"""VLR.gg MCP Server - Access VALORANT esports data through Claude."""

from fastmcp import FastMCP
import httpx
from bs4 import BeautifulSoup
from typing import Optional

# Initialize FastMCP server
mcp = FastMCP("VLR Stats")

BASE_URL = "https://www.vlr.gg"


@mcp.tool()
async def get_upcoming_matches(limit: int = 10) -> str:
    """
    Get upcoming VALORANT matches from VLR.gg.
    
    Args:
        limit: Maximum number of matches to return (default: 10)
    
    Returns:
        Formatted string containing upcoming match information
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/matches")
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        matches = []
        
        # Find match cards
        match_cards = soup.find_all('a', class_='wf-module-item', limit=limit)
        
        for card in match_cards:
            try:
                # Extract match details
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
                    'link': match_link
                })
            except Exception as e:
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
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/matches/results")
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        matches = []
        
        # Find match cards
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
                    'link': match_link
                })
            except Exception as e:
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
async def get_team_rankings(region: str = "international") -> str:
    """
    Get team rankings from VLR.gg.
    
    Args:
        region: Region to filter rankings (international, north-america, europe, etc.)
    
    Returns:
        Formatted string containing team rankings
    """
    async with httpx.AsyncClient() as client:
        # Use the regional rankings page which has actual team data
        response = await client.get(f"{BASE_URL}/rankings/{region}")
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        rankings = []
        
        # Find all table rows with ranking data
        rows = soup.find_all('tr')
        
        for row in rows:
            # Check if this row has team data
            team_cell = row.find('td', class_='rank-item-team')
            if not team_cell:
                continue
            
            try:
                # Extract rank
                rank_cell = row.find('td', class_='rank-item-rank')
                rank = rank_cell.text.strip() if rank_cell else "?"
                
                # Extract team name and region
                # The team cell contains text like "FNATIC     Europe"
                team_text = ' '.join(team_cell.stripped_strings)
                # Split and take first part as team name, last as region
                parts = team_text.split()
                if len(parts) >= 2:
                    team_name = ' '.join(parts[:-1])  # Everything except last word
                    region_name = parts[-1]  # Last word is the region
                else:
                    team_name = team_text
                    region_name = ""
                
                # Extract rating
                rating_cell = row.find('td', class_='rank-item-rating')
                rating = rating_cell.text.strip() if rating_cell else ""
                
                rankings.append({
                    'rank': rank,
                    'team': team_name,
                    'region': region_name,
                    'rating': rating
                })
                
                # Limit to top 20
                if len(rankings) >= 20:
                    break
                    
            except Exception as e:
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
    async with httpx.AsyncClient() as client:
        # Search for team
        response = await client.get(f"{BASE_URL}/search?q={team_name}")
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        
        # Find team link
        team_link = soup.find('a', class_='search-item')
        if not team_link:
            return f"No team found matching '{team_name}'"
        
        team_url = BASE_URL + team_link.get('href', '')
        team_name_found = team_link.find('div', class_='search-item-title')
        team_name_text = team_name_found.text.strip() if team_name_found else team_name
        
        # Get team page
        response = await client.get(team_url)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        
        result = f"Team: {team_name_text}\n"
        result += f"Link: {team_url}\n\n"
        
        # Try to get roster
        roster_section = soup.find('div', class_='wf-card')
        if roster_section:
            result += "Recent Information Available - visit the link for detailed stats.\n"
        
        return result


@mcp.tool()
async def get_events(status: str = "ongoing") -> str:
    """
    Get VALORANT events/tournaments from VLR.gg.
    
    Args:
        status: Event status - 'ongoing', 'upcoming', or 'completed'
    
    Returns:
        Formatted string containing event information
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/events")
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        events = []
        
        # Find event cards
        event_items = soup.find_all('a', class_='wf-card', limit=15)
        
        for item in event_items:
            try:
                event_link = BASE_URL + item.get('href', '')
                
                title_elem = item.find('div', class_='event-item-title')
                title = title_elem.text.strip() if title_elem else "Unknown Event"
                
                desc_elem = item.find('div', class_='event-item-desc')
                desc = desc_elem.text.strip() if desc_elem else ""
                
                dates_elem = item.find('div', class_='event-item-dates')
                dates = dates_elem.text.strip() if dates_elem else ""
                
                events.append({
                    'title': title,
                    'description': desc,
                    'dates': dates,
                    'link': event_link
                })
            except Exception as e:
                continue
        
        if not events:
            return "No events found."
        
        result = "VALORANT Events:\n\n"
        for i, event in enumerate(events, 1):
            result += f"{i}. {event['title']}\n"
            if event['description']:
                result += f"   {event['description']}\n"
            if event['dates']:
                result += f"   Dates: {event['dates']}\n"
            result += f"   Link: {event['link']}\n\n"
        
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
    async with httpx.AsyncClient(follow_redirects=True) as client:
        # First, search for the team to get its ID
        search_response = await client.get(f"{BASE_URL}/search?q={team_name}")
        search_response.raise_for_status()
        
        search_soup = BeautifulSoup(search_response.text, 'lxml')
        team_link = search_soup.find('a', class_='search-item', href=lambda x: x and '/team/' in x if x else False)
        
        if not team_link:
            return f"Team '{team_name}' not found"
        
        team_name_found = team_link.find('div', class_='search-item-title')
        team_display_name = team_name_found.text.strip() if team_name_found else team_name
        
        # Get team's match page
        endpoint = "/matches/results" if match_type == "results" else "/matches"
        response = await client.get(f"{BASE_URL}{endpoint}")
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        matches = []
        
        # Find all match cards and filter for this team (case-insensitive partial match)
        match_cards = soup.find_all('a', class_='wf-module-item')
        
        # Normalize team name for matching
        search_terms = [team_display_name.lower()]
        # Also add common variations
        if ' ' in team_display_name:
            search_terms.append(team_display_name.split()[0].lower())
        
        for card in match_cards:
            try:
                teams = card.find_all('div', class_='match-item-vs-team-name')
                if len(teams) < 2:
                    continue
                
                team1 = teams[0].text.strip()
                team2 = teams[1].text.strip()
                
                # Check if this match involves the team (flexible matching)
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
                        'link': match_link
                    })
                else:
                    time = card.find('div', class_='ml-eta')
                    match_time = time.text.strip() if time else "Time TBD"
                    
                    matches.append({
                        'teams': f"{team1} vs {team2}",
                        'event': event_name,
                        'time': match_time,
                        'link': match_link
                    })
                
                if len(matches) >= limit:
                    break
                    
            except Exception as e:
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
    # Validate timespan
    valid_timespans = ["30d", "60d", "90d", "all"]
    if timespan not in valid_timespans:
        return f"Invalid timespan '{timespan}'. Must be one of: {', '.join(valid_timespans)}"
    
    async with httpx.AsyncClient(follow_redirects=True) as client:
        # Search for player
        search_response = await client.get(f"{BASE_URL}/search?q={player_name}")
        search_response.raise_for_status()
        
        search_soup = BeautifulSoup(search_response.text, 'lxml')
        player_link = search_soup.find('a', class_='search-item', href=lambda x: x and '/player/' in x if x else False)
        
        if not player_link:
            return f"Player '{player_name}' not found"
        
        # Get the player URL (it will be a search redirect URL)
        player_search_url = BASE_URL + player_link.get('href', '')
        
        # First, get the real player URL by following redirects
        initial_response = await client.get(player_search_url)
        initial_response.raise_for_status()
        
        # Now we have the real player URL, add timespan parameter
        real_player_url = str(initial_response.url)
        player_url_with_timespan = f"{real_player_url}?timespan={timespan}"
        
        # Get player page with timespan
        response = await client.get(player_url_with_timespan)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        
        # Extract player name from page
        player_header = soup.find('h1', class_='wf-title')
        player_display_name = player_header.text.strip() if player_header else player_name
        
        # Find current team - look for the first team link with wf-module-item class
        # This represents the most recent/current team
        team_links = soup.find_all('a', class_='wf-module-item', href=lambda x: x and '/team/' in x if x else False)
        
        current_team = "Free Agent"
        team_url_str = ""
        team_status = ""
        
        if team_links:
            # First team link is the current/most recent team
            first_team_link = team_links[0]
            team_url_str = BASE_URL + first_team_link.get('href', '')
            
            # Extract team name - it's the first line of text
            team_full_text = first_team_link.text.strip()
            team_lines = [line.strip() for line in team_full_text.split('\n') if line.strip()]
            
            if team_lines:
                current_team = team_lines[0]
                
                # Check for status indicators (stand-in, inactive, etc.)
                team_text_lower = team_full_text.lower()
                if 'stand-in' in team_text_lower:
                    team_status = " (Stand-in)"
                elif 'inactive' in team_text_lower:
                    team_status = " (Inactive)"
                elif 'substitute' in team_text_lower:
                    team_status = " (Substitute)"
                
                # Check if there's a date range indicating past membership
                # If it says "joined in [month year]" with no end date, they're active
                # If it says "[start] – [end]", they're no longer on the team
                if '–' in team_full_text or '—' in team_full_text:
                    # This is a past team, look for "joined in" pattern
                    if 'joined in' not in team_full_text.lower():
                        # Past team, check if there's a current one
                        if len(team_links) > 1:
                            # This might be a past team, but let's keep it as is
                            team_status = " (Former)"
        
        # Try to find real name
        real_name = "N/A"
        # Look for player real name in various places
        player_info_divs = soup.find_all('div', class_='wf-title')
        for div in player_info_divs:
            text = div.text.strip()
            # Real name is usually different from player name and not a section title
            if text and text != player_display_name and not any(keyword in text.lower() for keyword in ['player', 'team', 'stats', 'matches']):
                real_name = text
                break
        
        # Build basic profile
        result = f"Player Profile: {player_display_name}\n"
        result += f"Timespan: {timespan.upper()}\n\n"
        if real_name != "N/A":
            result += f"Real Name: {real_name}\n"
        result += f"Current Team: {current_team}{team_status}\n"
        if team_url_str:
            result += f"Team Page: {team_url_str}\n"
        result += f"Profile: {str(response.url).split('?')[0]}\n"
        
        # Extract agent statistics
        container = soup.find('div', class_='player-summary-container')
        
        if container:
            # Check for "no data" message
            no_data_msg = container.find(string=lambda t: t and 'no agent data available' in t.lower() if t else False)
            
            if no_data_msg:
                result += f"\nNo agent statistics available for {timespan.upper()} timespan.\n"
                result += "Player has not played any recorded matches in this period.\n"
                return result
            
            table = container.find('table', class_='wf-table')
            
            if table:
                # Get table body rows
                tbody = table.find('tbody')
                rows = tbody.find_all('tr') if tbody else table.find_all('tr')[1:]
                
                if rows:
                    result += f"\n--- Agent Statistics ({timespan.upper()}) ---\n\n"
                    
                    agent_stats = []
                    
                    for row in rows:
                        cells = row.find_all(['td', 'th'])
                        
                        if len(cells) >= 14:
                            # First cell has the agent image
                            agent_img = cells[0].find('img')
                            agent_name = agent_img.get('alt', 'Unknown').capitalize() if agent_img else 'Unknown'
                            
                            # Extract stats (index 1-13)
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
                                'deaths': deaths
                            })
                    
                    if agent_stats:
                        # Display agent stats
                        for i, agent in enumerate(agent_stats, 1):
                            result += f"{i}. {agent['name']} - {agent['usage']}\n"
                            result += f"   Rating: {agent['rating']} | ACS: {agent['acs']} | K:D: {agent['kd']}\n"
                            result += f"   Rounds: {agent['rounds']} | ADR: {agent['adr']} | KAST: {agent['kast']}\n"
                            result += f"   KPR: {agent['kpr']} | APR: {agent['apr']} | FK/FD: {agent['fkpr']}/{agent['fdpr']}\n"
                            result += f"   Kills: {agent['kills']} | Deaths: {agent['deaths']}\n\n"
                        
                        # Find most used agent
                        most_used = agent_stats[0]
                        result += f"Most Used: {most_used['name']} ({most_used['usage']})\n"
                        
                        # Find best K:D agent (convert "1.45" to float for comparison)
                        try:
                            best_kd = max(agent_stats, key=lambda x: float(x['kd']) if x['kd'] and x['kd'] != '-' else 0)
                            result += f"Best K:D: {best_kd['name']} ({best_kd['kd']})\n"
                        except (ValueError, KeyError):
                            pass
                        
                        # Find highest ACS agent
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


if __name__ == "__main__":
    # Run the MCP server
    mcp.run()
