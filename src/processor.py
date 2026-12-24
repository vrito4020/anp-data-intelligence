import os
import shutil
from datetime import datetime

import pandas as pd

PROCESSED_FILE = "processed_data/anp_vendas_master.csv"
ARCHIVE_DIR = "input_data/archive"
EXPECTED_COLS = ["ANO", "MÊS", "GRANDE REGIÃO", "UNIDADE DA FEDERAÇÃO", "PRODUTO", "VENDAS"]


def _log(msg: str) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def process_file(file_path: str) -> bool:
    """Valida, limpa e consolida os dados da ANP na base mestre com escrita atômica."""
    _log(f"[INFO] Processando arquivo: {file_path}")
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    os.makedirs("processed_data", exist_ok=True)
    tmp_out = f"{PROCESSED_FILE}.tmp"

    try:
        df = pd.read_csv(file_path, sep=";", decimal=",", encoding="utf-8-sig")
        if df.empty:
            _log("[AVISO] Arquivo recebido está vazio. Base atual preservada.")
            return False

        df.columns = [c.strip().upper() for c in df.columns]
        missing_cols = [col for col in EXPECTED_COLS if col not in df.columns]
        if missing_cols:
            _log(f"[ERRO] Schema inválido. Colunas ausentes: {missing_cols}")
            return False

        df = df[EXPECTED_COLS].copy()
        df["ANO"] = pd.to_numeric(df["ANO"], errors="coerce")
        df["VENDAS"] = pd.to_numeric(df["VENDAS"], errors="coerce").fillna(0.0)
        df["MÊS"] = df["MÊS"].astype(str).str.strip().str.upper()
        df["GRANDE REGIÃO"] = df["GRANDE REGIÃO"].astype(str).str.strip().str.upper()
        df["UNIDADE DA FEDERAÇÃO"] = df["UNIDADE DA FEDERAÇÃO"].astype(str).str.strip().str.upper()
        df["PRODUTO"] = df["PRODUTO"].astype(str).str.strip().str.upper()
        df = df.dropna(subset=["ANO"]).copy()
        df["ANO"] = df["ANO"].astype(int)

        if df.empty:
            _log("[AVISO] Nenhum registro válido após limpeza. Base atual preservada.")
            return False

        # Escrita atômica para nunca deixar o dashboard lendo arquivo parcial
        df.to_csv(tmp_out, index=False)
        os.replace(tmp_out, PROCESSED_FILE)
        _log(f"[SUCESSO] {len(df):,} registros consolidados ({df['ANO'].min()}–{df['ANO'].max()}) -> {PROCESSED_FILE}")

        # Arquivamento do lote bruto (rastreabilidade)
        dest_path = os.path.join(ARCHIVE_DIR, os.path.basename(file_path))
        if os.path.exists(dest_path):
            os.remove(dest_path)
        shutil.move(file_path, dest_path)
        _log(f"[INFO] Lote bruto arquivado em {dest_path}")
        return True

    except Exception as e:
        if os.path.exists(tmp_out):
            os.remove(tmp_out)
        _log(f"[ERRO CRÍTICO] Falha ao processar {file_path}: {e}")
        return False
