import pandas as pd
from energy_cost_predictor.features import disaggregate_monthly_heating


def test_disaggregate_matches_month_total():
    # Create synthetic weather for January (5 days) with tavg
    weather = pd.DataFrame({
        'date': pd.date_range('2024-01-01', periods=5),
        'tavg': [0, -2, 1, 3, -1]
    })
    monthly = pd.DataFrame({'month': ['2024-01'], 'heating_therms': [50.0]})
    daily = disaggregate_monthly_heating(monthly, weather, month_col='month', heat_col='heating_therms')
    # totals should sum to monthly value (within fp error)
    assert abs(daily['heating_therms'].sum() - 50.0) < 1e-6
    # coldest day should get the largest allocation
    assert daily.loc[daily['heating_therms'].idxmax(), 'date'] == pd.Timestamp('2024-01-02')


def test_disaggregate_uniform_when_zero_hdd():
    # All days above base_temp -> HDD sum == 0 -> uniform split
    weather = pd.DataFrame({
        'date': pd.date_range('2024-07-01', periods=4),
        'tavg': [25, 26, 24, 23]
    })
    monthly = pd.DataFrame({'month': ['2024-07'], 'heating_therms': [20.0]})
    daily = disaggregate_monthly_heating(monthly, weather, month_col='month', heat_col='heating_therms')
    assert all(abs(x - 5.0) < 1e-6 for x in daily['heating_therms'])


def test_disaggregate_partial_month_missing_days():
    # If no matching days in weather, result is empty
    weather = pd.DataFrame({
        'date': pd.date_range('2024-02-01', periods=2),
        'tavg': [0, 1]
    })
    monthly = pd.DataFrame({'month': ['2024-01'], 'heating_therms': [10.0]})
    daily = disaggregate_monthly_heating(monthly, weather, month_col='month', heat_col='heating_therms')
    assert daily.empty
