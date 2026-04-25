"""Simple CLI to load model and predict costs for a forecast CSV.

Forecast CSV is expected to have a date column and temperature columns (tavg/tmin/tmax) or other features.
This script demonstrates how to use a trained model with incoming forecast data.
"""
import argparse
import pandas as pd
from energy_cost_predictor.features import add_degree_days
from energy_cost_predictor.model import load_model, predict


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True, help="Path to trained model (joblib)")
    p.add_argument("--forecast-csv", required=True, help="Forecast CSV file with date and temperature columns")
    p.add_argument("--output", default="predictions.csv", help="Output CSV path")
    args = p.parse_args()

    model = load_model(args.model)
    df = pd.read_csv(args.forecast_csv, parse_dates=["date"]) if True else pd.read_csv(args.forecast_csv)
    df = df.sort_values("date").reset_index(drop=True)
    df = add_degree_days(df)

    feature_cols = [c for c in df.columns if c in ["tavg", "HDD", "CDD"]]
    preds = predict(model, df, feature_cols)
    df_out = df.copy()
    df_out["predicted_cost"] = preds
    df_out.to_csv(args.output, index=False)
    print("Saved predictions to", args.output)


if __name__ == "__main__":
    main()
