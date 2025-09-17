"""Scraper for Ruff rules (https://docs.astral.sh/ruff/rules/)."""

import datetime
import json
from pathlib import Path

import requests
from tqdm import tqdm

from config import Config
from logger import logger
from scrape.listed_rules_page import (
    _ListedRulesPageExtractor,
)
from scrape.rule_pages import _RulePageExtractor


class RuffScraper:
    """Class to encapsulate Ruff scraping functionality.

    Attributes:
        scraped_data (dict[str, list[dict]] | None): The scraped data.
        section_titles (list[str]): List of section titles to extract.
        base_url (str): The URL of the main rules listing page.
        sleep_between_requests (float): Time to sleep between requests.

    Methods:
        scrape_all_rules: Scrape all Ruff rules from the main page and their detail pages.
        save_to_json: Save the scraped data to a JSON file.

    """

    scraped_data: dict[str, list[dict]] | None = None
    section_titles: list[str] = Config().section_titles
    base_url: str = Config().base_url
    sleep_between_requests: float = Config().sleep_between_requests
    _rule_page_extractor: _RulePageExtractor = _RulePageExtractor(
        section_titles=Config().section_titles,
        sleep_between_requests=Config().sleep_between_requests,
    )
    _listed_rules_page_extractor: _ListedRulesPageExtractor = _ListedRulesPageExtractor(
        base_url=Config().base_url,
    )

    def scrape_all_rules(self) -> None:
        """Scrape all Ruff rules from the main page and their detail pages."""
        rules_counter = 0
        deprecated_removed_counter = 0

        # get all categories and their tables
        categories = self._listed_rules_page_extractor.scrape_listed_rules_page()

        result = {}  # category -> list[rules]
        failed_requests = []  # list of dicts with keys: flags, rule_metadata, category_name

        # loop over categories and their tables
        for category_name, table in tqdm(categories, desc="Processing categories"):
            result.setdefault(category_name, [])
            rows = self._listed_rules_page_extractor.extract_rule_rows_from_table(table)

            # loop over each rule row
            for tr in rows:
                rule_metadata = (
                    self._listed_rules_page_extractor.extract_rule_metadata_from_row(
                        tr,
                    )
                )
                rules_counter += 1

                if rule_metadata is None:
                    continue

                # detect flags from the row (preview, fixable, deprecated, removed)
                flags = self._listed_rules_page_extractor.detect_legend_from_row(tr)

                # if the rule is marked deprecated or removed in the table, skip it
                if flags.get("deprecated") or flags.get("removed"):
                    deprecated_removed_counter += 1
                    continue

                # if the rule has no link, skip it (no detail page)
                if not rule_metadata["link"]:
                    logger.warning(
                        f"Warning: the rule {rule_metadata['code']} has no link, skipping it.",
                    )
                    continue

                # get rule info
                try:
                    rule_detail = self._rule_page_extractor.extract_sections(
                        rule_metadata["link"],
                        self.section_titles,
                    )
                except (
                    requests.RequestException,
                    requests.HTTPError,
                    requests.ConnectionError,
                    requests.Timeout,
                ) as e:
                    logger.warning(
                        f"Warning: error while fetching {rule_metadata['link']}: {e}",
                    )
                    # store the failed request info for retrying later
                    failed_requests.append(
                        {
                            "flags": flags,
                            "rule_metadata": rule_metadata,
                            "category_name": category_name,
                        },
                    )
                    continue

                # format the rule object
                rule_obj = self._format_rule_obj(
                    flags,
                    rule_metadata,
                    category_name,
                    rule_detail,
                )

                # append to the category list
                result[category_name].append(rule_obj)

        # Retry once for failed requests
        if failed_requests:
            logger.info(
                f"Retrying {len(failed_requests)} failed requests...",
            )

            for item in tqdm(failed_requests, desc="Retrying failed requests"):
                try:
                    rule_detail = self._rule_page_extractor.extract_sections(
                        item["rule_metadata"]["link"],
                        self.section_titles,
                    )
                except (
                    requests.RequestException,
                    requests.HTTPError,
                    requests.ConnectionError,
                    requests.Timeout,
                ) as e:
                    logger.warning(
                        f"Warning: error while fetching {item['rule_metadata']['link']}: {e}",
                    )
                    continue

                # format the rule object
                rule_obj = self._format_rule_obj(
                    item["flags"],
                    item["rule_metadata"],
                    item["category_name"],
                    rule_detail,
                )

                # append to the category list
                result[item["category_name"]].append(rule_obj)

        # Display the counters
        logger.info(f"Total rules processed: {rules_counter}")
        logger.info(
            f"Total deprecated/removed rules skipped: {deprecated_removed_counter}",
        )

        self.scraped_data = result

    def _format_rule_obj(
        self,
        flags: dict,
        rule_metadata: dict,
        category_name: str,
        rule_detail: dict,
    ) -> dict:
        """Format a rule object for JSON output.

        Arguments:
            flags (dict): Flags detected from the table row.
            rule_metadata (dict): Basic rule info extracted from the table row.
            category_name (str): The name of the category the rule belongs to.
            rule_detail (dict): Detailed information about the rule.

        Returns:
            dict: A formatted rule object.

        """
        # final flags : only keep preview and fixable
        final_flags = {
            "preview": flags.get("preview"),
            "fixable": flags.get("fixable"),
        }

        return {
            "code": rule_metadata["code"],
            "name": rule_metadata["name"],
            "message": rule_metadata["message"],
            "category": category_name,
            "link": rule_metadata["link"],
            "legend": [
                k for k, v in final_flags.items() if v
            ],  # e.g.: ["preview","fixable"]
            # sections: stored as HTML fragments
            "what_it_does_html": rule_detail.get("What it does", ""),
            "why_is_this_bad_html": rule_detail.get(
                "Why is this bad?",
                "",
            ),
            "example_html": rule_detail.get("Example", ""),
            "references_html": rule_detail.get("References", ""),
        }

    def save_to_json(
        self,
        filename: str = f"src/export/ruff_rules_{datetime.datetime.now(tz=datetime.UTC).strftime('%Y%m%d_%H%M%S')}.json",
    ) -> None:
        """Save the scraped data to a JSON file.

        Arguments:
            data (dict): The data to save.
            filename (str): The output filename.

        """
        # Ensure the directory exists
        Path(filename).parent.mkdir(parents=True, exist_ok=True)

        # Save the data to the JSON file
        with Path(filename).open("w", encoding="utf-8") as f:
            json.dump(self.scraped_data, f, ensure_ascii=False, indent=2)

        logger.info(f"Data successfully saved to {filename}")
