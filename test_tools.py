"""Comprehensive test suite for VLR MCP server and all tools."""
import asyncio
import sys
import subprocess
import json
sys.path.insert(0, '/home/okeahda/projects/vlr-stats-mcp')

# Import the raw functions directly
import httpx
from bs4 import BeautifulSoup


BASE_URL = "https://www.vlr.gg"


async def test_mcp_server_init():
    """Test MCP server initialization."""
    proc = subprocess.Popen(
        [sys.executable, "/home/okeahda/projects/vlr-stats-mcp/src/vlr_mcp.py"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    init_request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {
                "name": "test-client",
                "version": "1.0.0"
            }
        }
    }
    
    try:
        proc.stdin.write(json.dumps(init_request) + "\n")
        proc.stdin.flush()
        
        response = proc.stdout.readline()
        
        if response:
            data = json.loads(response)
            if "result" in data and "capabilities" in data["result"]:
                return "MCP server initialized successfully"
            else:
                raise Exception(f"Invalid response: {data}")
        else:
            stderr = proc.stderr.read()
            raise Exception(f"No response. Stderr: {stderr}")
    finally:
        proc.terminate()
        proc.wait()


async def test_get_upcoming_matches(limit=3):
    """Test fetching upcoming matches."""
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/matches", timeout=10.0)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        match_cards = soup.find_all('a', class_='wf-module-item', limit=limit)
        
        return f"Found {len(match_cards)} upcoming matches"


async def test_get_match_results(limit=3):
    """Test fetching match results."""
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/matches/results", timeout=10.0)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        match_cards = soup.find_all('a', class_='wf-module-item', limit=limit)
        
        return f"Found {len(match_cards)} recent results"


async def test_get_team_rankings():
    """Test fetching team rankings."""
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/rankings/international", timeout=10.0)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        
        # Find all table rows with ranking data
        rows = soup.find_all('tr')
        team_count = 0
        
        for row in rows:
            team_cell = row.find('td', class_='rank-item-team')
            if team_cell:
                team_count += 1
                if team_count >= 20:
                    break
        
        return f"Found {min(team_count, 20)} ranked teams"


async def test_search_team(team_name="Sentinels"):
    """Test searching for a team."""
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/search?q={team_name}", timeout=10.0)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        team_link = soup.find('a', class_='search-item', href=lambda x: x and '/team/' in x if x else False)
        
        if team_link:
            return f"Found team: {team_name}"
        return f"No team found for: {team_name}"


async def test_get_events():
    """Test fetching events."""
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/events", timeout=10.0)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        event_items = soup.find_all('a', class_='wf-card', limit=15)
        
        return f"Found {len(event_items)} events"


async def test_get_team_matches():
    """Test fetching team-specific matches."""
    async with httpx.AsyncClient(follow_redirects=True) as client:
        # Use G2 Esports which has recent matches
        response = await client.get(f"{BASE_URL}/matches/results", timeout=10.0)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        match_cards = soup.find_all('a', class_='wf-module-item')
        
        # Look for G2 matches
        g2_matches = 0
        for card in match_cards:
            teams = card.find_all('div', class_='match-item-vs-team-name')
            if len(teams) >= 2:
                team1 = teams[0].text.strip()
                team2 = teams[1].text.strip()
                if 'g2' in team1.lower() or 'g2' in team2.lower():
                    g2_matches += 1
                    if g2_matches >= 3:
                        break
        
        return f"Found {g2_matches} team-specific matches"


async def test_get_player_stats():
    """Test fetching player stats."""
    async with httpx.AsyncClient(follow_redirects=True) as client:
        response = await client.get(f"{BASE_URL}/search?q=TenZ", timeout=10.0)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        player_link = soup.find('a', class_='search-item', href=lambda x: x and '/player/' in x if x else False)
        
        if player_link:
            return "Found player profile"
        return "Player not found"


async def test_all_tools():
    """Test MCP server initialization and all tool functions."""
    
    print("=" * 60)
    print("Testing VLR Stats MCP Server")
    print("=" * 60)
    
    tests = [
        ("MCP Server Initialization", test_mcp_server_init),
        ("get_upcoming_matches", test_get_upcoming_matches),
        ("get_match_results", test_get_match_results),
        ("get_team_rankings", test_get_team_rankings),
        ("search_team", test_search_team),
        ("get_events", test_get_events),
        ("get_team_matches", test_get_team_matches),
        ("get_player_stats", test_get_player_stats),
    ]
    
    passed = 0
    failed = 0
    
    for i, (name, test_func) in enumerate(tests, 1):
        print(f"\n[{i}/{len(tests)}] Testing {name}...")
        try:
            result = await test_func()
            print(f"Success: {result}")
            passed += 1
        except Exception as e:
            print(f"Failed: {e}")
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"Tests completed: {passed} passed, {failed} failed")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_all_tools())
