import pandas as pd
import dash
from dash import dcc, html, Input, Output
import dash_bootstrap_components as dbc
import webbrowser
from datetime import datetime, timedelta
import plotly.graph_objects as go

# ==========================
# 1. Carregar dados
# ==========================
caminho = r"W:\A1-PRODUÇÃO\DADOS.xlsm.xlsx"
df = pd.read_excel(caminho, sheet_name="BaseTratada")

# ==========================
# 2. Converter colunas
# ==========================
df["QtdProduzida"] = pd.to_numeric(df["QtdProduzida"], errors="coerce")
df["QtdRejeitada"] = pd.to_numeric(df["QtdRejeitada"], errors="coerce")
df["QtdTeorica"] = pd.to_numeric(df.iloc[:,8], errors="coerce")

df["Data"] = pd.to_datetime(df["Data"], errors="coerce", dayfirst=True)
df["Ano"] = df["Data"].dt.year
df["Mes"] = df["Data"].dt.month
df["Dia"] = df["Data"].dt.day

df["Inicio"] = pd.to_datetime(df["Data"].dt.strftime('%Y-%m-%d') + ' ' + df["Inicio"].astype(str), errors="coerce")
df["Fim"] = pd.to_datetime(df["Data"].dt.strftime('%Y-%m-%d') + ' ' + df["Fim"].astype(str), errors="coerce")
df["DuracaoHoras"] = (df["Fim"] - df["Inicio"]).dt.total_seconds() / 3600
df["DuracaoHoras"] = df["DuracaoHoras"].fillna(0)

# ==========================
# 3. Criar Dashboard
# ==========================
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP,
                                               "https://use.fontawesome.com/releases/v5.15.4/css/all.css"])

# Dropdowns
anos_disponiveis = sorted(df["Ano"].dropna().unique())
meses_pt = ["Total","Janeiro","Fevereiro","Março","Abril","Maio","Junho",
            "Julho","Agosto","Setembro","Outubro","Novembro","Dezembro"]
meses_disponiveis = [{"label": m, "value": i} for i, m in enumerate(meses_pt)]
dias_disponiveis = [{"label": "Total", "value": "Total"}] + [{"label": d, "value": d} for d in range(1,32)]

# Ajuste altura dos filtros
controls = dbc.Row([
    dbc.Col(dcc.Dropdown(
        options=[{"label": y, "value": y} for y in anos_disponiveis],
        value=2025,
        id="ano-filter",
        style={"height":"30px"}
    ), width=2),
    dbc.Col(dcc.Dropdown(
        options=meses_disponiveis,
        value=0,
        id="mes-filter",
        style={"height":"30px"}
    ), width=2),
    dbc.Col(dcc.Dropdown(
        options=dias_disponiveis,
        value="Total",
        id="dia-filter",
        style={"height":"30px"}
    ), width=2),
], className="mb-2", style={"marginBottom":"5px"})

# Botões Hoje / Ontem - menores
filtros_rapidos = html.Div([
    dbc.Button("Hoje", id="btn-hoje", color="primary", outline=True, className="me-1",
               style={"padding":"4px 10px", "fontSize":"0.85rem"}),
    dbc.Button("Ontem", id="btn-ontem", color="primary", outline=True,
               style={"padding":"4px 10px", "fontSize":"0.85rem"}),
], style={"position": "absolute", "right": "10px", "top": "10px"})

# Container de cards de produção
cards_container = dbc.Row(id="cards-container", className="mt-2")

