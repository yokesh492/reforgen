from __future__ import annotations

import ast
import os
import pickle
import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import tensorflow as tf
from flask import Flask, render_template, request
from sklearn.preprocessing import StandardScaler


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "model"))
ARTIFACT_DIR = os.path.join(BASE_DIR, "artifacts")


CLIMATE_CLASSES = [
    "Alpine",
    "Arid",
    "Coastal",
    "Cool temperate",
    "Mediterranean",
    "Semi-arid",
    "Subtropical",
    "Temperate",
    "Tropical",
]

SOIL_CLASSES = [
    "Acidic",
    "Alluvial",
    "Clay",
    "Clay loam",
    "Dry",
    "Loamy",
    "Moist",
    "Poor",
    "Poorly drained",
    "Sandy",
    "Sandy loam",
    "Swampy",
    "Well-drained",
    "Wet",
]


@dataclass
class ModelAssets:
    dataframe: pd.DataFrame
    scaler: StandardScaler
    model: tf.keras.Model


def load_pickle(path: str):
    with open(path, "rb") as handle:
        return pickle.load(handle)


def save_pickle(path: str, data) -> None:
    with open(path, "wb") as handle:
        pickle.dump(data, handle)


def parse_ph_range(ph_range: str) -> Tuple[float, float]:
    cleaned = str(ph_range).strip()
    matches = [float(value) for value in re.findall(r"\d+(?:\.\d+)?", cleaned)]
    if len(matches) >= 2:
        return matches[0], matches[1]
    if len(matches) == 1:
        return matches[0], matches[0]
    return 6.0, 7.5


def create_training_data(df: pd.DataFrame, samples_per_tree: int = 120) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(42)
    features: List[List[float]] = []
    labels: List[int] = []

    for _, row in df.iterrows():
        min_temp = float(row["min-temp"])
        max_temp = float(row["max-temp"])
        min_ele = float(row["min-ele"])
        max_ele = float(row["max-ele"])
        ph_min, ph_max = parse_ph_range(str(row["soil_ph"]))

        climates = ast.literal_eval(row["climate"])
        soils = ast.literal_eval(row["soil_type"])

        for _ in range(samples_per_tree):
            temp = rng.uniform(min_temp, max_temp)
            ele = rng.uniform(min_ele, max_ele)
            ph = rng.uniform(ph_min, ph_max)
            climate_match = 1.0
            soil_match = 1.0
            features.append([temp, ele, ph, climate_match, soil_match])
            labels.append(1)

        for _ in range(samples_per_tree):
            temp = rng.choice([rng.uniform(min_temp - 15, min_temp - 2), rng.uniform(max_temp + 2, max_temp + 15)])
            ele = rng.choice([rng.uniform(min_ele - 200, min_ele - 20), rng.uniform(max_ele + 20, max_ele + 200)])
            ph = rng.choice([rng.uniform(ph_min - 2.0, ph_min - 0.2), rng.uniform(ph_max + 0.2, ph_max + 2.0)])
            climate_match = 0.0 if rng.random() < 0.7 else 1.0
            soil_match = 0.0 if rng.random() < 0.7 else 1.0
            features.append([temp, ele, ph, climate_match, soil_match])
            labels.append(0)

    return np.array(features, dtype=float), np.array(labels, dtype=int)


def ensure_demo_model(df: pd.DataFrame) -> Tuple[StandardScaler, tf.keras.Model]:
    os.makedirs(ARTIFACT_DIR, exist_ok=True)
    scaler_path = os.path.join(ARTIFACT_DIR, "demo_scaler.pkl")
    model_path = os.path.join(ARTIFACT_DIR, "demo_model.keras")

    if os.path.exists(scaler_path) and os.path.exists(model_path):
        scaler = load_pickle(scaler_path)
        model = tf.keras.models.load_model(model_path)
        return scaler, model

    features, labels = create_training_data(df)
    scaler = StandardScaler()
    features_scaled = scaler.fit_transform(features)

    model = tf.keras.Sequential(
        [
            tf.keras.layers.Input(shape=(features_scaled.shape[1],)),
            tf.keras.layers.Dense(16, activation="relu"),
            tf.keras.layers.Dense(8, activation="relu"),
            tf.keras.layers.Dense(1, activation="sigmoid"),
        ]
    )
    model.compile(optimizer="adam", loss="binary_crossentropy", metrics=["accuracy"])
    model.fit(features_scaled, labels, epochs=5, batch_size=64, verbose=0)

    save_pickle(scaler_path, scaler)
    model.save(model_path)

    return scaler, model


