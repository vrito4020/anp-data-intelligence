import json
import logging
import os
from datetime import datetime

import dash
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, State, dash_table, dcc, html

log = logging.getLogger("werkzeug")
log.setLevel(logging.ERROR)

PROCESSED_FILE = "processed_data/anp_vendas_master.csv"
FORECAST_FILE = "forecasts/timesfm_forecast.json"

MESES_MAP = {
    "JAN": "01", "FEV": "02", "MAR": "03", "ABR": "04",
    "MAI": "05", "JUN": "06", "JUL": "07", "AGO": "08",
    "SET": "09", "OUT": "10", "NOV": "11", "DEZ": "12",
}
MESES_ORDEM = ["JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"]

# Paleta executiva escura
BG_PAGE = "#0b1220"
BG_CARD = "#131e33"
BG_CARD_ALT = "#182640"
BORDER = "#243452"
TEXT_MAIN = "#e5edf7"
TEXT_MUTED = "#94a3b8"
CYAN = "#38bdf8"
EMERALD = "#10b981"
AMBER = "#f59e0b"
CORAL = "#f87171"
VIOLET = "#a78bfa"
PALETTE = [CYAN, EMERALD, AMBER, VIOLET, "#fb7185", "#2dd4bf", "#facc15", "#94a3b8"]

UF_SIGLA = {
    "ACRE": "AC", "ALAGOAS": "AL", "AMAPÁ": "AP", "AMAZONAS": "AM", "BAHIA": "BA",
    "CEARÁ": "CE", "DISTRITO FEDERAL": "DF", "ESPÍRITO SANTO": "ES", "GOIÁS": "GO",
    "MARANHÃO": "MA", "MATO GROSSO": "MT", "MATO GROSSO DO SUL": "MS", "MINAS GERAIS": "MG",
    "PARÁ": "PA", "PARAÍBA": "PB", "PARANÁ": "PR", "PERNAMBUCO": "PE", "PIAUÍ": "PI",
    "RIO DE JANEIRO": "RJ", "RIO GRANDE DO NORTE": "RN", "RIO GRANDE DO SUL": "RS",
    "RONDÔNIA": "RO", "RORAIMA": "RR", "SANTA CATARINA": "SC", "SÃO PAULO": "SP",
    "SERGIPE": "SE", "TOCANTINS": "TO",
}

app = dash.Dash(__name__, title="ANP Fuels Analytics | Data Pipeline")
server = app.server

# CSS customizado para deixar dropdowns, abas e botões integrados ao tema escuro
app.index_string = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    {{%metas%}}
    <title>{{%title%}}</title>
    {{%favicon%}}
    {{%css%}}
    <style>
        * {{ box-sizing: border-box; }}
        body {{
            margin: 0;
            background: {BG_PAGE};
            color: {TEXT_MAIN};
            font-family: 'Segoe UI', Inter, system-ui, -apple-system, sans-serif;
        }}
        .kpi-card {{
            background: {BG_CARD};
            border: 1px solid {BORDER};
            border-radius: 12px;
            padding: 16px 18px;
            flex: 1 1 210px;
            min-width: 200px;
        }}
        .panel-card {{
            background: {BG_CARD};
            border: 1px solid {BORDER};
            border-radius: 12px;
            padding: 14px 16px;
        }}
        .filter-label {{
            display: block;
            font-size: 12px;
            font-weight: 600;
            color: {TEXT_MUTED};
            margin-bottom: 6px;
            text-transform: uppercase;
            letter-spacing: 0.4px;
        }}
        .Select-control, .Select-menu-outer {{
            background-color: {BG_CARD_ALT} !important;
            border-color: {BORDER} !important;
            color: {TEXT_MAIN} !important;
        }}
        .Select-value-label, .Select-placeholder, .Select-input > input {{
            color: {TEXT_MAIN} !important;
        }}
        .Select-value {{
            background-color: rgba(56, 189, 248, 0.16) !important;
            border-color: rgba(56, 189, 248, 0.4) !important;
            color: {TEXT_MAIN} !important;
        }}
        .VirtualizedSelectOption {{
            background-color: {BG_CARD_ALT} !important;
            color: {TEXT_MAIN} !important;
        }}
        .VirtualizedSelectFocusedOption {{
            background-color: #253b63 !important;
        }}
        .anp-tab {{
            background: {BG_CARD} !important;
            color: {TEXT_MUTED} !important;
            border: 1px solid {BORDER} !important;
            border-bottom: none !important;
            border-radius: 10px 10px 0 0 !important;
            padding: 11px 18px !important;
            font-weight: 600 !important;
            font-size: 14px !important;
        }}
        .anp-tab--selected {{
            background: {BG_CARD_ALT} !important;
            color: {CYAN} !important;
            border-top: 2px solid {CYAN} !important;
        }}
        .btn-action {{
            background: {BG_CARD_ALT};
            color: {TEXT_MAIN};
            border: 1px solid {BORDER};
            border-radius: 8px;
            padding: 8px 14px;
            cursor: pointer;
            font-weight: 600;
            font-size: 13px;
        }}
        .btn-action:hover {{
            border-color: {CYAN};
            color: {CYAN};
        }}
        .btn-primary {{
            background: {CYAN};
            color: #081221;
            border: none;
            border-radius: 8px;
            padding: 9px 16px;
            cursor: pointer;
            font-weight: 700;
            font-size: 13px;
        }}
        #agrupamento-radio, #agrupamento-radio label, #agrupamento-radio span {{
            color: #f8fafc !important;
            font-weight: 600 !important;
            font-size: 13px !important;
        }}
        #agrupamento-radio input[type="radio"] {{
            accent-color: {CYAN};
            margin-right: 5px;
        }}
        .dash-dropdown, .dash-dropdown *, [class*="dash-dropdown"] {{
            color: {TEXT_MAIN};
        }}
        .dash-dropdown, .dash-dropdown button, .dash-dropdown-trigger, .dash-dropdown-content {{
            background-color: {BG_CARD_ALT} !important;
            border-color: {BORDER} !important;
            color: {TEXT_MAIN} !important;
        }}
        .dash-dropdown-option:hover, .dash-dropdown-option[data-highlighted="true"] {{
            background-color: #253b63 !important;
        }}
        input.dash-dropdown-search {{
            color: {TEXT_MAIN} !important;
        }}
    </style>
