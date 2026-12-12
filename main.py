import argparse
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import joblib
import pandas as pd
import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field


BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "housing_price_model.joblib"
PUBLIC_DIR = BASE_DIR / "public"
FEATURE_NAMES = ["Square_Feet", "Bedrooms", "Bathrooms", "Age_Years"]
TEST_RMSE = 19_877.0
CONFIDENCE_Z = 1.96


class PredictionRequest(BaseModel):
    Square_Feet: Annotated[float, Field(ge=800, le=3800)]
    Bedrooms: Annotated[float, Field(ge=1, le=5)]
    Bathrooms: Annotated[float, Field(ge=1, le=4.5)]
    Age_Years: Annotated[float, Field(ge=0, le=35)]


@asynccontextmanager
async def lifespan(app: FastAPI):
    bundle = joblib.load(MODEL_PATH)
    if bundle["features"] != FEATURE_NAMES:
        raise ValueError(
            f"Model features {bundle['features']!r} do not match {FEATURE_NAMES!r}"
        )
    app.state.model = bundle["model"]
    app.state.features = bundle["features"]
    yield


app = FastAPI(title="Plumb Home Valuations API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://127.0.0.1:8000"],
    allow_origin_regex=r"https://[A-Za-z0-9-]+\.github\.io",
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {
        "status": "ok",
        "message": "Everything is up & running!"
    }


@app.post("/api/predict")
async def predict(payload: PredictionRequest, request: Request) -> dict[str, float]:
    values = payload.model_dump()
    features = request.app.state.features
    row = pd.DataFrame([[values[name] for name in features]], columns=features)
    estimate = float(request.app.state.model.predict(row)[0])
    margin = CONFIDENCE_Z * TEST_RMSE
    return {
        "estimate": estimate,
        "low": max(0.0, estimate - margin),
        "high": estimate + margin,
    }


app.mount("/", StaticFiles(directory=PUBLIC_DIR, html=True), name="static")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Plumb API and frontend.")
    parser.add_argument("command", nargs="?", choices=("dev", "start"), default="start")
    args = parser.parse_args()

    if args.command == "dev":
        uvicorn.run("main:app", host="localhost", port=8000, reload=True)
    else:
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=int(os.environ.get("PORT", "8000")),
            reload=False,
        )


if __name__ == "__main__":
    main()
