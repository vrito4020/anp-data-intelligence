from requests import structures
import dash
from dash import dcc, html
from dash.dependencies import Input, Output
import plotly.express as px
import pandas as pd
import os
import logging

# Ocultando os logs padrões excessivos do servidor de desenvolvimento Flask (Werkzeug)
log = logging.getLogger('werkzeug')
log.setLevel(logging.ERROR)

PROCESSED_FILE = 'processed_data/anp_vendas_master.csv'

app = dash.Dash(__name__, title="Dashboard Operacional | ANP")

# Dicionário auxiliar para mapeamento do campo textual para formato de data numérico
meses_map = {
    'JAN': '01', 'FEV': '02', 'MAR': '03', 'ABR': '04',
    'MAI': '05', 'JUN': '06', 'JUL': '07', 'AGO': '08',
    'SET': '09', 'OUT': '10', 'NOV': '11', 'DEZ': '12'
}

def get_data():
    """
    Carrega a base mestre previamente tratada pelas rotinas do ETL.
    Adiciona colunas padronizadas de Timestamp para apoiar renderizações cronológicas
    nos painéis evolutivos.
    """
    if not os.path.exists(PROCESSED_FILE):
        return pd.DataFrame()
    
    df = pd.read_csv(PROCESSED_FILE)
    if not df.empty:
        # Transformação on-the-fly: Geração de colunas datetime para uso do Plotly
        df['MÊS_NUM'] = df['MÊS'].map(meses_map)
        df['DATA'] = pd.to_datetime(df['ANO'].astype(str) + '-' + df['MÊS_NUM'] + '-01', errors='coerce')
    return df

# Recuperação preliminar dos dados processados para alimentar as opções dos filtros da UI
initial_df = get_data()
produtos_disponiveis = [{'label': 'Visão Consolidada (Todos os Produtos)', 'value': 'TOTAL'}]
regioes = [{'label': 'Regiões', 'value': 'TOTAL'}]
ano = [{'label':'Ano', 'value':'TOTAL'}]
if not initial_df.empty:
    produtos_disponiveis += [{'label': prod, 'value': prod} for prod in sorted(initial_df['PRODUTO'].unique())]
    regioes += [{'label': reg, 'value': reg} for reg in sorted(initial_df['GRANDE REGIÃO'].unique())]
    ano += [{'label': ano, 'value': ano} for ano in sorted(initial_df['ANO'].unique())]

