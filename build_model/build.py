from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import LabelEncoder


BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data.csv"
MODEL_PATH = BASE_DIR / "aqi_forecast_model.pkl"
LAG_DAYS = 7


def load_data():
    df = pd.read_csv(DATA_PATH)
    df["date"] = pd.to_datetime(df["date"], format="%Y/%m/%d")
    df = df.sort_values(["city", "date"]).reset_index(drop=True)
    return df


def build_training_frame(df, lag_days=LAG_DAYS):
    frames = []

    for city, city_df in df.groupby("city"):
        city_df = city_df.sort_values("date").copy()
        city_df["month"] = city_df["date"].dt.month
        city_df["weekday"] = city_df["date"].dt.dayofweek
        city_df["dayofyear"] = city_df["date"].dt.dayofyear

        for lag in range(1, lag_days + 1):
            city_df[f"lag_{lag}"] = city_df["AQI"].shift(lag)

        shifted = city_df["AQI"].shift(1)
        city_df["rolling_mean_3"] = shifted.rolling(3).mean()
        city_df["rolling_mean_7"] = shifted.rolling(lag_days).mean()
        city_df["rolling_max_7"] = shifted.rolling(lag_days).max()
        city_df["rolling_min_7"] = shifted.rolling(lag_days).min()
        city_df["trend_3"] = city_df["AQI"].shift(1) - city_df["AQI"].shift(3)
        city_df["trend_7"] = city_df["AQI"].shift(1) - city_df["AQI"].shift(7)
        frames.append(city_df)

    dataset = pd.concat(frames, ignore_index=True)
    dataset = dataset.dropna().sort_values("date").reset_index(drop=True)
    return dataset


def train_model():
    raw_df = load_data()
    dataset = build_training_frame(raw_df)

    city_encoder = LabelEncoder()
    dataset["city_encoded"] = city_encoder.fit_transform(dataset["city"])

    feature_columns = [
        "city_encoded",
        "month",
        "weekday",
        "dayofyear",
        "lag_1",
        "lag_2",
        "lag_3",
        "lag_4",
        "lag_5",
        "lag_6",
        "lag_7",
        "rolling_mean_3",
        "rolling_mean_7",
        "rolling_max_7",
        "rolling_min_7",
        "trend_3",
        "trend_7",
    ]

    split_index = int(len(dataset) * 0.8)
    train_df = dataset.iloc[:split_index].copy()
    test_df = dataset.iloc[split_index:].copy()

    x_train = train_df[feature_columns]
    y_train = train_df["AQI"]
    x_test = test_df[feature_columns]
    y_test = test_df["AQI"]

    model = RandomForestRegressor(
        n_estimators=360,
        max_depth=16,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=1,
    )
    model.fit(x_train, y_train)

    predictions = model.predict(x_test)
    metrics = {
        "rmse": round(mean_squared_error(y_test, predictions) ** 0.5, 3),
        "mae": round(mean_absolute_error(y_test, predictions), 3),
        "r2": round(r2_score(y_test, predictions), 3),
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "lag_days": int(LAG_DAYS),
    }

    bundle = {
        "model": model,
        "city_encoder": city_encoder,
        "feature_columns": feature_columns,
        "lag_days": LAG_DAYS,
        "metrics": metrics,
        "latest_training_date": str(raw_df["date"].max().date()),
        "cities": sorted(raw_df["city"].unique().tolist()),
    }

    joblib.dump(bundle, MODEL_PATH)
    print("Forecast model saved to:", MODEL_PATH)
    print("Metrics:", metrics)
if __name__ == "__main__":
    train_model()
