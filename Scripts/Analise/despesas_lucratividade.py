import pandas as pd
import json
import os
import numpy as np 

def analisar_despesas_lucratividade(caminho_vendas: str, caminho_despesas: str, caminho_estoque: str, caminho_saida: str):
    """
    Realiza uma análise financeira completa, combinando dados de vendas, despesas e estoque
    para calcular lucratividade e rentabilidade do negócio.
    """
    try:
        # 1. Carregamento e Validação dos Arquivos de Entrada
        if not os.path.exists(caminho_vendas):
            print(f"Erro: O arquivo de vendas não foi encontrado em '{caminho_vendas}'.")
            return
        if not os.path.exists(caminho_despesas):
            print(f"Erro: O arquivo de despesas não foi encontrado em '{caminho_despesas}'.")
            return

        df_estoque = pd.DataFrame() 
        if not os.path.exists(caminho_estoque):
            print(f"Aviso: O arquivo de estoque não foi encontrado em '{caminho_estoque}'.")
            print("Continuando a análise sem os custos dos produtos. O lucro bruto será igual à receita.")
        else:
            df_estoque = pd.read_json(caminho_estoque)
            print("Arquivo de estoque carregado. O Custo do Produto Vendido (CPV) será calculado.")

        df_vendas = pd.read_json(caminho_vendas)
        df_despesas = pd.read_json(caminho_despesas)

        # 2. Pré-processamento dos Dados
        df_vendas['data_hora_venda'] = pd.to_datetime(df_vendas['data_hora_venda'])
        df_despesas['data_despesa'] = pd.to_datetime(df_despesas['data_despesa'])

        df_vendas['mes'] = df_vendas['data_hora_venda'].dt.to_period('M').astype(str)
        df_vendas['dia_da_semana'] = df_vendas['data_hora_venda'].dt.day_name(locale='pt_BR')
        df_despesas['mes'] = df_despesas['data_despesa'].dt.to_period('M').astype(str)

        # 3. Análise de Despesas (Estrutura de Custos)
        print("Realizando análise de despesas...")
        
        total_despesas = round(df_despesas['valor'].sum(), 2)

        distribuicao_despesas = df_despesas.groupby('descricao')['valor'].sum().round(2)
        total_distribuicao = distribuicao_despesas.sum()
        distribuicao_percentual = {
            desc: {'valor': valor, 'percentual': round((valor / total_distribuicao) * 100, 2)}
            for desc, valor in distribuicao_despesas.to_dict().items()
        }

        # 4. Análise de Lucratividade
        print("Realizando análise de lucratividade...")
        
        # Mescla dados de vendas e estoque para calcular o Custo do Produto Vendido (CPV).
        if not df_estoque.empty:
            df_vendas = pd.merge(df_vendas, df_estoque[['id_produto', 'preco_bruto']], on='id_produto', how='left')
            df_vendas['custo_unitario'] = df_vendas['preco_bruto'].fillna(0)
            df_vendas['cpv'] = df_vendas['quantidade_vendida'] * df_vendas['custo_unitario']
            df_vendas['lucro_bruto_transacao'] = df_vendas['valor_total'] - df_vendas['cpv']
        else:
            df_vendas['cpv'] = 0
            df_vendas['lucro_bruto_transacao'] = df_vendas['valor_total']
            
        # Calcula a margem de lucro bruta de cada transação (garante que não seja negativa).
        df_vendas['margem_lucro_bruta'] = df_vendas.apply(
            lambda row: round((row['lucro_bruto_transacao'] / row['valor_total']) * 100, 2) if row['valor_total'] > 0 else 0, axis=1
        )
        df_vendas['margem_lucro_bruta'] = df_vendas['margem_lucro_bruta'].apply(lambda x: max(0, x))

        # Calcula o lucro bruto mensal.
        lucro_bruto_mensal = df_vendas.groupby('mes')['lucro_bruto_transacao'].sum().round(2)
        lucro_bruto_mensal = lucro_bruto_mensal.apply(lambda x: 0.0 if np.isclose(x, 0) else x).to_dict()
        
        # Agrega dados para o cálculo do lucro líquido mensal.
        despesas_mensais = df_despesas.groupby('mes')['valor'].sum()
        df_lucro_mensal = pd.DataFrame({
            'receita': df_vendas.groupby('mes')['valor_total'].sum(),
            'cpv': df_vendas.groupby('mes')['cpv'].sum(),
            'despesas': despesas_mensais
        }).fillna(0)

        df_lucro_mensal['lucro_liquido'] = df_lucro_mensal['receita'] - df_lucro_mensal['cpv'] - df_lucro_mensal['despesas']
        lucro_liquido_mensal = df_lucro_mensal['lucro_liquido'].round(2).to_dict()

        # NOVO: Captura o CPV Mensal
        cpv_mensal = df_lucro_mensal['cpv'].round(2).to_dict() # <--- NOVO CÁLCULO
        
        # Calcula a margem de lucro por produto e por categoria, se houver dados de estoque.
        margem_lucro_produto = {}
        margem_lucro_categoria = {}
        if not df_estoque.empty:
            df_agregado_vendas = df_vendas.groupby('id_produto').agg(
                receita_total=('valor_total', 'sum'),
                lucro_bruto_total=('lucro_bruto_transacao', 'sum')
            ).reset_index()
            
            df_agregado_vendas = pd.merge(df_agregado_vendas, df_estoque[['id_produto', 'categoria']], on='id_produto', how='left')

            df_agregado_vendas['margem_lucro'] = df_agregado_vendas.apply(
                lambda row: max(0, round((row['lucro_bruto_total'] / row['receita_total']) * 100, 2)) if row['receita_total'] > 0 else 0, axis=1
            )
            margem_lucro_produto = df_agregado_vendas[['id_produto', 'margem_lucro']].set_index('id_produto').to_dict()['margem_lucro']
            
            margem_lucro_categoria_df = df_agregado_vendas.groupby('categoria').agg(
                receita_total=('receita_total', 'sum'),
                lucro_bruto_total=('lucro_bruto_total', 'sum')
            )
            margem_lucro_categoria_df['margem_lucro'] = margem_lucro_categoria_df.apply(
                lambda row: max(0, round((row['lucro_bruto_total'] / row['receita_total']) * 100, 2)) if row['receita_total'] > 0 else 0, axis=1
            )
            margem_lucro_categoria = margem_lucro_categoria_df['margem_lucro'].to_dict()

        # Calcula o lucro bruto por dia da semana.
        lucro_por_dia_semana_raw = df_vendas.groupby('dia_da_semana')['lucro_bruto_transacao'].sum().round(2)
        lucro_por_dia_semana = lucro_por_dia_semana_raw.apply(lambda x: 0.0 if np.isclose(x, 0) else x).sort_values(ascending=False).to_dict()

        # 5. Construção e Salvamento do Resultado
        resultados_analise = {
            "estrutura_de_custos": {
                "total_despesas": total_despesas,
                "distribuicao_percentual_por_categoria": distribuicao_percentual,
                "despesas_mensais": df_despesas.groupby('mes')['valor'].sum().round(2).to_dict(),
                "cpv_mensal": cpv_mensal, # <--- NOVO CAMPO INCLUÍDO AQUI
            },
            "analise_lucratividade": {
                "lucro_bruto_mensal": lucro_bruto_mensal,
                "lucro_liquido_mensal": lucro_liquido_mensal,
                "margem_lucro_por_produto": margem_lucro_produto,
                "margem_lucro_por_categoria": margem_lucro_categoria,
                "lucro_por_dia_da_semana": lucro_por_dia_semana
            }
        }
        
        diretorio_saida = os.path.dirname(caminho_saida)
        if diretorio_saida and not os.path.exists(diretorio_saida):
            os.makedirs(diretorio_saida)
            print(f"Diretório '{diretorio_saida}' criado.")

        with open(caminho_saida, 'w', encoding='utf-8') as f:
            json.dump(resultados_analise, f, ensure_ascii=False, indent=4)
        
        print(f"\nAnálise de despesas e lucratividade concluída. Resultados salvos em: {os.path.abspath(caminho_saida)}")

    except Exception as e:
        print(f"Ocorreu um erro durante a análise: {e}")

# Solicita o diretório ao usuário
while True:
    diretorio_destino = input("Por favor, digite o caminho completo do diretório onde estão os arquivos JSON e onde a análise será salva: ")
    if os.path.isdir(diretorio_destino):
        break
    else:
        print("Diretório inválido. Por favor, insira um caminho válido.")

# Define os caminhos dos arquivos de entrada e saída
caminho_vendas = os.path.join(diretorio_destino, 'vendas.json')
caminho_despesas = os.path.join(diretorio_destino, 'despesas.json')
caminho_estoque = os.path.join(diretorio_destino, 'estoque.json')
caminho_analise_saida = os.path.join(diretorio_destino, 'analise_despesas_lucratividade.json')

# Executa a função de análise
analisar_despesas_lucratividade(caminho_vendas, caminho_despesas, caminho_estoque, caminho_analise_saida)