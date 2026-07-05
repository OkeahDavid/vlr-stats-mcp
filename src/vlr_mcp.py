"""VLR.gg MCP Server - Access VALORANT esports data through Claude."""

from fastmcp import FastMCP

from src.tools.matches import mcp as matches_server
from src.tools.teams import mcp as teams_server
from src.tools.players import mcp as players_server
from src.tools.events import mcp as events_server
from src.tools.stats import mcp as stats_server
from src.tools.news import mcp as news_server
from src.tools.agents import mcp as agents_server

# Main server that composes all tool modules
mcp = FastMCP("VLR Stats")

mcp.mount(matches_server)
mcp.mount(teams_server)
mcp.mount(players_server)
mcp.mount(events_server)
mcp.mount(stats_server)
mcp.mount(news_server)
mcp.mount(agents_server)


def main():
    """Entry point for the MCP server."""
    mcp.run()


if __name__ == "__main__":
    main()
