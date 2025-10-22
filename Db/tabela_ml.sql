-- 1. Tabela Principal (Previsão Geral)
-- Esta tabela armazena os dados de resumo das previsões de despesas e vendas para um determinado mês.

CREATE TABLE IF NOT EXISTS previsao_geral (
    id_previsao SERIAL PRIMARY KEY,
    mes_previsao DATE NOT NULL UNIQUE, -- Chave que garante apenas uma previsão por mês
    -- Dados de Despesas
    despesa_prevista_geral NUMERIC(10, 2) NOT NULL,
    -- Dados de Vendas
    vendas_previstas_total NUMERIC(10, 2) NOT NULL,
    quantidade_sapatos_prevista_total NUMERIC(8, 0) NOT NULL,
    data_carga TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 2. Tabela de Detalhes de Despesas por Conta

CREATE TABLE IF NOT EXISTS previsao_despesas_detalhe (
    id_despesa_detalhe SERIAL PRIMARY KEY,
    id_previsao INTEGER REFERENCES previsao_geral(id_previsao) ON DELETE CASCADE,
    conta VARCHAR(100) NOT NULL,
    valor_previsto NUMERIC(10, 2) NOT NULL
);

-- 3. Tabela de Detalhes de Vendas por Categoria

CREATE TABLE IF NOT EXISTS previsao_vendas_categoria (
    id_venda_categoria SERIAL PRIMARY KEY,
    id_previsao INTEGER REFERENCES previsao_geral(id_previsao) ON DELETE CASCADE,
    categoria VARCHAR(50) NOT NULL,
    faturamento_previsto NUMERIC(10, 2) NOT NULL,
    quantidade_prevista NUMERIC(8, 0) NOT NULL
);

-- 4. Tabela de Detalhes de Vendas por Marcas (Top 5)

CREATE TABLE IF NOT EXISTS previsao_vendas_marcas (
    id_venda_marca SERIAL PRIMARY KEY,
    id_previsao INTEGER REFERENCES previsao_geral(id_previsao) ON DELETE CASCADE,
    marca VARCHAR(100) NOT NULL,
    percentual_historico NUMERIC(5, 2) NOT NULL,
    faturamento_previsto NUMERIC(10, 2) NOT NULL
);