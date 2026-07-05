"""Comprehensive test suite for VLR MCP server and all tools."""
import asyncio
import sys
import subprocess
import json
from pathlib import Path

# Add project root to path (relative, not hardcoded)
PROJECT_ROOT = str(Path(__file__).resolve().parent)
sys.path.insert(0, PROJECT_ROOT)

from src.tools.matches import (
    get_upcoming_matches as _get_upcoming_matches,
    get_live_matches as _get_live_matches,
    get_match_results as _get_match_results,
    get_match_details as _get_match_details,
)
from src.tools.teams import (
    get_team_rankings as _get_team_rankings,
    search_team as _search_team,
    get_team_matches as _get_team_matches,
    get_head_to_head as _get_head_to_head,
)
from src.tools.players import (
    get_player_stats as _get_player_stats,
)
from src.tools.events import (
    get_events as _get_events,
    get_event_details as _get_event_details,
)
from src.tools.stats import (
    get_stats_leaderboard as _get_stats_leaderboard,
)
from src.tools.news import (
    get_news as _get_news,
)
from src.tools.agents import (
    get_agent_stats as _get_agent_stats,
)

# @mcp.tool() wraps functions into FunctionTool objects; unwrap to call directly
get_upcoming_matches = _get_upcoming_matches.fn
get_live_matches = _get_live_matches.fn
get_match_results = _get_match_results.fn
get_match_details = _get_match_details.fn
get_team_rankings = _get_team_rankings.fn
search_team = _search_team.fn
get_team_matches = _get_team_matches.fn
get_head_to_head = _get_head_to_head.fn
get_player_stats = _get_player_stats.fn
get_events = _get_events.fn
get_event_details = _get_event_details.fn
get_stats_leaderboard = _get_stats_leaderboard.fn
get_news = _get_news.fn
get_agent_stats = _get_agent_stats.fn


BASE_URL = "https://www.vlr.gg"


def _first_match_link(results_text: str) -> str | None:
    """Pull the first match URL out of a get_match_results block."""
    for line in results_text.splitlines():
        line = line.strip()
        if line.startswith("Link: https://www.vlr.gg/"):
            return line.split("Link: ", 1)[1]
    return None


