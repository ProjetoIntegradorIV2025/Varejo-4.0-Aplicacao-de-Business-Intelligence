import pandas as pd
from faker import Faker
import random
import os
import json
from datetime import datetime, timedelta
import calendar

def gerar_despesas_aleatorias(configuracoes_vendas: dict, caminho_arquivo_saida: str = 'despesas.json'):
    """
    Gera dados de despesas simulados e salva-os em um arquivo JSON.

    As despesas são geradas mensalmente em um período de 6 meses, e os valores
    de certas despesas (água e energia) são ajustados com base no volume de vendas do mês.

    Args:
        configuracoes_vendas (dict): Um dicionário onde as chaves são strings
                                     no formato 'YYYY-MM' e os valores são o
                                     número de transações de vendas do mês.
        caminho_arquivo_saida (str): O caminho completo para o arquivo de saída.
    """
    # 1. Inicialização de variáveis
    fake = Faker('pt_BR')
    dados_despesas = []
    
    # Define os tipos de despesas, suas categorias e faixas de valores.
    tipos_despesa = {
        'agua': {'categoria': 'fixa', 'valor_base_min': 100.0, 'valor_base_max': 150.0},
        'energia': {'categoria': 'fixa', 'valor_base_min': 150.0, 'valor_base_max': 300.0},
        'aluguel': {'categoria': 'fixa', 'valor_base_min': 1000.0, 'valor_base_max': 1200.0},
        'internet': {'categoria': 'fixa', 'valor_base_min': 100.0, 'valor_base_max': 110.0},
        'manutencao': {'categoria': 'variavel', 'valor_min': 100.0, 'valor_max': 500.0}
    }

    # Define o período de geração das despesas.
    data_inicio = datetime(2025, 1, 1)
    data_fim = datetime(2025, 6, 30)
    
    # Inicializa o contador para o ID da despesa, garantindo que cada uma tenha um ID único.
    id_despesa_contador = 2000

    # 2. Loop principal para iterar sobre cada mês no período
    mes_atual = data_inicio
    while mes_atual <= data_fim:
        mes_str = mes_atual.strftime('%Y-%m')
        
        # Obtém o número de transações de vendas para o mês, usando 20 como padrão se não houver dados.
        num_transacoes_vendas_mes = configuracoes_vendas.get(mes_str, 20)
        print(f"Gerando despesas para {mes_str} com base em {num_transacoes_vendas_mes} transações de vendas.")

        # 3. Determina o fator de ajuste com base no volume de vendas
        fator_ajuste = 1.0
        if num_transacoes_vendas_mes < 10:  # Se o volume de vendas for baixo, os custos são ajustados para baixo.
            fator_ajuste = 0.8
        elif num_transacoes_vendas_mes > 50:  # Se o volume de vendas for alto, os custos são ajustados para cima.
            fator_ajuste = 1.2

        # 4. Itera sobre cada tipo de despesa para gerar o registro mensal
        for nome_despesa, detalhes in tipos_despesa.items():
            
            # Usa calendar.monthrange para pegar o número de dias no mês
            _, dias_no_mes = calendar.monthrange(mes_atual.year, mes_atual.month)
            dia_aleatorio = random.randint(1, dias_no_mes)
            data_despesa = mes_atual.replace(day=dia_aleatorio)
            
            valor = 0.0
            if detalhes['categoria'] == 'variavel':
                # Para despesas variáveis, o valor é aleatório dentro do intervalo predefinido.
                valor = round(random.uniform(detalhes['valor_min'], detalhes['valor_max']), 2)
            else:
                # Para despesas fixas, aplica o fator de ajuste ao valor base.
                valor_base_min = detalhes['valor_base_min'] * fator_ajuste
                valor_base_max = detalhes['valor_base_max'] * fator_ajuste
                valor = round(random.uniform(valor_base_min, valor_base_max), 2)

            # Adiciona o dicionário da despesa à lista de despesas.
            dados_despesas.append({
                'id_despesa': id_despesa_contador,
                'descricao': nome_despesa.capitalize(),
                'categoria_despesa': detalhes['categoria'],
                'valor': valor,
                'data_despesa': data_despesa.strftime('%Y-%m-%d')
            })
            id_despesa_contador += 1

        # Avança para o primeiro dia do próximo mês.
        mes_atual = (mes_atual.replace(day=1) + timedelta(days=32)).replace(day=1)

    # 5. Salva os dados no arquivo JSON
    diretorio = os.path.dirname(caminho_arquivo_saida)
    # Cria o diretório se ele não existir.
    if diretorio and not os.path.exists(diretorio):
        os.makedirs(diretorio)
        print(f"Diretório '{diretorio}' criado.")

    # Salva toda a lista em um único arquivo JSON, com formatação para legibilidade.
    with open(caminho_arquivo_saida, 'w', encoding='utf-8') as f:
        json.dump(dados_despesas, f, ensure_ascii=False, indent=4)
    
    print(f"\nArquivo JSON de despesas gerado com sucesso em: {os.path.abspath(caminho_arquivo_saida)}")

# 6. Interação com o usuário para definir o diretório de destino
while True:
    diretorio_destino = input("Por favor, digite o caminho completo do diretório onde deseja salvar o arquivo JSON de despesas (ex: C:\\Users\\SeuUsuario\\Documents): ")
    if os.path.isdir(diretorio_destino):
        break
    else:
        print("Diretório inválido. Por favor, insira um caminho válido.")

# 7. Exemplo de uso
configuracoes_vendas_exemplo = {
    '2025-01': 30,
    '2025-02': 15,
    '2025-03': 25,
    '2025-04': 10,
    '2025-05': 25,
    '2025-06': 40
}

nome_arquivo_despesas = "despesas.json"
caminho_arquivo_despesas = os.path.join(diretorio_destino, nome_arquivo_despesas)

# Chama a função para iniciar o processo de geração de dados
gerar_despesas_aleatorias(configuracoes_vendas=configuracoes_vendas_exemplo, caminho_arquivo_saida=caminho_arquivo_despesas)