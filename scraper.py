"""Scrape NBA and WNBA standings and player stats from ESPN using Selenium."""

from __future__ import annotations

import csv
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from teams import NBA_TEAMS, STATE_CODE_TO_NAME, WNBA_TEAMS

NBA_STANDINGS_URL = "https://www.espn.com/nba/standings/_/group/league"
WNBA_STANDINGS_URL = "https://www.espn.com/wnba/standings/_/group/league"
NBA_STATS_URL = (
    "https://www.espn.com/nba/stats/player/_/table/offensive"
    "/sort/avgPoints/dir/desc/seasontype/2"
)
WNBA_STATS_URL = (
    "https://www.espn.com/wnba/stats/player/_/table/offensive"
    "/sort/avgPoints/dir/desc/seasontype/2"
)
DATA_DIR = Path(__file__).parent / "data"
STANDINGS_COLUMNS = ["team", "wins", "losses", "win_pct", "ppg", "opp_ppg", "diff"]
PLAYER_COLUMNS = [
    "player_id",
    "player",
    "team",
    "birth_city",
    "birth_state",
    "birth_state_code",
    "pts",
    "reb",
    "ast",
    "gp",
]
US_STATE_CODES = set(STATE_CODE_TO_NAME.keys())
PLAYER_ID_PATTERN = re.compile(r"/id/(\d+)/")
ESPN_ATHLETE_API = "https://site.api.espn.com/apis/common/v3/sports/basketball/{league}/athletes/{player_id}"


def _parse_float(value: str) -> float:
    cleaned = value.strip().replace("+", "")
    return float(cleaned)


def _create_driver() -> webdriver.Chrome:
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    return webdriver.Chrome(options=options)


def _dismiss_cookies(driver: webdriver.Chrome) -> None:
    for selector in ("#onetrust-accept-btn-handler", "button[title='Accept']"):
        buttons = driver.find_elements(By.CSS_SELECTOR, selector)
        if buttons:
            driver.execute_script("arguments[0].click();", buttons[0])
            time.sleep(0.5)
            return


def _team_name_from_row(row) -> str:
    abbrs = row.find_elements(By.CSS_SELECTOR, "abbr[title]")
    if abbrs:
        return abbrs[0].get_attribute("title").strip()

    link = row.find_element(By.CSS_SELECTOR, "a[href*='/team/']")
    slug = link.get_attribute("href").rstrip("/").split("/")[-1]
    return slug.replace("-", " ").title()


def parse_birth_place(birth_place: str | None) -> dict[str, str] | None:
    if not birth_place or "," not in birth_place:
        return None

    parts = [part.strip() for part in birth_place.split(",")]
    code = parts[-1].upper()
    if len(code) != 2 or code not in US_STATE_CODES:
        return None

    return {
        "birth_city": ", ".join(parts[:-1]),
        "birth_state": STATE_CODE_TO_NAME[code],
        "birth_state_code": code,
    }


def scrape_league(driver: webdriver.Chrome, url: str) -> list[dict]:
    driver.get(url)
    wait = WebDriverWait(driver, 20)
    wait.until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, "div.ResponsiveTable table tbody tr")
        )
    )

    tables = driver.find_elements(By.CSS_SELECTOR, "div.ResponsiveTable table")
    if len(tables) < 2:
        raise ValueError("Expected two standings tables on the page")

    team_names = [
        _team_name_from_row(row)
        for row in tables[0].find_elements(By.CSS_SELECTOR, "tbody tr")
    ]

    stats_table = tables[1]
    headers = [
        th.text.strip().upper()
        for th in stats_table.find_elements(By.CSS_SELECTOR, "thead th")
    ]
    col = {name: index for index, name in enumerate(headers)}

    stats = []
    for row in stats_table.find_elements(By.CSS_SELECTOR, "tbody tr"):
        cells = row.find_elements(By.TAG_NAME, "td")
        if len(cells) < len(headers):
            continue
        try:
            stats.append(
                {
                    "wins": int(cells[col["W"]].text.strip()),
                    "losses": int(cells[col["L"]].text.strip()),
                    "win_pct": float(cells[col["PCT"]].text.strip()),
                    "ppg": float(cells[col["PPG"]].text.strip()),
                    "opp_ppg": float(cells[col["OPP PPG"]].text.strip()),
                    "diff": _parse_float(cells[col["DIFF"]].text.strip()),
                }
            )
        except (KeyError, ValueError):
            continue

    if len(team_names) != len(stats):
        raise ValueError(
            f"Team count ({len(team_names)}) does not match stats rows ({len(stats)})"
        )

    return [{"team": name, **row} for name, row in zip(team_names, stats)]


def _load_all_stats_rows(driver: webdriver.Chrome) -> None:
    for click in range(20):
        buttons = driver.find_elements(By.CSS_SELECTOR, "a.loadMore__link")
        if not buttons:
            break
        driver.execute_script("arguments[0].click();", buttons[0])
        time.sleep(0.8)
        if (click + 1) % 3 == 0:
            rows = len(
                driver.find_elements(By.CSS_SELECTOR, "div.ResponsiveTable table")[1]
                .find_elements(By.CSS_SELECTOR, "tbody tr")
            )
            print(f"  Loaded {rows} player rows...", flush=True)


