# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

### Backend
```bash
# Setup
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Run dev server (port 8000, hot-reload)
bash scripts/run_local_server.sh

# Tests
pytest tests/

# Run a single test file
pytest tests/test_model.py

# CLI batch predictions
python scripts/predict.py
```

### Frontend
```bash
cd frontend
npm install
npm run dev        # Vite dev server on port 5173
npm run build      # Output to frontend/dist (served by FastAPI in production)
```

### Docker
```bash
docker build -t project-energy-cost:latest .
docker run -p 8000:8000 project-energy-cost:latest
```

## Architecture

This is a weather-driven ML app that predicts daily energy costs (electricity + heating) from weather data.

### Data Flow

1. **Weather ingestion** — `src/energy_cost_predictor/data.py` fetches historical weather via Meteostat; future forecasts come from the Open-Meteo API (called directly in `src/serving/app.py`)
2. **Feature engineering** — `src/energy_cost_predictor/features.py` computes HDD/CDD (degree days at base 18°C) and disaggregates monthly heating totals into daily estimates using HDD-weighting
3. **Model** — `src/energy_cost_predictor/model.py` trains/loads a `RandomForestRegressor` wrapped in a `StandardScaler` pipeline; the trained artifact lives at `models/princeton_2025_pipeline.joblib`
4. **Cost calculation** — `src/energy_cost_predictor/costs.py` applies rates from `config/rates.yaml`; handles therm↔kWh conversion (1 therm ≈ 29.3071 kWh)
5. **API** — `src/serving/app.py` (FastAPI) exposes predictions; in production it also serves the pre-built React frontend from `frontend/dist`

### Key source locations

| Path | Purpose |
|------|---------|
| `src/energy_cost_predictor/` | Core ML logic (data, features, model, costs) |
| `src/serving/app.py` | FastAPI app — all API endpoints |
| `frontend/src/App.tsx` | Main React dashboard |
| `config/rates.yaml` | Electricity & heating rates (edit here to change cost calc) |
| `models/` | Persisted scikit-learn pipelines (joblib) |
| `examples/` | CSV templates for user energy data |
| `tests/` | pytest suite mirroring `src/` structure |

### API endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Model load status |
| `/api/predictions` | GET | Date-range predictions; `method` = `climatology` or `forecast`; accepts `lat`/`lon` |
| `/predict` | POST | JSON payload of `[{date, tavg, tmin, tmax}]` |
| `/predict/upload` | POST | CSV file upload |
| `/` | GET | Serves React SPA (if built) |

### Configuration

All configuration is file-based — no environment variables or secrets required:
- `config/rates.yaml`: `electricity_rate`, `heating_rate`, `heating_rate_unit` (`therm`/`kwh`), `fixed_daily_charge`
- Default location hardcoded in `app.py`: Princeton, NJ (lat 40.3573, lon -74.6672)
- No database — all state is in-memory DataFrames or files (CSVs, joblib)
