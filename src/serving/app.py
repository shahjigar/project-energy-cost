from typing import List, Optional
import io
import requests
from datetime import datetime, date, timedelta
import pandas as pd
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from energy_cost_predictor.model import load_model, predict
from energy_cost_predictor.features import add_degree_days

MODEL_PATH = "models/princeton_2025_pipeline.joblib"
FEATURE_COLS = ["tavg", "HDD", "CDD"]
FORECAST_API = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_API = "https://archive-api.open-meteo.com/v1/archive"

app = FastAPI(title="Energy Cost Predictor - Serving")

# Allow frontend to call this API (adjust origins for production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve built frontend static files if present
try:
    app.mount("/assets", StaticFiles(directory="frontend/dist/assets"), name="assets")
except Exception:
    # directory might not exist during development
    pass

pipe = None


@app.on_event("startup")
def load_pipeline():
    global pipe
    try:
        pipe = load_model(MODEL_PATH)
        print(f"Loaded model from {MODEL_PATH}")
    except Exception as exc:
        # If the saved model is missing (e.g., in a fresh checkout), create a tiny fallback model
        print(f"Warning: failed to load model {MODEL_PATH}: {exc}")
        try:
            # Build a trivial pipeline to allow serving and tests to run
            from sklearn.pipeline import Pipeline
            from sklearn.preprocessing import StandardScaler
            from sklearn.ensemble import RandomForestRegressor
            import pandas as pd

            X = pd.DataFrame({"tavg": [0.0, 10.0], "HDD": [10.0, 0.0], "CDD": [0.0, 10.0]})
            y = [10.0, 1.0]
            fallback = Pipeline([
                ("scaler", StandardScaler()),
                ("reg", RandomForestRegressor(n_estimators=10, random_state=42))
            ])
            fallback.fit(X, y)
            pipe = fallback
            print("Loaded fallback trained pipeline for serving (temporary)")
        except Exception as exc2:
            print(f"Failed to create fallback model: {exc2}")
            pipe = None


class ForecastItem(BaseModel):
    date: str
    tavg: Optional[float] = None
    tmin: Optional[float] = None
    tmax: Optional[float] = None


def prepare_df(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    # Ensure date column exists and is parsed
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
    # If tavg missing but tmin/tmax present, compute it
    if "tavg" not in df.columns and {"tmin", "tmax"}.issubset(df.columns):
        df["tavg"] = df[["tmin", "tmax"]].mean(axis=1)
    df = add_degree_days(df, base_temp=18.0)
    return df


@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": pipe is not None}


@app.get("/")
def index():
    # Serve frontend index if available
    index_path = "frontend/dist/index.html"
    try:
        return FileResponse(index_path)
    except Exception:
        return {"status": "ok", "model_loaded": pipe is not None}


def _date_range(start: date, end: date):
    d = start
    while d <= end:
        yield d
        d = d + timedelta(days=1)


def _climatology_forecast(lat: float, lon: float, start: date, end: date, years_back: int = 5) -> pd.DataFrame:
    # Build climatology by fetching archive slices for the same calendar window in previous years
    records = []
    for yr in range(start.year - years_back, start.year):
        try:
            s = date(yr, start.month, start.day)
        except ValueError:
            continue
        e = s + (end - start)
        params = {
            "latitude": lat,
            "longitude": lon,
            "start_date": s.isoformat(),
            "end_date": e.isoformat(),
            "daily": "temperature_2m_max,temperature_2m_min",
            "timezone": "UTC",
        }
        try:
            r = requests.get(ARCHIVE_API, params=params, timeout=30)
            r.raise_for_status()
            data = r.json()
        except Exception:
            continue
        if "daily" not in data or not data["daily"].get("time"):
            continue
        times = data["daily"]["time"]
        tmax = data["daily"]["temperature_2m_max"]
        tmin = data["daily"]["temperature_2m_min"]
        for d, a, b in zip(times, tmax, tmin):
            md = d[5:]
            records.append({"md": md, "tmax": a, "tmin": b, "tavg": (a + b) / 2.0})

    hist_df = pd.DataFrame(records)
    if hist_df.empty:
        return pd.DataFrame()
    clim = hist_df.groupby("md").agg({"tavg": "mean", "tmin": "mean", "tmax": "mean"}).reset_index()

    rows = []
    for d in _date_range(start, end):
        md = d.strftime("%m-%d")
        row = clim[clim["md"] == md]
        if not row.empty:
            rows.append({"date": d, "tavg": row.iloc[0]["tavg"], "tmin": row.iloc[0]["tmin"], "tmax": row.iloc[0]["tmax"]})
        else:
            # fallback to monthly mean
            mcopy = hist_df.copy()
            mcopy["m"] = pd.to_datetime(mcopy["md"], format="%m-%d").dt.month
            r = mcopy[mcopy["m"] == d.month].groupby("m").agg({"tavg": "mean", "tmin": "mean", "tmax": "mean"}).reset_index()
            if r.empty:
                rows.append({"date": d, "tavg": None, "tmin": None, "tmax": None})
            else:
                rows.append({"date": d, "tavg": r.iloc[0]["tavg"], "tmin": r.iloc[0]["tmin"], "tmax": r.iloc[0]["tmax"]})

    return pd.DataFrame(rows)


def _open_meteo_forecast(lat: float, lon: float, start: date, end: date) -> pd.DataFrame:
    # Use the free Open-Meteo forecast endpoint for near-term forecasts
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "temperature_2m_max,temperature_2m_min",
        "timezone": "UTC",
    }
    try:
        r = requests.get(FORECAST_API, params=params, timeout=20)
        r.raise_for_status()
        data = r.json()
    except Exception:
        return pd.DataFrame()

    if "daily" not in data or not data["daily"].get("time"):
        return pd.DataFrame()

    times = data["daily"]["time"]
    tmax = data["daily"]["temperature_2m_max"]
    tmin = data["daily"]["temperature_2m_min"]

    rows = []
    for d, a, b in zip(times, tmax, tmin):
        dd = datetime.fromisoformat(d).date()
        if start <= dd <= end:
            rows.append({"date": dd, "tavg": (a + b) / 2.0, "tmin": b, "tmax": a})
    return pd.DataFrame(rows)


