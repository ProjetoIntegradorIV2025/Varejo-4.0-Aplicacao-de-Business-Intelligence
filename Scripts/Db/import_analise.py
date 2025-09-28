import os
import json
import psycopg2
from dotenv import load_dotenv
from psycopg2 import extras
from datetime import date

def carregar_credenciais_db():
    """Carrega as credenciais do banco de dados a partir do arquivo .env."""
    load_dotenv()
    db_config = {
        "host": os.getenv("DB_HOST"),
        "port": os.getenv("DB_PORT"),
        "dbname": os.getenv("DB_NAME"),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
    }
    if not all(db_config.values()):
        raise ValueError("Certifique-se de que todas as variáveis de ambiente (DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD) estão definidas no arquivo .env.")
    return db_config

def conectar_db(db_config):
    """Estabelece a conexão com o banco de dados PostgreSQL."""
    try:
        conn = psycopg2.connect(**db_config)
        print("Conexão com o PostgreSQL estabelecida com sucesso!")
        return conn
    except psycopg2.OperationalError as e:
        print(f"Erro ao conectar ao banco de dados: {e}")
        return None

# A função importar_analise_vendas_receita não precisa de alteração, pois os dados novos não estão neste arquivo.
def importar_analise_vendas_receita(caminho_arquivo: str, conn):
    """
    Lê o JSON de vendas/receita e o distribui em várias tabelas.
    """
    try:
        with open(caminho_arquivo, 'r', encoding='utf-8') as f:
            dados = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"Erro ao ler o arquivo de análise de vendas/receita: {e}")
        return

    cur = conn.cursor()
    try:
        # Tabela: analise_vendas_receita_geral
        visao_geral = dados['visao_geral']
        dados_gerais = [(date.today(), visao_geral['total_vendas'], visao_geral['total_itens_vendidos'], dados['desempenho_por_periodo']['ticket_medio_por_transacao'])]
        extras.execute_values(
            cur,
            "INSERT INTO analise_vendas_receita_geral (data_importacao, total_vendas, total_itens_vendidos, ticket_medio_geral) VALUES %s ON CONFLICT (data_importacao) DO UPDATE SET total_vendas = EXCLUDED.total_vendas, total_itens_vendidos = EXCLUDED.total_itens_vendidos, ticket_medio_geral = EXCLUDED.ticket_medio_geral",
            dados_gerais
        )

        # Tabela: analise_vendas_por_pagamento
        pagamentos = visao_geral['distribuicao_pagamento']
        tickets_medios = visao_geral['ticket_medio_por_pagamento']
        dados_pagamentos = [(p, pagamentos[p]['total_arrecadado'], pagamentos[p]['percentual'], tickets_medios[p]) for p in pagamentos.keys()]
        extras.execute_values(
            cur,
            "INSERT INTO analise_vendas_por_pagamento (forma_pagamento, total_arrecadado, percentual, ticket_medio) VALUES %s ON CONFLICT (forma_pagamento) DO UPDATE SET total_arrecadado = EXCLUDED.total_arrecadado, percentual = EXCLUDED.percentual, ticket_medio = EXCLUDED.ticket_medio",
            dados_pagamentos
        )
        
        # Tabela: analise_receita_por_produto
        receita_por_produto = visao_geral['receita_por_produto']
        dados_produtos = [(int(p), receita_por_produto[p]) for p in receita_por_produto.keys()]
        extras.execute_values(
            cur,
            "INSERT INTO analise_receita_por_produto (id_produto, receita) VALUES %s ON CONFLICT (id_produto) DO UPDATE SET receita = EXCLUDED.receita",
            dados_produtos
        )
        
        # Tabela: analise_vendas_mensal
        vendas_mensais = dados['desempenho_por_periodo']['vendas_mensais']
        dados_mensais = [(m, vendas_mensais[m]) for m in vendas_mensais.keys()]
        extras.execute_values(
            cur,
            "INSERT INTO analise_vendas_mensal (mes, vendas_total) VALUES %s ON CONFLICT (mes) DO UPDATE SET vendas_total = EXCLUDED.vendas_total",
            dados_mensais
        )
        
        # Tabela: analise_vendas_por_dia_semana
        vendas_por_dia = dados['desempenho_por_periodo']['vendas_por_dia_da_semana']
        dados_por_dia = [(d, vendas_por_dia[d]) for d in vendas_por_dia.keys()]
        extras.execute_values(
            cur,
            "INSERT INTO analise_vendas_por_dia_semana (dia_semana, vendas_total) VALUES %s ON CONFLICT (dia_semana) DO UPDATE SET vendas_total = EXCLUDED.vendas_total",
            dados_por_dia
        )

        conn.commit()
        print("Análise de vendas/receita importada com sucesso para as tabelas correspondentes.")
    except psycopg2.Error as e:
        conn.rollback()
        print(f"Erro ao inserir dados da análise de vendas/receita: {e}")
    finally:
        cur.close()


