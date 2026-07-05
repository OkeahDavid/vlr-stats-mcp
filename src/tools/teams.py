"""Team-related MCP tools — rankings, team detail, team matches, head-to-head."""

import logging

from fastmcp import FastMCP

from src.config import BASE_URL, fetch_soup, make_client, resolve_search

logger = logging.getLogger(__name__)

mcp = FastMCP("VLR Teams")

_STAFF_ROLES = {"manager", "head coach", "assistant coach", "coach", "analyst"}


def _team_matches_url(team_url: str) -> str:
    """Turn a /team/<id>/<slug> URL into its /team/matches/<id>/<slug> counterpart."""
    return team_url.replace(f"{BASE_URL}/team/", f"{BASE_URL}/team/matches/", 1)


def _parse_m_item(card):
    """Parse a team-matches `m-item` card into a normalised dict, or None."""
    teams = card.find_all("div", class_="m-item-team")
    if len(teams) < 2:
        return None

    def team_label(t):
        name = t.find("span", class_="m-item-team-name")
        tag = t.find("span", class_="m-item-team-tag")
        return (name.get_text(strip=True) if name else t.get_text(" ", strip=True),
                tag.get_text(strip=True) if tag else "")

    own_name, own_tag = team_label(teams[0])
    opp_name, opp_tag = team_label(teams[1])

    result_el = card.find("div", class_="m-item-result")
    scores = [s.get_text(strip=True) for s in result_el.find_all("span")] if result_el else []
    completed = len(scores) >= 2 and scores[0].isdigit() and scores[1].isdigit()

    event_el = card.find("div", class_="m-item-event")
    event = ' '.join(event_el.get_text(" ", strip=True).split()) if event_el else "Unknown Event"

    date_el = card.find("div", class_="m-item-date")
    date = ' '.join(date_el.get_text(" ", strip=True).split()) if date_el else ""

    return {
        "own_name": own_name, "own_tag": own_tag,
        "opp_name": opp_name, "opp_tag": opp_tag,
        "scores": scores, "completed": completed,
        "event": event, "date": date,
        "link": BASE_URL + card.get("href", ""),
    }


@mcp.tool()
async def get_team_rankings(region: str = "international") -> str:
    """
    Get team rankings from VLR.gg.

    Args:
        region: Region to filter rankings (international, north-america, europe, etc.)

    Returns:
        Formatted string containing team rankings
    """
    soup = await fetch_soup(f"{BASE_URL}/rankings/{region}")
    rankings = []

    rows = soup.find_all('tr')

    for row in rows:
        team_cell = row.find('td', class_='rank-item-team')
        if not team_cell:
            continue

        try:
            rank_cell = row.find('td', class_='rank-item-rank')
            rank = rank_cell.text.strip() if rank_cell else "?"

            team_text = ' '.join(team_cell.stripped_strings)
            parts = team_text.split()
            if len(parts) >= 2:
                team_name = ' '.join(parts[:-1])
                region_name = parts[-1]
            else:
                team_name = team_text
                region_name = ""

            rating_cell = row.find('td', class_='rank-item-rating')
            rating = rating_cell.text.strip() if rating_cell else ""

            rankings.append({
                'rank': rank,
                'team': team_name,
                'region': region_name,
                'rating': rating,
            })

            if len(rankings) >= 20:
                break

        except Exception as e:
            logger.warning("Failed to parse ranking row: %s", e)
            continue

    if not rankings:
        return f"No rankings found for region: {region}"

    result = f"VALORANT Team Rankings ({region}):\n\n"
    for ranking in rankings:
        result += f"{ranking['rank']}. {ranking['team']}"
        if ranking['region']:
            result += f" ({ranking['region']})"
        if ranking['rating']:
            result += f" - Rating: {ranking['rating']}"
        result += "\n"

    return result


@mcp.tool()
async def search_team(team_name: str) -> str:
    """
    Search for a team on VLR.gg and return its profile: tag, roster, and staff.

    Args:
        team_name: Name of the team to search for

    Returns:
        Team profile including active roster (players) and staff
    """
    async with make_client() as client:
        team_url, found_name = await resolve_search(team_name, "/team/", client=client)
        if not team_url:
            return f"No team found matching '{team_name}'"

        soup = await fetch_soup(team_url, client=client)

    title_el = soup.find('h1', class_='wf-title')
    name = title_el.get_text(strip=True) if title_el else found_name

    tag_el = soup.find('h2', class_='team-header-tag')
    tag = tag_el.get_text(strip=True) if tag_el else ""

    players, staff = [], []
    for item in soup.find_all('div', class_='team-roster-item'):
        alias_el = item.find('div', class_='team-roster-item-name-alias')
        if not alias_el:
            continue
        alias = alias_el.get_text(strip=True)
        real_el = item.find('div', class_='team-roster-item-name-real')
        real = real_el.get_text(strip=True) if real_el else ""
        role_el = item.find('div', class_='wf-tag')
        role = role_el.get_text(strip=True).lower() if role_el else ""

        entry = {'alias': alias, 'real': real, 'role': role}
        if role and role in _STAFF_ROLES:
            staff.append(entry)
        else:
            players.append(entry)

    result = f"Team: {name}"
    if tag:
        result += f" [{tag}]"
    result += f"\nLink: {team_url}\n"

    if players:
        result += "\nRoster:\n"
        for p in players:
            real_str = f" ({p['real']})" if p['real'] else ""
            result += f"  - {p['alias']}{real_str}\n"

    if staff:
        result += "\nStaff:\n"
        for s in staff:
            real_str = f" ({s['real']})" if s['real'] else ""
            result += f"  - {s['alias']}{real_str} — {s['role']}\n"

    if not players and not staff:
        result += "\nNo roster information available.\n"

    return result


