import pandas as pd
import json
import os
import random
from datetime import datetime, timedelta

def gerar_dados_sensores(caminho_estoque: str, caminho_vendas: str, caminho_saida: str):
    """
    Gera dados simulados de sensores de toque para produtos, baseando a frequência
    e a duração das interações na popularidade de vendas de cada produto.

    Args:
        caminho_estoque (str): O caminho para o arquivo JSON contendo os dados de estoque.
        caminho_vendas (str): O caminho para o arquivo JSON contendo os dados de vendas.
        caminho_saida (str): O caminho para o arquivo JSON de saída onde os dados dos sensores serão salvos.
    """
    try:
        # 1. Validação e Carregamento dos Dados
        # Verifica se os arquivos de entrada necessários existem antes de prosseguir.
        if not os.path.exists(caminho_estoque):
            print(f"Erro: O arquivo de estoque '{caminho_estoque}' não foi encontrado.")
            return
        if not os.path.exists(caminho_vendas):
            print(f"Erro: O arquivo de vendas '{caminho_vendas}' não foi encontrado.")
            return

        print("Lendo dados de estoque e vendas para determinar a popularidade dos produtos...")
        df_estoque = pd.read_json(caminho_estoque)
        df_vendas = pd.read_json(caminho_vendas)

        # 2. Determinação da Popularidade
        # Agrupa as vendas por 'id_produto' para somar a quantidade total vendida de cada item.
        vendas_por_produto = df_vendas.groupby('id_produto')['quantidade_vendida'].sum().reset_index()
        vendas_por_produto = vendas_por_produto.rename(columns={'quantidade_vendida': 'total_vendido'})

        # Mescla os dados de vendas com o estoque para obter a lista completa de produtos e seus totais de vendas.
        # 'how=left' garante que todos os produtos do estoque sejam incluídos, mesmo os que não foram vendidos.
        df_produtos = pd.merge(df_estoque, vendas_por_produto, on='id_produto', how='left')
        df_produtos['total_vendido'] = df_produtos['total_vendido'].fillna(0) # Preenche produtos não vendidos com 0.
        df_produtos = df_produtos.sort_values(by='total_vendido', ascending=False)
        
        # Atribui um ID de sensor único a cada produto para simular um sensor físico.
        id_sensores = range(4000, 4000 + len(df_produtos))
        df_produtos['id_sensor'] = id_sensores
        mapa_sensores = df_produtos.set_index('id_produto')['id_sensor'].to_dict()

        print(f"Total de {len(df_produtos)} produtos com sensores atribuídos.")

        # 3. Geração de Interações dos Sensores
        dados_sensores = []
        
        # Define o período de tempo para a simulação das interações.
        data_inicio = datetime(2025, 1, 1, 9, 0)
        data_fim = datetime(2025, 6, 30, 22, 0)
        
        # Calcula um "peso" para cada produto com base em sua popularidade de vendas.
        # Produtos mais vendidos terão um peso maior.
        peso_popularidade = df_produtos['total_vendido'] / df_produtos['total_vendido'].sum()
        df_produtos['peso'] = peso_popularidade

        print("Gerando interações dos sensores de forma independente das vendas...")
        # Itera sobre cada produto no DataFrame para gerar suas interações simuladas.
        for _, row in df_produtos.iterrows():
            id_produto = row['id_produto']
            id_sensor = mapa_sensores[id_produto]
            peso = row['peso']
            
            # A quantidade de interações geradas é proporcional ao peso do produto.
            # Isso simula que produtos mais populares são mais tocados/interagidos.
            base_interacoes = 50
            num_interacoes = int(base_interacoes * (1 + peso * 10)) + random.randint(1, 10)
            
            for _ in range(num_interacoes):
                # A duração da interação também é influenciada pelo peso, simulando que produtos populares
                # são manuseados por mais tempo.
                tempo_min = int(10 * (1 + peso * 2))
                tempo_max = int(60 * (1 + peso * 2))
                tempo_retirada = random.randint(tempo_min, tempo_max)
                
                # Gera uma data e hora aleatória dentro do período de simulação.
                tempo_delta = data_fim - data_inicio
                segundos_aleatorios = random.randint(0, int(tempo_delta.total_seconds()))
                data_hora = data_inicio + timedelta(seconds=segundos_aleatorios)
                
                # Adiciona a interação à lista de dados.
                dados_sensores.append({
                    "id_sensor": id_sensor,
                    "id_produto": id_produto,
                    "data_hora": data_hora.isoformat(),
                    "tempo_retirado_segundos": tempo_retirada
                })

        # 4. Salvamento do Arquivo de Saída
        # Cria o diretório de saída se ele não existir.
        diretorio_saida = os.path.dirname(caminho_saida)
        if diretorio_saida and not os.path.exists(diretorio_saida):
            os.makedirs(diretorio_saida)
            print(f"Diretório '{diretorio_saida}' criado.")
        
        # Salva a lista de interações em um arquivo JSON.
        with open(caminho_saida, 'w', encoding='utf-8') as f:
            json.dump(dados_sensores, f, ensure_ascii=False, indent=4)
        
        print(f"\nArquivo JSON de dados de sensores gerado com sucesso em: {os.path.abspath(caminho_saida)}")
        print(f"Total de {len(dados_sensores)} interações geradas.")

    except Exception as e:
        # Em caso de erro, exibe uma mensagem clara para o usuário.
        print(f"Ocorreu um erro durante a geração dos dados: {e}")

if __name__ == "__main__":
    # Bloco principal de execução, garantindo que o código só rode quando o script é executado diretamente.
    while True:
        diretorio_destino = input("Por favor, digite o caminho completo do diretório onde estão os arquivos JSON: ")
        if os.path.isdir(diretorio_destino):
            break
        else:
            print("Diretório inválido. Por favor, insira um caminho válido.")

    # Define os caminhos dos arquivos com base no diretório fornecido.
    caminho_estoque = os.path.join(diretorio_destino, 'estoque.json')
    caminho_vendas = os.path.join(diretorio_destino, 'vendas.json')
    caminho_sensores = os.path.join(diretorio_destino, 'sensores_iot.json')

    # Chama a função principal para gerar os dados.
    gerar_dados_sensores(caminho_estoque, caminho_vendas, caminho_sensores)