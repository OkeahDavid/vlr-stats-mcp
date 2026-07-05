"""Stats leaderboard MCP tool — top players by rating/ACS across events and regions."""

import logging

from fastmcp import FastMCP

from src.config import BASE_URL, fetch_soup, make_client

logger = logging.getLogger(__name__)

mcp = FastMCP("VLR Stats Leaderboard")

# VLR.gg's /stats page 500s on timespan=all, so only rolling windows are offered.
VALID_TIMESPANS = ["30d", "60d", "90d"]

# Columns pulled from the leaderboard, keyed by the table's header label.
_WANTED_COLUMNS = ["R 2.0", "ACS", "K:D", "KAST", "ADR", "HS%"]


@mcp.tool()
async def get_stats_leaderboard(
    region: str = "all",
    timespan: str = "30d",
    limit: int = 15,
    min_rounds: int = 100,
    page: int = 1,
) -> str:
    """
    Get the VLR.gg player stats leaderboard (top performers), filterable by region
    and time window.

    Args:
        region: Region code, e.g. "all", "na", "eu", "ap", "kr", "br", "jp",
                "la-s", "la-n", "oce", "mn", "gc" (default: "all")
        timespan: Rolling window - "30d", "60d", or "90d" (default: "30d").
                  Note: all-time is not supported by VLR's stats page.
        limit: Number of players per page (default: 15)
        min_rounds: Minimum rounds played to qualify (default: 100)
        page: 1-based page number for paging past the top `limit` (default: 1)

    Returns:
        Formatted leaderboard with Rating, ACS, K:D, KAST, ADR, and HS%
    """
    if timespan not in VALID_TIMESPANS:
        return (f"Invalid timespan '{timespan}'. The stats leaderboard supports: "
                f"{', '.join(VALID_TIMESPANS)}.")
    if page < 1:
        page = 1

    params = {
        "event_group_id": "all",
        "event_id": "all",
        "region": region,
        "country": "all",
        "min_rounds": str(min_rounds),
        "min_rating": "0",
        "agent": "all",
        "map_id": "all",
        "timespan": timespan,
    }

    # First hit sets the session cookie (the page 302s to itself, dropping the
    # query string); the second hit — same client, now cookied — honours filters.
    async with make_client() as client:
        try:
            await client.get(f"{BASE_URL}/stats")
        except Exception as e:
            logger.warning("Stats warmup request failed: %s", e)
        soup = await fetch_soup(f"{BASE_URL}/stats", params=params, client=client)

    table = soup.find("table", class_="wf-table")
    if not table:
        return f"No stats table found for region '{region}' ({timespan})."

    header_row = table.find("tr")
    headers = [th.get_text(" ", strip=True) for th in header_row.find_all("th")]
    col_index = {h: i for i, h in enumerate(headers)}

    body = table.find("tbody")
    rows = body.find_all("tr") if body else table.find_all("tr")[1:]

    entries = []
    for row in rows:
        cells = row.find_all("td")
        if not cells:
            continue
        name_el = row.find("div", class_="text-of")
        if not name_el:
            continue
        name = name_el.text.strip()
        team_el = row.find("div", class_="stats-player-country")
        team = team_el.text.strip() if team_el else ""

        values = {}
        for col in _WANTED_COLUMNS:
            i = col_index.get(col)
            values[col] = cells[i].get_text(" ", strip=True) if i is not None and i < len(cells) else "-"

        entries.append({"name": name, "team": team, "values": values})

    if not entries:
        return f"No qualifying players for region '{region}' ({timespan}, min {min_rounds} rounds)."

    start = (page - 1) * limit
    page_entries = entries[start:start + limit]
    if not page_entries:
        total_pages = (len(entries) + limit - 1) // limit
        return (f"Page {page} is out of range — only {len(entries)} qualifying players "
                f"({total_pages} page(s) at {limit} per page).")

    region_label = "All regions" if region == "all" else region.upper()
    result = (f"VALORANT Stats Leaderboard — {region_label}, last {timespan} "
              f"(ranks {start + 1}-{start + len(page_entries)} of {len(entries)}):\n\n")
    for offset, e in enumerate(page_entries):
        rank = start + offset + 1
        team_str = f" [{e['team']}]" if e["team"] else ""
        v = e["values"]
        result += f"{rank}. {e['name']}{team_str}\n"
        result += (f"   Rating: {v['R 2.0']} | ACS: {v['ACS']} | K:D: {v['K:D']} | "
                   f"KAST: {v['KAST']} | ADR: {v['ADR']} | HS%: {v['HS%']}\n")

    return result
