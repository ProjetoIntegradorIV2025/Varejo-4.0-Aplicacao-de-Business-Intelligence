-- Tabela para o resumo geral de vendas e receita
CREATE TABLE analise_vendas_receita_geral (
    id SERIAL PRIMARY KEY,
    data_importacao DATE UNIQUE,
    total_vendas NUMERIC(10, 2),
    total_itens_vendidos INTEGER,
    ticket_medio_geral NUMERIC(10, 2)
);

-- Tabela para a distribuição de vendas por forma de pagamento
CREATE TABLE analise_vendas_por_pagamento (
    id SERIAL PRIMARY KEY,
    forma_pagamento VARCHAR(50) UNIQUE,
    total_arrecadado NUMERIC(10, 2),
    percentual NUMERIC(5, 2),
    ticket_medio NUMERIC(10, 2)
);

-- Tabela para a receita por produto
CREATE TABLE analise_receita_por_produto (
    id SERIAL PRIMARY KEY,
    id_produto INTEGER UNIQUE,
    receita NUMERIC(10, 2)
);

-- Tabela para as vendas mensais
CREATE TABLE analise_vendas_mensal (
    id SERIAL PRIMARY KEY,
    mes VARCHAR(7) UNIQUE,
    vendas_total NUMERIC(10, 2)
);

-- Tabela para as vendas por dia da semana
CREATE TABLE analise_vendas_por_dia_semana (
    id SERIAL PRIMARY KEY,
    dia_semana VARCHAR(20) UNIQUE,
    vendas_total NUMERIC(10, 2)
);

-- Tabela para os produtos e sua rotatividade
CREATE TABLE analise_estoque_rotatividade (
    id SERIAL PRIMARY KEY,
    nome_produto VARCHAR(255),
    marca_produto VARCHAR(255),
    total_vendido INTEGER,
    quantidade_em_estoque INTEGER,
    taxa_rotatividade NUMERIC(5, 2),
    tipo_rotatividade VARCHAR(20)
);

-- Tabela para a receita por categoria
CREATE TABLE analise_receita_por_categoria (
    id SERIAL PRIMARY KEY,
    categoria VARCHAR(50) UNIQUE,
    total_vendido INTEGER,
    receita_total NUMERIC(10, 2)
);

-- Tabela para a receita por marca
CREATE TABLE analise_receita_por_marca (
    id SERIAL PRIMARY KEY,
    marca VARCHAR(50) UNIQUE,
    receita NUMERIC(10, 2)
);

-- Tabela para as despesas por categoria
CREATE TABLE analise_despesas_por_categoria (
    id SERIAL PRIMARY KEY,
    categoria VARCHAR(50) UNIQUE,
    valor NUMERIC(10, 2),
    percentual NUMERIC(5, 2)
);

-- Tabela para as despesas mensais
CREATE TABLE analise_despesas_mensal (
    id SERIAL PRIMARY KEY,
    mes VARCHAR(7) UNIQUE,
    total_despesas NUMERIC(10, 2)
);

-- Tabela para o lucro mensal (bruto e líquido)
CREATE TABLE analise_lucro_mensal (
    id SERIAL PRIMARY KEY,
    mes VARCHAR(7) UNIQUE,
    lucro_bruto NUMERIC(10, 2),
    lucro_liquido NUMERIC(10, 2),
    cpv NUMERIC(10, 2)
);

-- Tabela para a margem de lucro por produto
CREATE TABLE analise_margem_lucro_por_produto (
    id SERIAL PRIMARY KEY,
    id_produto INTEGER UNIQUE,
    margem NUMERIC(5, 2)
);

-- Tabela para a margem de lucro por categoria
CREATE TABLE analise_margem_lucro_por_categoria (
    id SERIAL PRIMARY KEY,
    categoria VARCHAR(50) UNIQUE,
    margem NUMERIC(5, 2)
);

-- Tabela para o lucro por dia da semana
CREATE TABLE analise_lucro_por_dia_semana (
    id SERIAL PRIMARY KEY,
    dia_semana VARCHAR(20) UNIQUE,
    lucro NUMERIC(10, 2)
);