# Kurzpraesentation

## Projektidee

Dieses Projekt zeigt ein internes Analytics-Dashboard fuer Operational Technology und Data Science. Es wertet synthetische Produktionszeitreihen aus einem Pigment-/Farbenprozess aus und macht Anlagenleistung, Stillstand, Energieverbrauch, Ausschuss und Sensoranomalien sichtbar.

## Warum dieses Projekt zur Zielrolle passt

Die Stellenbeschreibung betont operative Datenanalyse, Datenmodellierung, Machine Learning, automatisierte Reports und Dashboards sowie MES-nahe Tools. Das Projekt adressiert diese Punkte in einer kompakten Demo:

- heterogene Datenquellen werden zusammengefuehrt
- Kennzahlen werden SQL-basiert berechnet
- Zeitreihen werden aggregiert und analysiert
- eine einfache ML-Komponente erkennt auffaellige Sensorfenster
- Dash stellt die Ergebnisse als interaktives Analysewerkzeug bereit

## Interview-Story

Die zentrale Botschaft:

> Ich kann Produktionsdaten nicht nur in einzelnen Tabellen analysieren, sondern daraus ein nutzbares Werkzeug bauen, das Prozessstabilitaet, Effizienz und Wartungsbedarf sichtbar macht.

Im Interview kann das Projekt entlang dieser Linie erklaert werden:

1. Fachlicher Kontext: Drei Anlagen produzieren bekannte Pigmentvarianten aus den vorherigen Portfolio-Projekten.
2. Datenbasis: Produktionslaeufe, Sensorzeitreihen, Alarme, Stillstaende, Wartung und Qualitaet werden synthetisch erzeugt.
3. Datenmodell: SQLite verbindet die Quellen und stellt Views fuer KPIs und Analysefenster bereit.
4. Analytics: Isolation Forest markiert auffaellige Zeitfenster und ordnet einfache Haupttreiber zu.
5. Dashboard: Dash zeigt KPI-Trends, Energie, Sensorverhalten, Stillstandsursachen, Anomalien und Wartungshinweise.

## Abgrenzung

Das Projekt behauptet keine echte Ausfallvorhersage. Die Anomalieerkennung liefert priorisierte Hinweise fuer Untersuchung und Prozessgespraeche. Genau das ist fuer eine erste, glaubwuerdige Data-Science-Demo im Produktionsumfeld sinnvoller als ein ueberkomplexes Modell.
