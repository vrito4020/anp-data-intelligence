import os
from datetime import datetime

import requests

ANP_URL = (
    "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/"
    "vdpb/vendas-derivados-petroleo-e-etanol/vendas-combustiveis-m3-1990-2025.csv"
)
DOWNLOAD_DESTINATION = "input_data/anp_data.csv"


def _log(msg: str) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def download_anp_data() -> str | None:
    """Baixa o CSV oficial de vendas de combustíveis da ANP com escrita atômica.

    Retorna o caminho local do arquivo baixado ou None em caso de erro de rede.
    """
    _log(f"[INFO] Conectando à fonte oficial da ANP: {ANP_URL}")
    os.makedirs("input_data", exist_ok=True)
    tmp_path = f"{DOWNLOAD_DESTINATION}.tmp"

    try:
        response = requests.get(ANP_URL, timeout=45)
        response.raise_for_status()

        if len(response.content) < 10_000:
            _log(f"[AVISO] Download suspeitamente pequeno ({len(response.content)} bytes). Abortando substituição.")
            return None

        with open(tmp_path, "wb") as f:
            f.write(response.content)
        os.replace(tmp_path, DOWNLOAD_DESTINATION)

        size_mb = len(response.content) / (1024 * 1024)
        _log(f"[SUCESSO] Ingestão concluída ({size_mb:.2f} MB) -> {DOWNLOAD_DESTINATION}")
        return DOWNLOAD_DESTINATION

    except Exception as e:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        _log(f"[ERRO DE REDE] Falha na extração da ANP: {e}")
        return None
