"""
Public-facing UFCStats scraping workflow overview.

This file is a cleaned, portfolio-oriented version of the original Selenium
scraper used to collect the raw MMA fight dataset. It documents the scraping
logic, output schema, and data-cleaning helpers without publishing the full
production scraper selectors, tab-navigation details, or experiment-specific
implementation code. It is intended to explain the workflow and schema, not to
serve as the full executable scraper.

Private pipeline output:
    Full raw Excel workbook kept private

Raw output shape used in this project:
    4,046 fighter-fight rows x 31 columns
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from selenium.webdriver import Chrome
from selenium.webdriver.chrome.options import Options


RAW_OUTPUT_COLUMNS = [
    "fight_id",
    "fight_name",
    "fight_date",
    "is_title_fight",
    "fighter_id",
    "fighter_name",
    "opponent_id",
    "opponent_name",
    "weight_class",
    "fighter_dob",
    "fighter_age",
    "fighter_height_cm",
    "fighter_reach_cm",
    "fighter_stance",
    "knockdowns",
    "sig_str_landed",
    "sig_str_attempted",
    "total_str_landed",
    "total_str_attempted",
    "td_landed",
    "td_attempted",
    "sub_attempts",
    "reversals",
    "ctrl_time_seconds",
    "winner_id",
    "is_winner",
    "method",
    "finish_round",
    "is_finish",
    "scheduled_rounds",
    "match_duration_seconds",
]


@dataclass
class FighterProfile:
    """Basic fighter attributes collected from the fighter profile page."""

    fighter_id: int
    fighter_name: str
    fighter_dob: pd.Timestamp | None
    fighter_height_cm: float | None
    fighter_reach_cm: float | None
    fighter_stance: str | None


@dataclass
class FighterFightRow:
    """One raw dataset row: one fighter's stats in one fight."""

    fight_id: int
    fight_name: str
    fight_date: str
    is_title_fight: int
    fighter_id: int
    fighter_name: str
    opponent_id: int
    opponent_name: str
    weight_class: str | None
    fighter_dob: str | None
    fighter_age: int | None
    fighter_height_cm: float | None
    fighter_reach_cm: float | None
    fighter_stance: str | None
    knockdowns: int | None
    sig_str_landed: int | None
    sig_str_attempted: int | None
    total_str_landed: int | None
    total_str_attempted: int | None
    td_landed: int | None
    td_attempted: int | None
    sub_attempts: int | None
    reversals: int | None
    ctrl_time_seconds: int | None
    winner_id: int | None
    is_winner: int | None
    method: str | None
    finish_round: int | None
    is_finish: int
    scheduled_rounds: int | None
    match_duration_seconds: int | None


def load_id_map(path: Path) -> dict[str, int]:
    """Load a persistent ID map used to keep fighter/fight IDs stable."""
    if path.exists():
        return json.loads(path.read_text())
    return {}


def save_id_map(id_map: dict[str, int], path: Path) -> None:
    """Save a persistent ID map with readable formatting."""
    path.write_text(json.dumps(id_map, indent=4))


def make_fighter_key(name: str, dob: Any) -> str:
    """Create a stable natural key for a fighter."""
    clean_name = " ".join(name.strip().split())
    clean_dob = str(dob).split(" ")[0] if dob is not None else "unknown"
    return f"{clean_name}|{clean_dob}"


def make_fight_key(fight_date: Any, fighter_id: int, opponent_id: int) -> str:
    """Create a stable natural key for a fight."""
    fighter_ids = sorted([fighter_id, opponent_id])
    clean_date = str(fight_date).split(" ")[0]
    return f"{clean_date}|{fighter_ids[0]}|{fighter_ids[1]}"


def get_or_create_id(key: str, id_map: dict[str, int]) -> int:
    """Return an existing ID or assign the next available integer ID."""
    if key not in id_map:
        id_map[key] = max(id_map.values(), default=0) + 1
    return id_map[key]


def clean_date(raw_date: str | None) -> pd.Timestamp | None:
    """Convert UFCStats-style date text into a pandas timestamp."""
    if not raw_date or raw_date == "--":
        return None

    raw_date = raw_date.replace("DOB:", "").replace(".", "").strip()

    try:
        return pd.to_datetime(raw_date)
    except (TypeError, ValueError):
        return None


def height_to_cm(raw_height: str | None) -> float | None:
    """Convert height text such as 5' 11\" into centimeters."""
    if not raw_height or "--" in raw_height:
        return None

    raw_height = raw_height.replace("HEIGHT:", "").strip()

    try:
        feet, inches = raw_height.split("'")
        total_inches = int(feet.strip()) * 12 + int(inches.replace('"', "").strip())
        return round(total_inches * 2.54, 2)
    except (ValueError, IndexError):
        return None


def reach_to_cm(raw_reach: str | None) -> float | None:
    """Convert reach text such as 72\" into centimeters."""
    if not raw_reach or "--" in raw_reach:
        return None

    raw_reach = raw_reach.replace("REACH:", "").replace('"', "").strip()

    try:
        return round(int(raw_reach) * 2.54, 2)
    except ValueError:
        return None


def calculate_age(fight_date: pd.Timestamp | None, dob: pd.Timestamp | None) -> int | None:
    """Calculate fighter age on fight night."""
    if fight_date is None or dob is None:
        return None

    age = fight_date.year - dob.year
    if (fight_date.month, fight_date.day) < (dob.month, dob.day):
        age -= 1
    return age


