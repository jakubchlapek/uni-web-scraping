# NBA / WNBA Geographic Comparison

Scrape NBA and WNBA team standings and player stats from ESPN with Selenium, then explore geographic comparisons in a Streamlit app.

## Requirements

- Python 3.11+
- [uv](https://docs.astral.sh/uv/)
- Google Chrome (Selenium Manager handles the driver)

## Setup

```bash
uv sync
```

## Scrape data

```bash
uv run python scraper.py
```

This writes:

- `data/nba.csv` and `data/wnba.csv` — team standings
- `data/nba_players.csv` and `data/wnba_players.csv` — player stats with US birth state

The player scrape takes longer than standings (stats pagination plus birthplace lookups via ESPN's athlete API).

## Run the app

```bash
uv run streamlit run app.py
```

## What it shows

### Teams tab
- Team and state rankings by win %, PPG, opponent PPG, and point differential
- Geography is based on where each **team** is located

### Players tab
- Individual player rankings and birth-state aggregations by PPG, RPG, and APG
- Geography is based on each player's **US birth state**
- Same click-to-compare state linking and mirror chart as the Teams tab

Team-to-state mapping lives in `teams.py`. Player birthplaces are scraped from ESPN player profile pages.
