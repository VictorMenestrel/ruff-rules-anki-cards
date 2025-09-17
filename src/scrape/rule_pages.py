"""Module to extract specific sections from rule detail pages."""

import time
from dataclasses import dataclass
from typing import LiteralString

from bs4 import NavigableString, Tag

from scrape.scraper_agent import get_soup


@dataclass
class _RulePageExtractor:
    """Class to extract sections from rule pages.

    Attributes:
        section_titles (list[str]): List of section titles to extract.
        sleep_between_requests (float): Time to sleep between requests.

    Methods:
        extract_sections: Extract specified sections from a rule detail page.

    """

    section_titles: list[str]
    sleep_between_requests: float

    def extract_sections(
        self,
        rule_url: str,
        section_titles: list[str],
    ) -> dict[str, LiteralString]:
        """Extract specified sections from a rule detail page.

        Extracts sections like "What it does", "Why is this bad?", "Example", "References"
        based on their headings (h2 or h3).

        Arguments:
            rule_url (str): The URL of the rule detail page.
            section_titles (list[str]): List of section titles to extract.

        Returns:
            dict[str, LiteralString]: A dictionary with section titles as keys and HTML content as values.

        """
        time.sleep(self.sleep_between_requests)
        soup = get_soup(rule_url)

        # The main area is usually the markdown content; we will look for the corresponding h2, h3 headers
        sections = {}

        # get all h2 and h3 headers
        for header in soup.find_all(["h2", "h3"]):
            title = header.get_text(strip=True)
            if title in section_titles:
                # gather all content until the next h2/h3
                parts = []
                node = header.next_sibling

                while node:
                    # stop if we reach another h2/h3
                    if isinstance(node, Tag) and node.name in ("h2", "h3"):
                        break

                    # only add Tag or NavigableString
                    if isinstance(node, (Tag, NavigableString)):
                        parts.append(str(node))

                    # move to the next sibling
                    node = node.next_sibling

                # join parts and strip
                html_fragment = "".join(parts).strip()

                # store the section
                sections[title] = html_fragment

        return sections
