"""CSV-Rohdaten in SQLite laden und analytische KPI-Views erzeugen."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
DATABASE_PATH = PROJECT_ROOT / "database" / "production_kpi.sqlite"


CSV_TABLES = {
    "production_runs": RAW_DIR / "production_runs.csv",
    "sensor_timeseries": RAW_DIR / "sensor_timeseries.csv",
    "downtime_events": RAW_DIR / "downtime_events.csv",
    "alarm_events": RAW_DIR / "alarm_events.csv",
    "maintenance_events": RAW_DIR / "maintenance_events.csv",
    "quality_summary": RAW_DIR / "quality_summary.csv",
}


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

DROP VIEW IF EXISTS v_maintenance_recommendations;
DROP VIEW IF EXISTS v_alarm_summary;
DROP VIEW IF EXISTS v_downtime_summary;
DROP VIEW IF EXISTS v_sensor_windows;
DROP VIEW IF EXISTS v_run_kpis;

DROP TABLE IF EXISTS quality_summary;
DROP TABLE IF EXISTS maintenance_events;
DROP TABLE IF EXISTS alarm_events;
DROP TABLE IF EXISTS downtime_events;
DROP TABLE IF EXISTS sensor_timeseries;
DROP TABLE IF EXISTS production_runs;

CREATE TABLE production_runs (
    run_id TEXT PRIMARY KEY,
    anlage TEXT NOT NULL,
    produktvariante TEXT NOT NULL,
    schicht TEXT NOT NULL,
    startzeit TEXT NOT NULL,
    endzeit TEXT NOT NULL,
    geplante_laufzeit_min REAL NOT NULL,
    geplante_menge_kg REAL NOT NULL,
    produzierte_menge_kg REAL NOT NULL,
    soll_durchsatz_kg_h REAL NOT NULL,
    energie_kwh REAL NOT NULL,
    stillstand_min REAL NOT NULL
);

CREATE TABLE sensor_timeseries (
    sensor_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    zeitpunkt TEXT NOT NULL,
    anlage TEXT NOT NULL,
    produktvariante TEXT NOT NULL,
    schicht TEXT NOT NULL,
    durchsatz_kg_h REAL NOT NULL,
    temperatur_abweichung_c REAL NOT NULL,
    vibration_mm_s REAL NOT NULL,
    filterdruck_bar REAL NOT NULL,
    energie_kw REAL NOT NULL,
    restfeuchte_prozent REAL NOT NULL,
    FOREIGN KEY (run_id) REFERENCES production_runs(run_id)
);

CREATE TABLE downtime_events (
    downtime_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    anlage TEXT NOT NULL,
    startzeit TEXT NOT NULL,
    dauer_min REAL NOT NULL,
    ursache TEXT NOT NULL,
    prozessschritt TEXT NOT NULL,
    geplant INTEGER NOT NULL,
    FOREIGN KEY (run_id) REFERENCES production_runs(run_id)
);

CREATE TABLE alarm_events (
    alarm_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    anlage TEXT NOT NULL,
    zeitpunkt TEXT NOT NULL,
    alarm_typ TEXT NOT NULL,
    prozessschritt TEXT NOT NULL,
    schweregrad TEXT NOT NULL,
    beschreibung TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES production_runs(run_id)
);

CREATE TABLE maintenance_events (
    maintenance_id TEXT PRIMARY KEY,
    anlage TEXT NOT NULL,
    startzeit TEXT NOT NULL,
    dauer_min REAL NOT NULL,
    wartungstyp TEXT NOT NULL,
    geplant INTEGER NOT NULL,
    beschreibung TEXT NOT NULL
);

CREATE TABLE quality_summary (
    quality_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    gutmenge_kg REAL NOT NULL,
    ausschuss_kg REAL NOT NULL,
    nacharbeit_kg REAL NOT NULL,
    ausschuss_prozent REAL NOT NULL,
    nacharbeit_prozent REAL NOT NULL,
    freigabestatus TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES production_runs(run_id)
);

CREATE INDEX idx_sensor_run_time ON sensor_timeseries(run_id, zeitpunkt);
CREATE INDEX idx_sensor_plant_time ON sensor_timeseries(anlage, zeitpunkt);
CREATE INDEX idx_runs_plant_product ON production_runs(anlage, produktvariante);
CREATE INDEX idx_downtime_run ON downtime_events(run_id);
CREATE INDEX idx_alarm_run ON alarm_events(run_id);
"""


