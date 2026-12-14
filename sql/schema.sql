-- =====================================================================
-- Esquema estrela: Cobertura Vacinal no Brasil (PostgreSQL 13+)
-- Fonte: TabNet / SI-PNI (DATASUS), cobertura (%) por UF, 2015–2022
-- Grão da fato: 1 linha por ano x UF x vacina
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS dw;
SET search_path TO dw, public;

-- ---------------------------------------------------------------------
-- Dimensão Tempo
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_tempo (
    id_tempo          INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ano               SMALLINT NOT NULL UNIQUE CHECK (ano BETWEEN 1990 AND 2100),
    decada            SMALLINT GENERATED ALWAYS AS ((ano / 10) * 10) STORED,
    periodo_pandemia  BOOLEAN NOT NULL DEFAULT FALSE
);

-- ---------------------------------------------------------------------
-- Dimensão Localidade (grão: UF)
-- codigo_uf = código IBGE da UF (ex.: 11 = Rondônia); 1º dígito = região
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_localidade (
    id_localidade  INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo_uf      CHAR(2)     NOT NULL UNIQUE CHECK (codigo_uf ~ '^[1-5][0-9]$'),
    uf             CHAR(2)     NOT NULL UNIQUE CHECK (uf ~ '^[A-Z]{2}$'),
    nome_uf        VARCHAR(30) NOT NULL,
    regiao         VARCHAR(30) NOT NULL
                   CHECK (regiao IN ('Norte', 'Nordeste', 'Centro-Oeste', 'Sudeste', 'Sul'))
);

-- ---------------------------------------------------------------------
-- Dimensão Vacina
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_vacina (
    id_vacina           INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo_imuno        VARCHAR(20)  NOT NULL UNIQUE,
    nome_vacina         VARCHAR(150) NOT NULL,
    doenca_alvo         VARCHAR(150),
    publico_alvo        VARCHAR(100),
    meta_cobertura_pct  NUMERIC(5, 2) NOT NULL DEFAULT 95.00
                        CHECK (meta_cobertura_pct BETWEEN 0 AND 100)
);

-- ---------------------------------------------------------------------
-- Fato Cobertura Vacinal
-- O TabNet entrega a cobertura pronta: ela é a medida principal.
-- Doses e população ficam opcionais (o TabNet exportado não as traz).
-- Cobertura acima de 100% existe nos dados, por isso não há teto.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fato_cobertura_vacinal (
    id_fato                BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_tempo               INT NOT NULL REFERENCES dim_tempo (id_tempo),
    id_localidade          INT NOT NULL REFERENCES dim_localidade (id_localidade),
    id_vacina              INT NOT NULL REFERENCES dim_vacina (id_vacina),
    cobertura_vacinal_pct  NUMERIC(7, 2) NOT NULL CHECK (cobertura_vacinal_pct >= 0),
    doses_aplicadas        BIGINT CHECK (doses_aplicadas >= 0),
    populacao_alvo         BIGINT CHECK (populacao_alvo > 0),
    data_carga             TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_fato_vacinacao UNIQUE (id_tempo, id_localidade, id_vacina)
);

-- O PostgreSQL não indexa chaves estrangeiras automaticamente.
CREATE INDEX IF NOT EXISTS ix_fato_localidade ON fato_cobertura_vacinal (id_localidade);
CREATE INDEX IF NOT EXISTS ix_fato_vacina     ON fato_cobertura_vacinal (id_vacina);

-- ---------------------------------------------------------------------
-- View analítica: atingiu_meta calculado na consulta, sempre coerente com a meta
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_cobertura AS
SELECT
    t.ano,
    t.periodo_pandemia,
    l.uf,
    l.nome_uf,
    l.regiao,
    v.nome_vacina,
    f.cobertura_vacinal_pct,
    v.meta_cobertura_pct,
    (f.cobertura_vacinal_pct >= v.meta_cobertura_pct) AS atingiu_meta
FROM fato_cobertura_vacinal f
JOIN dim_tempo      t ON t.id_tempo      = f.id_tempo
JOIN dim_localidade l ON l.id_localidade = f.id_localidade
JOIN dim_vacina     v ON v.id_vacina     = f.id_vacina;

-- ---------------------------------------------------------------------
-- Carga inicial da dim_tempo (2020 e 2021 marcados como pandemia)
-- ---------------------------------------------------------------------
INSERT INTO dim_tempo (ano, periodo_pandemia)
SELECT ano, ano IN (2020, 2021)
FROM generate_series(2015, 2024) AS ano
ON CONFLICT (ano) DO NOTHING;
