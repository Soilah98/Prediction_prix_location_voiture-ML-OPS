import json
import os
import pathlib
from contextlib import asynccontextmanager

import mlflow
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

MODEL_URI = os.getenv("MODEL_URI", "models:/rental-car-pricing@champion")
OPTIONS = json.loads((pathlib.Path(__file__).parent / "options.json").read_text())
CAT_FIELDS = ("brand", "fuel", "paint_color", "car_type", "has_gps",
              "has_air_conditioning", "automatic", "has_speed_regulator", "winter_tires")
NUM_FIELDS = ("mileage", "date_of_first_registration", "engine_power")

state: dict = {}


class CarFeatures(BaseModel):
    brand: str
    mileage: float = Field(ge=0)
    date_of_first_registration: float
    engine_power: float = Field(ge=0)
    fuel: str
    paint_color: str
    car_type: str
    has_gps: str
    has_air_conditioning: str
    automatic: str
    has_speed_regulator: str
    winter_tires: str

    @field_validator(*CAT_FIELDS)
    @classmethod
    def must_be_known(cls, v, info):
        if v not in OPTIONS[info.field_name]:
            raise ValueError(f"valeur inconnue '{v}' pour {info.field_name}")
        return v

    @field_validator(*NUM_FIELDS)
    @classmethod
    def in_training_range(cls, v, info):
        r = OPTIONS["_ranges"][info.field_name]
        if not r["min"] <= v <= r["max"]:
            raise ValueError(
                f"{info.field_name} hors de la plage d'entraînement [{r['min']}, {r['max']}]"
            )
        return v


def load_model():
    mlflow.set_tracking_uri(os.environ["MLFLOW_TRACKING_URI"])
    try:
        state["model"] = mlflow.pyfunc.load_model(MODEL_URI)
        state.pop("error", None)
    except Exception as e:
        state.pop("model", None)
        state["error"] = str(e)


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_model()
    yield


app = FastAPI(title="Rental car pricing", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": "model" in state}


@app.get("/options")
def options():
    return OPTIONS


@app.post("/predict")
def predict(rows: list[CarFeatures]):
    if "model" not in state:
        raise HTTPException(503, state.get("error", "modèle non chargé"))
    df = pd.DataFrame([r.model_dump() for r in rows])
    preds = state["model"].predict(df)
    return {"predictions": [round(float(p), 2) for p in preds]}


@app.post("/reload")
def reload():
    load_model()
    return {"model_loaded": "model" in state, "error": state.get("error")}