import json
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error
import numpy as np
from datetime import datetime
import os
import warnings

# Ignorar warnings do sklearn
warnings.filterwarnings("ignore")

def carregar_json(caminho_arquivo):
    """Carrega dados de um arquivo JSON."""
    try:
        with open(caminho_arquivo, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data
    except FileNotFoundError:
        print(f"Erro: Arquivo '{caminho_arquivo}' não encontrado.")
        return None
    except json.JSONDecodeError:
        print(f"Erro: Não foi possível decodificar o JSON do arquivo '{caminho_arquivo}'.")
        return None

def preprocessar_e_fundir_dados(vendas_json, iot_json):
    """
    Processa Vendas e Dados IoT, calcula métricas mensais e funde os DataFrames
    para o modelo de previsão de Faturamento TOTAL.
    """
    if not vendas_json or not iot_json:
        return pd.DataFrame()

    # --- 1. Processamento de Vendas ---
    df_vendas = pd.DataFrame(vendas_json)
    
    if 'data_hora_venda' not in df_vendas.columns or 'valor_total' not in df_vendas.columns:
        print("Erro nas Vendas: Colunas 'data_hora_venda' ou 'valor_total' ausentes.")
        return pd.DataFrame()
        
    df_vendas['data'] = pd.to_datetime(df_vendas['data_hora_venda'])
    df_vendas['ano_mes'] = df_vendas['data'].dt.to_period('M')

    df_vendas_mensais = df_vendas.groupby('ano_mes')['valor_total'].sum().reset_index()
    df_vendas_mensais.columns = ['mes', 'total_vendas']

    # --- 2. Processamento de Dados IoT (Tempo de Interação) ---
    df_iot = pd.DataFrame(iot_json)

    if 'data_hora' not in df_iot.columns or 'tempo_retirado_segundos' not in df_iot.columns:
        print("Erro no IoT: Colunas 'data_hora' ou 'tempo_retirado_segundos' ausentes.")
        return pd.DataFrame()

    df_iot['data'] = pd.to_datetime(df_iot['data_hora'])
    df_iot['ano_mes'] = df_iot['data'].dt.to_period('M')

    df_iot_mensal = df_iot.groupby('ano_mes')['tempo_retirado_segundos'].mean().reset_index()
    df_iot_mensal.columns = ['mes', 'tempo_interacao_medio']

    # --- 3. Fusão e Criação de Features Finais ---
    df_final = pd.merge(df_vendas_mensais, df_iot_mensal, on='mes', how='inner')
    
    df_final['mes'] = df_final['mes'].dt.to_timestamp()
    df_final['ano'] = df_final['mes'].dt.year
    df_final['mes_num'] = df_final['mes'].dt.month

    return df_final

def treinar_modelo_previsao(df_vendas):
    """Treina o modelo de Regressão Linear para prever o faturamento TOTAL."""
    if df_vendas.empty or len(df_vendas) < 2:
        return None, None

    FEATURES = ['ano', 'mes_num', 'tempo_interacao_medio']
    X = df_vendas[FEATURES] 
    y = df_vendas['total_vendas'] 

    model = LinearRegression()
    model.fit(X, y)

    y_pred = model.predict(X)
    mse = mean_squared_error(y, y_pred)
    rmse = np.sqrt(mse)
    print(f"RMSE (Root Mean Squared Error) no treino do Faturamento TOTAL: {rmse:.2f}")

    return model, FEATURES

def prever_proximo_mes(model, df_vendas, features_colunas):
    """Calcula a previsão de faturamento TOTAL para o próximo mês."""
    if model is None:
        return None, None

    ultima_data_treino = df_vendas['mes'].max()
    proximo_mes_dt = ultima_data_treino + pd.DateOffset(months=1)
    mes_previsto_str = proximo_mes_dt.strftime('%Y-%m')

    media_iot_historica = df_vendas['tempo_interacao_medio'].mean()
    print(f"Estimativa do 'tempo_interacao_medio' para {mes_previsto_str}: {media_iot_historica:.2f} segundos.")
    
    proximo_mes_features = pd.DataFrame([{
        'ano': proximo_mes_dt.year,
        'mes_num': proximo_mes_dt.month,
        'tempo_interacao_medio': media_iot_historica 
    }])
    
    proximo_mes_features = proximo_mes_features[features_colunas]

    previsao = model.predict(proximo_mes_features)[0]
    previsao_final = max(0.0, previsao)
    
    return round(previsao_final, 2), mes_previsto_str


def analisar_e_distribuir_detalhes(vendas_json, estoque_json, total_vendas_previsto):
    """
    Calcula a distribuição percentual das vendas históricas e aplica ao total previsto
    """
    df_vendas = pd.DataFrame(vendas_json)
    df_estoque = pd.DataFrame(estoque_json)
    
    # 1. Preparação dos dados para Merge
    df_vendas['id_produto'] = df_vendas['id_produto'].astype(str)
    df_estoque['id_produto'] = df_estoque['id_produto'].astype(str)
    
    df_detalhe = pd.merge(df_vendas, df_estoque, on='id_produto', how='inner')
    
    if df_detalhe.empty:
        return {}, 0.0

    # --- 2. Cálculo de Preços Unitários Médios ---
    df_preco_unitario = df_estoque.groupby('id_produto')['preco_unitario'].mean().reset_index()
    df_preco_unitario = df_preco_unitario.rename(columns={'preco_unitario': 'preco_unitario_medio'})
    
    preco_medio_geral = df_preco_unitario['preco_unitario_medio'].mean()
    if preco_medio_geral == 0:
        preco_medio_geral = 1 

    # --- 3. Geração dos Detalhes de Previsão ---
    detalhes = {}
    vendas_total_historico = df_detalhe['valor_total'].sum()
    
    if vendas_total_historico == 0:
        return {}, 0.0

    # A. Faturamento e QUANTIDADE Prevista por Categoria
    df_cat = df_detalhe.groupby('categoria')['valor_total'].sum().reset_index()
    df_cat['percentual'] = df_cat['valor_total'] / vendas_total_historico
    df_cat['faturamento_previsto'] = df_cat['percentual'] * total_vendas_previsto

    # Calcula o preço unitário médio por categoria
    df_cat_preco = df_estoque.groupby('categoria')['preco_unitario'].mean().reset_index()
    
    df_cat = pd.merge(df_cat, df_cat_preco, on='categoria', how='left').fillna(preco_medio_geral)
    
    df_cat['quantidade_prevista'] = df_cat['faturamento_previsto'] / df_cat['preco_unitario']
    
    detalhes['previsao_por_categoria'] = [
        {'categoria': row['categoria'], 
         'faturamento_previsto': round(row['faturamento_previsto'], 2),
         'quantidade_prevista': round(row['quantidade_prevista'], 0) # Arredonda para unidade de sapato
        } 
        for index, row in df_cat.iterrows()
    ]

    # B. Marcas com Maior Percentual de Faturamento (Top 5)
    df_marca = df_detalhe.groupby('marca_produto')['valor_total'].sum().reset_index()
    df_marca['percentual'] = (df_marca['valor_total'] / vendas_total_historico) * 100
    df_marca['faturamento_previsto'] = df_marca['percentual'] * total_vendas_previsto / 100
    df_marca = df_marca.sort_values(by='percentual', ascending=False).head(5)
    
    detalhes['top_5_marcas_faturamento_previsto'] = [
        {'marca': row['marca_produto'], 
         'percentual_historico': round(row['percentual'], 2),
         'faturamento_previsto': round(row['faturamento_previsto'], 2)
        } 
        for index, row in df_marca.iterrows()
    ]

    # C. Quantidade TOTAL Prevista (para o resumo geral)
    quantidade_prevista_total = total_vendas_previsto / preco_medio_geral
    
    return detalhes, round(quantidade_prevista_total, 0)

def gerar_arquivo_previsao(previsao_vendas, quantidade_total_prevista, mes_previsto, detalhes_previstos, caminho_saida):
    """
    Gera um arquivo JSON completo com a previsão geral e detalhada.
    """
    resultado = {
        "mes_previsao": mes_previsto,
        "vendas_previstas_total": previsao_vendas,
        "quantidade_sapatos_prevista_total": quantidade_total_prevista, 
        "detalhes_de_distribuicao": detalhes_previstos
    }

    try:
        with open(caminho_saida, 'w', encoding='utf-8') as f:
            json.dump(resultado, f, indent=4, ensure_ascii=False)
        print(f"\n✅ Previsão de Vendas COMPLETA para {mes_previsto} gerada com sucesso em '{caminho_saida}'.")
     #  print(f"   Faturamento Total Previsto: R$ {previsao_vendas:.2f}")
     #  print(f"   Quantidade Total Prevista: {quantidade_total_prevista:.0f} sapatos")
    except IOError as e:
        print(f"Erro ao escrever o arquivo de previsão: {e}")


if __name__ == "__main__":
    # Define os caminhos dos arquivos JSON
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    caminho_vendas_json = os.path.join(base_dir, 'Json', 'vendas.json')
    caminho_iot_json = os.path.join(base_dir, 'Json', 'sensores_iot.json')
    caminho_estoque_json = os.path.join(base_dir, 'Json', 'estoque.json')
    caminho_saida_json = os.path.join(base_dir, 'Json', 'previsao_vendas_proximo_mes.json')

    print("--- 💻 Iniciando Previsão de Vendas Detalhada (com dados IoT e Estoque) ---")
    
    # 1. Carregar dados brutos
    vendas_raw = carregar_json(caminho_vendas_json)
    iot_raw = carregar_json(caminho_iot_json)
    estoque_raw = carregar_json(caminho_estoque_json)

    if vendas_raw and iot_raw and estoque_raw:
        # 2. Pré-processar e fundir para o Modelo TOTAL
        df_final = preprocessar_e_fundir_dados(vendas_raw, iot_raw)

        if not df_final.empty and len(df_final) >= 2:
            
            # 3. Treinar e prever o TOTAL
            model, features = treinar_modelo_previsao(df_final)

            if model:
                previsao_vendas_total, mes_previsto = prever_proximo_mes(model, df_final, features)
                
                # 4. Analisar e Distribuir Detalhes (usando Estoque e Vendas)
                if previsao_vendas_total is not None:
                    # A função retorna detalhes e a quantidade total prevista
                    detalhes_previstos, quantidade_total_prevista = analisar_e_distribuir_detalhes(
                        vendas_raw, estoque_raw, previsao_vendas_total
                    )
                    
                    # 5. Gerar JSON de saída completo
                    if detalhes_previstos:
                        gerar_arquivo_previsao(
                            previsao_vendas_total, quantidade_total_prevista, mes_previsto, detalhes_previstos, caminho_saida_json
                        )
                    else:
                        print("🚫 Erro ao calcular a distribuição detalhada. Verifique a correspondência dos 'id_produto' entre Vendas e Estoque.")
                else:
                    print("🚫 Não foi possível gerar a previsão de vendas total.")
            else:
                print("🚫 Modelo de previsão total não pôde ser treinado.")
        else:
            print("🚫 Dados insuficientes para previsão. Mínimo de 2 meses de dados combinados de Vendas e IoT.")
    else:
        print("🚫 Erro ao carregar arquivos JSON. Verifique os caminhos e o formato de Vendas, IoT e Estoque.")