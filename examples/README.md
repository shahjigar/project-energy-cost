Energy usage CSV template

- File: `energy_usage_template.csv`
- Required columns:
  - `date` (ISO YYYY-MM-DD)
  - `electricity_kwh` (float, daily total)
- Heating input options:
  - Preferred: provide monthly heating totals in `examples/monthly_heating_sample.csv` with columns `month` (YYYY-MM) and `heating_therms` (therms). The pipeline will disaggregate monthly totals to daily estimates using HDD-weighting.

Notes about heating units:
- If using monthly heating, set `heating_rate_unit: therm` in `config/rates.yaml`.
- The code will convert therms -> kWh when needed using the factor (1 therm ≈ 29.3071 kWh).
Notes about heating units:
- Preferred: provide monthly totals in `examples/monthly_heating_sample.csv` with columns `month` and `heating_therms`, and set `heating_rate_unit: therm` in `config/rates.yaml`.
- If you have daily heating readings, you may include `heating_therms` in the daily CSV, but it's not required.
- The code will convert therms -> kWh when needed using the factor (1 therm ≈ 29.3071 kWh).
Tips:
- Ensure one row per calendar day.
- Use the same timezone as your meter readings (local dates are fine).

Rates and fixed charges
- You can set rates in `config/rates.yaml` (keys: `electricity_rate`, `heating_rate`).
- If you prefer, provide a JSON file with the same keys and a `fixed_daily_charge` (currency/day) field.

How to use
- Replace the sample rows in `energy_usage_template.csv` with your historical data, save, and then run the notebook `notebooks/example.ipynb` or use `scripts/predict.py` for forecasts.