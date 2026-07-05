"""Match-related MCP tools — upcoming matches, live games, results, and match detail."""

import logging
import re

from fastmcp import FastMCP

from src.config import BASE_URL, fetch_soup

logger = logging.getLogger(__name__)

mcp = FastMCP("VLR Matches")


def _match_url(match: str) -> str:
    """Normalise a match id, path, or full URL into an absolute VLR.gg URL."""
    m = str(match).strip()
    if m.startswith("http"):
        return m
    if m.startswith("/"):
        return f"{BASE_URL}{m}"
    return f"{BASE_URL}/{m}"


def _both_stat(cell) -> str:
    """VLR stat cells hold combined/attack/defense spans; return the combined value."""
    both = cell.find("span", class_="mod-both")
    return both.get_text(strip=True) if both else cell.get_text(" ", strip=True)


@mcp.tool()
async def get_upcoming_matches(limit: int = 10) -> str:
    """
    Get upcoming VALORANT matches from VLR.gg.

    Args:
        limit: Maximum number of matches to return (default: 10)

    Returns:
        Formatted string containing upcoming match information
    """
    soup = await fetch_soup(f"{BASE_URL}/matches")
    matches = []

    match_cards = soup.find_all('a', class_='wf-module-item', limit=limit)

    for card in match_cards:
        try:
            match_link = BASE_URL + card.get('href', '')

            teams = card.find_all('div', class_='match-item-vs-team-name')
            team1 = teams[0].text.strip() if len(teams) > 0 else "TBD"
            team2 = teams[1].text.strip() if len(teams) > 1 else "TBD"

            event = card.find('div', class_='match-item-event')
            event_name = ' '.join(event.get_text(' ', strip=True).split()) if event else "Unknown Event"

            time = card.find('div', class_='ml-eta')
            match_time = time.text.strip() if time else "Time TBD"

            matches.append({
                'teams': f"{team1} vs {team2}",
                'event': event_name,
                'time': match_time,
                'link': match_link,
            })
        except Exception as e:
            logger.warning("Failed to parse upcoming match card: %s", e)
            continue

    if not matches:
        return "No upcoming matches found."

    result = "Upcoming VALORANT Matches:\n\n"
    for i, match in enumerate(matches, 1):
        result += f"{i}. {match['teams']}\n"
        result += f"   Event: {match['event']}\n"
        result += f"   Time: {match['time']}\n"
        result += f"   Link: {match['link']}\n\n"

    return result


@mcp.tool()
async def get_live_matches() -> str:
    """
    Get VALORANT matches that are currently LIVE on VLR.gg, with the live map score.

    Returns:
        Formatted string listing in-progress matches, or a note if none are live
    """
    soup = await fetch_soup(f"{BASE_URL}/matches")
    matches = []

    for card in soup.find_all('a', class_='wf-module-item'):
        status = card.find('div', class_='ml-status')
        if not status or status.text.strip().upper() != "LIVE":
            continue
        try:
            teams = card.find_all('div', class_='match-item-vs-team-name')
            team1 = teams[0].text.strip() if len(teams) > 0 else "TBD"
            team2 = teams[1].text.strip() if len(teams) > 1 else "TBD"

            scores = card.find_all('div', class_='match-item-vs-team-score')
            score1 = scores[0].text.strip() if len(scores) > 0 else "-"
            score2 = scores[1].text.strip() if len(scores) > 1 else "-"

            event = card.find('div', class_='match-item-event')
            event_name = ' '.join(event.get_text(' ', strip=True).split()) if event else "Unknown Event"

            matches.append({
                'teams': f"{team1} {score1} - {score2} {team2}",
                'event': ' '.join(event_name.split()),
                'link': BASE_URL + card.get('href', ''),
            })
        except Exception as e:
            logger.warning("Failed to parse live match card: %s", e)
            continue

    if not matches:
        return "No matches are live right now."

    result = "LIVE VALORANT Matches:\n\n"
    for i, match in enumerate(matches, 1):
        result += f"{i}. {match['teams']}  [LIVE]\n"
        result += f"   Event: {match['event']}\n"
        result += f"   Link: {match['link']}\n\n"

    return result


@mcp.tool()
async def get_match_results(limit: int = 10) -> str:
    """
    Get recent VALORANT match results from VLR.gg.

    Args:
        limit: Maximum number of results to return (default: 10)

    Returns:
        Formatted string containing recent match results
    """
    soup = await fetch_soup(f"{BASE_URL}/matches/results")
    matches = []

    match_cards = soup.find_all('a', class_='wf-module-item', limit=limit)

    for card in match_cards:
        try:
            match_link = BASE_URL + card.get('href', '')

            teams = card.find_all('div', class_='match-item-vs-team-name')
            team1 = teams[0].text.strip() if len(teams) > 0 else "TBD"
            team2 = teams[1].text.strip() if len(teams) > 1 else "TBD"

            scores = card.find_all('div', class_='match-item-vs-team-score')
            score1 = scores[0].text.strip() if len(scores) > 0 else "-"
            score2 = scores[1].text.strip() if len(scores) > 1 else "-"

            event = card.find('div', class_='match-item-event')
            event_name = ' '.join(event.get_text(' ', strip=True).split()) if event else "Unknown Event"

            matches.append({
                'teams': f"{team1} {score1} - {score2} {team2}",
                'event': event_name,
                'link': match_link,
            })
        except Exception as e:
            logger.warning("Failed to parse match result card: %s", e)
            continue

    if not matches:
        return "No recent results found."

    result = "Recent VALORANT Match Results:\n\n"
    for i, match in enumerate(matches, 1):
        result += f"{i}. {match['teams']}\n"
        result += f"   Event: {match['event']}\n"
        result += f"   Link: {match['link']}\n\n"

    return result


