-- Criação da tabela de Estoque
-- Esta tabela armazena os dados dos produtos em inventário.
CREATE TABLE Estoque (
    id_produto VARCHAR(4) PRIMARY KEY,
    nome_produto VARCHAR(255) NOT NULL,
    marca_produto VARCHAR(255),
    categoria VARCHAR(50),
    quantidade_em_estoque INTEGER NOT NULL,
    preco_unitario NUMERIC(10, 2) NOT NULL,
    preco_bruto NUMERIC(10, 2) NOT NULL
);

-- Criação da tabela de Vendas
-- Esta tabela armazena cada transação de venda realizada.
-- A coluna id_produto é uma chave estrangeira, conectando a venda ao produto no estoque.
CREATE TABLE Vendas (
    id_transacao VARCHAR(100) PRIMARY KEY,
    id_produto VARCHAR(4) NOT NULL,
    quantidade_vendida INTEGER NOT NULL,
    data_hora_venda TIMESTAMP NOT NULL,
    valor_total NUMERIC(10, 2) NOT NULL,
    metodo_pagamento VARCHAR(50),
    FOREIGN KEY (id_produto) REFERENCES Estoque(id_produto)
);

-- Criação da tabela de Despesas
-- Esta tabela registra as despesas operacionais do negócio.
CREATE TABLE Despesas (
    id_despesa INTEGER PRIMARY KEY,
    descricao VARCHAR(255) NOT NULL,
    categoria_despesa VARCHAR(50),
    valor NUMERIC(10, 2) NOT NULL,
    data_despesa DATE NOT NULL
);

-- Criação da tabela de Sensores Iot
-- Esta tabela registra as interações dos clientes com os produtos
CREATE TABLE IF NOT EXISTS sensores_iot (
    id_sensor INT NOT NULL,
    id_produto VARCHAR(50) NOT NULL,
    data_hora TIMESTAMP WITH TIME ZONE NOT NULL,
    tempo_retirado_segundos INT NOT NULL,
    PRIMARY KEY (id_sensor, data_hora)
);