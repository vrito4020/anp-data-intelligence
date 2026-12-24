# Data Pipeline Automation — Dados Abertos ANP (1990–2026)

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Dash](https://img.shields.io/badge/Dash-Plotly-0284c7?logo=plotly&logoColor=white)](https://dash.plotly.com/)
[![Pandas](https://img.shields.io/badge/Pandas-ETL-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)

Pipeline automatizado **End-to-End** que extrai, valida, transforma, arquiva e disponibiliza em um **dashboard interativo** a série histórica oficial de vendas de combustíveis no Brasil da **Agência Nacional do Petróleo (ANP)** (`1990–2026`, **> 4,0 bilhões de m³** acumulados).

---

## Arquitetura do Pipeline

```mermaid
flowchart LR
    A["Dados Abertos ANP (CSV Oficial)"] -->|GET HTTP a cada 14 dias| B["src/fetcher.py (Staging + escrita atômica)"]
    B --> C["src/processor.py (Validação de Schema & Limpeza)"]
    C --> D["processed_data/anp_vendas_master.csv"]
    C --> E["input_data/archive/ (Rastreabilidade)"]
    D --> F["src/reporter.py (Dashboard Dash + Plotly)"]
    G["main.py (Orquestrador + Schedule)"] --> B
    G --> F
```

---

## Funcionalidades & Análises

- **Ingestão automatizada e resiliente (`src/fetcher.py`):** download periódico quinzenal com timeout defensivo, checagem de tamanho mínimo e **escrita atômica** (`.tmp` → `os.replace`) para nunca corromper a base servida pelo dashboard.
- **ETL & Governança (`src/processor.py`):** tratamento de padrão brasileiro (`;`, `,`, `utf-8-sig`), validação de schema obrigatório (`ANO`, `MÊS`, `GRANDE REGIÃO`, `UNIDADE DA FEDERAÇÃO`, `PRODUTO`, `VENDAS`) e arquivamento automático do lote bruto.
- **Logs em tempo real no Docker (`Dockerfile` + `main.py`):** `PYTHONUNBUFFERED=1` e timestamps explícitos com `flush=True` exibindo cada ciclo e a data da próxima atualização.
- **Dashboard executivo em 4 abas (`src/reporter.py`):**
  1. **Visão Geral:** KPIs dinâmicos, evolução anual/mensal (destacando ano parcial em linha tracejada), market share horizontal por produto, distribuição regional em donut e ranking completo das **27 UFs**.
  2. **Análises Avançadas:** variação percentual **YoY** (anos completos), **disputa Ciclo Otto** (`Gasolina C` vs `Etanol Hidratado`), **heatmap de sazonalidade** (`Mês × Produto`, índice base 100) e evolução dos **Top 5 Estados**.
  3. **Previsão (Google TimesFM 3.0):** backtest *zero-shot* em `2025` (12 meses, histórico `1990–2024`) vs *Seasonal Naive* e projeção para os **próximos 12 meses com intervalo `p10–p90`** servida a partir de JSON leve (`forecasts/timesfm_forecast.json`, sem pesar a imagem Docker com PyTorch).
  4. **Dados & Exportação:** tabela interativa filtrável/ordenável com **download CSV** do recorte selecionado.

---

## Resumo dos Dados (Snapshot `1990–2026`)

- **Volume total:** ~`4,00 bilhões de m³` (`94 mil+` registros mensais)
- **Produtos monitorados (8):** `Óleo Diesel` (`41,2%`), `Gasolina C` (`26,8%`), `GLP` (`11,1%`), `Etanol Hidratado`, `Óleo Combustível`, `Querosene de Aviação`, `Querosene Iluminante` e `Gasolina de Aviação`
- **Cobertura geográfica:** 5 Grandes Regiões e **27 Unidades da Federação** (`SP` lidera com `28,2%`, `MG` `11,0%`, `PR` `7,6%`)

---

## Previsão de Demanda — Google TimesFM 3.0 (Zero-Shot)

Backtest nos **12 meses completos de `2025`** usando apenas `1990–2024` como contexto (`scripts/run_timesfm_forecast.py`):

| Série | Seasonal Naive (`MAPE`) | **TimesFM 3.0 (`MAPE`)** | Ganho |
| :--- | ---: | ---: | ---: |
| **Total Brasil** | 2,65% | **`1,89%`** | `-0,76 pp` |
| **Óleo Diesel** | 3,67% | **`2,68%`** | `-0,99 pp` |
| **Gasolina C** | 4,69% | **`4,22%`** | `-0,47 pp` |
| **Etanol Hidratado** | 2,93% | 3,00% | `+0,07 pp` |
| **GLP** | 2,60% | **`2,51%`** | `-0,09 pp` |
| **Querosene de Aviação** | 5,76% | **`2,76%`** | `-3,00 pp` |

---

## Estrutura do Projeto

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
├── Dockerfile                   # Imagem Python 3.12-slim com PYTHONUNBUFFERED=1
├── requirements.txt
└── README.md
```

---

## Como Executar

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

---

**Autor:** Victor Bechelli — [LinkedIn](https://www.linkedin.com/in/victor-bechelli-weiszflog-giorgi/) • [GitHub](https://github.com/vrito4020)