# Layout principal full screen
app.layout = dbc.Container([
    html.H2("Dashboard de Produção - Crystal Company", className="text-center my-2", style={"color":"#0B3D91"}),
    controls,
    filtros_rapidos,
    html.Hr(),

    # 1. Cards
    cards_container,

    # 2. Gráfico de barras
    dbc.Row([
        dbc.Col(
            dbc.Card([
                html.H5("Produção por Linha", className="text-center", style={"color":"#0B3D91"}),
                dcc.Graph(id="barra-linhas", style={"height":"100%", "width":"100%"})
            ], style={"border":"2px solid #0B3D91", "borderRadius":"12px",
                      "padding":"10px", "boxShadow":"2px 2px 8px rgba(0,0,0,0.1)", "height":"280px"})
        )
    ], className="mb-3"),

    # 3. Flex container: Donut + Motivo de Paradas
    dbc.Row([
        dbc.Col(
            dbc.Card([
                html.H5("Horas Rodando x Paradas", className="text-center", style={"color":"#0B3D91"}),
                dcc.Graph(id="donut-horas", style={"height":"100%", "width":"100%"}),
                html.Div([
                    html.Span(style={"display":"inline-block", "width":"15px", "height":"15px",
                                     "backgroundColor":"#0B3D91", "marginRight":"5px"}),
                    "Produtivo",
                    html.Span(style={"display":"inline-block", "width":"15px", "height":"15px",
                                     "backgroundColor":"#A9CCE3", "marginLeft":"20px", "marginRight":"5px"}),
                    "Paradas"
                ], className="text-center mt-2", style={"fontWeight":"bold", "color":"#0B3D91"})
            ], style={"border":"2px solid #0B3D91", "borderRadius":"12px",
                      "padding":"8px", "boxShadow":"2px 2px 8px rgba(0,0,0,0.1)", "height":"190px"})
        , width=6),
        dbc.Col(
            dbc.Card([
                html.H5("Motivos de Paradas", className="text-center", style={"color":"#0B3D91"}),
                dcc.Graph(id="motivo-paradas", style={"height":"100%", "width":"100%"})
            ], style={"border":"2px solid #0B3D91", "borderRadius":"12px",
                      "padding":"8px", "boxShadow":"2px 2px 8px rgba(0,0,0,0.1)", "height":"190px"})
        , width=6)
    ], className="mb-3")
], fluid=True, style={"padding":"10px", "height":"100vh", "overflow":"hidden"})

