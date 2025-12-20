# VLR Stats MCP

A Model Context Protocol (MCP) server that provides Claude with access to VLR.gg VALORANT esports data. Built with FastMCP for easy integration with Claude Desktop.

## Features

This MCP server provides the following tools to access VALORANT esports data:

- **get_upcoming_matches** - Get upcoming VALORANT matches with team names, events, and timing
- **get_match_results** - View recent match results with scores and events
- **get_team_rankings** - Access current team rankings (top 20)
- **search_team** - Search for specific teams and get their information
- **get_events** - Browse ongoing, upcoming, and completed VALORANT tournaments

## Quick Start

### Installation

1. Clone this repository:
```bash
git clone <your-repo-url>
cd vlr-stats-mcp
```

2. Create a virtual environment and install dependencies:
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

3. Test the server:
```bash
python src/vlr_mcp.py
```

### Claude Desktop Integration

Add the MCP server to your Claude Desktop configuration:

**Configuration file location:**
- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`
- Linux: `~/.config/Claude/claude_desktop_config.json`

**Quick config example:**
```json
{
  "mcpServers": {
    "vlr-stats": {
      "command": "python",
      "args": ["/absolute/path/to/vlr-stats-mcp/src/vlr_mcp.py"]
    }
  }
}
```

📖 **For detailed setup instructions including WSL, Windows, and macOS configurations, see [SETUP.md](SETUP.md)**

After adding the configuration, restart Claude Desktop completely and the VLR Stats tools will be available!

## Example Usage

Once integrated, you can ask Claude:

- "What are the upcoming VALORANT matches?"
- "Show me recent match results"
- "What are the current team rankings?"
- "Search for Team Liquid"
- "What VALORANT events are happening now?"

## Tools Reference

| Tool | Description |
|------|-------------|
| `get_upcoming_matches(limit)` | Returns upcoming VALORANT matches |
| `get_match_results(limit)` | Returns recent match results with scores |
| `get_team_rankings(region)` | Returns top 20 ranked teams |
| `search_team(team_name)` | Search for a specific team |
| `get_events(status)` | Returns VALORANT tournaments and events |

## Development

Built with:
- **[FastMCP](https://github.com/jlowin/fastmcp)** - Simplified MCP server framework
- **httpx** - Async HTTP client for fetching VLR.gg data
- **BeautifulSoup4** - HTML parsing for extracting match and team data

## Contributing

Contributions are welcome! Feel free to open issues or submit pull requests.

## License

See [LICENSE](LICENSE) file for details.

## Disclaimer

This is an unofficial tool and is not affiliated with VLR.gg or Riot Games. Please respect VLR.gg's terms of service and rate limits.