@mcp.tool()
async def get_match_details(match: str, players_per_team: int = 5) -> str:
    """
    Get the full detail for a single VALORANT match: map veto, per-map scores,
    and the per-player scoreboard (agent, ACS, K/D/A, ADR) for each map.

    Args:
        match: A VLR.gg match URL or numeric match id
               (e.g. "https://www.vlr.gg/706767/..." or "706767")
        players_per_team: How many players to list per team, per map (default: 5)

    Returns:
        Formatted, multi-map scoreboard for the match
    """
    url = _match_url(match)
    soup = await fetch_soup(url)

    team_names = [t.get_text(strip=True) for t in soup.find_all('div', class_='wf-title-med')]
    team1 = team_names[0] if len(team_names) > 0 else "Team 1"
    team2 = team_names[1] if len(team_names) > 1 else "Team 2"

    notes = [n.get_text(strip=True) for n in soup.find_all('div', class_='match-header-vs-note')]
    status_line = " · ".join(n for n in notes if n)

    series = soup.find('div', class_='match-header-event-series')
    series_text = ' '.join(series.get_text(' ', strip=True).split()) if series else ""

    event_el = soup.find('div', class_='match-header-event')
    event_text = ""
    if event_el:
        event_text = ' '.join(event_el.get_text(' ', strip=True).split())

    result = f"Match: {team1} vs {team2}\n"
    if status_line:
        result += f"Status: {status_line}\n"
    if event_text:
        result += f"Event: {event_text}\n"
    elif series_text:
        result += f"Event: {series_text}\n"
    result += f"Link: {url}\n"

    veto = soup.find('div', class_='match-header-note')
    if veto:
        result += f"\nVeto: {veto.get_text(' ', strip=True)}\n"

    games = [
        g for g in soup.find_all('div', class_='vm-stats-game')
        if g.get('data-game-id') and g.get('data-game-id') != 'all'
    ]

    if not games:
        result += "\nNo per-map scoreboard is available yet for this match.\n"
        return result

    for idx, game in enumerate(games, 1):
        map_el = game.find('div', class_='map')
        map_raw = map_el.get_text(' ', strip=True) if map_el else ""
        # Strip "PICK"/"BAN" markers and any "mm:ss" duration to get the map name.
        map_name = re.sub(r'\b(PICK|BAN)\b', '', map_raw, flags=re.I)
        map_name = re.sub(r'\d+:\d+', '', map_name).strip() or "Unknown Map"

        scores = [s.get_text(strip=True) for s in game.find_all('div', class_='score')]
        score_str = f"{scores[0]} - {scores[1]}" if len(scores) >= 2 else ""

        result += f"\n--- Map {idx}: {map_name}"
        if score_str:
            result += f"  ({team1} {score_str} {team2})"
        result += " ---\n"

        tables = game.find_all('table', class_='wf-table-inset')
        for t_i, table in enumerate(tables[:2]):
            team_label = team1 if t_i == 0 else team2
            result += f"  {team_label}:\n"
            rows = table.find_all('tr')[1:]
            for row in rows[:players_per_team]:
                name_el = row.find('div', class_='text-of')
                name = name_el.text.strip() if name_el else "?"

                agent = ""
                agent_cell = row.find('td', class_='mod-agents')
                if agent_cell:
                    img = agent_cell.find('img')
                    if img:
                        agent = (img.get('alt') or img.get('title') or "").capitalize()

                stat_cells = row.find_all('td', class_='mod-stat')
                vals = [_both_stat(c) for c in stat_cells]
                # Column order: R2.0, ACS, K, D, A, +/-, KAST, ADR, HS%, FK, FD, ...
                acs = vals[1] if len(vals) > 1 else "-"
                kills = vals[2] if len(vals) > 2 else "-"
                deaths = vals[3] if len(vals) > 3 else "-"
                assists = vals[4] if len(vals) > 4 else "-"
                adr = vals[7] if len(vals) > 7 else "-"

                agent_str = f" ({agent})" if agent else ""
                result += (f"    {name}{agent_str} — {acs} ACS, "
                           f"{kills}/{deaths}/{assists} K/D/A, {adr} ADR\n")

    return result
