"""Feature engineering utilities."""
import pandas as pd


def add_degree_days(df: pd.DataFrame, base_temp: float = 18.0) -> pd.DataFrame:
    """Add Heating Degree Days (HDD) and Cooling Degree Days (CDD) using tavg.

    If `tavg` is missing but `tmin` and `tmax` exist, compute a simple average.
    """
    df = df.copy()
    if "tavg" not in df.columns and "tmin" in df.columns and "tmax" in df.columns:
        df["tavg"] = (df["tmin"] + df["tmax"]) / 2.0

    if "tavg" not in df.columns:
        raise ValueError("No temperature columns found (tavg or tmin/tmax required)")

    df["HDD"] = (base_temp - df["tavg"]).clip(lower=0)
    df["CDD"] = (df["tavg"] - base_temp).clip(lower=0)
    return df


def disaggregate_monthly_heating(monthly_df: pd.DataFrame, weather_df: pd.DataFrame, month_col: str = "month", heat_col: str = "heating_therms", base_temp: float = 18.0) -> pd.DataFrame:
    """Disaggregate monthly heating totals (therms) into daily estimates using HDD weighting.

    Args:
        monthly_df: DataFrame with a column identifying the month (e.g., 'month' as YYYY-MM or a date)
        weather_df: Daily weather DataFrame with a 'date' column and temperature columns (tavg or tmin/tmax)
        month_col: column name in monthly_df that contains the month identifier (YYYY-MM or first-of-month date)
        heat_col: column name in monthly_df with the monthly heating total (therms)
        base_temp: base temperature for HDD calculation

    Returns:
        daily_heating: DataFrame with columns ['date', 'heating_therms'] for each day in weather_df that falls within months covered by monthly_df

    Algorithm:
    - For each month M in monthly_df: compute HDD for each day in that month from weather_df
    - If monthly HDD sum > 0: distribute monthly total proportional to daily HDD
    - Else: distribute uniformly across days in month

    Notes:
    - The function expects weather_df['date'] to be datetime-like and monthly_df[month_col] to be parseable to month.
    """
    # Prepare copies
    monthly = monthly_df.copy()
    weather = weather_df.copy()

    # Normalize month column to first-of-month datetimes
    if monthly[month_col].dtype == object:
        # accept 'YYYY-MM' or 'YYYY-MM-DD'
        monthly['month_dt'] = pd.to_datetime(monthly[month_col].astype(str), format='%Y-%m', errors='coerce')
        if monthly['month_dt'].isnull().any():
            # try parsing full dates
            monthly['month_dt'] = pd.to_datetime(monthly[month_col])
        monthly['month_dt'] = monthly['month_dt'].dt.to_period('M').dt.to_timestamp()
    else:
        monthly['month_dt'] = pd.to_datetime(monthly[month_col]).dt.to_period('M').dt.to_timestamp()

    # Ensure daily temperatures exist
    if 'tavg' not in weather.columns:
        if 'tmin' in weather.columns and 'tmax' in weather.columns:
            weather['tavg'] = (weather['tmin'] + weather['tmax']) / 2.0
        else:
            raise ValueError('weather_df must contain tavg or tmin/tmax')

    weather = weather.copy()
    weather['date'] = pd.to_datetime(weather['date'])
    weather['month'] = weather['date'].dt.to_period('M').dt.to_timestamp()

    result_rows = []

    for _, mrow in monthly.iterrows():
        m = mrow['month_dt']
        total_therms = float(mrow[heat_col]) if pd.notna(mrow[heat_col]) else 0.0
        mask = (weather['month'] == m)
        days = weather.loc[mask].copy()
        if days.empty:
            # nothing to allocate; skip
            continue

        # compute HDD for days
        days['HDD'] = (base_temp - days['tavg']).clip(lower=0)
        hdd_sum = days['HDD'].sum()
        if hdd_sum > 0:
            days['heating_therms'] = days['HDD'] * (total_therms / hdd_sum)
        else:
            # uniform split
            days_in_month = len(days)
            days['heating_therms'] = total_therms / days_in_month if days_in_month > 0 else 0.0

        result_rows.append(days[['date', 'heating_therms']])

    if not result_rows:
        return pd.DataFrame(columns=['date', 'heating_therms'])

    daily_heating = pd.concat(result_rows).reset_index(drop=True)
    return daily_heating
