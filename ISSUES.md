# Code Review: Issues & Suggestions

## Critical

### 1. Missing `requests` dependency
**File:** `requirements.txt`

`src/serving/app.py` imports and uses `requests` for Open-Meteo API calls, but it is not listed in `requirements.txt`. The app will crash on any clean install.

**Fix:** Add `requests` to `requirements.txt`.

---

### 2. Data leakage in model training
**File:** `src/energy_cost_predictor/model.py`

The train/test split uses random index shuffling on time-series data. Test samples can have dates earlier than training samples, making evaluation metrics unreliable and real-world performance worse than reported.

**Fix:** Sort by date before splitting, or use `sklearn.model_selection.TimeSeriesSplit`.

---

### 3. Silent broad exception swallowing
**File:** `src/energy_cost_predictor/data.py:38-39`

A bare `except Exception: return pd.DataFrame()` hides all errors — API changes, auth failures, and real code bugs — leaving the caller with a silent empty result and no indication of what failed.

**Fix:** At minimum log the exception; ideally re-raise or return a typed error result.

---

## High Priority

### 4. Fallback model serves silently wrong predictions
**File:** `src/serving/app.py`

If the `.joblib` file is corrupted, the code creates a fallback model trained on 2 synthetic rows. This model will serve completely incorrect predictions without any warning to the caller.

**Fix:** If the model file exists but fails to load, raise an explicit startup error rather than falling back to a useless model.

---

### 5. No file upload size limit
**File:** `src/serving/app.py` — `/predict/upload` endpoint

The CSV upload endpoint has no size or row-count restriction. A large file can exhaust memory or CPU (denial-of-service vector).

**Fix:** Add a `UploadFile` size check or configure a `MAX_UPLOAD_SIZE` limit before calling `pd.read_csv()`.

---

### 6. CORS is fully open
**File:** `src/serving/app.py:23-29`

`allow_origins=["*"]` and `allow_methods=["*"]` are too permissive for any deployment beyond local development.

**Fix:** Restrict origins to the known frontend URL and limit methods to `GET, POST, OPTIONS`.

---

### 7. CSV export corrupts values containing commas
**File:** `frontend/src/App.tsx:48`

The download function builds CSV rows with `Object.values(r).join(',')`. Any value containing a comma or newline will corrupt the exported file.

**Fix:** Wrap each value in quotes and escape inner quotes, or use a small CSV-serialization helper.

---

## Medium Priority

### 8. `None` type inconsistency in cost calculation
**File:** `src/energy_cost_predictor/costs.py:26-27`

`row.get("electricity_kwh") or 0.0` treats an explicit `None` as falsy but will also coerce a legitimate `0.0` usage to `0.0` (harmless but misleading). More importantly, it creates a type inconsistency where some code paths return `None` and others return `float`.

**Fix:** Use `row.get("electricity_kwh", 0.0)` consistently.

---

### 9. Silent data loss in monthly heating disaggregation
**File:** `src/energy_cost_predictor/features.py`

Months where weather data is missing are silently skipped. Users receive no warning that part of their heating data was not disaggregated.

**Fix:** Log a warning (or raise) for each skipped month so users know their output is incomplete.

---

### 10. NaN / Inf values pass through to the model
**File:** `src/serving/app.py:255-257`

Feature presence is checked, but values are never validated as finite numbers. Garbage inputs (NaN, Inf) produce garbage predictions silently.

**Fix:** Add a check such as `df[features].replace([np.inf, -np.inf], np.nan).dropna()` and return a 422 error if any rows are invalid.

---

### 11. Test coverage gaps
**Files:** `tests/`

Missing test cases:
- Disaggregation with missing `tavg`, zero therms, or months not present in weather data
- `None` values and invalid rates in cost calculation
- Invalid dates, oversized requests, and malformed CSV in the serving layer
- Climatology fallback path behavior

---

## Low Priority

### 12. Unpinned dependencies
**File:** `requirements.txt`

No version pins on any package. A future release of `pandas`, `scikit-learn`, or `fastapi` could silently break behavior.

**Fix:** Pin to at least minor versions (e.g. `pandas>=2.0,<3`), or generate a `requirements-lock.txt` with `pip freeze`.

---

### 13. Base temperature is a magic number
**File:** `src/energy_cost_predictor/features.py`

The value `18.0` (base temperature for degree-day calculation) appears in multiple places with no named constant.

**Fix:** Define `BASE_TEMP_C = 18.0` once at the top of the module.

---

### 14. Inconsistent API response shapes
**File:** `src/serving/app.py`

`/predict` and `/predict/upload` return a slightly different response structure than `/api/predictions`. This makes it harder to write a single frontend handler for all three endpoints.

**Fix:** Standardize all prediction responses to the same schema.

---

### 15. Date range not validated on `/api/predictions`
**File:** `src/serving/app.py`

No limit on the requested date range. A request spanning many years will trigger many external API calls and return an extremely large payload.

**Fix:** Add a maximum date-range cap (e.g. 365 days) and return a 400 error if exceeded.
