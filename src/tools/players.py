"""Player-related MCP tools — player stats and agent performance."""

import logging

from fastmcp import FastMCP
import httpx
from bs4 import BeautifulSoup

from src.config import BASE_URL, HEADERS, TIMEOUT

logger = logging.getLogger(__name__)

mcp = FastMCP("VLR Players")


@mcp.tool()
async def get_player_stats(player_name: str, timespan: str = "all") -> str:
    """
    Get detailed statistics and agent performance for a specific VALORANT player.

    Args:
        player_name: Name of the player to search for (e.g., "TenZ", "aspas", "Demon1")
        timespan: Time period for stats - "30d", "60d", "90d", or "all" (default: "all")

    Returns:
        Player profile, team info, and detailed agent statistics with performance metrics
    """
    valid_timespans = ["30d", "60d", "90d", "all"]
    if timespan not in valid_timespans:
        return f"Invalid timespan '{timespan}'. Must be one of: {', '.join(valid_timespans)}"

    async with httpx.AsyncClient(follow_redirects=True, headers=HEADERS, timeout=TIMEOUT) as client:
        search_response = await client.get(f"{BASE_URL}/search", params={"q": player_name})
        search_response.raise_for_status()

        search_soup = BeautifulSoup(search_response.text, 'lxml')
        player_link = search_soup.find(
            'a', class_='search-item',
            href=lambda x: x and '/player/' in x if x else False,
        )

        if not player_link:
            return f"Player '{player_name}' not found"

        player_search_url = BASE_URL + player_link.get('href', '')

        initial_response = await client.get(player_search_url)
        initial_response.raise_for_status()

        real_player_url = str(initial_response.url)
        player_url_with_timespan = f"{real_player_url}?timespan={timespan}"

        response = await client.get(player_url_with_timespan)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'lxml')

        player_header = soup.find('h1', class_='wf-title')
        player_display_name = player_header.text.strip() if player_header else player_name

        team_links = soup.find_all(
            'a', class_='wf-module-item',
            href=lambda x: x and '/team/' in x if x else False,
        )

        current_team = "Free Agent"
        team_url_str = ""
        team_status = ""

        if team_links:
            first_team_link = team_links[0]
            team_url_str = BASE_URL + first_team_link.get('href', '')

            team_full_text = first_team_link.text.strip()
            team_lines = [line.strip() for line in team_full_text.split('\n') if line.strip()]

            if team_lines:
                current_team = team_lines[0]

                team_text_lower = team_full_text.lower()
                if 'stand-in' in team_text_lower:
                    team_status = " (Stand-in)"
                elif 'inactive' in team_text_lower:
                    team_status = " (Inactive)"
                elif 'substitute' in team_text_lower:
                    team_status = " (Substitute)"

                if '–' in team_full_text or '—' in team_full_text:
                    if 'joined in' not in team_full_text.lower():
                        if len(team_links) > 1:
                            team_status = " (Former)"

        real_name = "N/A"
        player_info_divs = soup.find_all('div', class_='wf-title')
        for div in player_info_divs:
            text = div.text.strip()
            if text and text != player_display_name and not any(
                keyword in text.lower()
                for keyword in ['player', 'team', 'stats', 'matches']
            ):
                real_name = text
                break

        result = f"Player Profile: {player_display_name}\n"
        result += f"Timespan: {timespan.upper()}\n\n"
        if real_name != "N/A":
            result += f"Real Name: {real_name}\n"
        result += f"Current Team: {current_team}{team_status}\n"
        if team_url_str:
            result += f"Team Page: {team_url_str}\n"
        result += f"Profile: {str(response.url).split('?')[0]}\n"

        container = soup.find('div', class_='player-summary-container')

        if container:
            no_data_msg = container.find(
                string=lambda t: t and 'no agent data available' in t.lower() if t else False,
            )

            if no_data_msg:
                result += f"\nNo agent statistics available for {timespan.upper()} timespan.\n"
                result += "Player has not played any recorded matches in this period.\n"
                return result

            table = container.find('table', class_='wf-table')

            if table:
                tbody = table.find('tbody')
                rows = tbody.find_all('tr') if tbody else table.find_all('tr')[1:]

                if rows:
                    result += f"\n--- Agent Statistics ({timespan.upper()}) ---\n\n"

                    agent_stats = []

                    for row in rows:
                        cells = row.find_all(['td', 'th'])

                        if len(cells) >= 14:
                            agent_img = cells[0].find('img')
                            agent_name = agent_img.get('alt', 'Unknown').capitalize() if agent_img else 'Unknown'

                            usage = cells[1].text.strip()
                            rounds = cells[2].text.strip()
                            rating = cells[3].text.strip()
                            acs = cells[4].text.strip()
                            kd = cells[5].text.strip()
                            adr = cells[6].text.strip()
                            kast = cells[7].text.strip()
                            kpr = cells[8].text.strip()
                            apr = cells[9].text.strip()
                            fkpr = cells[10].text.strip()
                            fdpr = cells[11].text.strip()
                            kills = cells[12].text.strip()
                            deaths = cells[13].text.strip()

                            agent_stats.append({
                                'name': agent_name,
                                'usage': usage,
                                'rounds': rounds,
                                'rating': rating,
                                'acs': acs,
                                'kd': kd,
                                'adr': adr,
                                'kast': kast,
                                'kpr': kpr,
                                'apr': apr,
                                'fkpr': fkpr,
                                'fdpr': fdpr,
                                'kills': kills,
                                'deaths': deaths,
                            })

                    if agent_stats:
                        for i, agent in enumerate(agent_stats, 1):
                            result += f"{i}. {agent['name']} - {agent['usage']}\n"
                            result += f"   Rating: {agent['rating']} | ACS: {agent['acs']} | K:D: {agent['kd']}\n"
                            result += f"   Rounds: {agent['rounds']} | ADR: {agent['adr']} | KAST: {agent['kast']}\n"
                            result += f"   KPR: {agent['kpr']} | APR: {agent['apr']} | FK/FD: {agent['fkpr']}/{agent['fdpr']}\n"
                            result += f"   Kills: {agent['kills']} | Deaths: {agent['deaths']}\n\n"

                        most_used = agent_stats[0]
                        result += f"Most Used: {most_used['name']} ({most_used['usage']})\n"

                        try:
                            best_kd = max(agent_stats, key=lambda x: float(x['kd']) if x['kd'] and x['kd'] != '-' else 0)
                            result += f"Best K:D: {best_kd['name']} ({best_kd['kd']})\n"
                        except (ValueError, KeyError):
                            pass

                        try:
                            best_acs = max(agent_stats, key=lambda x: float(x['acs']) if x['acs'] and x['acs'] != '-' else 0)
                            result += f"Highest ACS: {best_acs['name']} ({best_acs['acs']})\n"
                        except (ValueError, KeyError):
                            pass
                    else:
                        result += f"\nNo agent statistics available for {timespan.upper()} timespan.\n"
                        result += f"Player may not have played any matches in this period.\n"
                else:
                    result += f"\nNo agent statistics available for {timespan.upper()} timespan.\n"
                    result += f"Player may not have played any matches in this period.\n"
            else:
                result += f"\nNo agent statistics table found for {timespan.upper()} timespan.\n"
        else:
            result += "\nNo statistics container found on player page.\n"

        return result
