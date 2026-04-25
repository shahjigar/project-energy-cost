import pandas as pd
from energy_cost_predictor.features import add_degree_days


def test_degree_days_added():
    df = pd.DataFrame({
        "date": pd.date_range("2022-01-01", periods=3),
        "tmin": [0, 2, -1],
        "tmax": [4, 5, 6],
    })
    df2 = add_degree_days(df, base_temp=18.0)
    assert "HDD" in df2.columns and "CDD" in df2.columns
    assert (df2["HDD"] >= 0).all()