def time_to_seconds(time_text: str | None) -> int:
    """Convert MM:SS fight-clock text into seconds."""
    if not time_text or ":" not in time_text:
        return 0

    minutes, seconds = time_text.split(":")
    return int(minutes) * 60 + int(seconds)


def parse_action(action_text: str | None) -> tuple[int | None, int | None]:
    """Parse landed/attempted stat text, for example '12 of 25'."""
    if not action_text or action_text == "--":
        return None, None

    try:
        landed, attempted = action_text.lower().split("of")
        return int(landed.strip()), int(attempted.strip())
    except (ValueError, AttributeError):
        return None, None


def clean_method(raw_method: str | None) -> str | None:
    """Normalize fight result method labels."""
    if not raw_method:
        return None

    method = raw_method.upper()
    if "KO/TKO" in method:
        return "KO_TKO"
    if "DEC" in method:
        return "DEC"
    if "OVERTURNED" in method:
        return "NC"
    return method


def parse_scheduled_rounds(text: str | None) -> int | None:
    """Extract scheduled round count from fight details text."""
    if not text:
        return None

    match = re.search(r"(\d+)\s*Rnd", text)
    return int(match.group(1)) if match else None


def parse_weight_class(text: str | None) -> str | None:
    """Normalize UFCStats fight-title text into a weight class label."""
    if not text:
        return None

    cleaned = text.upper()
    for token in ["UFC", "TITLE", "BOUT", "INTERIM", "WEC", "ULTIMATE", "TOURNAMENT", "FIGHTER"]:
        cleaned = cleaned.replace(token, "")

    cleaned = cleaned.strip()
    if "CATCH" in cleaned:
        return "catchweight"
    return cleaned.lower()


def parse_win_loss(result_text: str | None) -> int | None:
    """Convert raw W/L labels to the binary target used in the raw file."""
    if result_text is None:
        return None

    result_text = result_text.upper()
    if result_text == "WIN":
        return 1
    if result_text == "LOSS":
        return 0
    return None


def create_driver(headless: bool = True) -> Chrome:
    """Create a Chrome Selenium driver for data collection."""
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    return Chrome(options=options)


def collect_fighter_profile(driver: Chrome, fighter_url: str, fighter_map: dict[str, int]) -> FighterProfile:
    """
    Collect fighter-level attributes from a UFCStats fighter page.

    Public note:
        The full project version contains the exact CSS selectors and page
        navigation logic. Those details are intentionally omitted here to keep
        the public repository concise.
    """
    raise NotImplementedError("Public overview omits site-specific selector details.")


def collect_fight_history_links(driver: Chrome, fighter_url: str) -> list[str]:
    """
    Collect fight-detail URLs from a fighter page.

    The production scraper iterates through each historical fight, skips future
    rows, opens the fight detail page, and extracts both fighter stat lines.
    """
    raise NotImplementedError("Public overview omits site-specific selector details.")


def parse_fight_detail(
    driver: Chrome,
    fight_url: str,
    main_fighter: FighterProfile,
    fighter_map: dict[str, int],
    fight_map: dict[str, int],
) -> tuple[FighterFightRow, FighterFightRow] | None:
    """
    Parse one fight-detail page into two fighter-fight rows.

    Each fight produces:
        1. One row for the selected fighter.
        2. One row for the opponent.

    The final feature-engineering notebook later converts these two-row raw
    records into one row per matchup.
    """
    raise NotImplementedError("Public overview omits site-specific selector details.")


def export_raw_dataset(rows: list[FighterFightRow], output_path: Path) -> None:
    """Export scraped rows to an Excel workbook with a stable schema."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame([asdict(row) for row in rows], columns=RAW_OUTPUT_COLUMNS)
    df.to_excel(output_path, index=False)


def run_scrape(fighter_urls: list[str], output_path: Path) -> None:
    """
    High-level scraping workflow used by the private production scraper.

    Steps:
        1. Open Selenium Chrome driver.
        2. Load persistent fighter/fight ID maps.
        3. Visit each fighter page.
        4. Parse fighter profile attributes.
        5. Parse historical fight-detail pages.
        6. Append two fighter-fight rows per completed fight.
        7. Export the raw Excel dataset.

    Public note:
        The ID maps and site-specific extraction functions are not included in
        the public repository. This function documents orchestration only.
    """
    driver = create_driver(headless=True)
    fighter_map = load_id_map(Path("fighter_id_map.json"))
    fight_map = load_id_map(Path("fight_id_map.json"))
    rows: list[FighterFightRow] = []

    try:
        for fighter_url in fighter_urls:
            fighter = collect_fighter_profile(driver, fighter_url, fighter_map)
            fight_links = collect_fight_history_links(driver, fighter_url)

            for fight_url in fight_links:
                parsed_rows = parse_fight_detail(driver, fight_url, fighter, fighter_map, fight_map)
                if parsed_rows is None:
                    continue
                rows.extend(parsed_rows)

        export_raw_dataset(rows, output_path)
        save_id_map(fighter_map, Path("fighter_id_map.json"))
        save_id_map(fight_map, Path("fight_id_map.json"))
    finally:
        driver.quit()


if __name__ == "__main__":
    print(
        "This is a public workflow overview. "
        "The production scraper's site-specific selector implementation is kept private."
    )