def load_assets() -> ModelAssets:
    dataframe_path = os.path.join(MODEL_DIR, "trees.csv")
    dataframe = pd.read_csv(dataframe_path)
    scaler, model = ensure_demo_model(dataframe)
    return ModelAssets(dataframe=dataframe, scaler=scaler, model=model)


def create_feature_vector(user_input: Dict[str, float | str], tree_row: pd.Series) -> np.ndarray:
    temp_in_range = 1.0 if tree_row["min-temp"] <= user_input["temp"] <= tree_row["max-temp"] else 0.0
    temp_below_min = max(0.0, tree_row["min-temp"] - user_input["temp"])
    temp_above_max = max(0.0, user_input["temp"] - tree_row["max-temp"])
    temp_range_width = tree_row["max-temp"] - tree_row["min-temp"]

    ele_in_range = 1.0 if tree_row["min-ele"] <= user_input["ele"] <= tree_row["max-ele"] else 0.0
    ele_below_min = max(0.0, tree_row["min-ele"] - user_input["ele"])
    ele_above_max = max(0.0, user_input["ele"] - tree_row["max-ele"])
    ele_range_width = tree_row["max-ele"] - tree_row["min-ele"]

    ph_min, ph_max = parse_ph_range(str(tree_row["soil_ph"]))
    ph_in_range = 1.0 if ph_min <= user_input["ph"] <= ph_max else 0.0
    ph_below_min = max(0.0, ph_min - user_input["ph"])
    ph_above_max = max(0.0, user_input["ph"] - ph_max)
    ph_range_width = ph_max - ph_min

    climate_match = 0.0
    if user_input["climate"] in CLIMATE_CLASSES:
        climate_match = 1.0 if user_input["climate"] in ast.literal_eval(tree_row["climate"]) else 0.0

    soil_match = 0.0
    if user_input["soil"] in SOIL_CLASSES:
        soil_match = 1.0 if user_input["soil"] in ast.literal_eval(tree_row["soil_type"]) else 0.0

    return np.array(
        [
            user_input["temp"],
            temp_in_range,
            temp_below_min,
            temp_above_max,
            temp_range_width,
            user_input["ele"],
            ele_in_range,
            ele_below_min,
            ele_above_max,
            ele_range_width,
            user_input["ph"],
            ph_in_range,
            ph_below_min,
            ph_above_max,
            ph_range_width,
            climate_match,
            soil_match,
        ],
        dtype=float,
    )


def predict_trees(
    assets: ModelAssets,
    user_input: Dict[str, float | str],
    top_n: int = 10,
) -> List[Tuple[str, float]]:
    feature_vectors = []
    tree_names = []

    for _, row in assets.dataframe.iterrows():
        feature_vectors.append(create_feature_vector(user_input, row))
        tree_names.append(row["treename"])

    feature_vectors_np = np.array(feature_vectors)
    feature_vectors_scaled = assets.scaler.transform(feature_vectors_np)
    scores = assets.model.predict(feature_vectors_scaled, verbose=0)

    results = [(tree_names[i], float(scores[i][0])) for i in range(len(tree_names))]
    results.sort(key=lambda item: item[1], reverse=True)
    return results[:top_n]


app = Flask(__name__)
ASSETS = load_assets()


@app.route("/", methods=["GET", "POST"])
def index():
    default_data = {
        "temp": 26.0,
        "ele": 250.0,
        "ph": 6.5,
        "climate": "Temperate",
        "soil": "Loamy",
    }

    results: List[Tuple[str, float]] = []
    error: str | None = None

    if request.method == "POST":
        try:
            temp = float(request.form.get("temp", default_data["temp"]))
            ele = float(request.form.get("ele", default_data["ele"]))
            ph = float(request.form.get("ph", default_data["ph"]))
            climate = request.form.get("climate", default_data["climate"])
            soil = request.form.get("soil", default_data["soil"])

            user_input = {
                "temp": temp,
                "ele": ele,
                "ph": ph,
                "climate": climate,
                "soil": soil,
            }

            results = predict_trees(ASSETS, user_input)
            default_data = user_input
        except ValueError:
            error = "Please enter valid numeric values for temperature, elevation, and soil pH."

    return render_template(
        "index.html",
        data=default_data,
        results=results,
        climates=CLIMATE_CLASSES,
        soils=SOIL_CLASSES,
        error=error,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=False, port=5002)
