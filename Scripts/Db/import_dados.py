import os
import json
import psycopg2
from dotenv import load_dotenv
import pandas as pd
from psycopg2 import extras

def carregar_credenciais_db():
    """
    Carrega as credenciais do banco de dados a partir do arquivo .env.
    
    Returns:
        dict: Um dicionário com as credenciais do banco de dados.
        
    Raises:
        ValueError: Se alguma variável de ambiente necessária não estiver definida.
    """
    load_dotenv()
    db_config = {
        "host": os.getenv("DB_HOST"),
        "port": os.getenv("DB_PORT"),
        "dbname": os.getenv("DB_NAME"),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
    }
    # Verifica se todas as credenciais foram carregadas com sucesso.
    if not all(db_config.values()):
        raise ValueError("Certifique-se de que todas as variáveis de ambiente (DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD) estão definidas no arquivo .env.")
    return db_config

def conectar_db(db_config):
    """
    Estabelece uma conexão com o banco de dados PostgreSQL.
    
    Args:
        db_config (dict): Dicionário contendo as credenciais de conexão.
        
    Returns:
        psycopg2.connection: O objeto de conexão, ou None em caso de falha.
    """
    try:
        conn = psycopg2.connect(**db_config)
        print("Conexão com o PostgreSQL estabelecida com sucesso!")
        return conn
    except psycopg2.OperationalError as e:
        print(f"Erro ao conectar ao banco de dados: {e}")
        return None

def limpar_tabela(conn, nome_tabela: str):
    """
    Limpa todos os dados de uma tabela usando TRUNCATE para um reset completo e rápido.
    
    Args:
        conn (psycopg2.connection): O objeto de conexão com o banco de dados.
        nome_tabela (str): O nome da tabela a ser limpa.
    """
    try:
        cur = conn.cursor()
        # TRUNCATE é mais rápido que DELETE e reinicia sequências de auto-incremento.
        cur.execute(f"TRUNCATE TABLE {nome_tabela} RESTART IDENTITY CASCADE;")
        conn.commit()
        print(f"Tabela '{nome_tabela}' limpa com sucesso.")
    except psycopg2.Error as e:
        conn.rollback() # Desfaz a operação em caso de erro.
        print(f"Erro ao limpar a tabela '{nome_tabela}': {e}")
    finally:
        if 'cur' in locals() and cur:
            cur.close()

def enviar_dados_para_db(caminho_arquivo_json: str, nome_tabela: str, conn):
    """
    Lê um arquivo JSON, converte-o para um DataFrame do Pandas e insere
    os dados em uma tabela PostgreSQL em lotes para otimizar a performance.

    Args:
        caminho_arquivo_json (str): O caminho para o arquivo JSON de origem.
        nome_tabela (str): O nome da tabela de destino no banco de dados.
        conn (psycopg2.connection): O objeto de conexão com o banco de dados.
    """
    try:
        # Carrega os dados do arquivo JSON.
        with open(caminho_arquivo_json, 'r', encoding='utf-8') as f:
            dados = json.load(f)
    except FileNotFoundError:
        print(f"Erro: Arquivo não encontrado em {caminho_arquivo_json}")
        return
    except json.JSONDecodeError:
        print(f"Erro: Não foi possível decodificar o JSON do arquivo {caminho_arquivo_json}")
        return

    if not dados:
        print(f"Aviso: O arquivo {caminho_arquivo_json} está vazio. Nenhum dado para inserir.")
        return

    # Validação do formato dos dados.
    if not isinstance(dados, list) or not all(isinstance(item, dict) for item in dados):
        print(f"Erro: O formato dos dados em {caminho_arquivo_json} não é uma lista de dicionários.")
        return

    # Converte os dados para um DataFrame do Pandas para facilitar a manipulação.
    df = pd.DataFrame(dados)
    cur = conn.cursor()

    try:
        # 1. Alinhamento de Colunas
        # Obtém os nomes das colunas da tabela do banco de dados para garantir a ordem correta.
        cur.execute(f"SELECT column_name FROM information_schema.columns WHERE table_name = '{nome_tabela}' ORDER BY ordinal_position")
        db_columns = [row[0] for row in cur.fetchall()]
        
        # Reordena o DataFrame para corresponder à ordem das colunas do banco de dados.
        # 'fill_value=None' garante que colunas ausentes no JSON sejam tratadas corretamente.
        df = df.reindex(columns=db_columns, fill_value=None)
        
        # 2. Inserção de Dados em Lotes
        batch_size = 1000
        total_registros = len(df)
        registros_inseridos = 0
        
        print(f"Total de {total_registros} registros a serem processados.")

        # Itera sobre o DataFrame em lotes (chunks).
        for i in range(0, total_registros, batch_size):
            batch_df = df.iloc[i:i + batch_size]
            # Converte o lote do DataFrame em uma lista de tuplas para a inserção em massa.
            dados_para_inserir = [tuple(row) for row in batch_df.values]

            try:
                # Usa `psycopg2.extras.execute_values` para uma inserção em massa eficiente.
                extras.execute_values(
                    cur,
                    f"INSERT INTO {nome_tabela} ({', '.join(db_columns)}) VALUES %s ON CONFLICT DO NOTHING",
                    dados_para_inserir
                )
                conn.commit() # Confirma a transação do lote.
                registros_inseridos += len(dados_para_inserir)
                print(f"Lote {i//batch_size + 1} de {len(dados_para_inserir)} registros enviado com sucesso. Total: {registros_inseridos}/{total_registros}")
            except psycopg2.Error as e:
                # Em caso de erro em um lote, desfaz a transação do lote e interrompe o processo.
                conn.rollback()
                print(f"Erro no Lote {i//batch_size + 1} do arquivo '{caminho_arquivo_json}': {e}")
                print(f"O problema pode estar em um dos registros entre a linha {i} e {i + batch_size - 1} do seu JSON.")
                break

    except psycopg2.Error as e:
        conn.rollback()
        print(f"Erro ao inserir dados na tabela '{nome_tabela}' do arquivo '{caminho_arquivo_json}': {e}")
    finally:
        if 'cur' in locals() and cur:
            cur.close()

