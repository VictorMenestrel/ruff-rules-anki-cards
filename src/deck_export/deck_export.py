"""apkg export functionality for Anki decks."""

import datetime
import json
import re
import secrets
from dataclasses import dataclass
from pathlib import Path

import genanki


@dataclass
class Card:
    """Anki card structure."""

    front: str
    back: str


class RuffDeckExport:
    """Class to handle exporting Ruff rules into Anki decks.

    Methods:
        export_deck: Export the Anki deck from scraped data.

    """

    def __init__(self) -> None:
        """Initialize the RuffDeckExport class.

        Attributes:
            scraped_data (dict[str, list[dict]]): The scraped data.
            learnable_rules (dict[str, list[Card]]): The rules that can be learned from examples.

        """
        self.scraped_data: dict[str, list[dict]] = {}
        self.learnable_rules: dict[str, list[Card]] = {}

    def _normalize_card(self, card: Card) -> Card:
        # remove <a> tags  and their content from front and back that contain href="#__codelineno"
        card.front = re.sub(r"<a[^>]*href=\"#__codelineno[^>]*>.*?</a>", "", card.front)
        card.back = re.sub(r"<a[^>]*href=\"#__codelineno[^>]*>.*?</a>", "", card.back)

        return card

    def _open_scraped_file(self, file_path: str) -> None:
        """Open the JSON file containing scraped data.

        Arguments:
            file_path (str): The path to the JSON file.

        """
        with Path.open(file_path, encoding="utf-8") as f:
            self.scraped_data = json.load(f)

    def _is_rule_learnable_from_example(self, rule: dict) -> bool:
        """Determine if a rule can be learned from its example section.

        Arguments:
            rule (dict): The rule object.

        """
        return "use instead" in rule["example_html"].lower()

    def _format_card(self, rule: dict) -> Card:
        """Format a rule into an Anki card structure.

        Arguments:
            rule (dict): The rule object.

        Returns:
            Card: A formatted card object.

        """
        # Split the example section at "use instead"
        # e.g. "This is an example. <p>Use instead this example</p> More text"
        # becomes ["This is an example. ", "<p>Use instead this example</p>", " More text"]
        example_parts = re.split(
            r"(<p>.*?[Uu]se instead.*?</p>)",
            rule["example_html"],
            maxsplit=1,
        )
        if len(example_parts) < 3:
            msg = "Example section does not contain 'Use instead'."
            raise ValueError(msg, rule)

        front = (
            "<strong>Can you think of a better way to write this code?</strong><br>",
            example_parts[0],
        )

        back = (
            f"<strong>{example_parts[1]}</strong>"
            + example_parts[2]
            + "<br><br>"
            + "Rule: "
            + rule["code"]
            + "<br>"
            + rule["name"]
            + "<br>"
            + rule["message"]
            + "<br>"
            + self._format_legend(rule["legend"])
            + "<br><br>"
            + "<strong>What it does:</strong><br>"
            + rule["what_it_does_html"]
            + "<br><br>"
            + "<strong>Why is this bad?</strong><br>"
            + rule["why_is_this_bad_html"]
            + "<br><br>"
            + "<strong>References:</strong><br>"
            + '<a href="'
            + rule["link"]
            + '" target="_blank">Ruff documentation</a>'
            + "<br>"
            + rule["references_html"]
            + (
                "<br><details style='font-size: 0.8em;'><summary>About this deck</summary><small>Do you like this deck? Consider visiting ⭐ the <a href='https://github.com/VictorMenestrel/ruff-rules-anki-cards'>GitHub repository</a>!</small></details>"
                if secrets.randbelow(10) / 10 < 0.1
                else ""
            )
        )

        return Card(front="".join(front), back="".join(back))

    def _format_legend(self, legend_list: list[str]) -> str:
        """Format the legend list into a string.

        Arguments:
            legend_list (list[str]): List of legend items.

        Returns:
            str: Formatted legend string.

        """
        message = ""

        if "fixable" in legend_list:
            message += "🛠️ fixable"
        if "preview" in legend_list:
            if message:
                message += " | "
            message += "🧪 preview"

        return message

    def _process_data(self) -> None:
        """Process the scraped data to prepare for export."""
        for category, rules in self.scraped_data.items():
            for rule in rules:
                if self._is_rule_learnable_from_example(rule):
                    card = self._format_card(rule)
                    card = self._normalize_card(card)
                    self.learnable_rules.setdefault(category, []).append(card)

    def _export_apkg(self, output_path: str) -> None:
        """Export the learnable rules to an Anki deck file.

        Arguments:
            output_path (str): The path to the output Anki deck file.

        """
        # generate random model and deck IDs
        model_id = secrets.randbelow(1 << 31) | (1 << 30)
        deck_id = secrets.randbelow(1 << 31) | (1 << 30)

        # create a genanki model
        model = genanki.Model(
            model_id,
            "Ruff Rules Model",
            fields=[
                {"name": "Front"},
                {"name": "Back"},
            ],
            templates=[
                {
                    "name": "Card 1",
                    "qfmt": "{{Front}}",
                    "afmt": '{{FrontSide}}<hr id="answer">{{Back}}',
                },
            ],
            css=self._get_ruff_style(),
        )

        # create a list of decks
        decks: list[genanki.Deck] = []

        # add each card to the deck
        for category, cards in self.learnable_rules.items():
            # generate a new deck ID for each category to create sub-decks
            deck_id = secrets.randbelow(1 << 31) | (1 << 30)
            # create a deck
            deck = genanki.Deck(
                deck_id,
                f"Ruff Rules::{category}",
            )
            for card in cards:
                # create a genanki note
                note = genanki.Note(
                    model=model,
                    fields=[card.front, card.back],
                )

                # add the note to the deck
                deck.add_note(note)

            # add the category deck to the main deck as a sub-deck
            decks.append(deck)

        # create a package and write to file
        genanki.Package(decks).write_to_file(output_path)

    def _get_ruff_style(self, style_path: str = r"src\data\style.css") -> str:
        """Get the CSS style for the Anki cards.

        Arguments:
            style_path (str): The path to the CSS file.

        Returns:
            str: The CSS content.

        """
        with Path.open(style_path, encoding="utf-8") as f:
            return f.read()

    def export_deck(
        self,
        scraped_json_data_filepath: str,
    ) -> None:
        """Export the Anki deck.

        Arguments:
            scraped_json_data_filepath (str): The path to the JSON file containing scraped data.

        """
        self._open_scraped_file(scraped_json_data_filepath)
        self._process_data()
        self._export_apkg(
            f"src/export/ruff_rules_anki_deck_{datetime.datetime.now(tz=datetime.UTC).strftime('%Y%m%d_%H%M%S')}.apkg",
        )
