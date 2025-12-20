# VLR Stats MCP - Setup Guide

## Installation

1. **Install dependencies with uv:**
```bash
uv venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
uv pip install -e .
```

> Don't have uv? Install it: `pip install uv` or see [uv docs](https://github.com/astral-sh/uv)

2. **Test the server:**
```bash
python src/vlr_mcp.py
```
You should see the FastMCP banner with "Server name: VLR Stats"

---

## Claude Desktop Configuration

### Find Your Config File

- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`
- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Linux:** `~/.config/Claude/claude_desktop_config.json`

### Choose Your Setup

**Windows + WSL:**
```json
{
  "mcpServers": {
    "vlr-stats": {
      "command": "wsl",
      "args": [
        "/home/<username>/path/to/vlr-stats-mcp/.venv/bin/python",
        "/home/<username>/path/to/vlr-stats-mcp/src/vlr_mcp.py"
      ]
    }
  }
}
```

**Windows Native:**
```json
{
  "mcpServers": {
    "vlr-stats": {
      "command": "C:\\path\\to\\vlr-stats-mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\vlr-stats-mcp\\src\\vlr_mcp.py"]
    }
  }
}
```

**Linux/macOS:**
```json
{
  "mcpServers": {
    "vlr-stats": {
      "command": "/path/to/vlr-stats-mcp/.venv/bin/python",
      "args": ["/path/to/vlr-stats-mcp/src/vlr_mcp.py"]
    }
  }
}
```

### Restart Claude Desktop

**Important:** Fully quit Claude Desktop (don't just close the window), then restart it.

- Windows: Right-click system tray icon → Exit
- macOS: Right-click Dock icon → Quit

---

## Verify Installation

1. Look for the MCP icon in Claude Desktop
2. Click it to see "vlr-stats" listed
3. Ask Claude: **"What are upcoming VALORANT matches?"**

---

## Troubleshooting

**Server not showing?**
- Verify JSON syntax in config file (no trailing commas)
- Check paths are absolute and correct
- Make sure you fully quit and restarted Claude Desktop

**Test your Python path:**
```bash
# WSL
wsl /path/to/.venv/bin/python --version

# Windows
C:\path\to\.venv\Scripts\python.exe --version

# Linux/macOS
/path/to/.venv/bin/python --version
```

**Check server manually:**
```bash
python src/vlr_mcp.py
```

**Still not working?**
- Check Claude Desktop logs: `%APPDATA%\Claude\logs` (Windows) or `~/.config/Claude/logs` (Linux)
- Ensure all dependencies are installed: `uv pip list`
- Verify Python 3.10+: `python --version`
- Run the test suite: `python test_tools.py`
