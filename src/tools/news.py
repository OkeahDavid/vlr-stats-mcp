"""News-related MCP tools — recent VALORANT esports articles from VLR.gg."""

import logging
import re

from fastmcp import FastMCP

from src.config import BASE_URL, fetch_soup

logger = logging.getLogger(__name__)

mcp = FastMCP("VLR News")

_MONTHS = ("January", "February", "March", "April", "May", "June", "July",
           "August", "September", "October", "November", "December")


@mcp.tool()
async def get_news(limit: int = 10) -> str:
    """
    Get recent VALORANT esports news articles from VLR.gg.

    Args:
        limit: Maximum number of articles to return (default: 10)

    Returns:
        Formatted list of recent articles with title, blurb, date, and author
    """
    soup = await fetch_soup(f"{BASE_URL}/news")
    articles = []

    for item in soup.find_all('a', class_='wf-module-item', limit=limit):
        try:
            # News items carry no useful class names; read the text nodes in order.
            parts = [p for p in item.stripped_strings if p and p != "•"]
            if not parts:
                continue

            title = parts[0]
            author = ""
            date = ""
            desc = ""
            for p in parts[1:]:
                if p.startswith("by "):
                    author = p[len("by "):]
                elif any(m in p for m in _MONTHS) or re.match(r'^[A-Za-z]+ \d', p):
                    date = p
                elif not desc:
                    desc = p

            articles.append({
                'title': title,
                'desc': desc,
                'date': date,
                'author': author,
                'link': BASE_URL + item.get('href', ''),
            })
        except Exception as e:
            logger.warning("Failed to parse news item: %s", e)
            continue

    if not articles:
        return "No news articles found."

    result = "Recent VALORANT News:\n\n"
    for i, a in enumerate(articles, 1):
        result += f"{i}. {a['title']}\n"
        if a['desc']:
            result += f"   {a['desc']}\n"
        meta = " · ".join(x for x in (a['date'], f"by {a['author']}" if a['author'] else "") if x)
        if meta:
            result += f"   {meta}\n"
        result += f"   Link: {a['link']}\n\n"

    return result
