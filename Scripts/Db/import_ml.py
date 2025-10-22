import json
import psycopg2
import os
from dotenv import load_dotenv
from datetime import datetime

# Carrega as variáveis do arquivo .env
load_dotenv()

# --- Configurações do Banco de Dados e Caminhos dos Arquivos ---

# Configurações do Banco
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT") 
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")

# Caminhos dos arquivos de previsão (lidos do .env)
# Certifique-se de que estas variáveis estão definidas no seu .env!
CAMINHO_DESPESAS = os.getenv("CAMINHO_JSON_DESPESAS_PREV")
CAMINHO_VENDAS = os.getenv("CAMINHO_JSON_VENDAS_PREV")

def carregar_json(caminho):
    """Carrega dados do arquivo JSON de previsão."""
    if not caminho or not os.path.exists(caminho):
        print(f"Erro: Caminho do arquivo JSON não encontrado ou vazio: {caminho}")
        return None
    try:
        with open(caminho, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Erro ao ler ou decodificar o arquivo JSON em {caminho}: {e}")
        return None

def conectar_db():
    """Conecta ao banco de dados PostgreSQL."""
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        return conn
    except psycopg2.Error as e:
        print(f"Erro ao conectar ao PostgreSQL: {e}")
        return None

def inserir_previsao(cursor, despesas_data, vendas_data):
    """
    Insere o resumo geral na tabela previsao_geral e retorna o id_previsao.
    """
    # Adiciona o dia 01 para formato DATE (assumindo que mes_previsao está em YYYY-MM)
    mes_previsao = vendas_data['mes_previsao'] + '-01' 
    
    # 1. Dados para previsao_geral
    despesa_geral = despesas_data['despesa_prevista_geral']
    vendas_total = vendas_data['vendas_previstas_total']
    quantidade_total = vendas_data['quantidade_sapatos_prevista_total']

    # SQL para inserir na tabela principal (ON CONFLICT para evitar duplicação)
    sql = """
    INSERT INTO previsao_geral (mes_previsao, despesa_prevista_geral, vendas_previstas_total, quantidade_sapatos_prevista_total)
    VALUES (%s, %s, %s, %s)
    ON CONFLICT (mes_previsao) DO UPDATE 
    SET 
        despesa_prevista_geral = EXCLUDED.despesa_prevista_geral,
        vendas_previstas_total = EXCLUDED.vendas_previstas_total,
        quantidade_sapatos_prevista_total = EXCLUDED.quantidade_sapatos_prevista_total,
        data_carga = CURRENT_TIMESTAMP
    RETURNING id_previsao;
    """
    
    # Executa a inserção/atualização e recupera o ID
    cursor.execute(sql, (mes_previsao, despesa_geral, vendas_total, quantidade_total))
    id_previsao = cursor.fetchone()[0]
    
    return id_previsao

def inserir_detalhes_despesas(cursor, id_previsao, despesas_data):
    """
    Insere os detalhes das despesas por conta.
    """
    detalhes = despesas_data['detalhe_por_conta']
    
    print(f"Inserindo {len(detalhes)} detalhes de despesas...")
    
    # Limpa dados antigos relacionados a esta previsão
    cursor.execute("DELETE FROM previsao_despesas_detalhe WHERE id_previsao = %s;", (id_previsao,))
    
    sql = """
    INSERT INTO previsao_despesas_detalhe (id_previsao, conta, valor_previsto)
    VALUES (%s, %s, %s);
    """
    
    for conta, valor in detalhes.items():
        cursor.execute(sql, (id_previsao, conta, valor))
        
def inserir_detalhes_vendas(cursor, id_previsao, vendas_data):
    """
    Insere os detalhes das vendas por categoria e as top marcas.
    """
    detalhes = vendas_data['detalhes_de_distribuicao']
    
    # --- Inserção de Categoria ---
    categorias = detalhes.get('previsao_por_categoria', [])
    print(f"Inserindo {len(categorias)} categorias de vendas...")
    cursor.execute("DELETE FROM previsao_vendas_categoria WHERE id_previsao = %s;", (id_previsao,))
    
    sql_cat = """
    INSERT INTO previsao_vendas_categoria (id_previsao, categoria, faturamento_previsto, quantidade_prevista)
    VALUES (%s, %s, %s, %s);
    """
    for item in categorias:
        cursor.execute(sql_cat, (
            id_previsao, 
            item['categoria'], 
            item['faturamento_previsto'], 
            item['quantidade_prevista']
        ))

    # --- Inserção de Marcas ---
    marcas = detalhes.get('top_5_marcas_faturamento_previsto', [])
    print(f"Inserindo {len(marcas)} marcas de vendas...")
    cursor.execute("DELETE FROM previsao_vendas_marcas WHERE id_previsao = %s;", (id_previsao,))
    
    sql_marca = """
    INSERT INTO previsao_vendas_marcas (id_previsao, marca, percentual_historico, faturamento_previsto)
    VALUES (%s, %s, %s, %s);
    """
    for item in marcas:
        cursor.execute(sql_marca, (
            id_previsao, 
            item['marca'], 
            item['percentual_historico'], 
            item['faturamento_previsto']
        ))


def main():
    """Função principal para coordenar o carregamento e envio dos dados."""
    
    print("--- 📥 Iniciando Envio de Previsões para o PostgreSQL ---")
    
    # 1. Carregar JSONs
    despesas_data = carregar_json(CAMINHO_DESPESAS)
    vendas_data = carregar_json(CAMINHO_VENDAS)
    
    if not despesas_data or not vendas_data:
        print("🚫 Falha ao carregar um ou ambos os arquivos JSON. Verifique os caminhos no .env.")
        return

    # 2. Conectar ao BD
    conn = conectar_db()
    if not conn:
        return

    try:
        cursor = conn.cursor()
        
        # 3. Inserir Resumo Geral e Obter ID
        id_previsao = inserir_previsao(cursor, despesas_data, vendas_data)
        print(f"✅ Previsão de {vendas_data['mes_previsao']} carregada no resumo geral. ID: {id_previsao}")

        # 4. Inserir Detalhes (Quebra Relacional)
        inserir_detalhes_despesas(cursor, id_previsao, despesas_data)
        inserir_detalhes_vendas(cursor, id_previsao, vendas_data)
        
        # 5. Commit
        conn.commit()
        print("🎉 Todos os dados foram enviados e a transação foi confirmada com sucesso.")

    except Exception as e:
        print(f"🛑 Erro durante a transação de banco de dados: {e}")
        conn.rollback()
        print("🔙 Transação desfeita (rollback).")
    finally:
        conn.close()
        print("Conexão com o banco de dados fechada.")

if __name__ == "__main__":
    main()