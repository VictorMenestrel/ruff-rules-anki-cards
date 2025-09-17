"""Module to scrape the listed rules page and extract categories and their associated tables."""

import re
from dataclasses import dataclass
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag

from logger import logger
from scrape.scraper_agent import get_soup


@dataclass
class _ListedRulesPageExtractor:
    """Class to represent the listed rules page and extract categories and their tables.

    Attributes:
        base_url (str): The URL of the main rules listing page.

    Methods:
        detect_legend_from_row: Detect flags from the row text (preview, fixable, deprecated, removed).
        extract_rule_rows_from_table: Extract all rule rows from a given table.
        extract_rule_metadata_from_row: Extract basic rule info (code, name, link, message) from a table row.
        scrape_listed_rules_page: Scrape the listed rules page and return a structured dictionary of

    """

    base_url: str

    def _extract_category_tables(self, soup: BeautifulSoup) -> list[tuple[str, Tag]]:
        """Search for category titles and their associated tables. When a category title
        is found, the next <table> sibling is assumed to contain the rules for that category.

        Arguments:
            soup (BeautifulSoup): The parsed HTML content of the main rules page.

        Returns:
            list[tuple[str, Tag]]: a list of tuples (category_name, table_tag)

        """  # noqa: D205
        categories = []
        # The category titles seem to be <h2> (e.g., "Airflow (AIR)")
        for h in soup.find_all(["h2", "h3"]):
            # Get the text and check if it matches the expected pattern
            text = h.get_text(strip=True)
            # heuristic: category title contains '(' and an abbreviation in uppercase within parentheses
            if "(" in text and re.search(r"\([A-Z0-9]{1,6}\)", text):
                table = h.find_next_sibling()
                # go to the first <table> encountered
                while table and table.name != "table":
                    table = table.find_next_sibling()
                if table and table.name == "table":
                    # append the category name and its table
                    categories.append((text, table))
        return categories

    def detect_legend_from_row(self, row: Tag) -> dict[str, bool]:
        """Detect flags from the row text (preview, fixable, deprecated, removed).

        Arguments:
            row (Tag): A <tr> tag from the rules table.

        Returns:
            dict[str, bool]: A dictionary with keys 'preview', 'fixable', 'deprecated', 'removed'.

        """
        text = row.get_text(separator=" ", strip=True)

        flags = {
            "preview": False,
            "fixable": False,
            "deprecated": False,
            "removed": False,
        }

        if "🧪" in text:
            flags["preview"] = True
        if "🛠" in text:
            flags["fixable"] = True
        if "⚠" in text:
            flags["deprecated"] = True
        if "❌" in text:
            flags["removed"] = True

        return flags

    def extract_rule_rows_from_table(self, table_tag: Tag) -> list[Tag]:
        """Extract all rule rows from a given table, ignoring header rows.

        Arguments:
            table_tag (Tag): A <table> tag containing rule rows.

        Returns:
            list[Tag]: A list of <tr> tags representing rule rows.

        """
        rows = []
        # iterate over all <tr> in the table
        for tr in table_tag.find_all("tr"):
            # ignore the header row(s) containing "Code", "Name", "Message"
            cells_text = "".join(td.get_text() for td in tr.find_all(["th", "td"]))
            if (
                "Code" in cells_text
                and "Name" in cells_text
                and "Message" in cells_text
            ):
                continue

            # otherwise, keep the row
            rows.append(tr)

        return rows

    def extract_rule_metadata_from_row(self, tr: Tag) -> dict | None:
        """Extract basic rule info (code, name, link, message) from a table row.

        Arguments:
            tr (Tag): A <tr> tag representing a rule row.

        Returns:
            dict | None: A dictionary with keys 'code', 'name', 'link', 'message', or None if the row is malformed.

        """
        tds = tr.find_all(["td", "th"])
        # we expect 4 columns: code | name(link) | message | legend (optional)
        if len(tds) != 4:
            return None

        # get the code from the first column
        code = tds[0].get_text(strip=True)

        # get the name and link from the second column
        name_cell = tds[1]
        a = name_cell.find("a")
        if a and a.has_attr("href"):
            link = urljoin(self.base_url, a["href"])
            name = a.get_text(strip=True)
        else:
            # fallback : raw text, no link
            link = None
            name = name_cell.get_text(strip=True)

        # get the message from the third column if present, else try to extract from the name cell
        message = tds[2].get_text(strip=True)

        return {"code": code, "name": name, "link": link, "message": message, "row": tr}

    def scrape_listed_rules_page(self) -> list[tuple[str, Tag]]:
        """Scrape the listed rules page and return a structured dictionary of rules.

        Returns:
            list[tuple[str, Tag]]: a list of tuples (category_name, table_tag)

        """
        # get the main page
        root_soup = get_soup(self.base_url)

        # get all categories and their tables
        categories = self._extract_category_tables(root_soup)

        logger.info(
            f"Found {len(categories)} categories.",
        )
        logger.debug(f"Existing categories: {[cat for cat, _ in categories]}")

        return categories
