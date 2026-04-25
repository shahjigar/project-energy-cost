import pandas as pd
from energy_cost_predictor.costs import therms_to_kwh, compute_daily_cost, compute_costs_dataframe


def test_therms_conversion():
    assert abs(therms_to_kwh(1.0) - 29.3071) < 1e-6


def test_compute_daily_cost_kwh_rate():
    row = {"electricity_kwh": 10.0, "heating_kwh": 5.0}
    rates = {"electricity_rate": 0.2, "heating_rate": 0.08, "heating_rate_unit": "kwh", "fixed_daily_charge": 0.0}
    cost = compute_daily_cost(row, rates)
    assert abs(cost - (10.0*0.2 + 5.0*0.08)) < 1e-6


def test_compute_daily_cost_therm_rate_with_therms():
    row = {"electricity_kwh": 10.0, "heating_therms": 2.0}
    rates = {"electricity_rate": 0.2, "heating_rate": 1.5, "heating_rate_unit": "therm", "fixed_daily_charge": 0.0}
    cost = compute_daily_cost(row, rates)
    assert abs(cost - (10.0*0.2 + 2.0*1.5)) < 1e-6


def test_compute_costs_dataframe_apply():
    df = pd.DataFrame({"date": ["2024-01-01"], "electricity_kwh": [10.0], "heating_therms": [1.0]})
    rates = {"electricity_rate": 0.2, "heating_rate": 1.0, "heating_rate_unit": "therm", "fixed_daily_charge": 0.5}
    df2 = compute_costs_dataframe(df, rates)
    assert "cost" in df2.columns
    assert abs(df2.at[0, "cost"] - (10.0*0.2 + 1.0*1.0 + 0.5)) < 1e-6
