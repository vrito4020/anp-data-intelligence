import threading
import time
from datetime import datetime, timedelta

import schedule

from src.fetcher import download_anp_data
from src.processor import process_file
from src.reporter import run_dashboard

UPDATE_INTERVAL_DAYS = 14


def _log(msg: str) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def job_update_data() -> None:
    """Orquestra o ciclo quinzenal de extração e transformação dos dados abertos da ANP."""
    _log("[INFO] Iniciando ciclo de ingestão automatizada de dados da ANP...")
    file_path = download_anp_data()
    if file_path:
        process_file(file_path)
    next_run = (datetime.now() + timedelta(days=UPDATE_INTERVAL_DAYS)).strftime("%Y-%m-%d %H:%M:%S")
    _log(f"[INFO] Próximo ciclo agendado para: {next_run}")


def run_schedule() -> None:
    """Monitora o agendador em background (thread daemon)."""
    while True:
        schedule.run_pending()
        time.sleep(30)


def main() -> None:
    """Entrypoint do pipeline: carga inicial, agendamento quinzenal e dashboard Dash."""
    print("\n" + "=" * 64, flush=True)
    print("  DATA PIPELINE AUTOMATION — DADOS ABERTOS ANP (1990–2026)", flush=True)
    print("=" * 64 + "\n", flush=True)

    # Carga inicial síncrona para garantir que o dashboard suba já populado
    job_update_data()

    # Agendamento contínuo a cada 14 dias
    schedule.every(UPDATE_INTERVAL_DAYS).days.do(job_update_data)
    scheduler_thread = threading.Thread(target=run_schedule, daemon=True)
    scheduler_thread.start()

    # Dashboard Dash + Plotly
    dash_thread = threading.Thread(target=run_dashboard, daemon=True)
    dash_thread.start()

    _log(f"[SUCESSO] Pipeline ativo com auto-atualização a cada {UPDATE_INTERVAL_DAYS} dias.")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        _log("[AVISO] Encerramento solicitado (CTRL+C). Finalizando serviços...")

    _log("[SUCESSO] Aplicação encerrada.")


if __name__ == "__main__":
    main()
