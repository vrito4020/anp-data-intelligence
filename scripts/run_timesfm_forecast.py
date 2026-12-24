"""Gera o backtest (2025) e a projeção de 12 meses com Google TimesFM 3.0 (zero-shot).

Execução local (não requer PyTorch dentro do container Docker da aplicação web):
    pip install "timesfm[torch]"
    python scripts/run_timesfm_forecast.py

Salva um JSON leve (~20 KB) em `forecasts/timesfm_forecast.json` consumido pela
aba "Previsão (TimesFM 3.0)" do dashboard Dash.
"""

import json
import os
import sys
import time
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import timesfm

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
from src.fetcher import download_anp_data
from src.processor import process_file

MESES_MAP = {
    "JAN": "01", "FEV": "02", "MAR": "03", "ABR": "04",
    "MAI": "05", "JUN": "06", "JUL": "07", "AGO": "08",
    "SET": "09", "OUT": "10", "NOV": "11", "DEZ": "12",
}
OUT_PATH = os.path.join(BASE_DIR, "forecasts", "timesfm_forecast.json")


def _metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    mae = float(np.mean(np.abs(y_true - y_pred)))
    rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
    mape = float(np.mean(np.abs(y_true - y_pred) / np.maximum(y_true, 1.0)) * 100)
    return {"mae": round(mae, 0), "rmse": round(rmse, 0), "mape": round(mape, 2)}


def main() -> None:
    t0 = time.time()
    os.chdir(BASE_DIR)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)

    # Atualiza base oficial da ANP antes de gerar a projeção
    fp = download_anp_data()
    if fp:
        process_file(fp)

    df = pd.read_csv(os.path.join(BASE_DIR, "processed_data", "anp_vendas_master.csv"))
    df["MÊS_NUM"] = df["MÊS"].map(MESES_MAP)
    df["DATA"] = pd.to_datetime(df["ANO"].astype(str) + "-" + df["MÊS_NUM"] + "-01", errors="coerce")
    df = df.dropna(subset=["DATA"])

    series_defs = [
        ("TOTAL BRASIL", df),
        ("ÓLEO DIESEL", df[df["PRODUTO"] == "ÓLEO DIESEL"]),
        ("GASOLINA C", df[df["PRODUTO"] == "GASOLINA C"]),
        ("ETANOL HIDRATADO", df[df["PRODUTO"] == "ETANOL HIDRATADO"]),
        ("GLP", df[df["PRODUTO"] == "GLP"]),
        ("QUEROSENE DE AVIAÇÃO", df[df["PRODUTO"] == "QUEROSENE DE AVIAÇÃO"]),
    ]

    model = timesfm.TimesFM3Forecaster.from_pretrained("google/timesfm-3.0-pytorch", device="cpu")
    items = []

    for name, sub in series_defs:
        s = sub.groupby("DATA")["VENDAS"].sum().sort_index()
        tr = s[s.index < "2025-01-01"]
        te = s[(s.index >= "2025-01-01") & (s.index <= "2025-12-31")]
        y_true = te.values.astype(float)
        y_naive = tr.values[-12:].astype(float)

        out_bt = model.predict(
            context=tr.values.astype(np.float32),
            horizon=12,
            return_quantiles=True,
            make_positive=True,
            sort_quantiles=True,
        )
        y_tfm = np.asarray(out_bt.forecast, dtype=float).ravel()[:12]
        m_naive = _metrics(y_true, y_naive)
        m_tfm = _metrics(y_true, y_tfm)

        out_fut = model.predict(
            context=s.values.astype(np.float32),
            horizon=12,
            return_quantiles=True,
            make_positive=True,
            sort_quantiles=True,
        )
        yf = np.asarray(out_fut.forecast, dtype=float).ravel()[:12]
        q_arr = np.asarray(out_fut.quantiles, dtype=float)  # (12, 9): p10..p90
        p10 = q_arr[:, 0]
        p90 = q_arr[:, 8]

        hist_tail = s.iloc[-24:]
        fut_dates = pd.date_range(s.index.max() + pd.offsets.MonthBegin(1), periods=12, freq="MS")

        items.append({
            "series": name,
            "last_actual_date": str(s.index.max().date()),
            "backtest_2025": {
                "dates": [str(d.date()) for d in te.index],
                "actual": [round(float(v), 0) for v in y_true],
                "naive": [round(float(v), 0) for v in y_naive],
                "timesfm": [round(float(v), 0) for v in y_tfm],
                "naive_metrics": m_naive,
                "timesfm_metrics": m_tfm,
            },
            "forecast_next_12m": {
                "hist_dates": [str(d.date()) for d in hist_tail.index],
                "hist_values": [round(float(v), 0) for v in hist_tail.values],
                "dates": [str(d.date()) for d in fut_dates],
                "point": [round(float(v), 0) for v in yf],
                "p10": [round(float(v), 0) for v in p10],
                "p90": [round(float(v), 0) for v in p90],
            },
        })
        print(f"{name:<22} | última={s.index.max().strftime('%Y-%m')} | Naive={m_naive['mape']:.2f}% | TimesFM={m_tfm['mape']:.2f}%", flush=True)

    payload = {
        "model": "google/timesfm-3.0-pytorch (zero-shot)",
        "generated_at": pd.Timestamp.now().strftime("%d/%m/%Y às %H:%M"),
        "series": items,
    }
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"\nSalvo em {OUT_PATH} ({time.time() - t0:.1f}s)", flush=True)


if __name__ == "__main__":
    main()