</head>
<body>
    {{%app_entry%}}
    <footer>
        {{%config%}}
        {{%scripts%}}
        {{%renderer%}}
    </footer>
</body>
</html>"""


def _fmt_label(s: str) -> str:
    txt = str(s).replace("REGIÃO ", "").title()
    for a, b in [(" De ", " de "), (" Do ", " do "), (" Da ", " da "), (" Dos ", " dos "), (" Das ", " das "), ("Glp", "GLP")]:
        txt = txt.replace(a, b)
    return txt


def _format_vol(v: float) -> str:
    if v >= 1e9:
        return f"{v / 1e9:.2f} bi m³"
    if v >= 1e6:
        return f"{v / 1e6:.1f} mi m³"
    if v >= 1e3:
        return f"{v / 1e3:.1f} mil m³"
    return f"{v:,.0f} m³"


def _base_fig_layout(fig: go.Figure, title: str, height: int = 380) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, font=dict(size=14, color=TEXT_MAIN), x=0.01, xanchor="left"),
        paper_bgcolor=BG_CARD,
        plot_bgcolor=BG_CARD,
        font=dict(color=TEXT_MAIN, family="Segoe UI, Inter, sans-serif", size=11),
        height=height,
        margin=dict(l=48, r=24, t=48, b=46),
        xaxis=dict(gridcolor=BORDER, zerolinecolor=BORDER, linecolor=BORDER),
        yaxis=dict(gridcolor=BORDER, zerolinecolor=BORDER, linecolor=BORDER),
        hoverlabel=dict(bgcolor=BG_CARD_ALT, font_color=TEXT_MAIN, bordercolor=CYAN),
    )
    return fig


def _empty_fig(msg: str, height: int = 340) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(size=13, color=TEXT_MUTED))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _base_fig_layout(fig, "", height=height)


def get_data() -> tuple[pd.DataFrame, str]:
    """Carrega a base mestre processada pelo ETL e retorna também a data da última atualização."""
    if not os.path.exists(PROCESSED_FILE):
        return pd.DataFrame(), "Aguardando primeira carga do pipeline..."

    df = pd.read_csv(PROCESSED_FILE)
    if df.empty:
        return pd.DataFrame(), "Base processada vazia."

    df["MÊS_NUM"] = df["MÊS"].map(MESES_MAP)
    df["DATA"] = pd.to_datetime(
        df["ANO"].astype(str) + "-" + df["MÊS_NUM"] + "-01", errors="coerce"
    )
    df["UF_SIGLA"] = df["UNIDADE DA FEDERAÇÃO"].map(UF_SIGLA).fillna(df["UNIDADE DA FEDERAÇÃO"])

    mtime = datetime.fromtimestamp(os.path.getmtime(PROCESSED_FILE)).strftime("%d/%m/%Y às %H:%M")
    last_year = int(df["ANO"].max())
    last_months = df.loc[df["ANO"] == last_year, "MÊS_NUM"].dropna()
    last_m = int(last_months.astype(int).max()) if not last_months.empty else 12
    info = (
        f"● Pipeline ativo  |  {len(df):,} registros  |  "
        f"Base até {last_m:02d}/{last_year}  |  Arquivo atualizado em {mtime}"
    )
    return df, info


def _filter_df(
    df: pd.DataFrame,
    regioes: list[str] | None,
    produtos: list[str] | None,
    anos: list[int] | None,
) -> pd.DataFrame:
    out = df
    if regioes:
        out = out[out["GRANDE REGIÃO"].isin(regioes)]
    if produtos:
        out = out[out["PRODUTO"].isin(produtos)]
    if anos:
        out = out[out["ANO"].isin([int(a) for a in anos])]
    return out


def _kpi_card(label: str, value: str, sub: str, accent: str) -> html.Div:
    return html.Div(
        className="kpi-card",
        style={"borderTop": f"3px solid {accent}"},
        children=[
            html.Div(label, style={"fontSize": "11px", "color": TEXT_MUTED, "textTransform": "uppercase", "letterSpacing": "0.5px"}),
            html.Div(value, style={"fontSize": "24px", "fontWeight": "700", "color": TEXT_MAIN, "marginTop": "6px"}),
            html.Div(sub, style={"fontSize": "12px", "color": accent, "marginTop": "4px", "fontWeight": "600"}),
        ],
    )


def _initial_options() -> tuple[list[dict], list[dict], list[dict]]:
    df, _ = get_data()
    if df.empty:
        return [], [], []
    reg_opts = [{"label": _fmt_label(r), "value": r} for r in sorted(df["GRANDE REGIÃO"].dropna().unique())]
    prod_opts = [{"label": _fmt_label(p), "value": p} for p in sorted(df["PRODUTO"].dropna().unique())]
    ano_opts = [{"label": str(a), "value": int(a)} for a in sorted(df["ANO"].dropna().unique(), reverse=True)]
    return reg_opts, prod_opts, ano_opts


def get_forecast_data() -> dict:
    """Carrega o backtest e a projeção de 12 meses pré-computados pelo Google TimesFM 3.0."""
    if not os.path.exists(FORECAST_FILE):
        return {}
    try:
        with open(FORECAST_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


_REG_OPTS, _PROD_OPTS, _ANO_OPTS = _initial_options()
_FC_DATA = get_forecast_data()
_FC_SERIES_OPTS = [
    {"label": _fmt_label(item["series"]), "value": item["series"]}
    for item in _FC_DATA.get("series", [])
]

app.layout = html.Div(
    style={"maxWidth": "1360px", "margin": "0 auto", "padding": "22px 24px 36px"},
    children=[
        # Header
        html.Div(
            style={
                "display": "flex", "justifyContent": "space-between", "alignItems": "center",
                "flexWrap": "wrap", "gap": "12px", "marginBottom": "18px",
            },
            children=[
                html.Div([
                    html.H1(
                        "ANP Fuels Analytics — Pipeline Automatizado",
                        style={"margin": 0, "fontSize": "24px", "fontWeight": "700", "color": TEXT_MAIN},
                    ),
                    html.Div(
                        "Dados Abertos da Agência Nacional do Petróleo (1990–2026)  •  Coleta quinzenal via Docker",
                        style={"fontSize": "13px", "color": TEXT_MUTED, "marginTop": "4px"},
                    ),
                ]),
                html.Div(
                    id="status-badge",
                    style={
                        "background": "rgba(16, 185, 129, 0.12)", "border": f"1px solid {EMERALD}",
                        "color": EMERALD, "padding": "7px 14px", "borderRadius": "999px",
                        "fontSize": "12px", "fontWeight": "600",
                    },
                ),
            ],
        ),

        # Filtros (multi=True corretos com listas vazias = sem filtro)
        html.Div(
            className="panel-card",
            style={"marginBottom": "16px"},
            children=[
                html.Div(
                    style={
                        "display": "grid",
                        "gridTemplateColumns": "repeat(auto-fit, minmax(210px, 1fr))",
                        "gap": "14px",
                        "alignItems": "end",
                    },
                    children=[
                        html.Div([
                            html.Label("Regiões", className="filter-label"),
                            dcc.Dropdown(id="regiao-dropdown", options=_REG_OPTS, value=[], multi=True, placeholder="Todas as regiões"),
                        ]),
                        html.Div([
                            html.Label("Produtos", className="filter-label"),
                            dcc.Dropdown(id="produto-dropdown", options=_PROD_OPTS, value=[], multi=True, placeholder="Todos os produtos"),
                        ]),
                        html.Div([
                            html.Label("Anos", className="filter-label"),
                            dcc.Dropdown(id="ano-dropdown", options=_ANO_OPTS, value=[], multi=True, placeholder="Todos os anos"),
                        ]),
                        html.Div([
                            html.Label("Granularidade", className="filter-label"),
                            dcc.RadioItems(
                                id="agrupamento-radio",
                                options=[
                                    {"label": html.Span("Anual", style={"color": "#f8fafc", "fontWeight": "600"}), "value": "ANO"},
                                    {"label": html.Span("Mensal", style={"color": "#f8fafc", "fontWeight": "600"}), "value": "MES"},
                                ],
                                value="ANO",
                                inline=True,
                                style={"color": "#f8fafc", "fontSize": "13px", "paddingBottom": "7px"},
                                labelStyle={"marginRight": "18px", "cursor": "pointer", "color": "#f8fafc", "display": "inline-flex", "alignItems": "center"},
                            ),
                        ]),
                        html.Div(
                            style={"display": "flex", "justifyContent": "flex-end"},
                            children=[html.Button("Limpar filtros", id="btn-reset", n_clicks=0, className="btn-action")],
                        ),
                    ],
                ),
            ],
        ),

        # KPIs
        html.Div(
            id="kpi-row",
            style={"display": "flex", "flexWrap": "wrap", "gap": "14px", "marginBottom": "18px"},
        ),

        # Abas
        dcc.Tabs(
            id="tabs",
            value="overview",
            children=[
                dcc.Tab(
                    label="📊 Visão Geral", value="overview",
                    className="anp-tab", selected_className="anp-tab--selected",
                    children=[
                        html.Div(
                            style={"background": BG_CARD_ALT, "border": f"1px solid {BORDER}", "borderRadius": "0 12px 12px 12px", "padding": "16px"},
                            children=[
                                html.Div(className="panel-card", style={"marginBottom": "16px"}, children=[
                                    dcc.Graph(id="vendas-evolucao-chart", config={"displayModeBar": False}),
                                ]),
                                html.Div(
                                    style={"display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(400px, 1fr))", "gap": "16px", "marginBottom": "16px"},
                                    children=[
                                        html.Div(className="panel-card", children=[
                                            dcc.Graph(id="vendas-produto-chart", config={"displayModeBar": False}),
                                        ]),
                                        html.Div(className="panel-card", children=[
                                            dcc.Graph(id="vendas-regiao-chart", config={"displayModeBar": False}),
                                        ]),
                                    ],
                                ),
                                html.Div(className="panel-card", children=[
                                    dcc.Graph(id="vendas-uf-chart", config={"displayModeBar": False}),
                                ]),
                            ],
                        )
                    ],
                ),
                dcc.Tab(
                    label="🔬 Análises Avançadas", value="insights",
                    className="anp-tab", selected_className="anp-tab--selected",
                    children=[
                        html.Div(
                            style={"background": BG_CARD_ALT, "border": f"1px solid {BORDER}", "borderRadius": "0 12px 12px 12px", "padding": "16px"},
                            children=[
                                html.Div(
                                    style={"display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(460px, 1fr))", "gap": "16px", "marginBottom": "16px"},
                                    children=[
                                        html.Div(className="panel-card", children=[
                                            dcc.Graph(id="yoy-chart", config={"displayModeBar": False}),
                                        ]),
                                        html.Div(className="panel-card", children=[
                                            dcc.Graph(id="otto-share-chart", config={"displayModeBar": False}),
                                        ]),
                                    ],
                                ),
                                html.Div(
                                    style={"display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(460px, 1fr))", "gap": "16px"},
                                    children=[
                                        html.Div(className="panel-card", children=[
                                            dcc.Graph(id="sazonalidade-heatmap", config={"displayModeBar": False}),
                                        ]),
                                        html.Div(className="panel-card", children=[
                                            dcc.Graph(id="top5-uf-chart", config={"displayModeBar": False}),
                                        ]),
                                    ],
                                ),
                            ],
                        )
                    ],
                ),
                dcc.Tab(
                    label="🔮 Previsão (TimesFM 3.0)", value="forecast",
                    className="anp-tab", selected_className="anp-tab--selected",
                    children=[
                        html.Div(
                            style={"background": BG_CARD_ALT, "border": f"1px solid {BORDER}", "borderRadius": "0 12px 12px 12px", "padding": "16px"},
                            children=[
                                html.Div(
                                    className="panel-card",
                                    style={"marginBottom": "16px", "display": "flex", "justifyContent": "space-between", "alignItems": "center", "flexWrap": "wrap", "gap": "14px"},
                                    children=[
                                        html.Div([
                                            html.Div("Google TimesFM 3.0 — Previsão Zero-Shot (sem treino específico)", style={"fontWeight": "700", "fontSize": "15px", "color": TEXT_MAIN}),
                                            html.Div(
                                                f"Modelo: {_FC_DATA.get('model', 'google/timesfm-3.0-pytorch')}  •  Gerado em {_FC_DATA.get('generated_at', '—')}  •  Faixa de confiança: p10–p90",
                                                style={"fontSize": "12px", "color": TEXT_MUTED, "marginTop": "4px"},
                                            ),
                                        ]),
                                        html.Div(
                                            style={"minWidth": "260px"},
                                            children=[
                                                html.Label("Série / Combustível", className="filter-label"),
                                                dcc.Dropdown(
                                                    id="fc-series-dropdown",
                                                    options=_FC_SERIES_OPTS,
                                                    value=_FC_SERIES_OPTS[0]["value"] if _FC_SERIES_OPTS else None,
                                                    clearable=False,
                                                ),
                                            ],
                                        ),
                                    ],
                                ),
                                html.Div(id="fc-kpi-row", style={"display": "flex", "flexWrap": "wrap", "gap": "14px", "marginBottom": "16px"}),
                                html.Div(
                                    style={"display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(460px, 1fr))", "gap": "16px", "marginBottom": "16px"},
                                    children=[
                                        html.Div(className="panel-card", children=[
                                            dcc.Graph(id="fc-future-chart", config={"displayModeBar": False}),
                                        ]),
                                        html.Div(className="panel-card", children=[
                                            dcc.Graph(id="fc-backtest-chart", config={"displayModeBar": False}),
                                        ]),
                                    ],
                                ),
                                html.Div(className="panel-card", children=[
                                    html.Div("Resumo do Backtest 2025 (12 meses — Histórico 1990–2024)", style={"fontSize": "13px", "fontWeight": "700", "color": TEXT_MAIN, "marginBottom": "10px"}),
                                    html.Div(id="fc-summary-table"),
                                ]),
                            ],
                        )
                    ],
                ),
                dcc.Tab(
                    label="📥 Dados & Exportação", value="data",
                    className="anp-tab", selected_className="anp-tab--selected",
                    children=[
                        html.Div(
                            style={"background": BG_CARD_ALT, "border": f"1px solid {BORDER}", "borderRadius": "0 12px 12px 12px", "padding": "16px"},
                            children=[
                                html.Div(
                                    style={"display": "flex", "justifyContent": "space-between", "alignItems": "center", "marginBottom": "12px", "flexWrap": "wrap", "gap": "10px"},
                                    children=[
                                        html.Div("Resumo consolidado por Ano, Região, UF e Produto (até 500 linhas exibidas; exportação inclui todo o recorte filtrado)", style={"color": TEXT_MUTED, "fontSize": "13px"}),
                                        html.Div([
                                            html.Button("⬇ Baixar CSV filtrado", id="btn-download", n_clicks=0, className="btn-primary"),
                                            dcc.Download(id="download-csv"),
                                        ]),
                                    ],
                                ),
                                html.Div(id="data-table-container"),
                            ],
                        )
                    ],
                ),
            ],
        ),

        # Refresh automático a cada 1 hora (leitura leve do CSV local)
        dcc.Interval(id="auto-refresh-interval", interval=60 * 60 * 1000, n_intervals=0),
    ],
)


@app.callback(
    [
        Output("regiao-dropdown", "value"),
        Output("produto-dropdown", "value"),
        Output("ano-dropdown", "value"),
    ],
    Input("btn-reset", "n_clicks"),
    prevent_initial_call=True,
)
def reset_filters(_n):
    return [], [], []


@app.callback(
    [
        Output("regiao-dropdown", "options"),
        Output("produto-dropdown", "options"),
        Output("ano-dropdown", "options"),
        Output("status-badge", "children"),
        Output("kpi-row", "children"),
        Output("vendas-evolucao-chart", "figure"),
        Output("vendas-produto-chart", "figure"),
        Output("vendas-regiao-chart", "figure"),
        Output("vendas-uf-chart", "figure"),
        Output("yoy-chart", "figure"),
        Output("otto-share-chart", "figure"),
        Output("sazonalidade-heatmap", "figure"),
        Output("top5-uf-chart", "figure"),
        Output("data-table-container", "children"),
    ],
    [
        Input("regiao-dropdown", "value"),
        Input("produto-dropdown", "value"),
        Input("ano-dropdown", "value"),
        Input("agrupamento-radio", "value"),
        Input("auto-refresh-interval", "n_intervals"),
    ],
)
def update_dashboard(regioes, produtos, anos, agrupamento, _n):
    df, status_info = get_data()
    if df.empty:
        empty = _empty_fig("Aguardando dados do pipeline ANP...")
        return [], [], [], status_info, [], empty, empty, empty, empty, empty, empty, empty, empty, html.Div("Sem dados disponíveis.", style={"color": TEXT_MUTED})

    reg_opts = [{"label": _fmt_label(r), "value": r} for r in sorted(df["GRANDE REGIÃO"].dropna().unique())]
    prod_opts = [{"label": _fmt_label(p), "value": p} for p in sorted(df["PRODUTO"].dropna().unique())]
    ano_opts = [{"label": str(a), "value": int(a)} for a in sorted(df["ANO"].dropna().unique(), reverse=True)]

    dff = _filter_df(df, regioes, produtos, anos)
    if dff.empty:
        empty = _empty_fig("Nenhum registro encontrado para os filtros selecionados.")
        return reg_opts, prod_opts, ano_opts, status_info, [
            _kpi_card("Volume Total", "0 m³", "Sem registros", AMBER)
        ], empty, empty, empty, empty, empty, empty, empty, empty, html.Div("Nenhum registro para exibir.", style={"color": TEXT_MUTED})

    total_vol = float(dff["VENDAS"].sum())
    by_year = dff.groupby("ANO")["VENDAS"].sum().sort_index()
    # Identifica último ano parcial (< 12 meses)
    months_per_year = dff.groupby("ANO")["MÊS_NUM"].nunique()
    last_year = int(by_year.index.max())
    is_partial = int(months_per_year.get(last_year, 12)) < 12
    full_years = by_year[months_per_year == 12]
    avg_year = float(full_years.mean()) if not full_years.empty else float(by_year.mean())

    top_prod_s = dff.groupby("PRODUTO")["VENDAS"].sum().sort_values(ascending=False)
    top_prod_name = _fmt_label(top_prod_s.index[0])
    top_prod_share = float(top_prod_s.iloc[0] / total_vol * 100) if total_vol > 0 else 0.0

    top_uf_s = dff.groupby("UNIDADE DA FEDERAÇÃO")["VENDAS"].sum().sort_values(ascending=False)
    top_uf_name = _fmt_label(top_uf_s.index[0])
    top_uf_share = float(top_uf_s.iloc[0] / total_vol * 100) if total_vol > 0 else 0.0

    kpis = [
        _kpi_card("Volume Total", _format_vol(total_vol), f"{dff['ANO'].min()}–{dff['ANO'].max()}", CYAN),
        _kpi_card("Média Anual (anos completos)", _format_vol(avg_year), f"{len(full_years)} ano(s) completo(s)", EMERALD),
        _kpi_card("Produto Líder", top_prod_name, f"{top_prod_share:.1f}% do volume filtrado", AMBER),
        _kpi_card("Estado (UF) Líder", top_uf_name, f"{top_uf_share:.1f}% do volume filtrado", VIOLET),
    ]

    # --- ABA 1: VISÃO GERAL ---
    if agrupamento == "ANO":
        ev = by_year.reset_index()
        ev.columns = ["ANO", "VENDAS"]
        fig1 = go.Figure()
        if is_partial and len(ev) > 1:
            ev_full = ev[ev["ANO"] < last_year]
            fig1.add_trace(go.Scatter(
                x=ev_full["ANO"], y=ev_full["VENDAS"], mode="lines+markers",
                name="Anos completos", line=dict(color=CYAN, width=2.8), marker=dict(size=6),
                hovertemplate="Ano %{x}<br>%{y:,.0f} m³<extra></extra>",
            ))
            ev_tail = ev.iloc[-2:]
            fig1.add_trace(go.Scatter(
                x=ev_tail["ANO"], y=ev_tail["VENDAS"], mode="lines+markers",
                name=f"{last_year} (parcial: {int(months_per_year[last_year])} meses)",
                line=dict(color=AMBER, width=2.6, dash="dash"), marker=dict(size=7),
                hovertemplate="Ano %{x} (parcial)<br>%{y:,.0f} m³<extra></extra>",
            ))
        else:
            fig1.add_trace(go.Scatter(
                x=ev["ANO"], y=ev["VENDAS"], mode="lines+markers",
                name="Volume anual", line=dict(color=CYAN, width=2.8), marker=dict(size=6),
                hovertemplate="Ano %{x}<br>%{y:,.0f} m³<extra></extra>",
            ))
        _base_fig_layout(fig1, "Evolução Anual de Vendas de Combustíveis (m³)", height=360)
        fig1.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    else:
        ev = dff.groupby("DATA")["VENDAS"].sum().reset_index().sort_values("DATA")
        fig1 = px.line(ev, x="DATA", y="VENDAS", color_discrete_sequence=[CYAN])
        fig1.update_traces(line=dict(width=2), hovertemplate="%{x|%b/%Y}<br>%{y:,.0f} m³<extra></extra>")
        _base_fig_layout(fig1, "Evolução Mensal Detalhada de Vendas (m³)", height=360)

    # Produto: barras HORIZONTAIS (produtos pequenos ficam visíveis com %)
    vp = dff.groupby("PRODUTO")["VENDAS"].sum().sort_values(ascending=True).reset_index()
    vp["SHARE"] = vp["VENDAS"] / total_vol * 100
    vp["LABEL"] = vp["PRODUTO"].map(_fmt_label)
    vp["TXT"] = vp["SHARE"].map(lambda s: f"{s:.1f}%")
    fig2 = px.bar(
        vp, x="VENDAS", y="LABEL", orientation="h", text="TXT",
        color="LABEL", color_discrete_sequence=PALETTE,
    )
    fig2.update_traces(textposition="outside", cliponaxis=False, hovertemplate="%{y}<br>%{x:,.0f} m³ (%{text})<extra></extra>")
    _base_fig_layout(fig2, "Participação por Produto", height=370)
    fig2.update_layout(showlegend=False, margin=dict(l=165, r=48, t=48, b=40), xaxis_title="Volume (m³)", yaxis_title="")

    # Região: donut centralizado com legenda horizontal embaixo
    vr = dff.groupby("GRANDE REGIÃO")["VENDAS"].sum().sort_values(ascending=False).reset_index()
    vr["LABEL"] = vr["GRANDE REGIÃO"].map(_fmt_label)
    fig3 = go.Figure(data=[go.Pie(
        labels=vr["LABEL"], values=vr["VENDAS"], hole=0.56,
        marker=dict(colors=PALETTE[:len(vr)], line=dict(color=BG_CARD, width=2)),
        textinfo="percent", textfont=dict(size=12, color=TEXT_MAIN),
        hovertemplate="%{label}<br>%{value:,.0f} m³ (%{percent})<extra></extra>",
        sort=False,
    )])
    _base_fig_layout(fig3, "Distribuição por Grande Região", height=370)
    fig3.update_layout(
        margin=dict(l=20, r=20, t=48, b=58),
        legend=dict(orientation="h", yanchor="top", y=-0.06, xanchor="center", x=0.5, font=dict(size=11)),
        annotations=[dict(text=f"<b>{_format_vol(total_vol)}</b>", x=0.5, y=0.5, font=dict(size=14, color=TEXT_MAIN), showarrow=False)],
    )

    # Ranking das 27 UFs (SEM colorbar redundante -> todos os 27 rótulos aparecem!)
    vu = dff.groupby(["UNIDADE DA FEDERAÇÃO", "UF_SIGLA"])["VENDAS"].sum().reset_index().sort_values("VENDAS", ascending=False)
    fig4 = go.Figure(data=[go.Bar(
        x=vu["UF_SIGLA"], y=vu["VENDAS"],
        marker=dict(color=[CYAN if i < 3 else "#2f6b99" for i in range(len(vu))]),
        customdata=vu["UNIDADE DA FEDERAÇÃO"].str.title(),
        hovertemplate="%{customdata} (%{x})<br>%{y:,.0f} m³<extra></extra>",
    )])
    _base_fig_layout(fig4, "Ranking de Vendas por Estado (27 UFs)", height=360)
    fig4.update_layout(xaxis=dict(type="category", tickmode="linear", tickfont=dict(size=11)), yaxis_title="Volume (m³)", margin=dict(l=52, r=24, t=48, b=44))

    # --- ABA 2: ANÁLISES AVANÇADAS ---
    # 1) Crescimento Ano a Ano (YoY %) — apenas anos completos
    if len(full_years) >= 2:
        yoy = full_years.pct_change().dropna() * 100
        fig_yoy = go.Figure(data=[go.Bar(
            x=yoy.index, y=yoy.values,
            marker_color=[EMERALD if v >= 0 else CORAL for v in yoy.values],
            hovertemplate="Ano %{x}<br>Variação: %{y:+.2f}%<extra></extra>",
        )])
        fig_yoy.add_hline(y=0, line_color=TEXT_MUTED, line_width=1)
        _base_fig_layout(fig_yoy, "Variação Percentual Ano a Ano — Anos Completos (%)", height=360)
        fig_yoy.update_layout(yaxis_title="Variação YoY (%)")
    else:
        fig_yoy = _empty_fig("Selecione pelo menos 2 anos completos para calcular o YoY.", height=360)

    # 2) Disputa Ciclo Otto: Gasolina C vs Etanol Hidratado (% participação)
    otto_src = _filter_df(df, regioes, None, anos)
    otto = otto_src[otto_src["PRODUTO"].isin(["GASOLINA C", "ETANOL HIDRATADO"])]
    if not otto.empty:
        op = otto.groupby(["ANO", "PRODUTO"])["VENDAS"].sum().unstack(fill_value=0)
        op_pct = op.div(op.sum(axis=1), axis=0) * 100
        fig_otto = go.Figure()
        if "GASOLINA C" in op_pct.columns:
            fig_otto.add_trace(go.Scatter(
                x=op_pct.index, y=op_pct["GASOLINA C"], name="Gasolina C",
                mode="lines", stackgroup="one", line=dict(color=AMBER, width=1.5),
                hovertemplate="Ano %{x}<br>Gasolina C: %{y:.1f}%<extra></extra>",
            ))
        if "ETANOL HIDRATADO" in op_pct.columns:
            fig_otto.add_trace(go.Scatter(
                x=op_pct.index, y=op_pct["ETANOL HIDRATADO"], name="Etanol Hidratado",
                mode="lines", stackgroup="one", line=dict(color=EMERALD, width=1.5),
                hovertemplate="Ano %{x}<br>Etanol Hidratado: %{y:.1f}%<extra></extra>",
            ))
        _base_fig_layout(fig_otto, "Ciclo Otto: Gasolina C vs Etanol Hidratado (%)", height=380)
        fig_otto.update_layout(
            yaxis=dict(range=[0, 100], title="Participação (%)"),
            margin=dict(l=52, r=24, t=48, b=68),
            legend=dict(orientation="h", yanchor="top", y=-0.16, xanchor="center", x=0.5),
        )
    else:
        fig_otto = _empty_fig("Sem dados de Gasolina C / Etanol para este recorte.", height=360)

    # 3) Heatmap de Sazonalidade (Mês × Produto, índice normalizado pela média do produto = 100)
    hm_df = dff.groupby(["PRODUTO", "MÊS"])["VENDAS"].mean().unstack(fill_value=0)
    cols_ord = [m for m in MESES_ORDEM if m in hm_df.columns]
    if not hm_df.empty and cols_ord:
        hm_df = hm_df[cols_ord]
        row_mean = hm_df.mean(axis=1).replace(0, np.nan)
        hm_idx = hm_df.div(row_mean, axis=0) * 100
        fig_hm = go.Figure(data=go.Heatmap(
            z=hm_idx.values,
            x=cols_ord,
            y=[_fmt_label(p) for p in hm_idx.index],
            colorscale=[[0.0, "#1e3a5f"], [0.5, "#1b2845"], [1.0, "#10b981"]],
            zmid=100,
            text=np.round(hm_idx.values, 0),
            texttemplate="%{text:.0f}",
            textfont=dict(size=9, color=TEXT_MAIN),
            hovertemplate="%{y} | %{x}<br>Índice sazonal: %{z:.1f} (média = 100)<extra></extra>",
            colorbar=dict(title="Índice", tickfont=dict(size=10)),
        ))
        _base_fig_layout(fig_hm, "Sazonalidade por Produto (Média do Produto = 100)", height=360)
        fig_hm.update_layout(margin=dict(l=155, r=24, t=48, b=40))
    else:
        fig_hm = _empty_fig("Sem dados suficientes para sazonalidade.", height=360)

    # 4) Evolução dos Top 5 Estados (UF)
    top5_names = top_uf_s.head(5).index.tolist()
    uf_ev = dff[dff["UNIDADE DA FEDERAÇÃO"].isin(top5_names)].groupby(["ANO", "UNIDADE DA FEDERAÇÃO"])["VENDAS"].sum().reset_index()
    if not uf_ev.empty:
        uf_ev["UF"] = uf_ev["UNIDADE DA FEDERAÇÃO"].map(_fmt_label)
        fig_top5 = px.line(uf_ev, x="ANO", y="VENDAS", color="UF", color_discrete_sequence=PALETTE)
        fig_top5.update_traces(line=dict(width=2.2), hovertemplate="%{fullData.name} | %{x}<br>%{y:,.0f} m³<extra></extra>")
        _base_fig_layout(fig_top5, "Evolução Anual dos Top 5 Estados (m³)", height=380)
        fig_top5.update_layout(
            yaxis_title="Volume (m³)",
            margin=dict(l=52, r=24, t=48, b=76),
            legend=dict(orientation="h", yanchor="top", y=-0.18, xanchor="center", x=0.5, title=""),
        )
    else:
        fig_top5 = _empty_fig("Sem dados para Top 5 UFs.", height=360)

    # --- ABA 3: TABELA ---
    tbl_df = (
        dff.groupby(["ANO", "GRANDE REGIÃO", "UNIDADE DA FEDERAÇÃO", "PRODUTO"], as_index=False)["VENDAS"]
        .sum()
        .sort_values(["ANO", "VENDAS"], ascending=[False, False])
        .head(500)
    )
    tbl_df["VENDAS (m³)"] = tbl_df["VENDAS"].map(lambda v: f"{v:,.0f}".replace(",", "."))
    tbl_df = tbl_df.drop(columns=["VENDAS"])

    table = dash_table.DataTable(
        data=tbl_df.to_dict("records"),
        columns=[{"name": c, "id": c} for c in tbl_df.columns],
        page_size=15,
        sort_action="native",
        filter_action="native",
        style_table={"overflowX": "auto"},
        style_header={"backgroundColor": BG_CARD, "color": CYAN, "fontWeight": "700", "border": f"1px solid {BORDER}"},
        style_cell={"backgroundColor": BG_CARD_ALT, "color": TEXT_MAIN, "border": f"1px solid {BORDER}", "padding": "8px 10px", "fontSize": "12px", "textAlign": "left"},
        style_filter={"backgroundColor": BG_CARD, "color": TEXT_MAIN, "border": f"1px solid {BORDER}"},
    )

    return (
        reg_opts, prod_opts, ano_opts, status_info, kpis,
        fig1, fig2, fig3, fig4, fig_yoy, fig_otto, fig_hm, fig_top5, table,
    )


@app.callback(
    [
        Output("fc-kpi-row", "children"),
        Output("fc-future-chart", "figure"),
        Output("fc-backtest-chart", "figure"),
        Output("fc-summary-table", "children"),
    ],
    Input("fc-series-dropdown", "value"),
)
def update_forecast_tab(series_name):
    data = get_forecast_data()
    items = data.get("series", [])
    if not items:
        empty = _empty_fig("Nenhuma projeção TimesFM encontrada em forecasts/timesfm_forecast.json.")
        return [], empty, empty, html.Div("Sem projeções disponíveis.", style={"color": TEXT_MUTED})

    selected = next((it for it in items if it["series"] == series_name), items[0])
    bt = selected["backtest_2025"]
    fn = selected["forecast_next_12m"]
    m_tfm = bt["timesfm_metrics"]
    m_nv = bt["naive_metrics"]
    delta = m_tfm["mape"] - m_nv["mape"]
    delta_txt = f"{delta:+.2f} pp vs Seasonal Naive"
    delta_color = EMERALD if delta <= 0 else AMBER

    kpis = [
        _kpi_card("MAPE TimesFM 3.0 (2025)", f"{m_tfm['mape']:.2f}%", delta_txt, delta_color),
        _kpi_card("MAPE Seasonal Naive", f"{m_nv['mape']:.2f}%", "Baseline (mesmo mês de 2024)", TEXT_MUTED),
        _kpi_card("Projeção 12 Meses", _format_vol(sum(fn["point"])), f"{fn['dates'][0][:7]} → {fn['dates'][-1][:7]}", CYAN),
    ]

    # Gráfico 1: Histórico recente (24m) + Projeção 12m + Faixa p10–p90
    fig_fut = go.Figure()
    fig_fut.add_trace(go.Scatter(
        x=fn["hist_dates"], y=fn["hist_values"], mode="lines+markers",
        name="Real (últimos 24m)", line=dict(color=CYAN, width=2.4), marker=dict(size=4),
        hovertemplate="%{x}<br>Real: %{y:,.0f} m³<extra></extra>",
    ))
    conn_x = [fn["hist_dates"][-1]] + fn["dates"]
    conn_y = [fn["hist_values"][-1]] + fn["point"]
    fig_fut.add_trace(go.Scatter(
        x=fn["dates"] + fn["dates"][::-1],
        y=fn["p90"] + fn["p10"][::-1],
        fill="toself", fillcolor="rgba(16, 185, 129, 0.18)", line=dict(color="rgba(0,0,0,0)"),
        name="Intervalo p10–p90", hoverinfo="skip",
    ))
    fig_fut.add_trace(go.Scatter(
        x=conn_x, y=conn_y, mode="lines+markers",
        name="Previsão TimesFM 3.0", line=dict(color=EMERALD, width=2.6, dash="dash"), marker=dict(size=5),
        hovertemplate="%{x}<br>Previsto: %{y:,.0f} m³<extra></extra>",
    ))
    _base_fig_layout(fig_fut, f"Projeção 12 Meses — {_fmt_label(selected['series'])} (p10–p90)", height=380)
    fig_fut.update_layout(
        yaxis_title="Volume (m³)",
        margin=dict(l=52, r=24, t=48, b=72),
        legend=dict(orientation="h", yanchor="top", y=-0.18, xanchor="center", x=0.5),
    )

    # Gráfico 2: Backtest 2025 (Real vs TimesFM vs Seasonal Naive)
    fig_bt = go.Figure()
    fig_bt.add_trace(go.Scatter(
        x=bt["dates"], y=bt["actual"], mode="lines+markers",
        name="Real 2025", line=dict(color=CYAN, width=2.6), marker=dict(size=6),
        hovertemplate="%{x}<br>Real: %{y:,.0f} m³<extra></extra>",
    ))
    fig_bt.add_trace(go.Scatter(
        x=bt["dates"], y=bt["timesfm"], mode="lines+markers",
        name=f"TimesFM 3.0 ({m_tfm['mape']:.2f}%)", line=dict(color=EMERALD, width=2.4, dash="dash"), marker=dict(size=5),
        hovertemplate="%{x}<br>TimesFM: %{y:,.0f} m³<extra></extra>",
    ))
    fig_bt.add_trace(go.Scatter(
        x=bt["dates"], y=bt["naive"], mode="lines",
        name=f"Seasonal Naive ({m_nv['mape']:.2f}%)", line=dict(color=AMBER, width=1.8, dash="dot"),
        hovertemplate="%{x}<br>Naive: %{y:,.0f} m³<extra></extra>",
    ))
    _base_fig_layout(fig_bt, f"Backtest 2025 — {_fmt_label(selected['series'])}", height=380)
    fig_bt.update_layout(
        yaxis_title="Volume (m³)",
        margin=dict(l=52, r=24, t=48, b=72),
        legend=dict(orientation="h", yanchor="top", y=-0.18, xanchor="center", x=0.5),
    )

    # Tabela resumo de todas as séries
    rows = []
    for it in items:
        mt = it["backtest_2025"]["timesfm_metrics"]["mape"]
        mn = it["backtest_2025"]["naive_metrics"]["mape"]
        d_pp = mt - mn
        rows.append({
            "Série": _fmt_label(it["series"]),
            "Seasonal Naive (MAPE)": f"{mn:.2f}%",
            "TimesFM 3.0 (MAPE)": f"{mt:.2f}%",
            "Diferença": f"{d_pp:+.2f} pp",
            "Vencedor": "TimesFM 3.0" if mt < mn else "Seasonal Naive",
        })
    tbl = dash_table.DataTable(
        data=rows,
        columns=[{"name": c, "id": c} for c in rows[0].keys()],
        style_table={"overflowX": "auto"},
        style_header={"backgroundColor": BG_CARD, "color": CYAN, "fontWeight": "700", "border": f"1px solid {BORDER}"},
        style_cell={"backgroundColor": BG_CARD_ALT, "color": TEXT_MAIN, "border": f"1px solid {BORDER}", "padding": "9px 12px", "fontSize": "12px", "textAlign": "left"},
    )
    return kpis, fig_fut, fig_bt, tbl


@app.callback(
    Output("download-csv", "data"),
    Input("btn-download", "n_clicks"),
    [
        State("regiao-dropdown", "value"),
        State("produto-dropdown", "value"),
        State("ano-dropdown", "value"),
    ],
    prevent_initial_call=True,
)
def download_filtered(_n, regioes, produtos, anos):
    df, _ = get_data()
    if df.empty:
        return dash.no_update
    dff = _filter_df(df, regioes, produtos, anos).drop(columns=["MÊS_NUM", "DATA", "UF_SIGLA"], errors="ignore")
    return dcc.send_data_frame(dff.to_csv, "anp_vendas_filtrado.csv", index=False)


def run_dashboard() -> None:
    """Inicia o servidor web Dash em 0.0.0.0:8050."""
    print("[INFO] Dashboard Dash disponível em http://0.0.0.0:8050", flush=True)
    app.run(debug=False, port=8050, host="0.0.0.0")
