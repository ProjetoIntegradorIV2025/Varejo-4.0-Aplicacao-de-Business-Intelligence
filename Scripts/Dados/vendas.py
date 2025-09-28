import pandas as pd
from faker import Faker
import random
import os
import json
from datetime import datetime, timedelta

def gerar_dados_vendas(arquivo_estoque: str, configuracoes_vendas: dict, arquivo_saida: str = 'vendas.json'):
    """
    Gera dados de vendas simulados com base em um arquivo de estoque e configurações de vendas.

    Args:
        arquivo_estoque (str): O caminho para o arquivo JSON contendo os dados de estoque.
        configuracoes_vendas (dict): Um dicionário com configurações de vendas por mês/ano.
        arquivo_saida (str): O nome do arquivo JSON de saída para os dados de vendas.
    """
    # 1. Carregamento e validação do arquivo de estoque
    try:
        # Tenta abrir e carregar o arquivo JSON de estoque
        with open(arquivo_estoque, 'r', encoding='utf-8') as f:
            dados_estoque = json.load(f)
    except FileNotFoundError:
        # Trata o erro se o arquivo não for encontrado
        print(f"Erro: O arquivo de estoque '{arquivo_estoque}' não foi encontrado.")
        return
    except json.JSONDecodeError:
        # Trata o erro se o JSON estiver mal formatado
        print(f"Erro: Não foi possível decodificar o arquivo JSON de estoque '{arquivo_estoque}'. Verifique a formatação.")
        return

    # 2. Verifica se o arquivo de estoque contém dados
    if not dados_estoque:
        print("Erro: O arquivo de estoque está vazio ou não contém dados.")
        return

    # 3. Inicialização de variáveis e configurações
    fake = Faker('pt_BR')
    dados_vendas = []
    # Inicia o ID de transação global a partir de 1000 para garantir um formato de 4 dígitos.
    # Esta variável é incrementada a cada transação gerada.
    id_transacao_global = 1000 
    metodos_pagamento = ['Cartão Débito', 'Cartão Crédito', 'Dinheiro', 'Pix']

    # 4. Criação do diretório de saída
    diretorio_saida = os.path.dirname(arquivo_saida)
    # Garante que o diretório de saída exista antes de tentar salvar o arquivo.
    if diretorio_saida and not os.path.exists(diretorio_saida):
        os.makedirs(diretorio_saida)
        print(f"Diretório '{diretorio_saida}' criado.")

    # 5. Loop principal para gerar vendas por mês
    for mes_ano, config_mes in configuracoes_vendas.items():
        try:
            # Converte a string do mês para um objeto datetime
            data_inicio_mes = datetime.strptime(f"{mes_ano}-01", "%Y-%m-%d")
            # Calcula o último dia do mês para definir o intervalo de datas da venda.
            if data_inicio_mes.month == 12:
                # Caso seja dezembro, o próximo mês é janeiro do ano seguinte.
                data_fim_mes = datetime(data_inicio_mes.year + 1, 1, 1) - timedelta(days=1)
            else:
                # Para os outros meses, avança para o próximo mês e subtrai um dia.
                data_fim_mes = datetime(data_inicio_mes.year, data_inicio_mes.month + 1, 1) - timedelta(days=1)
        except ValueError:
            # Pula para a próxima iteração se o formato da data for inválido.
            print(f"Aviso: Formato de mês inválido '{mes_ano}'. Ignorando esta configuração.")
            continue

        num_transacoes = config_mes.get('num_transacoes', 0)
        config_especifica = config_mes.get('config_especifica_venda', {})

        if num_transacoes <= 0:
            print(f"Aviso: Número de transações inválido para {mes_ano}. Ignorando.")
            continue

        print(f"Gerando {num_transacoes} transações para o mês de {mes_ano}...")

        # 6. Loop para gerar transações individuais
        for _ in range(num_transacoes):
            # Atribui o ID atual e incrementa para a próxima transação.
            id_transacao_atual = id_transacao_global
            id_transacao_global += 1

            # Seleciona um produto aleatório do estoque para a venda.
            produto_vendido = random.choice(dados_estoque)
            id_produto_vendido = produto_vendido['id_produto']
            preco_unitario = produto_vendido['preco_unitario']
            quantidade_em_estoque = produto_vendido['quantidade_em_estoque']

            # Define a quantidade a ser vendida
            qtd_min_venda = config_especifica.get('qtd_min_venda', 1)
            # Limita a quantidade máxima de venda para não exceder o estoque ou o valor configurado.
            qtd_max_venda = config_especifica.get('qtd_max_venda', min(quantidade_em_estoque, 10)) 
            
            # Gera a quantidade vendida aleatoriamente dentro do intervalo definido.
            quantidade_vendida = random.randint(qtd_min_venda, qtd_max_venda)
            
            # Garante que a quantidade vendida não seja maior que a disponível em estoque.
            if quantidade_vendida > quantidade_em_estoque:
                # Se o estoque for zero, a venda é de 0 unidades, senão é igual ao estoque disponível.
                quantidade_vendida = quantidade_em_estoque if quantidade_em_estoque > 0 else 0 

            # Calcula o valor total da venda e arredonda para duas casas decimais.
            valor_total = round(quantidade_vendida * preco_unitario, 2)
            metodo_pagamento = random.choice(metodos_pagamento)

            # Gera uma data e hora aleatória dentro do intervalo do mês.
            delta_dias = (data_fim_mes - data_inicio_mes).days
            dia_venda = random.randint(0, delta_dias)
            hora_venda = random.randint(0, 23)
            minuto_venda = random.randint(0, 59)
            segundo_venda = random.randint(0, 59)

            data_hora_venda = data_inicio_mes + timedelta(days=dia_venda, hours=hora_venda, minutes=minuto_venda, seconds=segundo_venda)
            data_hora_venda_str = data_hora_venda.strftime('%Y-%m-%d %H:%M:%S')

            # Adiciona os dados da transação à lista de vendas.
            dados_vendas.append({
                'id_transacao': id_transacao_atual,
                'id_produto': id_produto_vendido,
                'quantidade_vendida': quantidade_vendida,
                'data_hora_venda': data_hora_venda_str,
                'valor_total': valor_total,
                'metodo_pagamento': metodo_pagamento
            })

    # 7. Salvamento do arquivo de saída
    # Salva toda a lista de vendas em um único arquivo JSON.
    with open(arquivo_saida, 'w', encoding='utf-8') as f:
        # Usa indentação para formatar o JSON, tornando-o mais legível.
        json.dump(dados_vendas, f, ensure_ascii=False, indent=4)

    print(f"\nArquivo JSON de vendas gerado com sucesso em: {os.path.abspath(arquivo_saida)}")