@mcp.tool()
async def get_team_matches(team_name: str, limit: int = 10, match_type: str = "results") -> str:
    """
    Get recent or upcoming matches for a specific team, from the team's own page.

    Args:
        team_name: Name of the team to search for
        limit: Maximum number of matches to return (default: 10)
        match_type: "results" for completed matches, "upcoming" for scheduled ones

    Returns:
        Formatted string containing team-specific match information
    """
    want_completed = match_type != "upcoming"
    group = "completed" if want_completed else "upcoming"

    async with make_client() as client:
        team_url, found_name = await resolve_search(team_name, "/team/", client=client)
        if not team_url:
            return f"Team '{team_name}' not found"

        soup = await fetch_soup(_team_matches_url(team_url),
                                params={"group": group}, client=client)

    matches = []
    for card in soup.find_all("a", class_="m-item"):
        item = _parse_m_item(card)
        if not item or item["completed"] != want_completed:
            continue
        matches.append(item)
        if len(matches) >= limit:
            break

    if not matches:
        kind = "recent" if want_completed else "upcoming"
        return f"No {kind} matches found for {found_name}"

    heading = "Recent" if want_completed else "Upcoming"
    result = f"{heading} Matches for {found_name}:\n\n"
    for i, m in enumerate(matches, 1):
        if m["completed"]:
            own_s, opp_s = m["scores"][0], m["scores"][1]
            outcome = "W" if int(own_s) > int(opp_s) else "L"
            result += f"{i}. {m['own_name']} {own_s} - {opp_s} {m['opp_name']}  ({outcome})\n"
        else:
            result += f"{i}. {m['own_name']} vs {m['opp_name']}\n"
        result += f"   Event: {m['event']}\n"
        if m["date"]:
            result += f"   Date: {m['date']}\n"
        result += f"   Link: {m['link']}\n\n"

    return result


@mcp.tool()
async def get_head_to_head(team1: str, team2: str, limit: int = 10) -> str:
    """
    Get the head-to-head record between two teams, based on their completed matches.

    Args:
        team1: First team name
        team2: Second team name
        limit: Maximum number of past meetings to list (default: 10)

    Returns:
        Overall W-L record for team1 vs team2 plus a list of recent meetings
    """
    async with make_client() as client:
        url1, name1 = await resolve_search(team1, "/team/", client=client)
        if not url1:
            return f"Team '{team1}' not found"
        url2, name2 = await resolve_search(team2, "/team/", client=client)
        if not url2:
            return f"Team '{team2}' not found"

        # Grab team2's tag so we can match it in team1's opponent cells.
        soup2 = await fetch_soup(url2, client=client)
        tag2_el = soup2.find('h2', class_='team-header-tag')
        tag2 = tag2_el.get_text(strip=True).lower() if tag2_el else ""

        # Scan the first two pages of team1's completed match history.
        cards = []
        for page in (1, 2):
            soup1 = await fetch_soup(
                _team_matches_url(url1),
                params={"group": "completed", "page": page}, client=client)
            cards.extend(soup1.find_all("a", class_="m-item"))

    name2_l = name2.lower()
    meetings = []
    wins = losses = 0
    seen_links = set()
    for card in cards:
        item = _parse_m_item(card)
        if not item or not item["completed"]:
            continue
        if item["link"] in seen_links:
            continue
        opp_name_l = item["opp_name"].lower()
        opp_tag_l = item["opp_tag"].lower()
        # Exact name or exact tag only — loose substring matching wrongly pairs
        # e.g. "LOUD" with "Cloud9".
        is_match = opp_name_l == name2_l or (tag2 and opp_tag_l == tag2)
        if not is_match:
            continue

        own_s, opp_s = int(item["scores"][0]), int(item["scores"][1])
        if own_s > opp_s:
            wins += 1
        else:
            losses += 1
        seen_links.add(item["link"])
        meetings.append(item)

    if not meetings:
        return f"No completed head-to-head matches found between {name1} and {name2}."

    result = f"Head-to-Head: {name1} vs {name2}\n"
    result += f"Record (from {name1}'s perspective): {wins}W - {losses}L "
    result += f"across {len(meetings)} meeting(s)\n\n"

    for i, m in enumerate(meetings[:limit], 1):
        own_s, opp_s = m["scores"][0], m["scores"][1]
        outcome = "W" if int(own_s) > int(opp_s) else "L"
        result += f"{i}. {m['own_name']} {own_s} - {opp_s} {m['opp_name']}  ({outcome})\n"
        result += f"   Event: {m['event']}\n"
        if m["date"]:
            result += f"   Date: {m['date']}\n"
        result += f"   Link: {m['link']}\n\n"

    return result
