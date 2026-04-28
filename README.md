# Production KPI & Anomaly Analytics Dashboard

Dieses Portfolio-Projekt zeigt ein Analytics-Dashboard fuer Operational Technology und Data Science in einem synthetischen Pigment-/Farbenproduktionsumfeld. Im Mittelpunkt stehen nicht einzelne Chargenfreigaben oder Lot-Rueckverfolgung, sondern die Frage, wie sich Produktionslinien ueber Zeit verhalten: Welche Anlagen laufen stabil, wo entstehen Stillstaende, welche Sensortrends werden auffaellig und welche Prozessfenster liefern Hinweise fuer Wartung oder Prozessoptimierung?

Das Projekt baut fachlich auf den beiden vorherigen Portfolio-Projekten auf:

- Projekt 1: `pigment-batch-quality-predictor` zeigt Chargenqualitaet, Ausbeuteprognose und ML auf Batch-Ebene.
- Projekt 2: `mes-lot-traceability-root-cause-explorer` zeigt MES-nahe Rueckverfolgbarkeit, SQL-Datenmodellierung und Root-Cause-Drill-downs.
- Projekt 3 ergaenzt diese Reihe um Zeitreihen, Anlagen-KPIs, OEE-nahe Kennzahlen und einfache Anomalieerkennung.

Die Daten sind vollstaendig synthetisch und enthalten keine Unternehmensdaten.

## Zielbild

Die Anwendung soll wie ein internes Data-Science-/OT-Analysewerkzeug wirken. Sie richtet sich an Personen, die Produktionsdaten auswerten, Dashboards entwickeln, Prozessverbesserungen vorbereiten und datenbasierte Werkzeuge fuer Produktion und Management betreuen.

Typische Fragen:

1. Welche Anlage zeigt ueber mehrere Schichten die stabilste Leistung?
2. Wo entstehen Stillstandsminuten und wie stark beeinflussen sie OEE-nahe Kennzahlen?
3. Welche Produktvariante ist mit hoeherem Energiebedarf oder Ausschuss verbunden?
4. Welche Sensortrends deuten auf instabile Prozessbedingungen hin?
5. Welche Anomalien treten vor Stoerungen oder Wartungsereignissen auf?
6. Welche Wartungs- oder Prozesshinweise lassen sich aus den Daten ableiten?

## Fachlicher Kontext

Der angenommene Prozess ist ein vereinfachter Produktionsabschnitt fuer Pigmente oder Farbmaterialien am Standort Ludwigshafen. Betrachtet werden mehrere Anlagen aus den vorherigen Projekten:

- `ANL-01`
- `ANL-02`
- `ANL-03`

Die Produktvarianten bleiben ebenfalls konsistent:

- `PY-74_Gelb`
- `PB-15_Blau`
- `PR-254_Rot`
- `PG-7_Gruen`

Als Prozessschritte werden Begriffe aus Projekt 1 und 2 weiterverwendet:

- Ansatz
- Reaktion/Mahlung
- Filtration
- Trocknung
- Abfuellung

Damit entsteht eine glaubwuerdige Verbindung zwischen Batchdaten, MES-Traceability und zeitbasierter Anlagenanalyse, ohne die vorherigen Projekte fachlich zu wiederholen.

## Geplante Datenquellen

Die synthetischen Rohdaten sollen mehrere heterogene Quellen simulieren:

- `production_runs.csv`: Produktionslaeufe mit Anlage, Produktvariante, Schicht, Start-/Endzeit, geplanter und produzierter Menge
- `sensor_timeseries.csv`: zeitaufgeloeste Messwerte wie Durchsatz, Temperaturabweichung, Vibration, Filterdruck, Energieaufnahme und Feuchteproxy
- `downtime_events.csv`: Stillstaende mit Ursache, Dauer, Anlage, Schicht und Prozessschritt
- `alarm_events.csv`: Warnungen und Alarme aus Prozessleitsystem oder Anlagenmonitoring
- `maintenance_events.csv`: geplante und ungeplante Wartungsereignisse
- `quality_summary.csv`: aggregierte Ausschuss-, Nacharbeits- und Freigabekennzahlen je Lauf