def _player_from_row(row) -> dict | None:
    links = row.find_elements(By.CSS_SELECTOR, "a[href*='/player/_/id/']")
    if not links:
        return None

    link = links[0]
    href = link.get_attribute("href") or ""
    match = PLAYER_ID_PATTERN.search(href)
    if not match:
        return None

    lines = [line.strip() for line in row.text.splitlines() if line.strip()]
    team = lines[-1] if lines else ""
    player = link.text.strip() or (lines[1] if len(lines) > 1 else "")

    return {
        "player_id": match.group(1),
        "player": player,
        "team": team,
    }


def scrape_player_stats(driver: webdriver.Chrome, url: str) -> list[dict]:
    driver.get(url)
    time.sleep(2)
    _dismiss_cookies(driver)

    wait = WebDriverWait(driver, 20)
    wait.until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, "div.ResponsiveTable table tbody tr")
        )
    )
    _load_all_stats_rows(driver)

    tables = driver.find_elements(By.CSS_SELECTOR, "div.ResponsiveTable table")
    if len(tables) < 2:
        raise ValueError("Expected two player stats tables on the page")

    name_rows = tables[0].find_elements(By.CSS_SELECTOR, "tbody tr")
    stats_table = tables[1]
    headers = [
        th.text.strip().upper()
        for th in stats_table.find_elements(By.CSS_SELECTOR, "thead th")
    ]
    col = {name: index for index, name in enumerate(headers)}
    stat_rows = stats_table.find_elements(By.CSS_SELECTOR, "tbody tr")

    players = []
    for name_row, stat_row in zip(name_rows, stat_rows):
        info = _player_from_row(name_row)
        cells = stat_row.find_elements(By.TAG_NAME, "td")
        if info is None or len(cells) < len(headers):
            continue
        try:
            players.append(
                {
                    **info,
                    "gp": int(cells[col["GP"]].text.strip()),
                    "pts": float(cells[col["PTS"]].text.strip()),
                    "reb": float(cells[col["REB"]].text.strip()),
                    "ast": float(cells[col["AST"]].text.strip()),
                }
            )
        except (KeyError, ValueError):
            continue

    return players


def fetch_birthplace(league: str, player_id: str) -> str | None:
    url = ESPN_ATHLETE_API.format(league=league, player_id=player_id)
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            athlete = json.loads(response.read()).get("athlete", {})
    except (urllib.error.URLError, json.JSONDecodeError, TimeoutError):
        return None

    return athlete.get("displayBirthPlace") or athlete.get("birthPlace")


def scrape_birthplaces(league: str, player_ids: list[str]) -> dict[str, dict[str, str]]:
    birthplaces: dict[str, dict[str, str]] = {}
    total = len(player_ids)

    for index, player_id in enumerate(player_ids, start=1):
        parsed = parse_birth_place(fetch_birthplace(league, player_id))
        if parsed:
            birthplaces[player_id] = parsed
        if index % 50 == 0 or index == total:
            print(f"  Birthplaces: {index}/{total}", flush=True)

    return birthplaces


def build_player_rows(stats: list[dict], birthplaces: dict[str, dict[str, str]]) -> list[dict]:
    rows = []
    for player in stats:
        birthplace = birthplaces.get(player["player_id"])
        if birthplace is None:
            continue
        rows.append({**player, **birthplace})
    return rows


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def scrape_players(
    driver: webdriver.Chrome,
    league: str,
    stats_url: str,
    output_path: Path,
) -> None:
    print(f"  Scraping {league} player stats...", flush=True)
    stats = scrape_player_stats(driver, stats_url)
    player_ids = list(dict.fromkeys(player["player_id"] for player in stats))
    print(f"  Loaded {len(stats)} players, fetching birthplaces...", flush=True)
    birthplaces = scrape_birthplaces(league, player_ids)
    rows = build_player_rows(stats, birthplaces)
    write_csv(output_path, rows, PLAYER_COLUMNS)
    print(f"  Wrote {len(rows)} players to {output_path}", flush=True)


def main() -> None:
    driver = _create_driver()
    try:
        for name, url, path in [
            ("NBA", NBA_STANDINGS_URL, DATA_DIR / "nba.csv"),
            ("WNBA", WNBA_STANDINGS_URL, DATA_DIR / "wnba.csv"),
        ]:
            print(f"Scraping {name} standings...", flush=True)
            rows = scrape_league(driver, url)
            write_csv(path, rows, STANDINGS_COLUMNS)
            print(f"Wrote {len(rows)} teams to {path}", flush=True)

        for name, league, url, path in [
            ("NBA", "nba", NBA_STATS_URL, DATA_DIR / "nba_players.csv"),
            ("WNBA", "wnba", WNBA_STATS_URL, DATA_DIR / "wnba_players.csv"),
        ]:
            print(f"Scraping {name} players...", flush=True)
            scrape_players(driver, league, url, path)
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