def processar_arquivos(arquivos_e_tabelas: list):
    """
    Processa uma lista de arquivos JSON e os envia para suas tabelas
    correspondentes no PostgreSQL, gerenciando a conexão.

    Args:
        arquivos_e_tabelas (list): Lista de dicionários, onde cada um contém
                                  o 'caminho_arquivo' JSON e o 'nome_tabela' de destino.
    """
    try:
        # Carrega as credenciais e tenta conectar ao banco de dados.
        db_config = carregar_credenciais_db()
        conn = conectar_db(db_config)
        if not conn:
            return

        # Itera sobre a lista de arquivos/tabelas para processar cada um.
        for item in arquivos_e_tabelas:
            caminho_arquivo = item.get('caminho_arquivo')
            nome_tabela = item.get('nome_tabela')

            # Pula itens de configuração inválidos ou arquivos inexistentes.
            if not caminho_arquivo or not nome_tabela:
                print("Aviso: Item de configuração inválido na lista de arquivos. Ignorando.")
                continue
            
            if not os.path.exists(caminho_arquivo):
                print(f"Aviso: Arquivo '{caminho_arquivo}' não encontrado. Pulando.")
                continue
            
            print(f"\n--- Processando arquivo: {caminho_arquivo} -> Tabela: {nome_tabela} ---")
            
            # Limpa a tabela antes de cada nova importação para evitar duplicatas.
            limpar_tabela(conn, nome_tabela)
            
            # Envia os dados para o banco de dados.
            enviar_dados_para_db(caminho_arquivo, nome_tabela, conn)

    except Exception as e:
        print(f"Ocorreu um erro geral: {e}")
    finally:
        # Garante que a conexão com o banco de dados seja fechada no final, mesmo em caso de erro.
        if 'conn' in locals() and conn is not None:
            conn.close()
            print("\nConexão com o PostgreSQL fechada.")

# --- Configuração do Script e Ponto de Entrada ---
if __name__ == "__main__":
    # Carrega o .env antes de usar as variáveis para garantir que o script funcione corretamente.
    load_dotenv()
    
    arquivos_para_enviar = [
        {"caminho_arquivo": os.getenv("ESTOQUE_JSON_PATH"), "nome_tabela": "estoque"},
        {"caminho_arquivo": os.getenv("VENDAS_JSON_PATH"), "nome_tabela": "vendas"},
        {"caminho_arquivo": os.getenv("DESPESAS_JSON_PATH"), "nome_tabela": "despesas"},
        {"caminho_arquivo": os.getenv("SENSORES_JSON_PATH"), "nome_tabela": "sensores_iot"},
    ]

    print("--- Iniciando o processo de envio de dados para o PostgreSQL ---")
    processar_arquivos(arquivos_para_enviar)
    print("--- Processo de envio concluído ---")