Die Daten werden in einer SQLite-Datenbank zusammengefuehrt. Zusaetzlich entstehen analytische Views fuer KPI-Berechnung, Anomalieauswertung und Wartungshinweise.

## Geplante Kennzahlen

Das Dashboard soll OEE-nahe und produktionstechnische Kennzahlen berechnen:

- Durchsatz in kg/h
- produzierte Menge je Anlage, Schicht und Produktvariante
- Verfuegbarkeit aus geplanter Laufzeit und Stillstand
- Performance als Ist-Durchsatz gegen Soll-Durchsatz
- Qualitaetsrate aus Gutmenge, Ausschuss und Nacharbeit
- OEE-nahe Gesamtsicht aus Verfuegbarkeit, Performance und Qualitaet
- Energieverbrauch pro Tonne
- Stillstandsminuten und Stillstandsanteil
- Alarmrate und kritische Alarmhaeufigkeit
- Anteil auffaelliger Sensorfenster

Die Kennzahlen sind bewusst als plausible Portfolio-Demonstration gedacht, nicht als normierte OEE-Implementierung fuer einen realen Betrieb.

## Geplante ML-/Analytics-Komponente

Die Machine-Learning-Komponente soll schlank und im Interview gut erklaerbar bleiben. Vorgesehen ist eine Anomalieerkennung auf Zeitfenstern, zum Beispiel mit `IsolationForest` aus scikit-learn.

Moegliche Features je Zeitfenster:

- mittlerer Durchsatz
- Durchsatz-Schwankung
- Temperaturabweichung
- Vibrationsniveau
- Filterdruck
- Energieaufnahme
- Feuchteproxy nach Trocknung
- Alarmanzahl im Zeitfenster
- Minuten seit letzter Wartung

Ergebnis:

- Anomalie-Score je Zeitfenster
- Markierung auffaelliger Perioden
- Aggregation nach Anlage, Schicht und Produktvariante
- einfache Wartungshinweise, zum Beispiel "Vibration und Energiebedarf steigen seit mehreren Schichten auf ANL-02"

Wichtig: Das Modell soll keine echte Ausfallvorhersage behaupten. Es liefert Hinweise fuer Untersuchung und Priorisierung.

## Dash-App

Die App soll eher analytisch als rein operativ wirken. Vorgesehene Ansichten:

- KPI-Uebersicht mit Zeitraum-, Anlagen-, Schicht- und Produktfiltern
- Zeitreihentrends fuer Durchsatz, Energie, Vibration und Filterdruck
- OEE-nahe Kennzahlen nach Anlage und Produktvariante
- Stillstands- und Alarmanalyse nach Ursache und Prozessschritt
- Anomalieansicht mit markierten Sensorfenstern und Score-Verlauf
- Wartungshinweise mit priorisierten Anlagen und erklaerenden Treibern

Die UI-Sprache ist Deutsch. Code-Bezeichner koennen englisch sein, wenn es technisch lesbarer ist.

## Technischer Stack

- Python
- pandas
- SQLite
- SQL
- scikit-learn
- Dash
- Plotly

Docker ist fuer die erste Version nicht vorgesehen. Eine lokale Demo reicht.

## Geplante Projektstruktur