def importar_analise_estoque_vendas(caminho_arquivo: str, conn):
    """
    Lê o JSON de análise de estoque/vendas e o distribui em várias tabelas.
    INCLUI: low_marcas_por_receita
    """
    try:
        with open(caminho_arquivo, 'r', encoding='utf-8') as f:
            dados = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"Erro ao ler o arquivo de análise de estoque/vendas: {e}")
        return

    cur = conn.cursor()
    try:
        # Tabela: analise_estoque_rotatividade
        rotatividade = []
        for p in dados['relacao_estoque_vendas']['produtos_alta_rotatividade']:
            rotatividade.append((p['nome_produto'], p['marca_produto'], p['total_vendido'], p['quantidade_em_estoque'], p['taxa_rotatividade'], 'alta'))
        for p in dados['relacao_estoque_vendas']['produtos_baixa_rotatividade']:
            rotatividade.append((p['nome_produto'], p['marca_produto'], p['total_vendido'], p['quantidade_em_estoque'], p['taxa_rotatividade'], 'baixa'))
        extras.execute_values(
            cur,
            "INSERT INTO analise_estoque_rotatividade (nome_produto, marca_produto, total_vendido, quantidade_em_estoque, taxa_rotatividade, tipo_rotatividade) VALUES %s ON CONFLICT DO NOTHING",
            rotatividade
        )

        # Tabela: analise_receita_por_categoria
        categorias = dados['analise_receita']['top_categorias_por_receita']
        dados_categorias = [(c['categoria'], c['total_vendido'], c['receita_total']) for c in categorias]
        extras.execute_values(
            cur,
            "INSERT INTO analise_receita_por_categoria (categoria, total_vendido, receita_total) VALUES %s ON CONFLICT (categoria) DO UPDATE SET total_vendido = EXCLUDED.total_vendido, receita_total = EXCLUDED.receita_total",
            dados_categorias
        )
        
        # Tabela: analise_receita_por_marca (INCLUINDO LOW MARCAS)
        marcas_top = dados['analise_receita']['top_marcas_por_receita']
        marcas_low = dados['analise_receita']['low_marcas_por_receita'] # NOVO: Captura o ranking Low
        
        # Junta os dois dicionários. Se houver chaves iguais, o valor do 'low' será usado, mas o valor de 'receita' é o mesmo.
        todas_marcas = {**marcas_top, **marcas_low} 
        
        dados_marcas = [(m, todas_marcas[m]) for m in todas_marcas.keys()]
        extras.execute_values(
            cur,
            "INSERT INTO analise_receita_por_marca (marca, receita) VALUES %s ON CONFLICT (marca) DO UPDATE SET receita = EXCLUDED.receita",
            dados_marcas
        )

        conn.commit()
        print("Análise de estoque/vendas (incluindo Low Marcas) importada com sucesso para as tabelas correspondentes.")
    except psycopg2.Error as e:
        conn.rollback()
        print(f"Erro ao inserir dados da análise de estoque/vendas: {e}")
    finally:
        cur.close()


