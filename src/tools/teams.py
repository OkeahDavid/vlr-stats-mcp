"""Team-related MCP tools — search, rankings, and team matches."""

import logging

from fastmcp import FastMCP
import httpx
from bs4 import BeautifulSoup

from src.config import BASE_URL, HEADERS, TIMEOUT

logger = logging.getLogger(__name__)

mcp = FastMCP("VLR Teams")


@mcp.tool()
async def get_team_rankings(region: str = "international") -> str:
    """
    Get team rankings from VLR.gg.

    Args:
        region: Region to filter rankings (international, north-america, europe, etc.)

    Returns:
        Formatted string containing team rankings
    """
    async with httpx.AsyncClient(headers=HEADERS, timeout=TIMEOUT) as client:
        response = await client.get(f"{BASE_URL}/rankings/{region}")
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'lxml')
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
    Search for a specific team on VLR.gg and get their information.

    Args:
        team_name: Name of the team to search for

    Returns:
        Team information and recent matches
    """
    async with httpx.AsyncClient(headers=HEADERS, timeout=TIMEOUT, follow_redirects=True) as client:
        response = await client.get(f"{BASE_URL}/search", params={"q": team_name})
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'lxml')

        team_link = soup.find(
            'a', class_='search-item',
            href=lambda x: x and '/team/' in x if x else False,
        )
        if not team_link:
            return f"No team found matching '{team_name}'"

        team_url = BASE_URL + team_link.get('href', '')
        team_name_found = team_link.find('div', class_='search-item-title')
        team_name_text = team_name_found.text.strip() if team_name_found else team_name

        response = await client.get(team_url)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'lxml')

        result = f"Team: {team_name_text}\n"
        result += f"Link: {team_url}\n\n"

        roster_section = soup.find('div', class_='wf-card')
        if roster_section:
            result += "Recent Information Available - visit the link for detailed stats.\n"

        return result


@mcp.tool()
async def get_team_matches(team_name: str, limit: int = 10, match_type: str = "results") -> str:
    """
    Get recent or upcoming matches for a specific team.

    Args:
        team_name: Name of the team to search for
        limit: Maximum number of matches to return (default: 10)
        match_type: Type of matches - "results" for past matches, "upcoming" for future matches

    Returns:
        Formatted string containing team-specific match information
    """
    async with httpx.AsyncClient(follow_redirects=True, headers=HEADERS, timeout=TIMEOUT) as client:
        search_response = await client.get(f"{BASE_URL}/search", params={"q": team_name})
        search_response.raise_for_status()

        search_soup = BeautifulSoup(search_response.text, 'lxml')
        team_link = search_soup.find(
            'a', class_='search-item',
            href=lambda x: x and '/team/' in x if x else False,
        )

        if not team_link:
            return f"Team '{team_name}' not found"

        team_name_found = team_link.find('div', class_='search-item-title')
        team_display_name = team_name_found.text.strip() if team_name_found else team_name

        endpoint = "/matches/results" if match_type == "results" else "/matches"
        response = await client.get(f"{BASE_URL}{endpoint}")
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'lxml')
        matches = []

        match_cards = soup.find_all('a', class_='wf-module-item')

        search_terms = [team_display_name.lower()]
        if ' ' in team_display_name:
            search_terms.append(team_display_name.split()[0].lower())

        for card in match_cards:
            try:
                teams = card.find_all('div', class_='match-item-vs-team-name')
                if len(teams) < 2:
                    continue

                team1 = teams[0].text.strip()
                team2 = teams[1].text.strip()

                team_found = False
                for term in search_terms:
                    if term in team1.lower() or term in team2.lower():
                        team_found = True
                        break

                if not team_found:
                    continue

                match_link = BASE_URL + card.get('href', '')

                event = card.find('div', class_='match-item-event')
                event_name = event.text.strip() if event else "Unknown Event"

                if match_type == "results":
                    scores = card.find_all('div', class_='match-item-vs-team-score')
                    score1 = scores[0].text.strip() if len(scores) > 0 else "-"
                    score2 = scores[1].text.strip() if len(scores) > 1 else "-"

                    matches.append({
                        'teams': f"{team1} {score1} - {score2} {team2}",
                        'event': event_name,
                        'link': match_link,
                    })
                else:
                    time = card.find('div', class_='ml-eta')
                    match_time = time.text.strip() if time else "Time TBD"

                    matches.append({
                        'teams': f"{team1} vs {team2}",
                        'event': event_name,
                        'time': match_time,
                        'link': match_link,
                    })

                if len(matches) >= limit:
                    break

            except Exception as e:
                logger.warning("Failed to parse team match card: %s", e)
                continue

        if not matches:
            match_type_text = "recent" if match_type == "results" else "upcoming"
            return f"No {match_type_text} matches found for {team_display_name}"

        match_type_text = "Recent" if match_type == "results" else "Upcoming"
        result = f"{match_type_text} Matches for {team_display_name}:\n\n"

        for i, match in enumerate(matches, 1):
            result += f"{i}. {match['teams']}\n"
            result += f"   Event: {match['event']}\n"
            if 'time' in match:
                result += f"   Time: {match['time']}\n"
            result += f"   Link: {match['link']}\n\n"

        return result
