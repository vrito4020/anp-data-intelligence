import requests
import os

ANP_URL = 'https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/vdpb/vendas-derivados-petroleo-e-etanol/vendas-combustiveis-m3-1990-2025.csv'
DOWNLOAD_DESTINATION = 'input_data/anp_data.csv'

def download_anp_data():
    """
    Responsável por estabelecer a conexão HTTP com a base de dados abertos da ANP 
    e realizar a extração do arquivo bruto em formato CSV (Data Ingestion).
    O artefato resultante é alocado na camada de staging 'input_data'.
    
    Retorna o caminho absoluto do arquivo extraído ou None em caso de falhas de rede.
    """
    print(f"[INFO] Estabelecendo conexão para ingestão do dataset oficial da ANP: {ANP_URL}")
    
    # Validação e criação da camada de staging caso seja inexistente
    if not os.path.exists('input_data'):
        os.makedirs('input_data')
        
    try:
        # Request HTTP: Aplica um timeout defensivo de 30s para não travar a esteira em caso de instabilidade na fonte
        response = requests.get(ANP_URL, timeout=30)
        
        # Validação de Status Code: Lança exceção automaticamente em caso de código de resposta da série 4xx/5xx
        response.raise_for_status()
        
        # Persistência Local: Grava a stream de bytes da requisição diretamente no diretório estipulado
        with open(DOWNLOAD_DESTINATION, 'wb') as f:
            f.write(response.content)
            
        print(f"[SUCESSO] Ingestão HTTP concluída. Arquivo alocado na área de staging: {DOWNLOAD_DESTINATION}")
        return DOWNLOAD_DESTINATION
        
    except Exception as e:
        print(f"[ERRO DE REDE] Interrupção não esperada no processo de Extração. A API da ANP pode estar instável. Detalhe técnico: {str(e)}")
        return None
