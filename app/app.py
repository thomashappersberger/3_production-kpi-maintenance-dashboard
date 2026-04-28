"""Dash-App fuer Produktions-KPIs und Anomalieanalyse."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import dash
import pandas as pd
import plotly.express as px
from dash import Input, Output, dash_table, dcc, html


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = PROJECT_ROOT / "database" / "production_kpi.sqlite"
METRICS_PATH = PROJECT_ROOT / "models" / "anomaly_metrics.json"


def read_sql(query: str, params: tuple[object, ...] = ()) -> pd.DataFrame:
    if not DATABASE_PATH.exists():
        return pd.DataFrame()
    with sqlite3.connect(DATABASE_PATH) as connection:
        return pd.read_sql_query(query, connection, params=params)


def load_data() -> dict[str, pd.DataFrame]:
    return {
        "kpis": read_sql("SELECT * FROM v_run_kpis ORDER BY startzeit"),
        "windows": read_sql("SELECT * FROM v_sensor_windows ORDER BY zeitfenster_start"),
        "downtime": read_sql("SELECT * FROM v_downtime_summary ORDER BY stillstand_min DESC"),
        "alarms": read_sql("SELECT * FROM v_alarm_summary ORDER BY alarm_anzahl DESC"),
        "maintenance": read_sql("SELECT * FROM v_maintenance_recommendations ORDER BY oee_mittel"),
        "anomalies": read_sql("SELECT * FROM anomaly_scores ORDER BY zeitfenster_start"),
    }


data = load_data()
kpi_df = data["kpis"]
windows_df = data["windows"]
downtime_df = data["downtime"]
alarms_df = data["alarms"]
maintenance_df = data["maintenance"]
anomaly_df = data["anomalies"]

app = dash.Dash(__name__)
app.title = "Production KPI Analytics"


def table_columns(frame: pd.DataFrame) -> list[dict[str, str]]:
    return [{"name": column, "id": column} for column in frame.columns]


def option_list(frame: pd.DataFrame, column: str) -> list[dict[str, str]]:
    if frame.empty or column not in frame.columns:
        return []
    return [{"label": str(value), "value": value} for value in sorted(frame[column].dropna().unique())]


def kpi_card(title: str, value: str, detail: str = "") -> html.Div:
    return html.Div(
        className="kpi",
        children=[
            html.Div(title, className="kpi-title"),
            html.Div(value, className="kpi-value"),
            html.Div(detail, className="kpi-detail"),
        ],
    )


def percent(value: float) -> str:
    return f"{value * 100:.1f} %".replace(".", ",")


def number(value: float, digits: int = 0) -> str:
    return f"{value:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def empty_state() -> html.Div:
    return html.Div(
        className="empty-state",
        children=[
            html.H1("Production KPI & Anomaly Analytics Dashboard"),
            html.P("Es wurde noch keine vollstaendige Datenbasis gefunden. Bitte zuerst die Pipeline ausfuehren."),
            html.Code("python data_generation/generate_synthetic_data.py --n-days 45 --seed 42"),
            html.Code("python etl/build_database.py"),
            html.Code("python models/detect_anomalies.py"),
        ],
    )


def metric_note() -> str:
    if not METRICS_PATH.exists():
        return "Anomalie-Modell noch nicht ausgefuehrt"
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    return f"{metrics['anomalien']} auffaellige Fenster aus {metrics['sensorfenster']} Sensorfenstern"


def serve_layout() -> html.Div:
    if kpi_df.empty:
        return html.Div([empty_state()], className="page")

    return html.Div(
        className="page",
        children=[
            html.Header(
                className="header",
                children=[
                    html.Div(
                        children=[
                            html.H1("Production KPI & Anomaly Analytics Dashboard"),
                            html.P("OT-/Data-Science-Analyse fuer synthetische Pigment-Produktionsdaten"),
                        ]
                    ),
                    html.Div(
                        className="db-note",
                        children=[
                            html.Span("Datenbank"),
                            html.Strong(DATABASE_PATH.name),
                            html.Span(metric_note()),
                        ],
                    ),
                ],
            ),
            html.Section(
                className="filters",
                children=[
                    html.Label("Anlage"),
                    dcc.Dropdown(id="anlage-filter", options=option_list(kpi_df, "anlage"), multi=True),
                    html.Label("Produkt"),
                    dcc.Dropdown(id="produkt-filter", options=option_list(kpi_df, "produktvariante"), multi=True),
                    html.Label("Schicht"),
                    dcc.Dropdown(id="schicht-filter", options=option_list(kpi_df, "schicht"), multi=True),
                ],
            ),
            html.Section(id="kpi-row", className="kpi-row"),
            html.Section(
                className="grid-two",
                children=[
                    html.Div(dcc.Graph(id="oee-trend"), className="panel"),
                    html.Div(dcc.Graph(id="energy-chart"), className="panel"),
                ],
            ),
            html.Section(
                className="grid-two",
                children=[
                    html.Div(dcc.Graph(id="sensor-trend"), className="panel"),
                    html.Div(dcc.Graph(id="downtime-chart"), className="panel"),
                ],
            ),
            html.Section(
                className="grid-two",
                children=[
                    html.Div(dcc.Graph(id="anomaly-chart"), className="panel"),
                    html.Div(dcc.Graph(id="driver-chart"), className="panel"),
                ],
            ),
            html.Section(
                className="table-section",
                children=[
                    html.H2("Priorisierte Wartungs- und Prozesshinweise"),
                    dash_table.DataTable(
                        id="maintenance-table",
                        page_size=6,
                        sort_action="native",
                        style_table={"overflowX": "auto"},
                        style_cell={"fontFamily": "Arial, sans-serif", "fontSize": 13, "padding": "8px", "textAlign": "left"},
                        style_header={"fontWeight": "700", "backgroundColor": "#edf2f4"},
                    ),
                ],
            ),
            html.Section(
                className="table-section",
                children=[
                    html.H2("Auffaellige Sensorfenster"),
                    dash_table.DataTable(
                        id="anomaly-table",
                        page_size=10,
                        sort_action="native",
                        filter_action="native",
                        style_table={"overflowX": "auto"},
                        style_cell={"fontFamily": "Arial, sans-serif", "fontSize": 12, "padding": "7px", "textAlign": "left"},
                        style_header={"fontWeight": "700", "backgroundColor": "#edf2f4"},
                    ),
                ],
            ),
        ],
    )


app.layout = serve_layout


def filter_frame(frame: pd.DataFrame, anlagen: list[str] | None, produkte: list[str] | None, schichten: list[str] | None) -> pd.DataFrame:
    filtered = frame.copy()
    if anlagen and "anlage" in filtered.columns:
        filtered = filtered[filtered["anlage"].isin(anlagen)]
    if produkte and "produktvariante" in filtered.columns:
        filtered = filtered[filtered["produktvariante"].isin(produkte)]
    if schichten and "schicht" in filtered.columns:
        filtered = filtered[filtered["schicht"].isin(schichten)]
    return filtered


@app.callback(
    Output("kpi-row", "children"),
    Output("oee-trend", "figure"),
    Output("energy-chart", "figure"),
    Output("sensor-trend", "figure"),
    Output("downtime-chart", "figure"),
    Output("anomaly-chart", "figure"),
    Output("driver-chart", "figure"),
    Output("maintenance-table", "data"),
    Output("maintenance-table", "columns"),
    Output("anomaly-table", "data"),
    Output("anomaly-table", "columns"),
    Input("anlage-filter", "value"),
    Input("produkt-filter", "value"),
    Input("schicht-filter", "value"),
)
def update_dashboard(anlagen: list[str] | None, produkte: list[str] | None, schichten: list[str] | None):
    kpis = filter_frame(kpi_df, anlagen, produkte, schichten)
    windows = filter_frame(windows_df, anlagen, produkte, schichten)
    anomalies = filter_frame(anomaly_df, anlagen, produkte, schichten)
    downtime = filter_frame(downtime_df, anlagen, produkte, None)
    maintenance = filter_frame(maintenance_df, anlagen, None, None)

    if kpis.empty:
        blank = px.scatter(title="Keine Daten fuer die aktuelle Filterauswahl")
        return [], blank, blank, blank, blank, blank, blank, [], [], [], []

    anomaly_share = 0.0 if anomalies.empty else (anomalies["anomaly_label"] == "auffaellig").mean()
    cards = [
        kpi_card("OEE-nahe Kennzahl", percent(kpis["oee_nahe_kennzahl"].mean()), "Verfuegbarkeit x Performance x Qualitaet"),
        kpi_card("Produzierte Menge", f"{number(kpis['produzierte_menge_kg'].sum() / 1000, 1)} t", "im gefilterten Zeitraum"),
        kpi_card("Energie pro Tonne", f"{number(kpis['energie_kwh_pro_t'].mean(), 0)} kWh/t", "Mittelwert je Lauf"),
        kpi_card("Auffaellige Fenster", percent(anomaly_share), "Isolation-Forest-Hinweis"),
        kpi_card("Stillstand", f"{number(kpis['stillstand_min'].sum(), 0)} min", "ungeplante Ereignisse"),
        kpi_card("Ausschuss", percent(kpis["ausschuss_prozent"].mean() / 100), "Mittelwert je Lauf"),
    ]

    oee_data = kpis.groupby(["datum", "anlage"], as_index=False).agg(oee=("oee_nahe_kennzahl", "mean"))
    oee_fig = px.line(
        oee_data,
        x="datum",
        y="oee",
        color="anlage",
        markers=True,
        title="OEE-nahe Kennzahl ueber Zeit",
        labels={"datum": "Datum", "oee": "OEE-nahe Kennzahl", "anlage": "Anlage"},
    )
    oee_fig.update_layout(yaxis_tickformat=".0%", margin=dict(l=20, r=20, t=55, b=30))

    energy_fig = px.box(
        kpis,
        x="anlage",
        y="energie_kwh_pro_t",
        color="produktvariante",
        title="Energieverbrauch pro Tonne nach Anlage und Produkt",
        labels={"anlage": "Anlage", "energie_kwh_pro_t": "kWh/t", "produktvariante": "Produktvariante"},
    )
    energy_fig.update_layout(margin=dict(l=20, r=20, t=55, b=30))

    sensor_plot = windows.copy()
    sensor_plot["zeitfenster_start"] = pd.to_datetime(sensor_plot["zeitfenster_start"])
    sensor_fig = px.line(
        sensor_plot,
        x="zeitfenster_start",
        y="vibration_mittel_mm_s",
        color="anlage",
        title="Vibration als Anlagenzustandsindikator",
        labels={"zeitfenster_start": "Zeit", "vibration_mittel_mm_s": "Vibration mm/s", "anlage": "Anlage"},
    )
    sensor_fig.update_layout(margin=dict(l=20, r=20, t=55, b=30))

    downtime_top = downtime.head(12)
    downtime_fig = px.bar(
        downtime_top.sort_values("stillstand_min"),
        x="stillstand_min",
        y="ursache",
        color="prozessschritt",
        orientation="h",
        title="Stillstandsminuten nach Ursache",
        labels={"stillstand_min": "Stillstand min", "ursache": "Ursache", "prozessschritt": "Prozessschritt"},
    )
    downtime_fig.update_layout(margin=dict(l=20, r=20, t=55, b=30))

    anomaly_plot = anomalies.copy()
    if not anomaly_plot.empty:
        anomaly_plot["zeitfenster_start"] = pd.to_datetime(anomaly_plot["zeitfenster_start"])
    anomaly_fig = px.scatter(
        anomaly_plot,
        x="zeitfenster_start",
        y="anomaly_score",
        color="anomaly_label",
        symbol="anlage",
        hover_data=["produktvariante", "schicht", "haupttreiber"],
        title="Anomalie-Score je Sensorfenster",
        labels={"zeitfenster_start": "Zeit", "anomaly_score": "Anomalie-Score", "anomaly_label": "Status"},
        color_discrete_map={"normal": "#4c78a8", "auffaellig": "#d62728"},
    )
    anomaly_fig.update_layout(margin=dict(l=20, r=20, t=55, b=30))

    driver_data = (
        anomalies[anomalies["anomaly_label"] == "auffaellig"]
        .groupby(["anlage", "haupttreiber"], as_index=False)
        .agg(fenster=("zeitfenster_start", "count"))
        .sort_values("fenster", ascending=False)
    )
    driver_fig = px.bar(
        driver_data,
        x="anlage",
        y="fenster",
        color="haupttreiber",
        title="Haupttreiber auffaelliger Fenster",
        labels={"anlage": "Anlage", "fenster": "Fenster", "haupttreiber": "Treiber"},
    )
    driver_fig.update_layout(margin=dict(l=20, r=20, t=55, b=30))

    maintenance_cols = [
        "anlage",
        "oee_mittel",
        "energie_kwh_pro_t_mittel",
        "ausschuss_mittel_prozent",
        "vibration_mittel_mm_s",
        "filterdruck_mittel_bar",
        "stillstand_min",
        "alarm_anzahl",
        "letzte_wartung",
        "empfehlung",
    ]
    maintenance_table = maintenance[[col for col in maintenance_cols if col in maintenance.columns]].copy()

    anomaly_cols = [
        "zeitfenster_start",
        "anlage",
        "produktvariante",
        "schicht",
        "anomaly_score",
        "haupttreiber",
        "durchsatz_mittel_kg_h",
        "vibration_mittel_mm_s",
        "filterdruck_mittel_bar",
        "energie_mittel_kw",
        "alarm_anzahl",
    ]
    anomaly_table = anomalies[anomalies["anomaly_label"] == "auffaellig"][[col for col in anomaly_cols if col in anomalies.columns]]
    anomaly_table = anomaly_table.sort_values("anomaly_score", ascending=False).head(150)

    return (
        cards,
        oee_fig,
        energy_fig,
        sensor_fig,
        downtime_fig,
        anomaly_fig,
        driver_fig,
        maintenance_table.to_dict("records"),
        table_columns(maintenance_table),
        anomaly_table.to_dict("records"),
        table_columns(anomaly_table),
    )


app.index_string = """
<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
        {%css%}
        <style>
            body {
                margin: 0;
                background: #f4f6f7;
                color: #1b252f;
                font-family: Arial, sans-serif;
            }
            .page {
                max-width: 1420px;
                margin: 0 auto;
                padding: 26px;
            }
            .header {
                display: flex;
                justify-content: space-between;
                align-items: flex-start;
                gap: 24px;
                margin-bottom: 18px;
            }
            h1 {
                margin: 0 0 6px;
                font-size: 28px;
                letter-spacing: 0;
            }
            h2 {
                margin: 0 0 12px;
                font-size: 18px;
            }
            p {
                margin: 0;
                color: #536272;
            }
            .db-note {
                display: grid;
                gap: 4px;
                text-align: right;
                font-size: 13px;
            }
            .filters {
                display: grid;
                grid-template-columns: 80px minmax(180px, 1fr) 80px minmax(220px, 1fr) 80px minmax(180px, 1fr);
                gap: 10px;
                align-items: center;
                margin-bottom: 16px;
            }
            .filters label {
                font-weight: 700;
                font-size: 13px;
            }
            .kpi-row {
                display: grid;
                grid-template-columns: repeat(6, minmax(130px, 1fr));
                gap: 12px;
                margin-bottom: 14px;
            }
            .kpi, .panel, .table-section, .empty-state {
                background: #ffffff;
                border: 1px solid #d8e0e5;
                border-radius: 6px;
            }
            .kpi {
                min-height: 82px;
                padding: 14px;
            }
            .kpi-title {
                color: #5e6e7c;
                font-size: 13px;
                margin-bottom: 8px;
            }
            .kpi-value {
                font-size: 23px;
                font-weight: 700;
            }
            .kpi-detail {
                color: #6b7985;
                font-size: 12px;
                margin-top: 4px;
            }
            .grid-two {
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 14px;
                margin-bottom: 16px;
            }
            .panel {
                padding: 10px;
                min-height: 340px;
            }
            .table-section {
                padding: 16px;
                margin-bottom: 16px;
            }
            .empty-state {
                display: grid;
                gap: 12px;
                margin-top: 80px;
                padding: 28px;
            }
            code {
                display: block;
                width: fit-content;
                background: #edf1f4;
                padding: 8px 10px;
                border-radius: 4px;
            }
            @media (max-width: 1100px) {
                .header,
                .filters,
                .kpi-row,
                .grid-two {
                    display: grid;
                    grid-template-columns: 1fr;
                }
                .page {
                    padding: 16px;
                }
                .db-note {
                    text-align: left;
                }
            }
        </style>
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>
"""


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8052, debug=True)
