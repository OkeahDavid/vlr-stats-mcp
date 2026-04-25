"""Match-related MCP tools — upcoming matches and recent results."""

import logging

from fastmcp import FastMCP
import httpx
from bs4 import BeautifulSoup

from src.config import BASE_URL, HEADERS, TIMEOUT

logger = logging.getLogger(__name__)

mcp = FastMCP("VLR Matches")


@mcp.tool()
async def get_upcoming_matches(limit: int = 10) -> str:
    """
    Get upcoming VALORANT matches from VLR.gg.

    Args:
        limit: Maximum number of matches to return (default: 10)

    Returns:
        Formatted string containing upcoming match information
    """
    async with httpx.AsyncClient(headers=HEADERS, timeout=TIMEOUT) as client:
        response = await client.get(f"{BASE_URL}/matches")
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'lxml')
        matches = []

        match_cards = soup.find_all('a', class_='wf-module-item', limit=limit)

        for card in match_cards:
            try:
                match_link = BASE_URL + card.get('href', '')

                teams = card.find_all('div', class_='match-item-vs-team-name')
                team1 = teams[0].text.strip() if len(teams) > 0 else "TBD"
                team2 = teams[1].text.strip() if len(teams) > 1 else "TBD"

                event = card.find('div', class_='match-item-event')
                event_name = event.text.strip() if event else "Unknown Event"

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
async def get_match_results(limit: int = 10) -> str:
    """
    Get recent VALORANT match results from VLR.gg.

    Args:
        limit: Maximum number of results to return (default: 10)

    Returns:
        Formatted string containing recent match results
    """
    async with httpx.AsyncClient(headers=HEADERS, timeout=TIMEOUT) as client:
        response = await client.get(f"{BASE_URL}/matches/results")
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'lxml')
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
                event_name = event.text.strip() if event else "Unknown Event"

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
