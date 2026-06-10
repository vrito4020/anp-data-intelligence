import time
import threading
import schedule
from src.fetcher import download_anp_data
from src.processor import process_file
from src.reporter import run_dashboard

def job_update_data():
    """
    Orquestra a rotina quinzenal de atualização dos dados abertos da ANP.
    O fluxo de extração e transformação é disparado sequencialmente.
    """
    print("[INFO] Iniciando ciclo de ingestão automatizada de dados da ANP...")
    file_path = download_anp_data()
    if file_path:
        process_file(file_path)

def run_schedule():
    """
    Processo contínuo em background (daemon) dedicado a monitorar 
    o relógio interno e disparar as rotinas agendadas (schedule) no momento correto.
    """
    while True:
        schedule.run_pending()
        time.sleep(1)

def main():
    """
    Ponto de entrada (Entrypoint) principal do Pipeline de Dados.
    Responsável por orquestrar threads concorrentes para garantir 
    o processamento contínuo em background juntamente com o consumo visual (Dashboard).
    """
    print("\n" + "="*60)
    print(" STARTING DATA PIPELINE - DADOS ABERTOS ANP")
    print("="*60 + "\n")
    
    print("[INFO] Inicializando a arquitetura do sistema...")
    
    # Orquestração: Agendar o processo de ETL para execução cíclica (a cada 14 dias)
    schedule.every(14).days.do(job_update_data)
    
    # Bootstrapping: Forçar o primeiro ciclo da carga completa imediatamente ao subir o sistema
    job_update_data()
    
    # Concorrência: Inicia o gerenciador de agendamentos numa thread dedicada e não-bloqueante
    scheduler_thread = threading.Thread(target=run_schedule, daemon=True)
    scheduler_thread.start()
    
    # Apresentação Visual: Levanta o serviço web (Dashboard Dash) em uma thread separada
    dash_thread = threading.Thread(target=run_dashboard, daemon=True)
    dash_thread.start()
    
    print("\n[SUCESSO] Pipeline ativado! Sistema consumindo dados abertos da ANP.")
    print("[INFO] Configurado mecanismo de auto-atualização num ciclo de 14 dias.")
    print("[INFO] Pressione CTRL+C a qualquer momento para interromper a execução gracefully.\n")
    
    try:
        # Loop principal (Main Thread): Responsável unicamente por manter a aplicação no ar
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[AVISO] Sinal de interrupção (CTRL+C) interceptado. Iniciando desligamento seguro (graceful shutdown)...")
        
    print("[SUCESSO] Todos os serviços encerrados. Fim do ciclo de vida da aplicação.")

if __name__ == "__main__":
    main()