# ==========================
# Callback
# ==========================
@app.callback(
    Output("cards-container", "children"),
    Output("donut-horas", "figure"),
    Output("barra-linhas", "figure"),
    Output("motivo-paradas", "figure"),
    Input("ano-filter", "value"),
    Input("mes-filter", "value"),
    Input("dia-filter", "value"),
    Input("btn-hoje", "n_clicks"),
    Input("btn-ontem", "n_clicks"),
)
def atualizar_dashboard(ano, mes, dia, hoje_clicks, ontem_clicks):
    ctx = dash.callback_context
    dff = df.copy()
    hoje = datetime.today().date()
    ontem = hoje - timedelta(days=1)

    # ==========================
    # Aplicar filtros
    # ==========================
    if ctx.triggered:
        botao = ctx.triggered[0]["prop_id"].split(".")[0]
        if botao == "btn-hoje":
            dff = dff[dff["Data"].dt.date == hoje]
        elif botao == "btn-ontem":
            dff = dff[dff["Data"].dt.date == ontem]
        else:
            if ano is not None:
                dff = dff[dff["Ano"] == ano]
            if mes != 0:
                dff = dff[dff["Mes"] == mes]
            if dia != "Total":
                dff = dff[dff["Dia"] == dia]
    else:
        if ano is not None:
            dff = dff[dff["Ano"] == ano]
        if mes != 0:
            dff = dff[dff["Mes"] == mes]
        if dia != "Total":
            dff = dff[dff["Dia"] == dia]

    # ==========================
    # Cálculos principais
    # ==========================
    qtd_produzida = dff["QtdProduzida"].sum()
    qtd_rejeitada = dff["QtdRejeitada"].sum()
    total_horas = dff["DuracaoHoras"].sum()
    horas_paradas = dff.loc[dff.get("Ocorrencia").notna(), "DuracaoHoras"].sum()
    horas_produtivas = dff.loc[dff.get("Ocorrencia").isna(), "DuracaoHoras"].sum()
    meta_mensal = dff["QtdTeorica"].sum()

    # ==========================
    # Cards
    # ==========================
    valores = [
        (meta_mensal, "Qtd Teórica", "fas fa-cogs"),
        (qtd_produzida, "Qtd Produzida", "fas fa-industry"),
        (qtd_rejeitada, "Qtd Rejeitada", "fas fa-tools"),
        (total_horas, "Total Horas", "fas fa-clock"),
        (horas_produtivas, "Horas Produtivas", "fas fa-play-circle"),
        (horas_paradas, "Horas Paradas", "fas fa-ban"),
    ]

    cards = []
    for valor, texto, icone in valores:
        cards.append(
            dbc.Col(dbc.Card(
                dbc.CardBody([
                    html.Div([
                        html.I(className=icone, style={"fontSize":"18px", "color":"#0B3D91", "marginRight":"8px"}),
                        html.Div([
                            html.H6(f"{valor:,.0f}".replace(",", "."), style={"color":"#0B3D91", "margin":"0"}),
                            html.P(texto, style={"color":"#0B3D91", "margin":"0", "fontSize":"0.8rem"}),
                        ], style={"display":"inline-block", "verticalAlign":"middle"})
                    ], style={"display":"flex", "alignItems":"center"})
                ]),
                color="white",
                outline=True,
                style={
                    "border":"3px solid #0B3D91",
                    "borderRadius":"12px",
                    "boxShadow":"2px 2px 10px rgba(0,0,0,0.15)",
                    "padding":"10px",
                    "height":"auto"
                }
            ), width=2)
        )

    # ==========================
    # Donut atualizado
    # ==========================
    horas_produtivas = horas_produtivas or 0
    horas_paradas = horas_paradas or 0
    valores_donut = [horas_produtivas, horas_paradas]
    if sum(valores_donut) == 0:
        valores_donut = [1]
    labels = ["Rodando", "Paradas"] if sum(valores_donut) > 0 else ["Sem Dados"]
    cores_donut = ["#0B3D91", "#A9CCE3"] if sum(valores_donut) > 0 else ["#D3D3D3"]

    porcentagens = [f"{(v/sum(valores_donut)*100):.1f}%" for v in valores_donut]
    labels_com_porcentagem = [f"{l} ({p})" for l, p in zip(labels, porcentagens)]

    fig_donut = go.Figure(data=[go.Pie(
        labels=labels_com_porcentagem,
        values=valores_donut,
        hole=0.5,
        marker=dict(colors=cores_donut),
        textinfo='label',
        sort=False,
        direction='clockwise'
    )])
    fig_donut.update_layout(showlegend=False, margin=dict(l=5,r=5,t=5,b=5))

    # ==========================
    # Barras produção
    # ==========================
    if not dff.empty and "CodigoLinha" in dff.columns:
        barras_linhas = dff.groupby("CodigoLinha")["QtdProduzida"].sum().reset_index()
    else:
        barras_linhas = pd.DataFrame({"CodigoLinha": [], "QtdProduzida": []})
    fig_barras = go.Figure(data=[go.Bar(
        x=barras_linhas["CodigoLinha"],
        y=barras_linhas["QtdProduzida"],
        text=barras_linhas["QtdProduzida"].map(lambda x: f"{x:,.0f}".replace(",", ".")),
        textposition='auto',
        marker_color="#0B3D91"
    )])
    fig_barras.update_layout(
        xaxis_title="Linha",
        yaxis_title="Qtd Produzida",
        yaxis=dict(tickformat=','),
        plot_bgcolor='white',
        paper_bgcolor='white',
        margin=dict(l=40, r=40, t=40, b=40),
        xaxis=dict(tickmode="linear")
    )

    # ==========================
    # Gráfico motivo paradas
    # ==========================
    if not dff.empty and "Ocorrencia" in dff.columns:
        motivo_df = dff[dff["Ocorrencia"].notna()]
    else:
        motivo_df = pd.DataFrame()
    if not motivo_df.empty:
        motivo_group = motivo_df.groupby(["CodigoLinha", "Ocorrencia"])["DuracaoHoras"].sum().reset_index()
        motivo_group["HorasMinutos"] = motivo_group["DuracaoHoras"].apply(lambda x: f"{int(x)}h {int((x%1)*60)}m")
        fig_motivo = go.Figure()
        for linha in motivo_group["CodigoLinha"].unique():
            subset = motivo_group[motivo_group["CodigoLinha"]==linha].copy()
            y_labels = subset["Ocorrencia"].astype(str) + " - " + str(linha)
            fig_motivo.add_trace(go.Bar(
                y=y_labels,
                x=subset["DuracaoHoras"],
                text=subset["HorasMinutos"],
                textposition='outside',
                orientation='h',
                marker_color="#0B3D91",
                name=str(linha)
            ))
        fig_motivo.update_layout(
            barmode='stack',
            xaxis_title='Horas Paradas',
            yaxis_title='Motivo / Linha',
            plot_bgcolor='white',
            paper_bgcolor='white',
            margin=dict(l=40,r=40,t=40,b=40),
            height=190
        )
    else:
        fig_motivo = go.Figure()
        fig_motivo.update_layout(
            plot_bgcolor='white',
            paper_bgcolor='white',
            margin=dict(l=40,r=40,t=40,b=40),
            height=190
        )

    return cards, fig_donut, fig_barras, fig_motivo

# ==========================
# Executar
# ==========================
if __name__ == "__main__":
    webbrowser.open("http://127.0.0.1:8050/")
    app.run(debug=True)
