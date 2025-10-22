# 📊 Varejo 4.0: Aplicação de Business Intelligence, IoT e Aprendizado de Máquina no Setor de Calçados 

## Visão Geral

Este projeto é um *pipeline* de dados customizado, desenvolvido em Python, que utiliza um ecossistema de dados de uma pequena loja de varejo (focada em calçados/sapatos) e, em seguida, executa análises financeiras e de inventário aprofundadas.

O objetivo principal é gerar **insights acionáveis** sobre **popularidade de produtos**, **lucratividade** e **desempenho de vendas** e persistir esses dados em um banco de dados PostgreSQL para uso em relatórios de *Business Intelligence* (BI) no Power BI.


## 📁 Estrutura do Repositório

Sua estrutura de arquivos e pastas garante a separação lógica das etapas do pipeline:

```shell
PROJETO_INTEGRADOR_IV/
├── Db/
│   ├── tabela_analise.sql
│   ├── tabela_dados_iot.sql
│   └── tabela_ml.sql
├── Json/
│   ├── analise_despesas_lucratividade.json
│   ├── analise_estoque_vendas.json
│   ├── analise_vendas_receita.json
│   ├── despesas.json
│   ├── estoque.json
│   ├── sensores_iot.json
│   └── vendas.json
├── Page/
│   └── Dashboard.pbix
└── Scripts/
    ├── Analise/
    │   ├── despesas_lucratividade.py
    │   ├── estoque_vendas.py
    │   └── vendas_receita.py
    ├── Dados/
    │   ├── despesas.py
    │   ├── estoque.py
    │   └── vendas.py
    ├── Db/
    │   ├── .env 
    │   ├── import_analise.py 
    │   ├── import_dados.py 
    │   └── import_ml.py
    ├── IoT/
    │   ├── .env 
    │   ├── api_web.py
    │   ├── iot.ino 
    │   └── iot.py 
    └── Machine_Learning/
        ├── previsao_despesas.py
        └── previsao_vendas.py
```


## 🚀 Arquitetura e Fluxo de Dados

O fluxo de dados segue uma sequência lógica de Geração, Processamento/Análise e Carregamento (ETL).

| Módulo | Script | Função Principal |
| :--- | :--- | :--- |
| **Geração de Dados** | `Scripts/Dados/*.py` | Cria os arquivos base (`estoque.json`, `vendas.json` e `despesas.json`.) com dados da loja para o ciclo de análise. |
| **IoT** | `Scripts/IoT/*.py` | Interação de clientes em tempo real (sensores) e gera o arquivo `sensores_iot.json`. |
| **Análise (Data Crunching)** | `Scripts/Analise/*.py` | Executa o cálculo de **KPIs complexos** (Lucratividade, CPV, Rotatividade, Rankings). |
| **Persistência (ETL)** | `Scripts/Db/import_analise.py` | Envia os resultados das análises (arquivos `analise_*.json`) para o PostgreSQL. |


## ⚙️ Configuração e Instalação

### Tecnologias Utilizadas

| Categoria	| Tecnologia	| Uso no Projeto
| :--- | :--- | :--- |
|**Banco de Dados**	| PostgreSQL	| Persistência e estruturação dos dados transacionais e analíticos.|
|**Linguagem** |	Python	| Ingestão, transformação de dados (ETL), Machine Learning e IoT.|
|**Dados** |	JSON	| Formato dos dados de entrada (Transacionais e Analíticos).|
|**Visualização** | 	Power BI	| Criação do dashboard interativo (Dashboard.pbix).|
|**IoT**| 	Arquivo .ino  |	Código para coleta de dados de sensores (Iot).|


### Pré-requisitos

* Python 3.8+ ,
* PostgreSQL 9.6+ ,
* Power BI Desktop (para visualizar os dashboards),
* Arduino IDE (para programação do IoT).


### Dependências Python

Instale as bibliotecas necessárias usando `pip`:

```bash
pip install pandas numpy psycopg2-binary python-dotenv
```


### Configuração Banco de Dados


#### 1. Dados Bases
* **Variáveis de Ambiente:** O arquivo `Scripts/Db/.env` é crucial para a conexão com o banco de dados. Crie-o com o seguinte conteúdo:

```bash
# Credenciais do PostgreSQL
DB_HOST=[SEU_HOST]
DB_PORT=[SUA_PORTA]
DB_NAME=[SEU_DB_NAME]
DB_USER=[SEU_USUARIO]
DB_PASSWORD=[SUA_SENHA]

# Caminhos para os arquivos 'Json/'
ESTOQUE_JSON_PATH=Json/estoque.json
VENDAS_JSON_PATH=Json/vendas.json
DESPESAS_JSON_PATH=Json/despesas.json
SENSORES_JSON_PATH=Json/sensores_iot.json

ANALISE_LUCRATIVIDADE_PATH=Json/analise_despesas_lucratividade.json
ANALISE_ESTOQUE_PATH=Json/analise_estoque_vendas.json
ANALISE_VENDAS_PATH=Json/analise_vendas_receita.json
```


* **Variáveis de Ambiente:** O arquivo `Scripts/IoT/.env` é crucial para a conexão do IoT (ESSP32 ou Arduino) com o banco de dados. Crie-o com o seguinte conteúdo:

```bash
# Credenciais do PostgreSQL
POSTGRES_DB=[SEU_DB_NAME]
POSTGRES_USER=[SEU_USUARIO]
POSTGRES_PASSWORD=[SUA_SENHA]
POSTGRES_HOST=[SEU_HOST]
POSTGRES_PORT=[SUA_PORTA]
```


* **Tabelas:** Os arquivos `DB/tabela_dados_iot.sql` e `DB/tabela_analise.sql` é necessário executar os comandos dentro do banco de dados utilizado para criar os schemas do projeto para poder receber os dados que serão enviados.



## 🚀 Como Executar o Pipeline
O pipeline deve ser executado sequencialmente:


#### 1.🔁 Dados Bases
* Gere os dados bases para execução dos scripts de análise:

```bash
python Scripts/Dados/estoque.py
python Scripts/Dados/vendas.py
python Scripts/Dados/despesas.py 
```


#### 2.🔁 Execução das Análises
* Gere os relatórios analíticos:

```bash
python Scripts/Analise/despesas_lucratividade.py
python Scripts/Analise/estoque_vendas.py
python Scripts/Analise/vendas_receita.py 
```


#### 3.📈 Machine Learning
* Gere os dados dos modelos preditivos

```bash
python Scripts/Machine_Learning/previsao_vendas.py
python Scripts/Machine_Learning/previsao_despesas.py
```


#### 4.📄 Importação para o Banco de Dados
* Envie os resultados para o PostgreSQL:

```bash
python Scripts/Db/import_dados.py
python Scripts/Db/import_analise.py
python Scripts/Db/import_ml.py
```


#### 5.📊 Visualização de Dados
* O dashboard principal do projeto está contido no arquivo `Page/Dashboard.pbix` e deve ser executado no aplicativo Power BI.
* Ele deve ser conectar ao banco de dados PostgreSQL para ler as tabelas estruturadas criadas anteriormente para atualização das informações nos painéis, que contem as seguintes informações:

    1. Receita e Vendas.
    2. Distribuição de Pagamentos.
    3. Rotatividade de Estoque.
    4. Lucratividade Mensal (Bruta e Líquida).
    5. Projeções de Vendas e Despesas .