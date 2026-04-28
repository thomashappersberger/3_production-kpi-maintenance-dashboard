# Datenmodell

Dieses Projekt nutzt synthetische Daten fuer ein Produktions-KPI- und Anomalie-Dashboard. Die Daten sind so aufgebaut, dass sie typische Quellen aus Produktion, Operational Technology, Qualitaet und Wartung nachbilden.

## Rohdaten

- `production_runs`: Produktionslaeufe mit Anlage, Produktvariante, Schicht, Start-/Endzeit, geplanter Menge, produzierter Menge, Energie und Stillstand.
- `sensor_timeseries`: 15-Minuten-Zeitreihen fuer Durchsatz, Temperaturabweichung, Vibration, Filterdruck, Energieaufnahme und Restfeuchte.
- `downtime_events`: ungeplante Stillstaende mit Ursache, Dauer und Prozessschritt.
- `alarm_events`: Warnungen und kritische Alarme aus dem simulierten Anlagenmonitoring.
- `maintenance_events`: geplante und ungeplante Wartungsereignisse.
- `quality_summary`: aggregierte Gutmenge, Ausschuss, Nacharbeit und Freigabestatus je Produktionslauf.

## Zentrale Beziehungen

```text
production_runs 1---n sensor_timeseries
production_runs 1---n downtime_events
production_runs 1---n alarm_events
production_runs 1---1 quality_summary
maintenance_events beziehen sich auf Anlagen und Zeitpunkte
```

## Analytische Views

- `v_run_kpis`: OEE-nahe Kennzahlen je Produktionslauf.
- `v_sensor_windows`: stuendlich aggregierte Sensorfenster fuer Trend- und ML-Analysen.
- `v_downtime_summary`: Stillstandsminuten nach Anlage, Produkt, Ursache und Prozessschritt.
- `v_alarm_summary`: Alarmhaeufigkeiten nach Anlage, Produkt, Prozessschritt und Schweregrad.
- `v_maintenance_recommendations`: einfache priorisierte Hinweise auf Basis von OEE, Energie, Ausschuss, Vibration, Filterdruck, Stillstand und Alarmen.

Nach der Anomalieerkennung wird zusaetzlich die Tabelle `anomaly_scores` geschrieben.

## KPI-Logik

Die OEE-nahe Kennzahl ist eine vereinfachte Portfolio-Kennzahl:

```text
Verfuegbarkeit = (geplante Laufzeit - Stillstand) / geplante Laufzeit
Performance = produzierte Menge / geplante Menge
Qualitaetsrate = Gutmenge / produzierte Menge
OEE-nahe Kennzahl = Verfuegbarkeit * Performance * Qualitaetsrate
```

Sie ist bewusst plausibel, aber nicht als normierte OEE-Implementierung fuer reale Betriebsdaten zu verstehen.
