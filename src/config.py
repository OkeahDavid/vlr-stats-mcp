"""Shared configuration for VLR MCP tools."""

import httpx

BASE_URL = "https://www.vlr.gg"
HEADERS = {"User-Agent": "VLR-Stats-MCP/0.1.0 (esports stats bot)"}
TIMEOUT = httpx.Timeout(15.0)
