"""Synthetische Produktions-, Sensor- und Wartungsdaten erzeugen."""

from __future__ import annotations

import argparse
import csv
import random
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "raw"


@dataclass(frozen=True)
class ProductProfile:
    produktvariante: str
    soll_durchsatz_kg_h: float
    energie_basis_kw: float
    temperatur_soll_c: float
    filterdruck_basis_bar: float
    ausschuss_basis_prozent: float


PRODUCTS = [
    ProductProfile("PY-74_Gelb", 145.0, 92.0, 82.0, 1.75, 1.4),
    ProductProfile("PB-15_Blau", 132.0, 104.0, 88.0, 1.95, 1.8),
    ProductProfile("PR-254_Rot", 118.0, 112.0, 91.0, 2.10, 2.2),
    ProductProfile("PG-7_Gruen", 136.0, 99.0, 86.0, 1.85, 1.6),
]
PLANTS = ["ANL-01", "ANL-02", "ANL-03"]
SHIFTS = ["Frueh", "Spaet", "Nacht"]
PROCESS_STEPS = ["Ansatz", "Reaktion/Mahlung", "Filtration", "Trocknung", "Abfuellung"]
DOWNTIME_REASONS = [
    ("Filterwechsel", "Filtration"),
    ("Ruehrer-Vibration", "Reaktion/Mahlung"),
    ("Dampfversorgung instabil", "Trocknung"),
    ("Sensorcheck", "Ansatz"),
    ("Abfuellstoerung", "Abfuellung"),
]
ALARMS = [
    ("Filterdruck Warnung", "Filtration"),
    ("Vibration Warnung", "Reaktion/Mahlung"),
    ("Temperaturabweichung", "Trocknung"),
    ("Durchsatz niedrig", "Abfuellung"),
    ("Energieaufnahme hoch", "Reaktion/Mahlung"),
]


def clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def shift_for_time(timestamp: datetime) -> str:
    if 6 <= timestamp.hour < 14:
        return "Frueh"
    if 14 <= timestamp.hour < 22:
        return "Spaet"
    return "Nacht"


def choose_product(rng: random.Random) -> ProductProfile:
    return rng.choices(PRODUCTS, weights=[0.31, 0.27, 0.22, 0.20], k=1)[0]


def plant_factor(plant: str) -> dict[str, float]:
    return {
        "ANL-01": {"speed": 1.02, "vibration": 0.86, "energy": 0.98},
        "ANL-02": {"speed": 0.96, "vibration": 1.18, "energy": 1.05},
        "ANL-03": {"speed": 1.00, "vibration": 0.98, "energy": 1.01},
    }[plant]