# Definição Estrutural da Interface (Frontend Architecture)
app.layout = html.Div([
    html.H1("Centro de Comando: Histórico de Vendas de Derivados (ANP)", 
            style={'textAlign': 'center', 'color': '#2c3e50', 'fontFamily': 'Segoe UI, Arial'}),
    html.P("Fonte Analítica: Dados Abertos ANP | Engine rodando em Job Cron Quinzenal", 
           style={'textAlign': 'center', 'color': '#7f8c8d', 'fontFamily': 'Segoe UI, Arial'}),
    
    html.Div(id='last-update-text', style={'textAlign': 'center', 'marginBottom': '20px', 'fontWeight': 'bold', 'color': '#2980b9'}),
    # Filtro de Segmento Comercial (Região)
    html.Div([
        html.Label("Regiões:", style={'fontWeight': 'bold'}),
        dcc.Dropdown(
            id='regiao-dropdown',
            options=regioes,
            value='TOTAL',
            clearable=False,
            style={'width': '350px', 'marginLeft': '10px'},
            multi=True,
            closeOnSelect=False
        ),
        html.Label("Ano:", style={'fontWeight': 'bold', 'marginLeft': '20px'}),
        dcc.Dropdown(
            id='ano-dropdown',
            options=ano,
            value='TOTAL',
            clearable=False,
            style={'width': '350px'},
            multi=True,
            closeOnSelect=False
        )    
    ], style={'display': 'flex', 'alignItems': 'center', 'padding': '10px', 'backgroundColor': '#fff', 'borderRadius': '5px', 'boxShadow': '0 2px 4px rgba(0,0,0,0.1)', 'marginBottom': '10px'}),
    # Módulo Analítico Principal: Tendência e Sazonalidade
    html.Div([
        html.Div([
            html.Label("Filtro de Segmento Comercial (Produto):", style={'fontWeight': 'bold'}),
            dcc.Dropdown(
                id='produto-dropdown',
                options=produtos_disponiveis,
                value='TOTAL',
                clearable=False,
                style={'width': '350px'}
            ),
            html.Label("Granularidade Temporal:", style={'fontWeight': 'bold', 'marginLeft': '20px'}),
            dcc.RadioItems(
                id='agrupamento-radio',
                options=[
                    {'label': ' Agrupamento Anual', 'value': 'ANO'},
                    {'label': ' Quebra Mensal (Detalhada)', 'value': 'MES'}
                ],
                value='ANO',
                inline=True,
                style={'marginLeft': '10px'}
            )
        ], style={'display': 'flex', 'alignItems': 'center', 'padding': '10px', 'backgroundColor': '#fff', 'borderRadius': '5px', 'boxShadow': '0 2px 4px rgba(0,0,0,0.1)', 'marginBottom': '10px'}),
        
        dcc.Graph(id='vendas-evolucao-chart', style={'width': '100%'})
    ], style={'width': '100%', 'marginBottom': '30px'}),
    
    # Módulos Complementares: Visões de Quebra e Market Share Local
    html.Div([
        html.Div(dcc.Graph(id='vendas-produto-chart'), style={'flex': '1', 'minWidth': '30%'}),
        html.Div(dcc.Graph(id='vendas-regiao-chart'), style={'flex': '1', 'minWidth': '30%'}),
        html.Div(dcc.Graph(id='vendas-uf-chart'), style={'flex': '1', 'minWidth': '30%'})
    ], style={'display': 'flex', 'flexWrap': 'wrap', 'gap': '20px'}),
    
    # Engine de Atualização Automática (Hot Reload): Sincronizado com o Schedule de 14 dias
    dcc.Interval(
        id='auto-refresh-interval',
        interval=14 * 24 * 60 * 60 * 1000, 
        n_intervals=0
    )
], style={'padding': '30px', 'fontFamily': 'Segoe UI, Arial', 'backgroundColor': '#f5f6fa', 'minHeight': '100vh'})


