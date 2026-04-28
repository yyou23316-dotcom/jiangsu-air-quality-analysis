import datetime
from pathlib import Path

import pandas as pd


DATA_PATH = Path(__file__).resolve().parent / "build_model" / "data.csv"


def get_aqi_level(aqi):
    if aqi <= 50:
        return "优"
    if aqi <= 100:
        return "良"
    if aqi <= 150:
        return "轻度污染"
    if aqi <= 200:
        return "中度污染"
    if aqi <= 300:
        return "重度污染"
    return "严重污染"


def get_recent_years(df, city, max_years=3):
    city_df = df[df["city"] == city]
    return sorted(city_df["date"].dt.year.unique())[-max_years:]


def get_reference_for_year(df, city, year, month, day):
    city_df = df[(df["city"] == city) & (df["date"].dt.year == year) & (df["date"].dt.month == month)].copy()
    if city_df.empty:
        return None

    city_df["day_gap"] = (city_df["date"].dt.day - day).abs()
    city_df = city_df.sort_values(["day_gap", "date"])
    return city_df.iloc[0]


def predict(city, month, day, target_year=None):
    target_year = target_year or datetime.date.today().year
    df = pd.read_csv(DATA_PATH)
    df["date"] = pd.to_datetime(df["date"], format="%Y/%m/%d")

    years = get_recent_years(df, city)
    references = []
    weighted_sum = 0.0
    total_weight = 0.0

    for index, year in enumerate(years, start=1):
        record = get_reference_for_year(df, city, year, month, day)
        if record is None:
            continue

        weight = index * (1 / (1 + int(record["day_gap"])))
        weighted_sum += float(record["AQI"]) * weight
        total_weight += weight
        references.append({
            "year": int(year),
            "date": record["date"].date().isoformat(),
            "aqi": round(float(record["AQI"]), 2),
            "level": str(record["airQuality"]),
            "day_gap": int(record["day_gap"]),
        })

    if not references or total_weight == 0:
        raise ValueError("缺少足够历史同期数据，无法预测。")

    predicted_aqi = round(weighted_sum / total_weight, 2)
    return {
        "city": city,
        "target_date": f"{target_year:04d}-{month:02d}-{day:02d}",
        "aqi": predicted_aqi,
        "level": get_aqi_level(predicted_aqi),
        "references": references,
    }


if __name__ == "__main__":
    result = predict("南京", 4, 23, 2026)
    print(result)
