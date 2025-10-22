import json
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error
from datetime import datetime
import os
import warnings
import numpy as np 

# Ignorar warnings do sklearn que podem poluir a saída
warnings.filterwarnings("ignore")

def carregar_despesas(caminho_arquivo_json):
    """Carrega os dados de despesas do arquivo JSON."""
    try:
        with open(caminho_arquivo_json, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data
    except FileNotFoundError:
        print(f"Erro: Arquivo '{caminho_arquivo_json}' não encontrado.")
        return None
    except json.JSONDecodeError:
        print(f"Erro: Não foi possível decodificar o JSON do arquivo '{caminho_arquivo_json}'.")
        return None

def preprocessar_dados(despesas_json):
    """
    Processa o JSON de despesas, agrupando por Mês e Descrição (conta).
    Retorna um DataFrame pronto para a modelagem de séries temporais por categoria.
    """
    if not despesas_json:
        return pd.DataFrame()

    df = pd.DataFrame(despesas_json)
    
    # Renomear e garantir tipos de colunas, usando 'data_despesa' e 'descricao' conforme sua estrutura
    df = df.rename(columns={'data_despesa': 'data', 'descricao': 'conta'})
    
    # Verificação básica de colunas
    if 'data' not in df.columns or 'valor' not in df.columns or 'conta' not in df.columns:
        print("Erro: O JSON de despesas deve conter as colunas 'data_despesa', 'valor' e 'descricao'.")
        return pd.DataFrame()

    df['data'] = pd.to_datetime(df['data'])
    
    # Criar a chave de período (Ano-Mês)
    df['ano_mes'] = df['data'].dt.to_period('M')

    # Agrupar por 'ano_mes' e 'conta' (descrição) para obter o total mensal de cada conta
    despesas_mensais_por_conta = df.groupby(['ano_mes', 'conta'])['valor'].sum().reset_index()
    despesas_mensais_por_conta.columns = ['mes', 'conta', 'total_despesa']

    # Converter 'mes' para datetime para facilitar a criação de features numéricas
    despesas_mensais_por_conta['mes'] = despesas_mensais_por_conta['mes'].dt.to_timestamp()

    # Criar features de tempo (necessárias para a regressão)
    despesas_mensais_por_conta['ano'] = despesas_mensais_por_conta['mes'].dt.year
    despesas_mensais_por_conta['mes_num'] = despesas_mensais_por_conta['mes'].dt.month

    return despesas_mensais_por_conta

def treinar_e_prever_por_conta(df_despesas_mensais):
    """
    Treina um modelo separado para cada conta e gera a previsão.
    """
    resultados_previsao = {}
    
    # 1. Obter a data do próximo mês para a previsão
    ultima_data_treino = df_despesas_mensais['mes'].max()
    proximo_mes_dt = ultima_data_treino + pd.DateOffset(months=1)
    mes_previsto_str = proximo_mes_dt.strftime('%Y-%m')
    
    # Features para a previsão
    proximo_mes_features = pd.DataFrame([{
        'ano': proximo_mes_dt.year,
        'mes_num': proximo_mes_dt.month
    }])
    
    total_previsto_geral = 0.0

    # 2. Iterar por cada conta/descrição
    for conta, df_conta in df_despesas_mensais.groupby('conta'):
        
        # O modelo precisa de pelo menos dois pontos de dados (dois meses)
        if len(df_conta) < 2:
            print(f"Aviso: Dados insuficientes para previsão da conta '{conta}' (apenas {len(df_conta)} mês(es)). Ignorando.")
            continue

        # Definir X e y para o modelo
        X = df_conta[['ano', 'mes_num']] 
        y = df_conta['total_despesa'] 

        try:
            # Treinar o modelo de Regressão Linear
            model = LinearRegression()
            model.fit(X, y)

            # Fazer a previsão para o próximo mês
            previsao = model.predict(proximo_mes_features)[0]
            
            # Garantir que a previsão não seja negativa
            previsao_final = max(0.0, previsao)
            
            resultados_previsao[conta] = round(previsao_final, 2)
            total_previsto_geral += previsao_final

            # Opcional: Mostrar erro para acompanhamento
            y_pred = model.predict(X)
            
            # CÁLCULO MANUAL DO RMSE para evitar erro de compatibilidade de versão
            mse = mean_squared_error(y, y_pred) # Calcula o Mean Squared Error
            rmse = np.sqrt(mse) # Calcula a raiz quadrada para obter o RMSE
            
            print(f"Previsão para '{conta}': R$ {previsao_final:.2f} (RMSE: {rmse:.2f})")

        except Exception as e:
            print(f"Erro ao treinar ou prever para a conta '{conta}': {e}")
            
    return resultados_previsao, round(total_previsto_geral, 2), mes_previsto_str

def gerar_arquivo_previsao(previsoes_por_conta, total_geral, mes_previsto, caminho_saida):
    """
    Gera um arquivo JSON estruturado com a previsão geral e detalhada.
    """
    # Estrutura final do JSON
    resultado = {
        "mes_previsao": mes_previsto,
        "despesa_prevista_geral": total_geral,
        "detalhe_por_conta": previsoes_por_conta
    }

    try:
        with open(caminho_saida, 'w', encoding='utf-8') as f:
            json.dump(resultado, f, indent=4, ensure_ascii=False)
        print(f"\n✅ Previsão de despesas para {mes_previsto} gerada com sucesso em '{caminho_saida}'.")
      # print(f"   Total Geral Previsto: R$ {total_geral:.2f}")
    except IOError as e:
        print(f"Erro ao escrever o arquivo de previsão: {e}")

if __name__ == "__main__":
    # Define o caminho base do projeto usando manipulação de caminhos relativos
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    caminho_despesas_json = os.path.join(base_dir, 'Json', 'despesas.json')
    caminho_saida_json = os.path.join(base_dir, 'Json', 'previsao_despesas_proximo_mes.json')

    print("--- 💻 Iniciando Previsão de Despesas por Conta ---")
    print(f"Carregando dados de: {caminho_despesas_json}")
    
    # 1. Carregar dados brutos
    despesas_raw = carregar_despesas(caminho_despesas_json)

    if despesas_raw:
        # 2. Pré-processar e agrupar
        df_despesas_mensais = preprocessar_dados(despesas_raw)

        if not df_despesas_mensais.empty and len(df_despesas_mensais['conta'].unique()) > 0:
            
            # 3. Treinar e prever
            previsoes_por_conta, total_geral, mes_previsto = treinar_e_prever_por_conta(df_despesas_mensais)
            
            # 4. Gerar JSON de saída
            if previsoes_por_conta:
                gerar_arquivo_previsao(previsoes_por_conta, total_geral, mes_previsto, caminho_saida_json)
            else:
                print("\n🚫 Nenhuma previsão pôde ser gerada. Verifique se há dados históricos suficientes (mínimo 2 meses por conta).")
        else:
            print("🚫 Dados mensais insuficientes ou nenhuma conta encontrada após o pré-processamento.")
    else:
        print("🚫 Não foi possível carregar os dados de despesas. Verifique o arquivo JSON.")