```text
production-kpi-maintenance-dashboard/
|-- README.md
|-- requirements.txt
|-- data/
|   |-- raw/
|   `-- processed/
|-- database/
|-- data_generation/
|   `-- generate_synthetic_data.py
|-- etl/
|   `-- build_database.py
|-- models/
|   `-- detect_anomalies.py
|-- app/
|   `-- app.py
|-- docs/
|   |-- datenmodell.md
|   `-- kurzpraesentation.md
`-- screenshots/
```

## Bezug zur Zielrolle

Das Projekt adressiert zentrale Anforderungen einer Data-Scientist-Rolle im industriellen Produktionsumfeld:

- Verknuepfung heterogener Datenquellen aus Produktion, Sensorik, Qualitaet, Wartung und Alarmmanagement
- Analyse und Modellierung operativer Daten zur Prozessoptimierung
- Entwicklung mathematischer und statistischer Modelle zur Abbildung von Anlagenverhalten
- automatisierte Bereitstellung von Informationen in Dashboards
- Python, SQL, Datenmodellierung und Softwareentwicklung in einem nachvollziehbaren Projekt
- Beratungssituation: Aus technischen Daten werden belastbare Hinweise fuer Produktion, Operational Technology und Management

Die zentrale Interview-Story: Ich kann nicht nur einzelne Batches oder Lot-Beziehungen analysieren, sondern auch kontinuierliche Produktionsdaten in ein nutzbares Analytics-Werkzeug uebersetzen, das Stabilitaet, Effizienz und Wartungsbedarf sichtbar macht.

## Abgrenzung zu Projekt 1 und 2

Projekt 1 beantwortet: "Welche Chargen haben ein Qualitaets- oder Ausbeuterisiko?"

Projekt 2 beantwortet: "Welche Lots, Prozessschritte und Abweichungen haengen mit auffaelligen Chargen zusammen?"

Projekt 3 beantwortet: "Wie entwickeln sich Anlagenleistung, Stillstand, Energiebedarf und Sensorstabilitaet ueber Zeit, und welche Muster sollten untersucht werden?"

Damit entsteht eine konsistente Portfolio-Reihe:

1. Chargenprognose
2. MES-Traceability
3. Produktionszeitreihen und Anomalieanalyse

## Erste Umsetzungsschritte

1. Synthetischen Datengenerator fuer Produktionslaeufe, Sensorzeitreihen, Alarme, Stillstaende, Wartung und Qualitaetszusammenfassung erstellen.
2. SQLite-Datenmodell und analytische Views fuer KPIs und Zeitfenster aufbauen.
3. Anomalieerkennung auf aggregierten Sensorfenstern trainieren und Ergebnisse speichern.
4. Dash-App mit KPI-, Trend-, Anomalie- und Wartungshinweis-Ansichten umsetzen.
5. Dokumentation mit Datenmodell, Interview-Story und lokaler Ausfuehrung ergaenzen.

## Lokale Ausfuehrung

```powershell
cd C:\gitProjects\ds\production-kpi-maintenance-dashboard
C:\Users\Thomas\anaconda3\python.exe data_generation\generate_synthetic_data.py --n-days 45 --seed 42
C:\Users\Thomas\anaconda3\python.exe etl\build_database.py
C:\Users\Thomas\anaconda3\python.exe models\detect_anomalies.py
C:\Users\Thomas\anaconda3\python.exe app\app.py
```

Die lokale App laeuft standardmaessig unter:

```text
http://127.0.0.1:8052
```

## Umgesetzte erste Version

- synthetischer Datengenerator fuer Produktionslaeufe, Sensorzeitreihen, Stillstaende, Alarme, Wartung und Qualitaet
- SQLite-Datenbank mit relationalen Tabellen und analytischen Views
- OEE-nahe KPI-Berechnung mit Verfuegbarkeit, Performance und Qualitaetsrate
- stuendliche Sensorfenster als Basis fuer Zeitreihenanalyse und ML
- Isolation-Forest-Anomalieerkennung mit Score, Label und einfachem Haupttreiber
- Dash-App mit Filtern nach Anlage, Produktvariante und Schicht
- KPI-Kacheln, OEE-Trend, Energievergleich, Sensortrend, Stillstandsursachen, Anomalie-Score und Wartungshinweise
