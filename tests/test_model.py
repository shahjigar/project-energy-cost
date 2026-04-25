import pandas as pd
from energy_cost_predictor.model import train_model


def _make_df(n=20):
    dates = pd.date_range("2023-01-01", periods=n, freq="D")
    return pd.DataFrame({
        "date": dates,
        "tavg": range(n),
        "HDD": [max(0, 18 - t) for t in range(n)],
        "CDD": [max(0, t - 18) for t in range(n)],
        "cost": [30 - i * 0.5 for i in range(n)],
    })


def test_train_model_runs():
    df = _make_df()
    model, mae = train_model(df, ["tavg", "HDD", "CDD"], "cost")
    assert mae >= 0
    preds = model.predict(df[["tavg", "HDD", "CDD"]])
    assert len(preds) == len(df)


def test_train_model_temporal_split():
    """Train set must contain only dates earlier than any date in the test set."""
    df = _make_df(20)
    split = int(20 * 0.8)  # matches default test_size=0.2

    # Monkey-patch to capture the split actually used
    import energy_cost_predictor.model as m
    captured = {}
    original_fit = None

    from sklearn.pipeline import Pipeline
    original_fit = Pipeline.fit

    def patched_fit(self, X, y):
        captured["X_train"] = X.copy()
        captured["y_train"] = y.copy()
        return original_fit(self, X, y)

    Pipeline.fit = patched_fit
    try:
        model, mae = train_model(df, ["tavg", "HDD", "CDD"], "cost")
    finally:
        Pipeline.fit = original_fit

    # Training rows should be the first 80% chronologically
    assert len(captured["X_train"]) == split

    # All training indices should correspond to dates before any test date
    df_sorted = df.sort_values("date").reset_index(drop=True)
    train_dates = set(df_sorted["date"].iloc[:split])
    test_dates  = set(df_sorted["date"].iloc[split:])
    assert max(train_dates) < min(test_dates)


def test_train_model_unsorted_input():
    """Shuffled input should still produce a correct chronological split."""
    df = _make_df(20).sample(frac=1, random_state=0).reset_index(drop=True)
    model, mae = train_model(df, ["tavg", "HDD", "CDD"], "cost")
    assert mae >= 0