def generate(n_days: int, seed: int, output_dir: Path) -> None:
    rng = random.Random(seed)
    start = datetime(2025, 1, 6, 6, 0)
    end = start + timedelta(days=n_days)

    production_runs: list[dict[str, object]] = []
    sensor_rows: list[dict[str, object]] = []
    downtime_rows: list[dict[str, object]] = []
    alarm_rows: list[dict[str, object]] = []
    maintenance_rows: list[dict[str, object]] = []
    quality_rows: list[dict[str, object]] = []

    last_maintenance = {plant: start - timedelta(days=rng.randint(5, 18)) for plant in PLANTS}
    run_counter = 1
    sensor_counter = 1
    downtime_counter = 1
    alarm_counter = 1
    maintenance_counter = 1

    for plant in PLANTS:
        current = start
        degradation = rng.uniform(0.05, 0.22)
        while current < end:
            product = choose_product(rng)
            duration_h = rng.choice([6.0, 7.0, 8.0, 9.0, 10.0]) + rng.uniform(-0.4, 0.4)
            planned_minutes = int(duration_h * 60)
            run_start = current
            run_end = min(current + timedelta(minutes=planned_minutes), end)
            if run_end <= run_start:
                break

            shift = shift_for_time(run_start)
            pf = plant_factor(plant)
            age_days = max(0.0, (run_start - last_maintenance[plant]).total_seconds() / 86400)
            degradation = clamp(degradation + rng.uniform(0.005, 0.025), 0.0, 1.45)

            planned_rate = product.soll_durchsatz_kg_h * pf["speed"]
            produced_kg = 0.0
            energy_kwh = 0.0
            vibration_sum = 0.0
            pressure_sum = 0.0
            temp_dev_abs_sum = 0.0
            sensor_count = 0
            run_downtime_min = 0.0
            run_alarm_count = 0
            anomaly_burst = (plant == "ANL-02" and rng.random() < 0.18) or rng.random() < 0.07
            burst_start = run_start + timedelta(minutes=rng.randint(80, max(90, planned_minutes - 70)))
            burst_end = burst_start + timedelta(minutes=rng.randint(35, 95))

            timestamp = run_start
            while timestamp < run_end:
                in_burst = anomaly_burst and burst_start <= timestamp <= burst_end
                operating = rng.random() > 0.015

                speed_loss = degradation * 0.055 + (0.16 if in_burst else 0.0)
                throughput = planned_rate * (1 - speed_loss) + rng.gauss(0, planned_rate * 0.035)
                if not operating:
                    throughput *= rng.uniform(0.05, 0.22)
                throughput = clamp(throughput, 0.0, planned_rate * 1.12)

                vibration = 2.1 * pf["vibration"] + degradation * 0.75 + rng.gauss(0, 0.16)
                filter_pressure = product.filterdruck_basis_bar + degradation * 0.35 + rng.gauss(0, 0.11)
                temp_dev = rng.gauss(0.0, 0.55) + degradation * 0.18
                moisture = clamp(0.82 + degradation * 0.28 + rng.gauss(0, 0.08), 0.35, 2.4)
                energy_kw = product.energie_basis_kw * pf["energy"] + throughput * 0.20 + degradation * 7.5 + rng.gauss(0, 3.5)

                if in_burst:
                    vibration += rng.uniform(0.7, 1.6)
                    filter_pressure += rng.uniform(0.25, 0.75)
                    temp_dev += rng.choice([-1, 1]) * rng.uniform(1.0, 2.4)
                    energy_kw += rng.uniform(8.0, 18.0)
                    moisture += rng.uniform(0.12, 0.35)

                if vibration > 3.25 or filter_pressure > 2.75 or abs(temp_dev) > 1.85 or energy_kw > product.energie_basis_kw * 1.65:
                    if rng.random() < 0.42:
                        alarm_type, step = rng.choice(ALARMS)
                        severity = rng.choices(["Info", "Warnung", "Kritisch"], weights=[0.18, 0.62, 0.20], k=1)[0]
                        alarm_rows.append(
                            {
                                "alarm_id": f"AL-{alarm_counter:06d}",
                                "run_id": f"RUN-{run_counter:05d}",
                                "anlage": plant,
                                "zeitpunkt": timestamp.isoformat(timespec="minutes"),
                                "alarm_typ": alarm_type,
                                "prozessschritt": step,
                                "schweregrad": severity,
                                "beschreibung": f"{alarm_type} auf {plant}",
                            }
                        )
                        alarm_counter += 1
                        run_alarm_count += 1

                produced_kg += throughput / 4.0
                energy_kwh += energy_kw / 4.0
                vibration_sum += vibration
                pressure_sum += filter_pressure
                temp_dev_abs_sum += abs(temp_dev)
                sensor_count += 1

                sensor_rows.append(
                    {
                        "sensor_id": f"SENS-{sensor_counter:08d}",
                        "run_id": f"RUN-{run_counter:05d}",
                        "zeitpunkt": timestamp.isoformat(timespec="minutes"),
                        "anlage": plant,
                        "produktvariante": product.produktvariante,
                        "schicht": shift_for_time(timestamp),
                        "durchsatz_kg_h": round(throughput, 2),
                        "temperatur_abweichung_c": round(temp_dev, 2),
                        "vibration_mm_s": round(vibration, 3),
                        "filterdruck_bar": round(filter_pressure, 3),
                        "energie_kw": round(energy_kw, 2),
                        "restfeuchte_prozent": round(moisture, 3),
                    }
                )
                sensor_counter += 1
                timestamp += timedelta(minutes=15)

            if anomaly_burst or rng.random() < 0.15:
                reason, step = rng.choice(DOWNTIME_REASONS)
                downtime_min = round(rng.uniform(12, 80) * (1.35 if anomaly_burst else 1.0), 1)
                run_downtime_min += downtime_min
                downtime_rows.append(
                    {
                        "downtime_id": f"DT-{downtime_counter:05d}",
                        "run_id": f"RUN-{run_counter:05d}",
                        "anlage": plant,
                        "startzeit": (run_start + timedelta(minutes=rng.randint(30, max(31, planned_minutes - 20)))).isoformat(timespec="minutes"),
                        "dauer_min": downtime_min,
                        "ursache": reason,
                        "prozessschritt": step,
                        "geplant": 0,
                    }
                )
                downtime_counter += 1

            if age_days > 18 and (degradation > 1.0 or rng.random() < 0.28):
                maintenance_type = rng.choice(["Inspektion", "Filterwechsel", "Lager-/Ruehrercheck"])
                maintenance_rows.append(
                    {
                        "maintenance_id": f"MAINT-{maintenance_counter:05d}",
                        "anlage": plant,
                        "startzeit": run_end.isoformat(timespec="minutes"),
                        "dauer_min": rng.choice([90, 120, 180, 240]),
                        "wartungstyp": maintenance_type,
                        "geplant": int(rng.random() < 0.65),
                        "beschreibung": f"{maintenance_type} nach auffaelligen Anlagenindikatoren",
                    }
                )
                maintenance_counter += 1
                last_maintenance[plant] = run_end
                degradation *= rng.uniform(0.18, 0.42)

            runtime_h = max(0.25, (run_end - run_start).total_seconds() / 3600)
            avg_vibration = vibration_sum / max(sensor_count, 1)
            avg_pressure = pressure_sum / max(sensor_count, 1)
            avg_temp_abs = temp_dev_abs_sum / max(sensor_count, 1)
            scrap_rate = clamp(
                product.ausschuss_basis_prozent
                + degradation * 1.15
                + max(0, avg_vibration - 2.8) * 0.85
                + max(0, avg_pressure - 2.25) * 0.75
                + rng.gauss(0, 0.22),
                0.4,
                8.5,
            )
            rework_rate = clamp(scrap_rate * rng.uniform(0.35, 0.72) + avg_temp_abs * 0.18, 0.2, 5.5)
            good_kg = produced_kg * (1 - scrap_rate / 100)

            production_runs.append(
                {
                    "run_id": f"RUN-{run_counter:05d}",
                    "anlage": plant,
                    "produktvariante": product.produktvariante,
                    "schicht": shift,
                    "startzeit": run_start.isoformat(timespec="minutes"),
                    "endzeit": run_end.isoformat(timespec="minutes"),
                    "geplante_laufzeit_min": round(runtime_h * 60, 1),
                    "geplante_menge_kg": round(planned_rate * runtime_h, 1),
                    "produzierte_menge_kg": round(produced_kg, 1),
                    "soll_durchsatz_kg_h": round(planned_rate, 1),
                    "energie_kwh": round(energy_kwh, 1),
                    "stillstand_min": round(run_downtime_min, 1),
                }
            )
            quality_rows.append(
                {
                    "quality_id": f"QSUM-{run_counter:05d}",
                    "run_id": f"RUN-{run_counter:05d}",
                    "gutmenge_kg": round(good_kg, 1),
                    "ausschuss_kg": round(produced_kg * scrap_rate / 100, 1),
                    "nacharbeit_kg": round(produced_kg * rework_rate / 100, 1),
                    "ausschuss_prozent": round(scrap_rate, 2),
                    "nacharbeit_prozent": round(rework_rate, 2),
                    "freigabestatus": "auffaellig" if scrap_rate > 4.2 or run_alarm_count > 5 else "freigegeben",
                }
            )

            current = run_end + timedelta(minutes=rng.randint(10, 45))
            run_counter += 1

    write_csv(
        output_dir / "production_runs.csv",
        production_runs,
        [
            "run_id",
            "anlage",
            "produktvariante",
            "schicht",
            "startzeit",
            "endzeit",
            "geplante_laufzeit_min",
            "geplante_menge_kg",
            "produzierte_menge_kg",
            "soll_durchsatz_kg_h",
            "energie_kwh",
            "stillstand_min",
        ],
    )
    write_csv(
        output_dir / "sensor_timeseries.csv",
        sensor_rows,
        [
            "sensor_id",
            "run_id",
            "zeitpunkt",
            "anlage",
            "produktvariante",
            "schicht",
            "durchsatz_kg_h",
            "temperatur_abweichung_c",
            "vibration_mm_s",
            "filterdruck_bar",
            "energie_kw",
            "restfeuchte_prozent",
        ],
    )
    write_csv(
        output_dir / "downtime_events.csv",
        downtime_rows,
        ["downtime_id", "run_id", "anlage", "startzeit", "dauer_min", "ursache", "prozessschritt", "geplant"],
    )
    write_csv(
        output_dir / "alarm_events.csv",
        alarm_rows,
        ["alarm_id", "run_id", "anlage", "zeitpunkt", "alarm_typ", "prozessschritt", "schweregrad", "beschreibung"],
    )
    write_csv(
        output_dir / "maintenance_events.csv",
        maintenance_rows,
        ["maintenance_id", "anlage", "startzeit", "dauer_min", "wartungstyp", "geplant", "beschreibung"],
    )
    write_csv(
        output_dir / "quality_summary.csv",
        quality_rows,
        ["quality_id", "run_id", "gutmenge_kg", "ausschuss_kg", "nacharbeit_kg", "ausschuss_prozent", "nacharbeit_prozent", "freigabestatus"],
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Synthetische Produktionszeitreihen erzeugen.")
    parser.add_argument("--n-days", type=int, default=45, help="Anzahl simulierter Kalendertage.")
    parser.add_argument("--seed", type=int, default=42, help="Seed fuer reproduzierbare Daten.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="Zielordner fuer CSV-Dateien.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.n_days < 7:
        raise SystemExit("--n-days muss mindestens 7 sein.")
    output_dir = args.output_dir if args.output_dir.is_absolute() else PROJECT_ROOT / args.output_dir
    generate(args.n_days, args.seed, output_dir)
    print(f"Synthetische Rohdaten geschrieben nach: {output_dir}")


if __name__ == "__main__":
    main()
