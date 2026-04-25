# Energy Cost Predictor (weather-driven)

This project fetches weather data (via Meteostat) and trains a simple model to predict daily energy costs (electricity + heating) from weather features (HDD, CDD, temperatures, etc.).

⚡ Features
- Fetch daily weather from Meteostat for a point (lat/lon)
- Compute heating/cooling degree days (HDD and CDD). See definitions below.
- Train a scikit-learn regression pipeline and save the model
- CLI + example Jupyter notebook

![alt text](screenshot.png)
### Degree days (HDD / CDD)
- We use **base_temp = 18°C (~65°F)** by default. These features are useful proxies for heating and cooling demand and are used by the model to predict daily energy costs.
- **Heating Degree Days (HDD):** A measure of how cold a day is relative to a base temperature. HDD = max(0, base_temp - tavg). Example: if base_temp=18°C and tavg=10°C, HDD=8.
- **Cooling Degree Days (CDD):** A measure of how warm a day is relative to a base temperature. CDD = max(0, tavg - base_temp). Example: if base_temp=18°C and tavg=24°C, CDD=6.


📋 What I need from you
- Historical energy *usage* (daily `electricity_kwh`) and optionally monthly heating totals (`month`, `heating_therms`) OR
- The location(s) to predict for (latitude/longitude or nearest station)

---

Quick start
1. Create virtual env and install deps:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. See `notebooks/example.ipynb` for an end-to-end demo.

Serving & deployment

- FastAPI server: `src/serving/app.py` provides `/predict` (JSON), `/predict/upload` (CSV), `/api/predictions` (date-range) and a `/health` endpoint. The server also serves a single-page React dashboard (frontend) from `frontend/dist` when available.
- Run locally: `scripts/run_local_server.sh` (requires deps in `requirements.txt`). The frontend has its own dev server available under `frontend/` (Vite).
- Docker: `Dockerfile` now builds the React frontend and packages it into the same container so a single `docker run` will start the API and serve the dashboard on port 8000. The GitHub Actions workflow can be extended to build and push this image to Docker Hub (set `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` secrets).

Examples:

```bash
# run locally
bash scripts/run_local_server.sh

# or build and run docker
docker build -t your-dockerhub-username/project-energy-cost:latest .
docker run -p 8000:8000 your-dockerhub-username/project-energy-cost:latest

# build and run podman images
podman build -t project-energy-cost .
podman run -p 8000:8000 project-energy-cost
```
Provide your historical data

- Use `examples/energy_usage_template.csv` as a template for your historical usage. Required columns: `date` (YYYY-MM-DD) and `electricity_kwh` (daily kWh).
- If you have monthly heating totals, provide them in `examples/monthly_heating_sample.csv` with columns `month` (YYYY-MM) and `heating_therms` (therms). Set `heating_rate_unit` to `therm` in `config/rates.yaml`.
- Set supplier rates in `config/rates.yaml` (example keys: `electricity_rate`, `heating_rate`).
- After filling your CSV(s), run the notebook or `scripts/predict.py` to train/predict.