# Solicita o diretório ao usuário e valida a entrada
while True:
    diretorio_destino = input("Por favor, digite o caminho completo do diretório onde deseja salvar os arquivos (estoque.json e vendas.json): ")
    if os.path.isdir(diretorio_destino):
        break
    else:
        print("Diretório inválido. Por favor, insira um caminho válido.")

# Definição dos Arquivos
# Define os caminhos completos dos arquivos de entrada e saída.
nome_arquivo_estoque = "estoque.json"
caminho_arquivo_estoque = os.path.join(diretorio_destino, nome_arquivo_estoque)

nome_arquivo_vendas = "vendas.json"
caminho_arquivo_vendas = os.path.join(diretorio_destino, nome_arquivo_vendas)

# Configuração das Vendas por Mês
# Dicionário que define o número de transações e a quantidade de itens por venda para cada mês.
configuracoes_para_gerar_vendas = {
    '2025-01': {
        'num_transacoes': 30,
        'config_especifica_venda': {
            'qtd_min_venda': 1,
            'qtd_max_venda': 5 
        }
    },
    '2025-02': {
        'num_transacoes': 15,
        'config_especifica_venda': {
            'qtd_min_venda': 1,
            'qtd_max_venda': 5
        }
    },
    '2025-03': {
        'num_transacoes': 25,
        'config_especifica_venda': {
            'qtd_min_venda': 1, 
            'qtd_max_venda': 5
        }
    },
    '2025-04': {
        'num_transacoes': 10,
        'config_especifica_venda': {
            'qtd_min_venda': 1,
            'qtd_max_venda': 5
        }
    },
    '2025-05': {
        'num_transacoes': 25,
        'config_especifica_venda': {
            'qtd_min_venda': 1,
            'qtd_max_venda': 5
        }
    },
    '2025-06': {
        'num_transacoes': 40,
        'config_especifica_venda': {
            'qtd_min_venda': 1,
            'qtd_max_venda': 5
        }
    }
}

# Chama a função para iniciar o processo de geração de dados
gerar_dados_vendas(
    arquivo_estoque=caminho_arquivo_estoque,
    configuracoes_vendas=configuracoes_para_gerar_vendas,
    arquivo_saida=caminho_arquivo_vendas
)