VIEW_SQL = """
CREATE VIEW v_run_kpis AS
SELECT
    r.run_id,
    r.anlage,
    r.produktvariante,
    r.schicht,
    date(r.startzeit) AS datum,
    r.startzeit,
    r.endzeit,
    r.geplante_laufzeit_min,
    r.stillstand_min,
    r.geplante_menge_kg,
    r.produzierte_menge_kg,
    q.gutmenge_kg,
    q.ausschuss_kg,
    q.nacharbeit_kg,
    q.ausschuss_prozent,
    q.nacharbeit_prozent,
    q.freigabestatus,
    r.soll_durchsatz_kg_h,
    ROUND(r.produzierte_menge_kg / NULLIF((r.geplante_laufzeit_min - r.stillstand_min) / 60.0, 0), 2) AS ist_durchsatz_kg_h,
    r.energie_kwh,
    ROUND(r.energie_kwh / NULLIF(r.produzierte_menge_kg / 1000.0, 0), 2) AS energie_kwh_pro_t,
    ROUND(MAX(0.0, MIN(1.0, (r.geplante_laufzeit_min - r.stillstand_min) / NULLIF(r.geplante_laufzeit_min, 0))), 4) AS verfuegbarkeit,
    ROUND(MAX(0.0, MIN(1.2, (r.produzierte_menge_kg / NULLIF(r.geplante_menge_kg, 0)))), 4) AS performance,
    ROUND(MAX(0.0, MIN(1.0, q.gutmenge_kg / NULLIF(r.produzierte_menge_kg, 0))), 4) AS qualitaetsrate,
    ROUND(
        MAX(0.0, MIN(1.0, (r.geplante_laufzeit_min - r.stillstand_min) / NULLIF(r.geplante_laufzeit_min, 0)))
        * MAX(0.0, MIN(1.2, (r.produzierte_menge_kg / NULLIF(r.geplante_menge_kg, 0))))
        * MAX(0.0, MIN(1.0, q.gutmenge_kg / NULLIF(r.produzierte_menge_kg, 0))),
        4
    ) AS oee_nahe_kennzahl,
    COUNT(DISTINCT a.alarm_id) AS alarm_anzahl,
    COUNT(DISTINCT CASE WHEN a.schweregrad = 'Kritisch' THEN a.alarm_id END) AS kritische_alarme,
    COUNT(DISTINCT d.downtime_id) AS stillstand_ereignisse
FROM production_runs r
JOIN quality_summary q ON r.run_id = q.run_id
LEFT JOIN alarm_events a ON r.run_id = a.run_id
LEFT JOIN downtime_events d ON r.run_id = d.run_id
GROUP BY
    r.run_id, r.anlage, r.produktvariante, r.schicht, r.startzeit, r.endzeit,
    r.geplante_laufzeit_min, r.stillstand_min, r.geplante_menge_kg,
    r.produzierte_menge_kg, q.gutmenge_kg, q.ausschuss_kg, q.nacharbeit_kg,
    q.ausschuss_prozent, q.nacharbeit_prozent, q.freigabestatus,
    r.soll_durchsatz_kg_h, r.energie_kwh;

CREATE VIEW v_sensor_windows AS
SELECT
    s.anlage,
    s.produktvariante,
    s.schicht,
    s.run_id,
    date(s.zeitpunkt) AS datum,
    strftime('%Y-%m-%d %H:00:00', s.zeitpunkt) AS zeitfenster_start,
    COUNT(*) AS messpunkte,
    AVG(s.durchsatz_kg_h) AS durchsatz_mittel_kg_h,
    AVG(s.temperatur_abweichung_c) AS temp_abweichung_mittel_c,
    AVG(ABS(s.temperatur_abweichung_c)) AS temp_abweichung_abs_c,
    AVG(s.vibration_mm_s) AS vibration_mittel_mm_s,
    AVG(s.filterdruck_bar) AS filterdruck_mittel_bar,
    AVG(s.energie_kw) AS energie_mittel_kw,
    AVG(s.restfeuchte_prozent) AS restfeuchte_mittel_prozent,
    MAX(s.vibration_mm_s) AS vibration_max_mm_s,
    MAX(s.filterdruck_bar) AS filterdruck_max_bar,
    COUNT(DISTINCT a.alarm_id) AS alarm_anzahl
FROM sensor_timeseries s
LEFT JOIN alarm_events a
    ON s.run_id = a.run_id
    AND strftime('%Y-%m-%d %H:00:00', s.zeitpunkt) = strftime('%Y-%m-%d %H:00:00', a.zeitpunkt)
GROUP BY
    s.anlage, s.produktvariante, s.schicht, s.run_id, date(s.zeitpunkt),
    strftime('%Y-%m-%d %H:00:00', s.zeitpunkt);

CREATE VIEW v_downtime_summary AS
SELECT
    r.anlage,
    r.produktvariante,
    d.prozessschritt,
    d.ursache,
    COUNT(*) AS ereignisse,
    SUM(d.dauer_min) AS stillstand_min,
    AVG(d.dauer_min) AS mittlere_dauer_min
FROM downtime_events d
JOIN production_runs r ON d.run_id = r.run_id
GROUP BY r.anlage, r.produktvariante, d.prozessschritt, d.ursache;

CREATE VIEW v_alarm_summary AS
SELECT
    r.anlage,
    r.produktvariante,
    a.prozessschritt,
    a.alarm_typ,
    a.schweregrad,
    COUNT(*) AS alarm_anzahl
FROM alarm_events a
JOIN production_runs r ON a.run_id = r.run_id
GROUP BY r.anlage, r.produktvariante, a.prozessschritt, a.alarm_typ, a.schweregrad;

CREATE VIEW v_maintenance_recommendations AS
SELECT
    k.anlage,
    COUNT(DISTINCT k.run_id) AS laeufe,
    ROUND(AVG(k.oee_nahe_kennzahl), 4) AS oee_mittel,
    ROUND(AVG(k.energie_kwh_pro_t), 1) AS energie_kwh_pro_t_mittel,
    ROUND(AVG(k.ausschuss_prozent), 2) AS ausschuss_mittel_prozent,
    ROUND(AVG(w.vibration_mittel_mm_s), 3) AS vibration_mittel_mm_s,
    ROUND(AVG(w.filterdruck_mittel_bar), 3) AS filterdruck_mittel_bar,
    SUM(k.stillstand_min) AS stillstand_min,
    SUM(k.alarm_anzahl) AS alarm_anzahl,
    MAX(m.startzeit) AS letzte_wartung,
    CASE
        WHEN AVG(w.vibration_mittel_mm_s) > 3.0 AND SUM(k.alarm_anzahl) > 20 THEN 'Ruehrer/Vibration pruefen'
        WHEN AVG(w.filterdruck_mittel_bar) > 2.35 THEN 'Filtration und Filterzustand pruefen'
        WHEN AVG(k.energie_kwh_pro_t) > 900 THEN 'Energiebedarf und Trocknung pruefen'
        WHEN SUM(k.stillstand_min) > 500 THEN 'Stillstandsursachen priorisieren'
        ELSE 'weiter beobachten'
    END AS empfehlung
FROM v_run_kpis k
LEFT JOIN v_sensor_windows w ON k.run_id = w.run_id
LEFT JOIN maintenance_events m ON k.anlage = m.anlage
GROUP BY k.anlage;
"""


