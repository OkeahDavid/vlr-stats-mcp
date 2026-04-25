"""Event-related MCP tools — tournaments and competitions."""

import logging

from fastmcp import FastMCP
import httpx
from bs4 import BeautifulSoup

from src.config import BASE_URL, HEADERS, TIMEOUT

logger = logging.getLogger(__name__)

mcp = FastMCP("VLR Events")


@mcp.tool()
async def get_events(status: str = "ongoing") -> str:
    """
    Get VALORANT events/tournaments from VLR.gg.

    Args:
        status: Event status - 'ongoing', 'upcoming', or 'completed'

    Returns:
        Formatted string containing event information
    """
    async with httpx.AsyncClient(headers=HEADERS, timeout=TIMEOUT) as client:
        response = await client.get(f"{BASE_URL}/events")
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'lxml')
        events = []

        event_items = soup.find_all('a', class_='wf-card')

        for item in event_items:
            try:
                card_text = item.text.lower()
                if status == "ongoing" and "ongoing" not in card_text:
                    continue
                elif status == "upcoming" and "upcoming" not in card_text:
                    continue
                elif status == "completed" and "completed" not in card_text:
                    continue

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
                    'link': event_link,
                })

                if len(events) >= 15:
                    break
            except Exception as e:
                logger.warning("Failed to parse event card: %s", e)
                continue

        if not events:
            return f"No {status} events found."

        result = f"VALORANT Events ({status.capitalize()}):\n\n"
        for i, event in enumerate(events, 1):
            result += f"{i}. {event['title']}\n"
            if event['description']:
                result += f"   {event['description']}\n"
            if event['dates']:
                result += f"   Dates: {event['dates']}\n"
            result += f"   Link: {event['link']}\n\n"

        return result
