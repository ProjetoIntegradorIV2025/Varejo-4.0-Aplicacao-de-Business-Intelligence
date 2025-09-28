import pandas as pd
from faker import Faker
import random
import os
import json

def gerar_dados_estoque_consolidado(configuracoes_geracao: list, caminho_arquivo: str = 'estoque.json'):
    """
    Gera dados de estoque simulados em um arquivo JSON com base em uma lista de configurações.

    Args:
        configuracoes_geracao (list): Uma lista de dicionários, onde cada dicionário
                                      contém as configurações para um grupo de produtos.
        caminho_arquivo (str): O caminho completo para o arquivo de saída JSON.
    """
    # 1. Inicialização de variáveis
    fake = Faker('pt_BR')
    dados_consolidados = []
    # O contador global garante que cada produto terá um ID único e sequencial.
    contador_global_id = 1 

    # 2. Criação do diretório de saída
    diretorio = os.path.dirname(caminho_arquivo)
    # Verifica se o diretório existe e o cria caso não exista.
    if diretorio and not os.path.exists(diretorio):
        os.makedirs(diretorio)
        print(f"Diretório '{diretorio}' criado.")

    # 3. Itera sobre cada grupo de configuração para gerar produtos
    for config_item in configuracoes_geracao:
        # Extrai a configuração específica e o número de registros desejado.
        config_especifica = config_item.get('config_especifica')
        num_registros = config_item.get('num_registros', 0)

        # 4. Validação da configuração
        # Pula para a próxima configuração se os dados estiverem ausentes ou inválidos.
        if not config_especifica or num_registros <= 0:
            print("Aviso: Uma configuração ou quantidade de registros inválida foi encontrada e será ignorada.")
            continue

        # 5. Loop para gerar cada produto individualmente
        print(f"Gerando {num_registros} itens para a categoria '{config_especifica.get('categorias', ['Geral'])[0]}'...")
        for i in range(num_registros):
            # Formata o ID do produto para ter 4 dígitos, preenchendo com zeros à esquerda.
            id_produto_formatado = f"{contador_global_id:04d}"

            # Seleciona aleatoriamente um nome, marca e categoria da lista de configurações.
            nome_produto = random.choice(config_especifica.get('nomes_produtos', ['Produto Genérico']))
            marca_produto = random.choice(config_especifica.get('marcas_produtos', ['Marca Genérica']))
            categoria = random.choice(config_especifica.get('categorias', ['Geral']))

            # Gera uma quantidade em estoque aleatória dentro do intervalo definido.
            qtd_min = config_especifica.get('qtd_min', 10)
            qtd_max = config_especifica.get('qtd_max', 100)
            quantidade_em_estoque = random.randint(qtd_min, qtd_max)

            # Gera um preço unitário aleatório, arredondando para duas casas decimais.
            preco_min = config_especifica.get('preco_min', 10.0)
            preco_max = config_especifica.get('preco_max', 500.0)
            preco_unitario = round(random.uniform(preco_min, preco_max), 2)
            
            # --- Preço Bruto ---
            # O preço bruto será um valor entre 60% e 90% do preço de venda (unitário).
            # Isso simula um custo de aquisição.
            fator_bruto = random.uniform(0.6, 0.9)
            preco_bruto = round(preco_unitario * fator_bruto, 2)

            # Adiciona os dados do produto à lista consolidada.
            dados_consolidados.append({
                'id_produto': id_produto_formatado,
                'nome_produto': nome_produto,
                'marca_produto': marca_produto,
                'categoria': categoria,
                'quantidade_em_estoque': quantidade_em_estoque,
                'preco_bruto': preco_bruto,
                'preco_unitario': preco_unitario
            })
            # Incrementa o contador para o próximo ID único.
            contador_global_id += 1 

    # 6. Salvamento do arquivo de saída
    with open(caminho_arquivo, 'w', encoding='utf-8') as f:
        json.dump(dados_consolidados, f, ensure_ascii=False, indent=4)

    print(f"\nArquivo JSON gerado com sucesso em: {os.path.abspath(caminho_arquivo)}")

# 7. Interação com o usuário para obter o diretório de destino
while True:
    diretorio_destino = input("Por favor, digite o caminho completo do diretório onde deseja salvar o arquivo JSON (ex: C:\\Users\\SeuUsuario\\Documents): ")
    if os.path.isdir(diretorio_destino):
        break
    else:
        print("Diretório inválido. Por favor, insira um caminho válido.")

# 8. Definição das configurações de geração de dados
configuracoes_para_gerar = [
    {
        'config_especifica': {
            'nomes_produtos': ['Sapatênis', 'Sapato', 'Tênis Casual', 'Bota'],
            'marcas_produtos': ['Democrata', 'Ferracini', 'Freeway', 'Pegada', 'Milano'],
            'categorias': ['Masculino'],
            'qtd_min': 1,
            'qtd_max': 50,
            'preco_min': 100.0,
            'preco_max': 500.0
        },
        'num_registros': 10
    },
    {
        'config_especifica': {
            'nomes_produtos': ['Sapatilha', 'Rasteirinha', 'Tênis Casual', 'Bota'],
            'marcas_produtos': ['Arezzov', 'Vizzano', 'Via Marte', 'Santa Lolla', 'Luiza Barcelos'],
            'categorias': ['Feminino'],
            'qtd_min': 1,
            'qtd_max': 50,
            'preco_min': 100.0,
            'preco_max': 500.0
        },
        'num_registros': 10
    },
    {
        'config_especifica': {
            'nomes_produtos': ['Tênis Casual', 'Tênis Esportivo', 'Sapatilha', 'Botinha'],
            'marcas_produtos': ['Tip Toey Joey', 'Pampili', 'Klin', 'Bibi', 'Ortopé'],
            'categorias': ['Infantil'],
            'qtd_min': 1,
            'qtd_max': 50,
            'preco_min': 100.0,
            'preco_max': 500.0
        },
        'num_registros': 10
    },
    {
        'config_especifica': {
            'nomes_produtos': ['Tênis Esportivo', 'Tênis Casual', 'Chinelo', 'Mocassim'],
            'marcas_produtos': ['Vans', 'Adidas', 'Nike', 'Puma', 'Under Armour'],
            'categorias': ['Unisex'],
            'qtd_min': 10,
            'qtd_max': 50,
            'preco_min': 100.0,
            'preco_max': 500.0
        },
        'num_registros': 10
    }
]

# 9. Chamada da função principal
nome_arquivo_consolidado = "estoque.json"
caminho_arquivo_consolidado = os.path.join(diretorio_destino, nome_arquivo_consolidado)
gerar_dados_estoque_consolidado(configuracoes_geracao=configuracoes_para_gerar, caminho_arquivo=caminho_arquivo_consolidado)