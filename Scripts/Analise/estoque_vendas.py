import pandas as pd
import json
import os

def analisar_estoque_vendas_completo(caminho_estoque: str, caminho_vendas: str, caminho_saida: str, n_top: int = 5):
    """
    Realiza uma análise combinada aprofundada dos dados de estoque e vendas,
    incluindo rankings de desempenho, rotatividade de estoque e análise ABC.
    """
    try:
        # 1. Carregamento e Validação dos Arquivos
        if not os.path.exists(caminho_estoque):
            print(f"Erro: O arquivo de estoque não foi encontrado em '{caminho_estoque}'.")
            return
        if not os.path.exists(caminho_vendas):
            print(f"Erro: O arquivo de vendas não foi encontrado em '{caminho_vendas}'.")
            return

        df_estoque = pd.read_json(caminho_estoque)
        df_vendas = pd.read_json(caminho_vendas)

        # 2. Mescla e Pré-processamento dos Dados
        df_analise = pd.merge(df_estoque, df_vendas, on='id_produto', how='outer')
        df_analise['quantidade_vendida'] = df_analise['quantidade_vendida'].fillna(0).astype(int)
        df_analise['receita_total'] = df_analise['quantidade_vendida'] * df_analise['preco_unitario']
        
        df_produto_agregado = df_analise.groupby('id_produto').agg(
            nome_produto=('nome_produto', 'first'),
            marca_produto=('marca_produto', 'first'),
            categoria=('categoria', 'first'),
            quantidade_em_estoque=('quantidade_em_estoque', 'first'),
            total_vendido=('quantidade_vendida', 'sum'),
            receita_total=('receita_total', 'sum')
        ).reset_index()

        # --- 3. Análise de Vendas e Receita ---
        print("Realizando análise de receita...")

        # Encontra os N produtos com maior receita.
        top_receita_produtos = df_produto_agregado.sort_values(by='receita_total', ascending=False).head(n_top)
        top_receita_produtos_json = top_receita_produtos[['nome_produto', 'marca_produto', 'receita_total']].round(2).to_dict('records')

        # Agrega dados para encontrar as N categorias com maior receita.
        vendas_por_categoria = df_produto_agregado.groupby('categoria').agg(
            total_vendido=('total_vendido', 'sum'),
            receita_total=('receita_total', 'sum')
        ).reset_index().sort_values(by='receita_total', ascending=False)
        top_categorias_json = vendas_por_categoria.head(n_top).round(2).to_dict('records')
        
        # Agrega dados para encontrar as N marcas com MAIOR receita (Original)
        receita_por_marca = df_produto_agregado.groupby('marca_produto')['receita_total'].sum().round(2).sort_values(ascending=False)
        top_marcas_json = receita_por_marca.head(n_top).to_dict()

        # Agrega dados para encontrar as N marcas com MENOR receita (NOVO)
        receita_por_marca_low = df_produto_agregado.groupby('marca_produto')['receita_total'].sum().round(2).sort_values(ascending=True)
        low_marcas_json = receita_por_marca_low.head(n_top).to_dict() # <--- NOVA VARIÁVEL
        
        # --- 4. Relação entre Estoque e Vendas (Rotatividade) ---
        print("Realizando análise de rotatividade de estoque...")

        # Calcula a taxa de rotatividade (total_vendido / quantidade_em_estoque).
        df_produto_agregado['taxa_rotatividade'] = df_produto_agregado.apply(
            lambda row: row['total_vendido'] / row['quantidade_em_estoque'] if row['quantidade_em_estoque'] > 0 else 0, axis=1
        )
        df_produto_agregado['taxa_rotatividade'] = df_produto_agregado['taxa_rotatividade'].fillna(0).round(2)
        
        # Encontra os N produtos com a maior rotatividade.
        alta_rotatividade = df_produto_agregado.sort_values(by='taxa_rotatividade', ascending=False).head(n_top)
        alta_rotatividade_json = alta_rotatividade[['nome_produto', 'marca_produto', 'total_vendido', 'quantidade_em_estoque', 'taxa_rotatividade']].to_dict('records')

        # Encontra os N produtos com a menor rotatividade.
        baixa_rotatividade = df_produto_agregado[df_produto_agregado['total_vendido'] > 0].sort_values(by='taxa_rotatividade', ascending=True).head(n_top)
        baixa_rotatividade_json = baixa_rotatividade[['nome_produto', 'marca_produto', 'quantidade_em_estoque', 'total_vendido', 'taxa_rotatividade']].to_dict('records')

        # --- 5. Análise de Desempenho do Portfólio (Análise ABC) ---
        print("Realizando análise de portfólio (ABC)...")

        # Ordena por receita total e calcula a contribuição percentual acumulada.
        df_abc = df_produto_agregado.sort_values(by='receita_total', ascending=False).copy()
        total_receita_geral = df_abc['receita_total'].sum()
        df_abc['receita_percentual'] = (df_abc['receita_total'] / total_receita_geral) * 100
        df_abc['receita_acumulada'] = df_abc['receita_percentual'].cumsum()
        
        # Define uma função para classificar os produtos em classes A, B ou C.
        def classificar_abc(row):
            if row['receita_acumulada'] <= 80:
                return 'A'
            elif row['receita_acumulada'] <= 95:
                return 'B'
            else:
                return 'C'

        # Aplica a função para criar a nova coluna de classificação.
        df_abc['classe_abc'] = df_abc.apply(classificar_abc, axis=1)
        
        # Cria um resumo da análise ABC.
        resumo_abc = df_abc.groupby('classe_abc').agg(
            numero_produtos=('id_produto', 'count'),
            receita_total=('receita_total', 'sum'),
            id_produtos=('id_produto', lambda x: list(x))
        ).round({'receita_total': 2}).to_dict('index')

        # 6. Construção e Salvamento do Resultado
        # Reúne todos os resultados em um único dicionário.
        resultados_analise = {
            "analise_receita": {
                "top_produtos_por_receita": top_receita_produtos_json,
                "top_categorias_por_receita": top_categorias_json,
                "top_marcas_por_receita": top_marcas_json,
                "low_marcas_por_receita": low_marcas_json 
            },
            "relacao_estoque_vendas": {
                "produtos_alta_rotatividade": alta_rotatividade_json,
                "produtos_baixa_rotatividade": baixa_rotatividade_json
            },
            "analise_portfolio": {
                "resumo_abc": resumo_abc
            }
        }
        
        # Cria o diretório de saída se ele não existir.
        diretorio_saida = os.path.dirname(caminho_saida)
        if diretorio_saida and not os.path.exists(diretorio_saida):
            os.makedirs(diretorio_saida)
            print(f"Diretório '{diretorio_saida}' criado.")

        # Salva o dicionário de resultados em um novo arquivo JSON.
        with open(caminho_saida, 'w', encoding='utf-8') as f:
            json.dump(resultados_analise, f, ensure_ascii=False, indent=4)
        
        print(f"\nAnálise de estoque e vendas concluída com sucesso. Resultados salvos em: {os.path.abspath(caminho_saida)}")

    except Exception as e:
        # Captura e exibe qualquer erro inesperado que possa ocorrer.
        print(f"Ocorreu um erro durante a análise: {e}")

# Solicita o diretório ao usuário
while True:
    diretorio_destino = input("Por favor, digite o caminho completo do diretório onde estão os arquivos JSON e onde a análise será salva: ")
    if os.path.isdir(diretorio_destino):
        break
    else:
        print("Diretório inválido. Por favor, insira um caminho válido.")

# Define os caminhos dos arquivos de entrada e saída
caminho_estoque = os.path.join(diretorio_destino, 'estoque.json')
caminho_vendas = os.path.join(diretorio_destino, 'vendas.json')
caminho_analise_saida = os.path.join(diretorio_destino, 'analise_estoque_vendas.json')

# Executa a função de análise completa
analisar_estoque_vendas_completo(caminho_estoque, caminho_vendas, caminho_analise_saida)