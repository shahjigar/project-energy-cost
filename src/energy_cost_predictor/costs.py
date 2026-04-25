"""Cost calculation utilities, including therm <-> kWh conversion."""
from typing import Dict

THERM_TO_KWH = 29.3071  # 1 therm ≈ 29.3071 kWh (100,000 BTU)


def therms_to_kwh(therms: float) -> float:
    return therms * THERM_TO_KWH if therms is not None else None


def compute_daily_cost(row: Dict, rates: Dict) -> float:
    """Compute daily cost for a row (dict-like) and rates dict.

    Rates dict keys:
    - electricity_rate (per kWh)
    - heating_rate (per kWh or per therm depending on heating_rate_unit)
    - heating_rate_unit: 'kwh' or 'therm'
    - fixed_daily_charge: optional fixed charge per day

    Row expected keys:
    - electricity_kwh (float)
    - heating_kwh (float) OR heating_therms (float)

    Returns: total cost (float)
    """
    elec = row.get("electricity_kwh") or 0.0
    heating_kwh = row.get("heating_kwh")
    heating_therms = row.get("heating_therms")

    # Determine heating amount in the correct unit
    unit = rates.get("heating_rate_unit", "kwh")

    if unit == "kwh":
        # Ensure we have kWh; convert if therms provided
        if heating_kwh is None and heating_therms is not None:
            heating_kwh = therms_to_kwh(heating_therms)
        heating_cost = (heating_kwh or 0.0) * rates.get("heating_rate", 0.0)
    elif unit == "therm":
        # If we have heating_kwh but rates are per therm, convert kWh -> therms
        if heating_therms is None and heating_kwh is not None:
            heating_therms = heating_kwh / THERM_TO_KWH
        heating_cost = (heating_therms or 0.0) * rates.get("heating_rate", 0.0)
    else:
        raise ValueError("Unsupported heating_rate_unit: {}".format(unit))

    elec_cost = elec * rates.get("electricity_rate", 0.0)
    fixed = rates.get("fixed_daily_charge", 0.0) or 0.0
    return elec_cost + heating_cost + fixed


def compute_costs_dataframe(df, rates: Dict):
    """Add a `cost` column to `df` using `rates` dict."""
    df = df.copy()
    df["cost"] = df.apply(lambda row: compute_daily_cost(row, rates), axis=1)
    return df
