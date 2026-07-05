"""Agent meta MCP tool — per-event agent pick rates and per-map win rates."""

import logging
import re

from fastmcp import FastMCP

from src.config import BASE_URL, fetch_soup

logger = logging.getLogger(__name__)

mcp = FastMCP("VLR Agents")


def _agents_url(event: str) -> str | None:
    """Build the /event/agents/<id> URL from an event id or any event URL."""
    e = str(event).strip()
    match = re.search(r'/event/(?:agents/)?(\d+)', e) or re.search(r'^(\d+)$', e)
    if not match:
        digits = re.search(r'(\d+)', e)
        if not digits:
            return None
        return f"{BASE_URL}/event/agents/{digits.group(1)}"
    return f"{BASE_URL}/event/agents/{match.group(1)}"


def _agent_name(th) -> str:
    """Get an agent name from a header cell (text, img alt, or img filename)."""
    text = th.get_text(strip=True)
    if text:
        return text
    img = th.find('img')
    if img:
        alt = (img.get('alt') or "").strip()
        if alt:
            return alt.capitalize()
        src = img.get('src', "")
        base = src.rsplit('/', 1)[-1].rsplit('.', 1)[0]
        return base.capitalize()
    return "?"


@mcp.tool()
async def get_agent_stats(event: str, top: int = 12) -> str:
    """
    Get agent-composition stats for a single event: overall agent pick rates plus
    per-map attack/defense win rates.

    Args:
        event: A VLR.gg event id or URL (e.g. "2952" or an /event/... link)
        top: Number of top agents (by overall pick rate) to list (default: 12)

    Returns:
        Formatted agent pick rates and per-map win rates for the event
    """
    url = _agents_url(event)
    if not url:
        return f"Could not determine an event id from '{event}'."

    soup = await fetch_soup(url)

    title_el = soup.find(class_='event-header-main-title') or soup.find('h1', class_='wf-title')
    title = title_el.get_text(strip=True) if title_el else "Event"

    table = soup.find('table', class_='wf-table')
    if not table:
        return f"No agent stats available for {title}."

    header_cells = table.find('tr').find_all('th')
    # Columns 0-3 are Map, #, ATK WIN, DEF WIN; agents start at index 4.
    agent_start = 4
    agent_names = [_agent_name(th) for th in header_cells[agent_start:]]

    body = table.find('tbody')
    rows = body.find_all('tr') if body else table.find_all('tr')[1:]
    if not rows:
        return f"No agent stats rows for {title}."

    def cell_texts(row):
        return [c.get_text(' ', strip=True) for c in row.find_all('td')]

    # First row (blank map name) is the all-maps aggregate; fall back to row 0.
    aggregate = None
    map_rows = []
    for row in rows:
        cells = cell_texts(row)
        if not cells:
            continue
        map_name = re.sub(r'^[A-Z]\s+', '', cells[0]).strip()
        if not map_name:
            aggregate = cells
        else:
            map_rows.append((map_name, cells))
    if aggregate is None and rows:
        aggregate = cell_texts(rows[0])

    result = f"Agent Composition — {title}\n"
    result += f"Link: {url}\n"

    # Overall pick rates from the aggregate row.
    picks = []
    for i, name in enumerate(agent_names):
        col = agent_start + i
        val = aggregate[col] if col < len(aggregate) else ""
        pct = re.match(r'(\d+)%', val or "")
        if pct and int(pct.group(1)) > 0:
            picks.append((name, int(pct.group(1)), val))
    picks.sort(key=lambda x: x[1], reverse=True)

    if picks:
        result += "\nMost-picked agents (overall):\n"
        for i, (name, _pct, val) in enumerate(picks[:top], 1):
            result += f"  {i}. {name} — {val}\n"

    if map_rows:
        result += "\nPer-map win rates (ATK / DEF):\n"
        for map_name, cells in map_rows:
            games = cells[1] if len(cells) > 1 else "?"
            atk = cells[2] if len(cells) > 2 else "?"
            deff = cells[3] if len(cells) > 3 else "?"
            result += f"  {map_name} ({games} maps): ATK {atk} / DEF {deff}\n"

    return result
