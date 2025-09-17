"""Main module to run the Ruff rules scraper."""

import argparse

from deck_export.deck_export import RuffDeckExport
from logger import logger
from scrape.scrape_ruff import RuffScraper


def run_scraper() -> None:
    """Run the scraper and save data to JSON."""
    logger.info("Starting scrape of Ruff rules...")
    scraper = RuffScraper()
    scraper.scrape_all_rules()
    scraper.save_to_json()
    logger.info("Scraping completed successfully.")


def run_exporter(
    scraped_json_data_filepath: str,
) -> None:
    """Run the exporter to create an Anki deck from scraped data."""
    logger.info("Starting export of Ruff rules to Anki deck...")
    exporter = RuffDeckExport()
    exporter.export_deck(scraped_json_data_filepath)
    logger.info("Export completed successfully.")


def main() -> None:
    """Run the scraper and save data to JSON."""
    parser = argparse.ArgumentParser(description="Ruff rules scraper and exporter.")
    subparsers = parser.add_subparsers(dest="command")

    # Subparser for the scraper command
    subparsers.add_parser(
        "scraper",
        help="Run the scraper to fetch Ruff rules.",
    )

    # Subparser for the exporter command
    exporter_parser = subparsers.add_parser(
        "exporter",
        help="Run the exporter to create an Anki deck.",
    )
    exporter_parser.add_argument(
        "--filepath",
        type=str,
        required=True,
        help="Path to the JSON file containing scraped data.",
    )

    args = parser.parse_args()

    if args.command == "scraper":
        run_scraper()
    elif args.command == "exporter":
        run_exporter(scraped_json_data_filepath=args.filepath)


if __name__ == "__main__":
    main()
