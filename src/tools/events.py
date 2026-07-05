"""Event-related MCP tools — tournament listings and event detail."""

import logging

from fastmcp import FastMCP

from src.config import BASE_URL, fetch_soup

logger = logging.getLogger(__name__)

mcp = FastMCP("VLR Events")


def _value_without_label(node) -> str:
    """Return an event-item value with its trailing '...-label' span removed."""
    if not node:
        return ""
    label = node.find(class_='event-item-desc-item-label')
    if label:
        label.extract()
    return ' '.join(node.get_text(' ', strip=True).split())


def _event_url(event: str) -> str:
    """Normalise an event id, path, or URL into an absolute VLR.gg event URL."""
    e = str(event).strip()
    if e.startswith("http"):
        return e
    if e.startswith("/event/"):
        return f"{BASE_URL}{e}"
    if e.startswith("/"):
        return f"{BASE_URL}{e}"
    return f"{BASE_URL}/event/{e}"


@mcp.tool()
async def get_events(status: str = "ongoing") -> str:
    """
    Get VALORANT events/tournaments from VLR.gg.

    Args:
        status: Event status - 'ongoing', 'upcoming', or 'completed'

    Returns:
        Formatted string containing event information
    """
    soup = await fetch_soup(f"{BASE_URL}/events")
    events = []

    event_items = soup.find_all('a', class_='event-item')

    for item in event_items:
        try:
            status_el = item.find('span', class_='event-item-desc-item-status')
            item_status = status_el.text.strip().lower() if status_el else ""
            if status and item_status and item_status != status.lower():
                continue

            event_link = BASE_URL + item.get('href', '')

            title_elem = item.find('div', class_='event-item-title')
            title = title_elem.text.strip() if title_elem else "Unknown Event"

            prize = _value_without_label(item.find('div', class_='mod-prize'))
            dates = _value_without_label(item.find('div', class_='mod-dates'))

            events.append({
                'title': title,
                'prize': prize,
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
        if event['dates']:
            result += f"   Dates: {event['dates']}\n"
        if event['prize']:
            result += f"   {event['prize']}\n"
        result += f"   Link: {event['link']}\n\n"

    return result


@mcp.tool()
async def get_event_details(event: str) -> str:
    """
    Get details for a single VALORANT event: prize pool, dates, location, and the
    list of participating teams.

    Args:
        event: A VLR.gg event URL or numeric event id
               (e.g. "https://www.vlr.gg/event/2952/..." or "2952")

    Returns:
        Formatted event overview with participating teams
    """
    url = _event_url(event)
    soup = await fetch_soup(url)

    header = soup.find('div', class_='event-header')
    title_el = (header or soup).find(class_='event-header-main-title') \
        or (header or soup).find('h1', class_='wf-title')
    title = title_el.get_text(strip=True) if title_el else "Unknown Event"

    result = f"Event: {title}\n"
    result += f"Link: {url}\n\n"

    # Info items are label/value pairs (Dates, Prize, Location, ...).
    if header:
        for label in header.find_all(class_='label'):
            value = label.find_next(class_='value')
            if value:
                result += f"{label.get_text(strip=True)}: {value.get_text(' ', strip=True)}\n"

    teams = []
    container = soup.find(class_='event-teams-container')
    if container:
        for link in container.find_all('a', href=True):
            if not link.get('href', '').startswith('/team/'):
                continue
            name_el = link.find(class_='event-team-name')
            name = name_el.get_text(strip=True) if name_el else link.get_text(' ', strip=True)
            if name:
                teams.append(name)

    if teams:
        result += f"\nParticipating Teams ({len(teams)}):\n"
        for name in teams:
            result += f"  - {name}\n"

    return result
