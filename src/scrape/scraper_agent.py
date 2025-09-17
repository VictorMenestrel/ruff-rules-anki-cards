"""Scraper agent for fetching and parsing HTML content from web pages."""

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "ruff-rules-anki-cards-scraper/1.0 (+https://github.com/VictorMenestrel/ruff-rules-anki-cards)",
}
SESSION = requests.Session()
SESSION.headers.update(HEADERS)


def get_soup(url: str) -> BeautifulSoup:
    """Get BeautifulSoup object for a given URL.

    Arguments:
        url (str): The URL to fetch.

    Returns:
        BeautifulSoup: Parsed HTML content.

    Raises:
        HTTPError: If the request fails.

    """
    resp = SESSION.get(url, timeout=10)
    resp.raise_for_status()
    return BeautifulSoup(resp.text, "html.parser")