@app.callback(
    [Output('vendas-evolucao-chart', 'figure'),
     Output('vendas-produto-chart', 'figure'),
     Output('vendas-regiao-chart', 'figure'),
     Output('vendas-uf-chart', 'figure'),
     Output('last-update-text', 'children')],
    [Input('produto-dropdown', 'value'),
    Input('regiao-dropdown', 'value'),
    Input('ano-dropdown','value'),
    Input('agrupamento-radio', 'value'),
    Input('auto-refresh-interval', 'n_intervals')]
)
def update_dashboard(produto_selecionado,regiao_selecionada,ano_selecionado, agrupamento, n):
    """
    Processo de Callback Interativo (Reatividade Web).
    Essa função atua como um controller, filtrando a base analítica consolidada em 
    memória toda vez que há interação da UI com os inputs (dropdown, radio ou reload automático) 
    e devolve os painéis renderizados pelo Plotly.
    """
    df = get_data()
    
    # Fallback/Tratativa defensiva: Caso o pipeline de dados ainda não tenha terminado seu primeiro processamento
    if df.empty:
        return dash.no_update, dash.no_update, dash.no_update, dash.no_update, "⚠️ Infraestrutura em aguardo: Nenhum dado foi indexado ainda pelo pipeline."
        
    try:
        # -- LÓGICA DE GERAÇÃO: PAINEL EVOLUTIVO --
        df_evolucao = df.copy()
        if produto_selecionado != 'TOTAL':
            df_evolucao = df_evolucao[df_evolucao['PRODUTO'] == produto_selecionado]
            
        if  regiao_selecionada != 'TOTAL':
            df_evolucao = df_evolucao[df_evolucao['GRANDE REGIÃO'] == regiao_selecionada]

        if  ano_selecionado != 'TOTAL':
            df_evolucao = df_evolucao[df_evolucao['ANO'] == ano_selecionado]

        if agrupamento == 'ANO':
            vendas_evol = df_evolucao.groupby('ANO')['VENDAS'].sum().reset_index()
            fig1 = px.line(vendas_evol, x='ANO', y='VENDAS', 
                           title=f'Histórico de Demandas ({produto_selecionado})', markers=True,
                           labels={'VENDAS': 'Volume Operacionado (m³)', 'ANO': 'Período Base'})
        else:
            vendas_evol = df_evolucao.groupby('DATA')['VENDAS'].sum().reset_index()
            fig1 = px.line(vendas_evol, x='DATA', y='VENDAS', 
                           title=f'Visão Sazonal Detalhada por Mês ({produto_selecionado})',
                           labels={'VENDAS': 'Volume Operacionado (m³)', 'DATA': 'Linha do Tempo'})
            
        fig1.update_layout(template='plotly_white', margin=dict(l=40, r=40, t=40, b=40))
        
        # -- LÓGICA DE GERAÇÃO: COMPARATIVO DE PRODUTOS --
        vendas_produto = df.groupby('PRODUTO')['VENDAS'].sum().reset_index().sort_values('VENDAS', ascending=False)
        fig2 = px.bar(vendas_produto, x='PRODUTO', y='VENDAS', 
                      title='Consolidado do Market Share por Produto', color='PRODUTO',
                      labels={'VENDAS': 'Total Operacionado (m³)'})
        fig2.update_layout(template='plotly_white', margin=dict(l=40, r=40, t=40, b=40), xaxis_tickangle=-45, showlegend=False)
        
        # -- LÓGICA DE GERAÇÃO: DENSIDADE REGIONAL --
        vendas_regiao = df.groupby('GRANDE REGIÃO')['VENDAS'].sum().reset_index()
        fig3 = px.pie(vendas_regiao, values='VENDAS', names='GRANDE REGIÃO', 
                      title='Concentração Geográfica do Volume Comercial', hole=0.3)
        fig3.update_layout(template='plotly_white', margin=dict(l=40, r=40, t=40, b=40))
        
        # -- LÓGICA DE GERAÇÃO: RANKING ESTADUAL (UF) --
        vendas_uf = df.groupby('UNIDADE DA FEDERAÇÃO')['VENDAS'].sum().reset_index().sort_values('VENDAS', ascending=False)
        fig4 = px.bar(vendas_uf, x='UNIDADE DA FEDERAÇÃO', y='VENDAS', 
                      title='Ranking de Distribuição: Volume por Estado (UF)', color='VENDAS',
                      color_continuous_scale='Blues')
        fig4.update_layout(template='plotly_white', margin=dict(l=40, r=40, t=40, b=40), xaxis_tickangle=-45)
        
        # Check de Pulso para sinalizar sanidade do sistema para o usuário da aplicação
        current_time = pd.Timestamp.now().strftime('%d/%m/%Y às %H:%M:%S')
        status_text = f"✅ Datacenter Sincronizado | Engine Dashboard atualizada às: {current_time}"
        
        return fig1, fig2, fig3, fig4, status_text
        
    except Exception as e:
        print(f"[ERRO DE RENDERIZAÇÃO] O sistema encontrou falhas ao repintar os gráficos da UI. Stacktrace: {e}")
        return dash.no_update, dash.no_update, dash.no_update, dash.no_update, f"❌ Erro Crítico UI: Impossível formatar pacote de dados de visualização: {str(e)}"

def run_dashboard():
    """
    Expõe o serviço local de visualização da DashApp via protocolo HTTP padrão 
    nas configurações de rede estabelecidas.
    """
    print("[INFO] Web App Instanciado e Rodando. O ambiente de visualização operacional está exposto e liberado no servidor local.")
    print("      -> Acessar Painel: http://127.0.0.1:8050")
    
    # Inicia o servidor web interno com debugger desligado para não estourar threads na arquitetura background
    app.run(debug=False, port=8050, host='0.0.0.0')
