"""Model training and prediction utilities."""
from typing import List, Tuple
import joblib
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error


def train_model(df: pd.DataFrame, feature_cols: List[str], target_col: str, test_size: float = 0.2, random_state: int = 42) -> Tuple[Pipeline, float]:
    """Train a simple regression pipeline and return (pipeline, test_mae)."""
    # Sort chronologically so test set is always the most recent data,
    # preventing future data from leaking into the training window.
    df_sorted = df.sort_values("date").reset_index(drop=True)
    split = int(len(df_sorted) * (1 - test_size))
    X_train = df_sorted[feature_cols].iloc[:split]
    X_test  = df_sorted[feature_cols].iloc[split:]
    y_train = df_sorted[target_col].iloc[:split]
    y_test  = df_sorted[target_col].iloc[split:]

    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("reg", RandomForestRegressor(n_estimators=100, random_state=random_state))
    ])
    pipeline.fit(X_train, y_train)
    preds = pipeline.predict(X_test)
    mae = mean_absolute_error(y_test, preds)
    return pipeline, mae


def save_model(pipe: Pipeline, path: str) -> None:
    joblib.dump(pipe, path)


def load_model(path: str) -> Pipeline:
    return joblib.load(path)


def predict(pipe: Pipeline, df: pd.DataFrame, feature_cols: List[str]) -> pd.Series:
    return pd.Series(pipe.predict(df[feature_cols]), index=df.index)