def importar_analise_despesas_lucratividade(caminho_arquivo: str, conn):
    """
    Lê o JSON de despesas/lucratividade e o distribui em várias tabelas.
    INCLUI: cpv_mensal
    """
    try:
        with open(caminho_arquivo, 'r', encoding='utf-8') as f:
            dados = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"Erro ao ler o arquivo de análise de despesas/lucratividade: {e}")
        return

    cur = conn.cursor()
    try:
        # Tabela: analise_despesas_por_categoria
        despesas_cat = dados['estrutura_de_custos']['distribuicao_percentual_por_categoria']
        dados_despesas_cat = [(c, despesas_cat[c]['valor'], despesas_cat[c]['percentual']) for c in despesas_cat.keys()]
        extras.execute_values(
            cur,
            "INSERT INTO analise_despesas_por_categoria (categoria, valor, percentual) VALUES %s ON CONFLICT (categoria) DO UPDATE SET valor = EXCLUDED.valor, percentual = EXCLUDED.percentual",
            dados_despesas_cat
        )

        # Tabela: analise_despesas_mensal
        despesas_mensais = dados['estrutura_de_custos']['despesas_mensais']
        dados_despesas_mensal = [(m, despesas_mensais[m]) for m in despesas_mensais.keys()]
        extras.execute_values(
            cur,
            "INSERT INTO analise_despesas_mensal (mes, total_despesas) VALUES %s ON CONFLICT (mes) DO UPDATE SET total_despesas = EXCLUDED.total_despesas",
            dados_despesas_mensal
        )
        
        # Tabela: analise_lucro_mensal
        lucro_bruto = dados['analise_lucratividade']['lucro_bruto_mensal']
        lucro_liquido = dados['analise_lucratividade']['lucro_liquido_mensal']
        cpv_mensal = dados['estrutura_de_custos']['cpv_mensal'] # NOVO: Captura o CPV
        
        dados_lucro_mensal = [(m, lucro_bruto[m], lucro_liquido[m], cpv_mensal[m]) for m in lucro_bruto.keys()]
        extras.execute_values(
            cur,
            "INSERT INTO analise_lucro_mensal (mes, lucro_bruto, lucro_liquido, cpv) VALUES %s ON CONFLICT (mes) DO UPDATE SET lucro_bruto = EXCLUDED.lucro_bruto, lucro_liquido = EXCLUDED.lucro_liquido, cpv = EXCLUDED.cpv",
            dados_lucro_mensal
        )
        
        # Tabela: analise_margem_lucro_por_produto
        margem_produto = dados['analise_lucratividade']['margem_lucro_por_produto']
        dados_margem_produto = [(int(p), margem_produto[p]) for p in margem_produto.keys()]
        extras.execute_values(
            cur,
            "INSERT INTO analise_margem_lucro_por_produto (id_produto, margem) VALUES %s ON CONFLICT (id_produto) DO UPDATE SET margem = EXCLUDED.margem",
            dados_margem_produto
        )

        # Tabela: analise_margem_lucro_por_categoria
        margem_categoria = dados['analise_lucratividade']['margem_lucro_por_categoria']
        dados_margem_categoria = [(c, margem_categoria[c]) for c in margem_categoria.keys()]
        extras.execute_values(
            cur,
            "INSERT INTO analise_margem_lucro_por_categoria (categoria, margem) VALUES %s ON CONFLICT (categoria) DO UPDATE SET margem = EXCLUDED.margem",
            dados_margem_categoria
        )
        
        # Tabela: analise_lucro_por_dia_semana
        lucro_dia = dados['analise_lucratividade']['lucro_por_dia_da_semana']
        dados_lucro_dia = [(d, lucro_dia[d]) for d in lucro_dia.keys()]
        extras.execute_values(
            cur,
            "INSERT INTO analise_lucro_por_dia_semana (dia_semana, lucro) VALUES %s ON CONFLICT (dia_semana) DO UPDATE SET lucro = EXCLUDED.lucro",
            dados_lucro_dia
        )
        conn.commit()
        print("Análise de despesas/lucratividade (incluindo CPV) importada com sucesso para as tabelas correspondentes.")
    except psycopg2.Error as e:
        conn.rollback()
        print(f"Erro ao inserir dados da análise de despesas/lucratividade: {e}")
    finally:
        cur.close()


# --- Configuração dos Arquivos de Análise (Via .env) ---
load_dotenv()
arquivos_de_analise = [
    {"caminho_arquivo": os.getenv("ANALISE_LUCRATIVIDADE_PATH"), "funcao": importar_analise_despesas_lucratividade},
    {"caminho_arquivo": os.getenv("ANALISE_ESTOQUE_PATH"), "funcao": importar_analise_estoque_vendas},
    {"caminho_arquivo": os.getenv("ANALISE_VENDAS_PATH"), "funcao": importar_analise_vendas_receita},
]

if __name__ == "__main__":
    print("--- Iniciando o processo de envio de dados de análise para o PostgreSQL ---")
        
    conn = None
    try:
        db_config = carregar_credenciais_db()
        conn = conectar_db(db_config)
        if conn:
            for item in arquivos_de_analise:
                print(f"\nIniciando importação de análise: {os.path.basename(item['caminho_arquivo'])}")
                item['funcao'](item['caminho_arquivo'], conn)

    except Exception as e:
        print(f"Ocorreu um erro geral: {e}")
    finally:
        if conn:
            conn.close()
            print("\nConexão com o PostgreSQL fechada.")
    
    print("--- Processo de envio concluído ---")