async def test_mcp_server_init():
    """Test MCP server initialization."""
    server_script = str(Path(PROJECT_ROOT) / "src" / "vlr_mcp.py")
    proc = subprocess.Popen(
        [sys.executable, server_script],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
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


async def test_get_upcoming_matches():
    """Test fetching upcoming matches via the real tool."""
    result = await get_upcoming_matches(limit=3)
    assert isinstance(result, str)
    assert "Upcoming VALORANT Matches" in result or "No upcoming matches" in result
    return f"OK — {len(result)} chars"


async def test_get_live_matches():
    """Test fetching live matches via the real tool."""
    result = await get_live_matches()
    assert isinstance(result, str)
    assert "LIVE VALORANT Matches" in result or "No matches are live" in result
    return f"OK — {len(result)} chars"


async def test_get_match_results():
    """Test fetching match results via the real tool."""
    result = await get_match_results(limit=3)
    assert isinstance(result, str)
    assert "Recent VALORANT Match Results" in result or "No recent results" in result
    return f"OK — {len(result)} chars"


async def test_get_match_details():
    """Test fetching per-map match detail via the real tool."""
    results = await get_match_results(limit=5)
    link = _first_match_link(results)
    assert link, "could not find a match link to test against"
    result = await get_match_details(match=link)
    assert isinstance(result, str)
    assert "Match:" in result
    return f"OK — {len(result)} chars"


async def test_get_team_rankings():
    """Test fetching team rankings via the real tool."""
    result = await get_team_rankings(region="international")
    assert isinstance(result, str)
    assert "Team Rankings" in result or "No rankings" in result
    return f"OK — {len(result)} chars"


async def test_search_team():
    """Test searching for a team via the real tool."""
    result = await search_team(team_name="Sentinels")
    assert isinstance(result, str)
    assert "Team:" in result or "No team found" in result
    return f"OK — {len(result)} chars"


async def test_get_events():
    """Test fetching events via the real tool."""
    result = await get_events(status="ongoing")
    assert isinstance(result, str)
    assert "Events" in result or "No ongoing events" in result
    return f"OK — {len(result)} chars"


async def test_get_event_details():
    """Test fetching a single event's details via the real tool."""
    result = await get_event_details(event="2952")
    assert isinstance(result, str)
    assert "Event:" in result
    return f"OK — {len(result)} chars"


async def test_get_team_matches():
    """Test fetching team-specific completed matches via the real tool."""
    result = await get_team_matches(team_name="G2", limit=3, match_type="results")
    assert isinstance(result, str)
    return f"OK — {len(result)} chars"


async def test_get_team_matches_upcoming():
    """Test fetching team-specific upcoming matches via the real tool."""
    result = await get_team_matches(team_name="Paper Rex", limit=3, match_type="upcoming")
    assert isinstance(result, str)
    return f"OK — {len(result)} chars"


async def test_get_head_to_head():
    """Test the head-to-head tool via the real tool."""
    result = await get_head_to_head(team1="Sentinels", team2="LOUD", limit=5)
    assert isinstance(result, str)
    assert "Head-to-Head" in result or "No completed head-to-head" in result
    return f"OK — {len(result)} chars"


async def test_get_stats_leaderboard():
    """Test the stats leaderboard tool via the real tool."""
    result = await get_stats_leaderboard(region="all", timespan="30d", limit=5)
    assert isinstance(result, str)
    assert "Stats Leaderboard" in result or "No" in result
    return f"OK — {len(result)} chars"


async def test_get_stats_leaderboard_invalid_timespan():
    """Test that the stats leaderboard rejects unsupported timespans."""
    result = await get_stats_leaderboard(timespan="all")
    assert "Invalid timespan" in result
    return "OK — invalid timespan rejected"


async def test_get_stats_leaderboard_pagination():
    """Test that leaderboard paging returns a later rank window."""
    result = await get_stats_leaderboard(region="all", timespan="30d", limit=5, page=2)
    assert isinstance(result, str)
    assert "Stats Leaderboard" in result or "out of range" in result
    return f"OK — {len(result)} chars"


async def test_get_news():
    """Test fetching news via the real tool."""
    result = await get_news(limit=5)
    assert isinstance(result, str)
    assert "Recent VALORANT News" in result or "No news" in result
    return f"OK — {len(result)} chars"


async def test_get_agent_stats():
    """Test fetching event agent stats via the real tool."""
    result = await get_agent_stats(event="2952")
    assert isinstance(result, str)
    assert "Agent Composition" in result or "No agent stats" in result
    return f"OK — {len(result)} chars"


async def test_get_player_stats():
    """Test fetching player stats via the real tool."""
    result = await get_player_stats(player_name="TenZ", timespan="all")
    assert isinstance(result, str)
    assert "Player Profile" in result or "not found" in result
    return f"OK — {len(result)} chars"


async def test_get_player_stats_invalid_timespan():
    """Test that invalid timespan is rejected."""
    result = await get_player_stats(player_name="TenZ", timespan="999d")
    assert "Invalid timespan" in result
    return "OK — invalid timespan rejected"


async def test_all_tools():
    """Test MCP server initialization and all tool functions."""

    print("=" * 60)
    print("Testing VLR Stats MCP Server")
    print("=" * 60)

    tests = [
        ("MCP Server Initialization", test_mcp_server_init),
        ("get_upcoming_matches", test_get_upcoming_matches),
        ("get_live_matches", test_get_live_matches),
        ("get_match_results", test_get_match_results),
        ("get_match_details", test_get_match_details),
        ("get_team_rankings", test_get_team_rankings),
        ("search_team", test_search_team),
        ("get_events", test_get_events),
        ("get_event_details", test_get_event_details),
        ("get_team_matches", test_get_team_matches),
        ("get_team_matches (upcoming)", test_get_team_matches_upcoming),
        ("get_head_to_head", test_get_head_to_head),
        ("get_stats_leaderboard", test_get_stats_leaderboard),
        ("get_stats_leaderboard (bad timespan)", test_get_stats_leaderboard_invalid_timespan),
        ("get_stats_leaderboard (page 2)", test_get_stats_leaderboard_pagination),
        ("get_news", test_get_news),
        ("get_agent_stats", test_get_agent_stats),
        ("get_player_stats", test_get_player_stats),
        ("get_player_stats (bad timespan)", test_get_player_stats_invalid_timespan),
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
    return failed


if __name__ == "__main__":
    failures = asyncio.run(test_all_tools())
    sys.exit(1 if failures else 0)
