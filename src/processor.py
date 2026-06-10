import pandas as pd
import os
import shutil

PROCESSED_FILE = 'processed_data/anp_vendas_master.csv'
ARCHIVE_DIR = 'input_data/archive'

def process_file(file_path):
    """
    Realiza o processamento e a padronização dos dados de vendas da ANP.
    O fluxo inclui leitura do arquivo, validação estrutural, limpeza dos tipos
    e consolidação na base de dados mestre.
    """
    print(f"[INFO] Iniciando o processamento do arquivo: {file_path}")
    
    # Cria o diretório de arquivamento caso não exista
    if not os.path.exists(ARCHIVE_DIR):
        os.makedirs(ARCHIVE_DIR)
        
    try:
        # Extração: Carrega os dados brutos considerando os padrões brasileiros 
        # (separador de coluna ';' e delimitador decimal ','). 
        # A codificação utf-8-sig garante a remoção do Byte Order Mark (BOM).
        df = pd.read_csv(file_path, sep=';', decimal=',', encoding='utf-8-sig')
            
        if df.empty:
            print("[AVISO] Operação cancelada: O arquivo analisado está vazio.")
            return

        # Validação Estrutural: Verifica a integridade do schema de dados 
        # garantindo que todas as colunas essenciais estejam presentes.
        expected_cols = ['ANO', 'MÊS', 'GRANDE REGIÃO', 'UNIDADE DA FEDERAÇÃO', 'PRODUTO', 'VENDAS']
        missing_cols = [col for col in expected_cols if col not in df.columns]
        
        if missing_cols:
            print(f"[ERRO] Falha estrutural. Colunas ausentes: {missing_cols}. Colunas detectadas: {df.columns.tolist()}")
            return
                
        # Transformação: Assegura a consistência dos tipos de dados numéricos. 
        # Valores inválidos na métrica de vendas são normalizados preenchendo as falhas com zero.
        df['VENDAS'] = pd.to_numeric(df['VENDAS'], errors='coerce').fillna(0)
        
        if df.empty:
            print("[AVISO] Operação cancelada: Não restaram registros válidos após o processo de limpeza.")
            return

        # Consolidação: Garante a existência do repositório destino e armazena os dados processados.
        # Adota-se a estratégia de substituição completa (Full Load) para garantir a sincronia 
        # com os arquivos massivos da ANP, prevenindo duplicidade nos históricos consolidados.
        if not os.path.exists('processed_data'):
            os.makedirs('processed_data')
            
        df.to_csv(PROCESSED_FILE, index=False)
        print(f"[SUCESSO] Processamento concluído: {len(df)} registros processados e integrados à base mestre.")
        
        # Backup e Governança: Move o arquivo fonte para um diretório histórico seguro (cold storage),
        # garantindo a rastreabilidade e limpando a área de staging.
        filename = os.path.basename(file_path)
        dest_path = os.path.join(ARCHIVE_DIR, filename)
        
        if os.path.exists(dest_path):
            os.remove(dest_path)
            
        shutil.move(file_path, dest_path)
        print(f"[INFO] Governança de arquivos: O lote original foi arquivado com sucesso em {dest_path}")
        
    except Exception as e:
        print(f"[ERRO CRÍTICO] Ocorreu uma exceção não tratada ao processar o arquivo {file_path}. Detalhes técnicos: {str(e)}")
