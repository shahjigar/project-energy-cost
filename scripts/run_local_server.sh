#!/usr/bin/env bash
# Run the FastAPI server locally
set -euo pipefail

uvicorn src.serving.app:app --host 0.0.0.0 --port 8000 --reload