def read_csvs() -> dict[str, pd.DataFrame]:
    missing = [str(path) for path in CSV_TABLES.values() if not path.exists()]
    if missing:
        raise SystemExit("Rohdaten fehlen. Bitte zuerst den Generator ausfuehren:\n" + "\n".join(missing))
    return {table: pd.read_csv(path) for table, path in CSV_TABLES.items()}


def load_tables(connection: sqlite3.Connection, frames: dict[str, pd.DataFrame]) -> None:
    for table in [
        "production_runs",
        "sensor_timeseries",
        "downtime_events",
        "alarm_events",
        "maintenance_events",
        "quality_summary",
    ]:
        frames[table].to_sql(table, connection, if_exists="append", index=False)


def export_processed_views(connection: sqlite3.Connection) -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for view_name in [
        "v_run_kpis",
        "v_sensor_windows",
        "v_downtime_summary",
        "v_alarm_summary",
        "v_maintenance_recommendations",
    ]:
        frame = pd.read_sql_query(f"SELECT * FROM {view_name}", connection)
        frame.to_csv(PROCESSED_DIR / f"{view_name}.csv", index=False, encoding="utf-8")


def main() -> None:
    frames = read_csvs()
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute("PRAGMA foreign_keys = ON;")
        connection.executescript(SCHEMA_SQL)
        load_tables(connection, frames)
        connection.executescript(VIEW_SQL)
        export_processed_views(connection)
    print(f"SQLite-Datenbank geschrieben nach: {DATABASE_PATH}")
    print(f"Analytische Views als CSV geschrieben nach: {PROCESSED_DIR}")


if __name__ == "__main__":
    main()
