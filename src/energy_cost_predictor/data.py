"""Data retrieval utilities using Meteostat."""
from datetime import datetime
import pandas as pd
from meteostat import Point, daily


def get_daily_weather(lat: float, lon: float, start: datetime, end: datetime) -> pd.DataFrame:
    """Fetch daily weather data for the given point and date range.

    Returns a DataFrame with a `date` column and Meteostat daily fields
    (tavg, tmin, tmax, prcp, snow, wdir, wspd, pres, tsun, ...).
    
    Returns an empty DataFrame if no data is available.
    """
    try:
        print(f"\n=== get_daily_weather ===")
        point = Point(lat, lon)
        result = daily(point, start, end)
        df = result.fetch()
        
        if df is None or df.empty:
            print(f"Empty DataFrame returned.")
            print(f"=================================\n")
            return pd.DataFrame()
        
        df = df.reset_index()
        
        if 'time' in df.columns:
            df.rename(columns={"time": "date"}, inplace=True)
        
        print(f"\n=== get_daily_weather result ===")
        print(f"Shape: {df.shape}")
        print(f"Columns: {df.columns.tolist()}")
        print(f"Data types:\n{df.dtypes}")
        print(f"\nFirst 10 rows:\n{df.head(10).to_string()}")
        print(f"=================================\n")
        return df
    except Exception:
        return pd.DataFrame()
