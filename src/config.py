"""Module to hold configuration constants."""

from pathlib import Path
from threading import Lock

import yaml


class ConfigMeta(type):
    """A metaclass for singleton pattern."""

    _instance = None
    _lock: Lock = Lock()

    def __call__(cls, *args, **kwargs):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__call__(*args, **kwargs)

        return cls._instance


class Config(metaclass=ConfigMeta):
    """Class to hold configuration constants.

    Attributes:
        base_url (str): Base URL for the application.
        sleep_between_requests (float): Time to sleep between requests (in seconds).
        section_titles (list[str]): List of sections we want to extract from each rule page (heading text as shown).

    """

    def __init__(self) -> None:  # noqa: D107
        self._config_file_path = Path(__file__).parent / "config" / "config.yaml"
        self.base_url = ""
        self.sleep_between_requests = 0.2
        self.section_titles = []
        self._load_config()

    def _load_config(self) -> None:
        with self._config_file_path.open() as file:
            yaml_file = yaml.safe_load(file)
            self.base_url = yaml_file.get(
                "BASE_URL",
                self.base_url,
            )
            self.sleep_between_requests = yaml_file.get(
                "SLEEP_BETWEEN_REQUESTS",
                self.sleep_between_requests,
            )
            self.section_titles = yaml_file.get(
                "SECTION_TITLES",
                self.section_titles,
            )