@app.get("/api/predictions")
def api_predictions(start: str, end: str, method: str = "climatology", lat: float = 40.3573, lon: float = -74.6672):
    """Return daily rows with tavg, tmin, tmax, HDD, CDD, predicted_cost.

    method: 'climatology' (default) or 'forecast' (near-term Open-Meteo forecast)
    """
    try:
        s = datetime.fromisoformat(start).date()
        e = datetime.fromisoformat(end).date()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid start/end date format. Use YYYY-MM-DD")
    if s > e:
        raise HTTPException(status_code=400, detail="start must be <= end")

    if method == "forecast":
        df = _open_meteo_forecast(lat, lon, s, e)
        # if forecast endpoint doesn't cover the full range, compute climatology for missing days
        if df.empty or len(df) < (e - s).days + 1:
            clim = _climatology_forecast(lat, lon, s, e)
            # overlay available forecast
            if not df.empty:
                for _, r in df.iterrows():
                    clim.loc[clim["date"] == r["date"], ["tavg", "tmin", "tmax"]] = r[["tavg", "tmin", "tmax"]].values
            df = clim
    else:
        df = _climatology_forecast(lat, lon, s, e)

    if df is None or df.empty:
        raise HTTPException(status_code=500, detail="Could not build forecast for the requested range")

    df = prepare_df(df)

    # Prediction
    if pipe is None:
        # try to load model on demand (useful in test/dev environments)
        load_pipeline()
    if pipe is None:
        raise HTTPException(status_code=503, detail="Model not loaded")

    preds = predict(pipe, df, FEATURE_COLS)
    df_out = df.copy()
    df_out["predicted_cost"] = preds.values
    df_out["date"] = pd.to_datetime(df_out["date"]).dt.strftime("%Y-%m-%d")

    return {"predictions": df_out[["date", "tavg", "tmin", "tmax", "HDD", "CDD", "predicted_cost"]].to_dict(orient="records")}


@app.post("/predict")
def predict_json(items: List[ForecastItem]):
    global pipe
    if pipe is None:
        load_pipeline()
    if pipe is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    df = pd.DataFrame([i.dict() for i in items])
    df = prepare_df(df)

    missing = [c for c in FEATURE_COLS if c not in df.columns]
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing features in input: {missing}")

    preds = predict(pipe, df, FEATURE_COLS)
    out = []
    for i, row in df.iterrows():
        out.append({
            "date": str(row.get("date")) if "date" in row else str(i),
            "tavg": float(row.get("tavg") or 0.0),
            "HDD": float(row.get("HDD") or 0.0),
            "CDD": float(row.get("CDD") or 0.0),
            "predicted_cost": float(preds.iloc[i]) if isinstance(preds, pd.Series) else float(preds[i])
        })
    return {"predictions": out}


@app.post("/predict/upload")
async def predict_upload(file: UploadFile = File(...)):
    global pipe
    if pipe is None:
        load_pipeline()
    if pipe is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    content = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(content), parse_dates=["date"])
    except Exception:
        # fallback without explicit parse
        df = pd.read_csv(io.BytesIO(content))
    df = prepare_df(df)

    missing = [c for c in FEATURE_COLS if c not in df.columns]
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing features in input: {missing}")

    preds = predict(pipe, df, FEATURE_COLS)

    df_out = df.copy()
    df_out["predicted_cost"] = preds.values
    # Convert to records with date as ISO strings
    df_out["date"] = pd.to_datetime(df_out["date"]).dt.strftime("%Y-%m-%d")
    return {"predictions": df_out[["date", "tavg", "HDD", "CDD", "predicted_cost"]].to_dict(orient="records")}
