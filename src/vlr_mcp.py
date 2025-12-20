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
        region: Region to filter rankings (international, na, eu, etc.)
    
    Returns:
        Formatted string containing team rankings
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/rankings")
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        rankings = []
        
        # Find ranking rows
        ranking_items = soup.find_all('div', class_='rank-item')
        
        for item in ranking_items[:20]:  # Top 20 teams
            try:
                rank_elem = item.find('div', class_='rank-item-rank')
                rank = rank_elem.text.strip() if rank_elem else "?"
                
                team_elem = item.find('div', class_='rank-item-team-name')
                team = team_elem.text.strip() if team_elem else "Unknown"
                
                region_elem = item.find('div', class_='rank-item-team-region')
                team_region = region_elem.text.strip() if region_elem else ""
                
                record_elem = item.find('div', class_='rank-item-record')
                record = record_elem.text.strip() if record_elem else ""
                
                rankings.append({
                    'rank': rank,
                    'team': team,
                    'region': team_region,
                    'record': record
                })
            except Exception as e:
                continue
        
        if not rankings:
            return "No rankings found."
        
        result = "VALORANT Team Rankings:\n\n"
        for ranking in rankings:
            result += f"{ranking['rank']}. {ranking['team']}"
            if ranking['region']:
                result += f" ({ranking['region']})"
            if ranking['record']:
                result += f" - {ranking['record']}"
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


if __name__ == "__main__":
    # Run the MCP server
    mcp.run()
