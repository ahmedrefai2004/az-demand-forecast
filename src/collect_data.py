"""Day 1: download hourly electricity demand (EIA) and weather (Open-Meteo).

Usage:
    export EIA_API_KEY=...     # free key from https://www.eia.gov/opendata/register.php
    python collect_data.py --test                       # one small request to each API
    python collect_data.py --start 2019-01-01 --end 2025-12-31
    python collect_data.py --summary                    # row counts, date range, gaps

Output (all timestamps are UTC):
    data/raw/demand_<UTILITY>.csv   columns: period, demand_mw, utility_forecast_mw
    data/raw/weather.csv            columns: period, temperature_c, humidity_pct, dew_point_c
"""

import argparse
import os
import pathlib
import time

import pandas as pd
import requests

RAW_DIR = pathlib.Path("data/raw")
EIA_URL = "https://api.eia.gov/v2/electricity/rto/region-data/data/"
WEATHER_URL = "https://archive-api.open-meteo.com/v1/archive"
PAGE = 5000  # the EIA API returns at most 5,000 rows per request

# EIA "type" codes: D = actual demand, DF = the utility's own day-ahead forecast
TYPES = {"D": "demand_mw", "DF": "utility_forecast_mw"}


def fetch_demand(utility, start, end, max_rows=None):
    key = os.environ.get("EIA_API_KEY")
    if not key:
        raise SystemExit("Set EIA_API_KEY first (see the top of this file).")
    rows, offset = [], 0
    while True:
        params = [
            ("api_key", key),
            ("frequency", "hourly"),
            ("data[0]", "value"),
            ("facets[respondent][]", utility),
            ("facets[type][]", "D"),
            ("facets[type][]", "DF"),
            ("start", f"{start}T00"),
            ("end", f"{end}T23"),
            ("sort[0][column]", "period"),
            ("sort[0][direction]", "asc"),
            ("offset", offset),
            ("length", min(PAGE, max_rows) if max_rows else PAGE),
        ]
        r = requests.get(EIA_URL, params=params, timeout=60)
        r.raise_for_status()
        resp = r.json()["response"]
        batch = resp["data"]
        rows.extend(batch)
        total = int(resp.get("total", 0))
        print(f"demand: {len(rows)} / {total} rows")
        offset += len(batch)
        if not batch or offset >= total or (max_rows and len(rows) >= max_rows):
            break
        time.sleep(0.5)  # stay well under the API's rate limits

    if not rows:
        raise SystemExit(f"No rows returned for utility '{utility}'. Check the code.")
    df = pd.DataFrame(rows)
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df["period"] = pd.to_datetime(df["period"], utc=True)
    wide = (
        df.pivot_table(index="period", columns="type", values="value", aggfunc="first")
        .rename(columns=TYPES)
        .reset_index()
    )
    wide.columns.name = None
    return wide


def fetch_weather(lat, lon, start, end):
    frames = []
    first_year, last_year = int(start[:4]), int(end[:4])
    for year in range(first_year, last_year + 1):  # one request per year
        params = {
            "latitude": lat,
            "longitude": lon,
            "start_date": max(start, f"{year}-01-01"),
            "end_date": min(end, f"{year}-12-31"),
            "hourly": "temperature_2m,relative_humidity_2m,dew_point_2m",
            "timezone": "GMT",
        }
        r = requests.get(WEATHER_URL, params=params, timeout=60)
        r.raise_for_status()
        h = r.json()["hourly"]
        frames.append(pd.DataFrame({
            "period": pd.to_datetime(h["time"], utc=True),
            "temperature_c": h["temperature_2m"],
            "humidity_pct": h["relative_humidity_2m"],
            "dew_point_c": h["dew_point_2m"],
        }))
        print(f"weather: {year} done")
        time.sleep(0.5)
    return pd.concat(frames, ignore_index=True)


def summary():
    for path in sorted(RAW_DIR.glob("*.csv")):
        df = pd.read_csv(path, parse_dates=["period"])
        expected = pd.date_range(df["period"].min(), df["period"].max(), freq="h")
        print(f"\n{path.name}")
        print(f"  rows: {len(df)}   range: {df['period'].min()} -> {df['period'].max()}")
        print(f"  missing hours: {len(expected) - df['period'].nunique()}")
        print(f"  duplicate hours: {int(df['period'].duplicated().sum())}")
        print("  empty values per column:")
        for col, n in df.drop(columns="period").isna().sum().items():
            print(f"    {col}: {n}")
        print(df.drop(columns="period").describe().loc[["min", "mean", "max"]].round(1))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--utility", default="AZPS",
                   help="EIA balancing authority code, e.g. AZPS or SRP")
    p.add_argument("--lat", type=float, default=33.45, help="default: Phoenix")
    p.add_argument("--lon", type=float, default=-112.07)
    p.add_argument("--start", default="2019-01-01")
    p.add_argument("--end", default="2025-12-31")
    p.add_argument("--test", action="store_true", help="small sample, nothing saved")
    p.add_argument("--summary", action="store_true")
    args = p.parse_args()

    if args.summary:
        summary()
    elif args.test:
        print(fetch_demand(args.utility, "2025-07-01", "2025-07-02", max_rows=100).head(10))
        print(fetch_weather(args.lat, args.lon, "2025-07-01", "2025-07-02").head(10))
    else:
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        demand = fetch_demand(args.utility, args.start, args.end)
        demand.to_csv(RAW_DIR / f"demand_{args.utility}.csv", index=False)
        weather = fetch_weather(args.lat, args.lon, args.start, args.end)
        weather.to_csv(RAW_DIR / "weather.csv", index=False)
        summary()
