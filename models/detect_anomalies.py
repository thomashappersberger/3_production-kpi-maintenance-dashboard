"""Anomalieerkennung auf aggregierten Sensorfenstern trainieren."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = PROJECT_ROOT / "database" / "production_kpi.sqlite"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
MODEL_PATH = PROJECT_ROOT / "models" / "anomaly_model.joblib"
METRICS_PATH = PROJECT_ROOT / "models" / "anomaly_metrics.json"
SCORES_PATH = PROCESSED_DIR / "anomaly_scores.csv"


FEATURES = [
    "durchsatz_mittel_kg_h",
    "temp_abweichung_abs_c",
    "vibration_mittel_mm_s",
    "filterdruck_mittel_bar",
    "energie_mittel_kw",
    "restfeuchte_mittel_prozent",
    "vibration_max_mm_s",
    "filterdruck_max_bar",
    "alarm_anzahl",
]


def load_windows() -> pd.DataFrame:
    if not DATABASE_PATH.exists():
        raise SystemExit("SQLite-Datenbank fehlt. Bitte zuerst etl/build_database.py ausfuehren.")
    with sqlite3.connect(DATABASE_PATH) as connection:
        frame = pd.read_sql_query("SELECT * FROM v_sensor_windows ORDER BY zeitfenster_start", connection)
    if frame.empty:
        raise SystemExit("Keine Sensorfenster gefunden.")
    return frame


def driver_label(row: pd.Series, medians: pd.Series) -> str:
    candidates = {
        "Vibration": row["vibration_mittel_mm_s"] / max(medians["vibration_mittel_mm_s"], 0.01),
        "Filterdruck": row["filterdruck_mittel_bar"] / max(medians["filterdruck_mittel_bar"], 0.01),
        "Energie": row["energie_mittel_kw"] / max(medians["energie_mittel_kw"], 0.01),
        "Temperaturabweichung": row["temp_abweichung_abs_c"] / max(medians["temp_abweichung_abs_c"], 0.01),
        "Restfeuchte": row["restfeuchte_mittel_prozent"] / max(medians["restfeuchte_mittel_prozent"], 0.01),
        "Alarmdichte": 1.0 + row["alarm_anzahl"],
    }
    return max(candidates, key=candidates.get)


def write_scores_to_database(scores: pd.DataFrame) -> None:
    with sqlite3.connect(DATABASE_PATH) as connection:
        scores.to_sql("anomaly_scores", connection, if_exists="replace", index=False)
        connection.executescript(
            """
            DROP VIEW IF EXISTS v_anomaly_overview;
            CREATE VIEW v_anomaly_overview AS
            SELECT
                anlage,
                produktvariante,
                schicht,
                datum,
                zeitfenster_start,
                anomaly_score,
                anomaly_label,
                haupttreiber,
                durchsatz_mittel_kg_h,
                vibration_mittel_mm_s,
                filterdruck_mittel_bar,
                energie_mittel_kw,
                alarm_anzahl
            FROM anomaly_scores;
            """
        )


def main() -> None:
    windows = load_windows()
    model_frame = windows.copy()
    model_frame[FEATURES] = model_frame[FEATURES].fillna(model_frame[FEATURES].median(numeric_only=True))

    pipeline = Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            ("model", IsolationForest(n_estimators=250, contamination=0.08, random_state=42)),
        ]
    )
    pipeline.fit(model_frame[FEATURES])

    decision = pipeline.decision_function(model_frame[FEATURES])
    prediction = pipeline.predict(model_frame[FEATURES])
    medians = model_frame[FEATURES].median(numeric_only=True)

    scores = windows.copy()
    scores["anomaly_score"] = (-decision).round(5)
    scores["anomaly_label"] = ["auffaellig" if value == -1 else "normal" for value in prediction]
    scores["haupttreiber"] = model_frame.apply(lambda row: driver_label(row, medians), axis=1)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    scores.to_csv(SCORES_PATH, index=False, encoding="utf-8")
    joblib.dump(pipeline, MODEL_PATH)
    write_scores_to_database(scores)

    metrics = {
        "sensorfenster": int(len(scores)),
        "anomalien": int((scores["anomaly_label"] == "auffaellig").sum()),
        "anomalie_anteil": round(float((scores["anomaly_label"] == "auffaellig").mean()), 4),
        "features": FEATURES,
    }
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"Anomalie-Scores geschrieben nach: {SCORES_PATH}")
    print(f"Modellartefakt geschrieben nach: {MODEL_PATH}")
    print(f"Metriken geschrieben nach: {METRICS_PATH}")


if __name__ == "__main__":
    main()
