import pandas as pd
import json
import os

def analisar_vendas_completo(caminho_arquivo_vendas: str, caminho_arquivo_saida: str):
    """
    Realiza uma análise aprofundada dos dados de vendas, incluindo total de vendas,
    distribuição por método de pagamento, ticket médio e desempenho por período.

    Args:
        caminho_arquivo_vendas (str): O caminho para o arquivo JSON de vendas.
        caminho_arquivo_saida (str): O caminho para o arquivo JSON de saída com os resultados da análise.
    """
    try:
        # 1. Validação e Carregamento dos Dados
        # Verifica se o arquivo de vendas existe no caminho especificado.
        if not os.path.exists(caminho_arquivo_vendas):
            print(f"Erro: O arquivo de vendas não foi encontrado em '{caminho_arquivo_vendas}'.")
            return

        # Carrega os dados do arquivo JSON para um DataFrame do Pandas.
        df_vendas = pd.read_json(caminho_arquivo_vendas)

        # Converte a coluna de data para o formato datetime para permitir análises de tempo.
        df_vendas['data_hora_venda'] = pd.to_datetime(df_vendas['data_hora_venda'])
        
        # Cria colunas para facilitar a análise por período, extraindo o mês e o dia da semana.
        df_vendas['mes'] = df_vendas['data_hora_venda'].dt.to_period('M').astype(str)
        df_vendas['dia_da_semana'] = df_vendas['data_hora_venda'].dt.day_name(locale='pt_BR')

        # 2. Análise de Visão Geral de Vendas
        print("Realizando análise de visão geral...")
        # Calcula o total da receita e o total de itens vendidos.
        total_vendas = round(df_vendas['valor_total'].sum(), 2)
        total_itens_vendidos = int(df_vendas['quantidade_vendida'].sum())

        # Agrupa os dados por método de pagamento para calcular a receita total e o percentual de cada um.
        distribuicao_pagamento = df_vendas.groupby('metodo_pagamento')['valor_total'].agg(
            total_arrecadado='sum',
            percentual=lambda x: round(len(x) / len(df_vendas) * 100, 2)
        ).to_dict('index')
        # Formata o dicionário para uma melhor apresentação.
        distribuicao_pagamento = {k: {'total_arrecadado': round(v['total_arrecadado'], 2), 'percentual': v['percentual']} for k, v in distribuicao_pagamento.items()}

        # Calcula o ticket médio (valor médio por transação) para cada método de pagamento.
        ticket_medio_por_pagamento = df_vendas.groupby('metodo_pagamento')['valor_total'].mean().round(2).to_dict()

        # Calcula a receita total gerada por cada produto, ordenando do maior para o menor.
        receita_por_produto = df_vendas.groupby('id_produto')['valor_total'].sum().round(2).sort_values(ascending=False).to_dict()

        # 3. Análise de Desempenho por Período
        print("Realizando análise de desempenho por período...")
        # Calcula a receita total para cada mês.
        vendas_mensais = df_vendas.groupby('mes')['valor_total'].sum().round(2).to_dict()
        
        # Calcula o ticket médio geral de todas as transações.
        ticket_medio = round(df_vendas['valor_total'].mean(), 2)

        # Calcula a receita total para cada dia da semana.
        vendas_por_dia_semana = df_vendas.groupby('dia_da_semana')['valor_total'].sum().round(2).to_dict()

        # 4. Construção e Salvamento do Resultado
        # Consolida todos os resultados em um único dicionário para fácil salvamento em JSON.
        resultados_analise = {
            "visao_geral": {
                "total_vendas": total_vendas,
                "total_itens_vendidos": total_itens_vendidos,
                "distribuicao_pagamento": distribuicao_pagamento,
                "ticket_medio_por_pagamento": ticket_medio_por_pagamento,
                "receita_por_produto": receita_por_produto
            },
            "desempenho_por_periodo": {
                "vendas_mensais": vendas_mensais,
                "ticket_medio_por_transacao": ticket_medio,
                "vendas_por_dia_da_semana": vendas_por_dia_semana
            }
        }
        
        # Cria o diretório de saída se ele ainda não existir.
        diretorio_saida = os.path.dirname(caminho_arquivo_saida)
        if diretorio_saida and not os.path.exists(diretorio_saida):
            os.makedirs(diretorio_saida)
            print(f"Diretório '{diretorio_saida}' criado.")

        # Salva o dicionário de resultados em um novo arquivo JSON, formatado para legibilidade.
        with open(caminho_arquivo_saida, 'w', encoding='utf-8') as f:
            json.dump(resultados_analise, f, ensure_ascii=False, indent=4)
        
        print(f"\nAnálise de vendas concluída com sucesso. Resultados salvos em: {os.path.abspath(caminho_arquivo_saida)}")

    except Exception as e:
        # Captura e imprime qualquer erro que ocorra durante o processo.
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
caminho_analise_saida = os.path.join(diretorio_destino, 'analise_vendas_receita.json')

# Executa a função de análise completa
analisar_vendas_completo(caminho_vendas, caminho_analise_saida)