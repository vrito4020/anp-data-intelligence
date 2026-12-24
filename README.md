<img alt="ANP — Data Pipeline Automation (1990–2026)" src="img/anp_banner.png"/>

# Data Pipeline Automation — Dados Abertos ANP (1990–2026)

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Dash](https://img.shields.io/badge/Dash-Plotly-0284c7?logo=plotly&logoColor=white)](https://dash.plotly.com/)
[![TimesFM](https://img.shields.io/badge/Google-TimesFM%203.0-10b981)](https://github.com/google-research/timesfm)
[![Pandas](https://img.shields.io/badge/Pandas-ETL-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)

Pipeline automatizado **End-to-End** de Engenharia de Dados e *Forecasting* que extrai, valida, transforma, arquiva e disponibiliza em um **dashboard interativo em 4 abas** a série histórica oficial de vendas de derivados de petróleo e etanol da **Agência Nacional do Petróleo, Gás Natural e Biocombustíveis (ANP)** (`1990–10/2026`, **`95.472` registros** e **`4,09 bilhões de m³`** acumulados).

---

## 1.0. Objetivo & Problema Resolvido

Acompanhar manualmente planilhas públicas atualizadas periodicamente pela ANP é lento e sujeito a erro humano (encoding brasileiro, separadores `;`/`,`, arquivos parciais). Este projeto substitui o processo manual por um serviço **autônomo em container Docker** que:

- Coleta e valida os dados oficiais automaticamente a cada **14 dias**;
- Preserva a base em produção usando **escrita atômica** (sem nunca expor arquivos incompletos);
- Entrega análises exploratórias, sazonais e de **previsão de demanda *zero-shot* (Google TimesFM 3.0)** prontas para tomada de decisão.

---

## 2.0. Arquitetura e O Que Foi Feito em Cada Módulo

```mermaid
flowchart LR
    A["Dados Abertos ANP (CSV Oficial)"] -->|GET HTTP a cada 14 dias| B["src/fetcher.py (Staging + escrita atômica)"]
    B --> C["src/processor.py (Schema, limpeza & archive)"]
    C --> D["processed_data/anp_vendas_master.csv"]
    C --> E["input_data/archive/ (Rastreabilidade)"]
    D --> F["src/reporter.py (Dash + Plotly — 4 abas)"]
    D -.-> H["scripts/run_timesfm_forecast.py (Local)"]
    H -.-> I["forecasts/timesfm_forecast.json (~20 KB)"]
    I --> F
    G["main.py (Orquestrador + Schedule)"] --> B
    G --> F
```

| Arquivo | Responsabilidade Técnica |
| :--- | :--- |
| **[`main.py`](main.py)** | Orquestra carga inicial síncrona, thread daemon de agendamento quinzenal (`schedule`, **14 dias**) e servidor web Dash em paralelo, com timestamps e `flush=True`. |
| **[`src/fetcher.py`](src/fetcher.py)** | Faz ingestão HTTP com timeout defensivo (`45s`), valida tamanho mínimo do payload (`> 10 KB`) e grava via arquivo temporário (`.tmp` → `os.replace`) para evitar corrupção em quedas de rede. |
| **[`src/processor.py`](src/processor.py)** | Lê CSV no padrão brasileiro (`sep=';'`, `decimal=','`, `encoding='utf-8-sig'`), valida schema obrigatório (`ANO`, `MÊS`, `GRANDE REGIÃO`, `UNIDADE DA FEDERAÇÃO`, `PRODUTO`, `VENDAS`), padroniza textos/tipos, consolida em `processed_data/anp_vendas_master.csv` (escrita atômica) e arquiva o lote bruto em `input_data/archive/`. |
| **[`src/reporter.py`](src/reporter.py)** | Dashboard **Dash + Plotly** (tema escuro, porta `8050`, `debug=False`) com filtros `multi=True` corrigidos (`.isin(...)`), 4 KPIs dinâmicos, botão *Limpar filtros*, 4 abas responsivas e exportação CSV. |
| **[`scripts/run_timesfm_forecast.py`](scripts/run_timesfm_forecast.py)** | Roda localmente o **Google TimesFM 3.0 (`google/timesfm-3.0-pytorch`)** em modo *zero-shot*, executa o backtest de `2025` e gera um JSON leve em `forecasts/timesfm_forecast.json` — mantendo a imagem Docker leve (sem PyTorch em produção). |
| **[`Dockerfile`](Dockerfile)** | Imagem `python:3.12-slim` com **`PYTHONUNBUFFERED=1`** e **`PYTHONDONTWRITEBYTECODE=1`**, garantindo logs em tempo real no painel de hospedagem. |

---

## 3.0. Principais Insights Encontrados nos Dados (`1990–10/2026`)

- **Crescimento estrutural:** o volume anual saltou de **`73,0 mi m³` (`1990`)** para **`159,8 mi m³` (`2025`)** — alta acumulada de **`+118,9%`**, com média de **`109,7 mi m³`** nos 36 anos completos.
- **Choque pandêmico & retomada:** a pandemia derrubou a demanda em **`-5,97%` (`2020`)**, seguida por retomada contínua até **`+2,39%` (`2025`)**. *(Os dados de `2026` exibidos em linha tracejada cobrem `10 meses` parciais: `135,8 mi m³`.)*

<p align="center">
  <img alt="Evolução histórica e YoY ANP" src="img/anp_evolucao_anual.png" />
</p>

- **Concentração por produto e região:** **`Óleo Diesel` (`41,3%`)**, **`Gasolina C` (`26,8%`)** e **`GLP` (`11,0%`)** somam quase **80%** do volume nacional. O **Sudeste** concentra **`47,5%`** (`SP: 28,2%`, `MG: 11,0%`, `PR: 7,6%`, `RJ: 6,4%`, `RS: 6,2%`).

<p align="center">
  <img alt="Market Share por produto e região" src="img/anp_produtos_regioes.png" />
</p>

- **Ciclo Otto & Sazonalidade mensal:** o heatmap evidencia picos claros de **Gasolina de Aviação** em `DEZ/JAN` (`120–124`), **Óleo Diesel** no 2º semestre (`JUL–OUT`, safra e logística, índice `105–110`), **Etanol/Gasolina C** em `DEZ` (`111–113`) e vale generalizado em `FEV` (mês mais curto, `88–94`).

<p align="center">
  <img alt="Ciclo Otto e sazonalidade mensal" src="img/anp_ciclo_otto_sazonalidade.png" />
</p>

---

## 4.0. Previsão de Demanda — Google TimesFM 3.0 (*Zero-Shot*)

Backtest nos **12 meses completos de `2025`** utilizando apenas `1990–2024` como contexto (`420 meses`), sem nenhum treinamento específico no dataset, comparado ao baseline sazonal (*mesmo mês de 2024*):

| Série | Seasonal Naive (`MAPE`) | **TimesFM 3.0 (`MAPE`)** | Ganho | Vencedor |
| :--- | ---: | ---: | ---: | :--- |
| **Total Brasil** | 2,65% | **`1,89%`** | `-0,76 pp` | **TimesFM 3.0** |
| **Óleo Diesel** | 3,67% | **`2,68%`** | `-0,99 pp` | **TimesFM 3.0** |
| **Gasolina C** | 4,69% | **`4,22%`** | `-0,47 pp` | **TimesFM 3.0** |
| **Etanol Hidratado** | **`2,93%`** | 3,00% | `+0,07 pp` | Seasonal Naive *(empate técnico)* |
| **GLP** | 2,60% | **`2,51%`** | `-0,09 pp` | **TimesFM 3.0** |
| **Querosene de Aviação** | 5,76% | **`2,76%`** | **`-3,00 pp`** | **TimesFM 3.0** |

> Em média, para o **Total Brasil**, cada `100` milhões de m³ vendidos em 2025 tiveram erro de apenas **`±1,89` milhão de m³**. Para **`11/2026 → 10/2027`**, o modelo projeta **`166,1 mi m³`** no Total Brasil e **`7,9 mi m³`** em Querosene de Aviação.

<p align="center">
  <img alt="Projeção 12 meses Google TimesFM 3.0" src="img/anp_timesfm_forecast.png" />
</p>

---

## 5.0. As 4 Abas do Dashboard Interativo

1. **Visão Geral:** 4 KPIs dinâmicos, evolução anual/mensal (destacando ano parcial), market share horizontal por produto (mantendo produtos menores legíveis), donut regional centralizado e ranking completo das **27 UFs** (todos os rótulos visíveis).
2. **Análises Avançadas:** crescimento **YoY** (somente anos completos), disputa **Ciclo Otto** (`Gasolina C` vs `Etanol Hidratado`), **heatmap de sazonalidade** (`Mês × Produto`) e evolução dos **Top 5 Estados**.
3. **Previsão (TimesFM 3.0):** seletor de série, KPIs de `MAPE`, gráfico de **projeção 12 meses com faixa `p10–p90`**, gráfico de **backtest 2025** e tabela resumo.
4. **Dados & Exportação:** `DataTable` interativa (ordenação, paginação e busca por coluna) com botão de **download CSV** do recorte filtrado.

---

## 6.0. Estrutura do Repositório

```text
data_pipeline_automation/
├── main.py                      # Orquestrador (carga inicial + schedule 14 dias + Dash)
├── src/
│   ├── fetcher.py               # Extração HTTP da ANP com escrita atômica
│   ├── processor.py             # Validação de schema, limpeza e arquivamento
│   └── reporter.py              # Dashboard Dash + Plotly (4 abas, tema escuro)
├── scripts/
│   └── run_timesfm_forecast.py  # Projeção zero-shot local com Google TimesFM 3.0
├── forecasts/
│   └── timesfm_forecast.json    # Backtest 2025 e projeção 12m (p10–p90)
├── img/                         # Banner institucional ANP e gráficos do README
├── Dockerfile                   # Python 3.12-slim com PYTHONUNBUFFERED=1
├── requirements.txt
└── README.md
```

---

## 7.0. Como Executar

### Via Docker (recomendado)
```bash
docker build -t anp-pipeline .
docker run -d -p 8050:8050 --name anp-pipeline anp-pipeline
```
Acesse em [http://localhost:8050](http://localhost:8050).

### Localmente com Python
```bash
pip install -r requirements.txt
python main.py
```

### Atualizando as previsões com Google TimesFM 3.0 (opcional, local)
```bash
pip install "timesfm[torch]"
python scripts/run_timesfm_forecast.py
```

---

**Autor:** Victor Bechelli — [LinkedIn](https://www.linkedin.com/in/victor-bechelli-weiszflog-giorgi/) • [GitHub](https://github.com/vrito4020)
