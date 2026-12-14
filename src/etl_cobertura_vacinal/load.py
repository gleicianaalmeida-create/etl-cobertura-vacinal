"""Carga das tabelas do esquema estrela no banco de dados."""

import logging
import re

import pandas as pd
from pandas import DataFrame
from sqlalchemy import Connection, Engine, create_engine, text
from sqlalchemy.schema import CreateSchema

from etl_cobertura_vacinal.config import Settings
from etl_cobertura_vacinal.transform import ModeloEstrela
from etl_cobertura_vacinal.transform_tabnet import CODIGOS_IBGE

logger = logging.getLogger(__name__)

# Vacinas com meta de cobertura de 90%; as demais seguem o padrão de 95%.
METAS_90 = frozenset({"BCG", "ROTA"})
SIGLA_PARA_CODIGO_UF = {sigla: codigo for codigo, sigla in CODIGOS_IBGE.items()}


def criar_engine(config: Settings) -> Engine:
    """Cria a conexão do SQLAlchemy com o PostgreSQL configurado."""
    return create_engine(config.database_url)


def carregar_dados(
    modelo: ModeloEstrela, engine: Engine, schema: str | None = None
) -> None:
    """Grava todas as tabelas numa única transação, recriando-as a cada carga.

    Como as chaves substitutas são geradas a cada execução, as tabelas são
    substituídas por inteiro (carga completa). Se algo falhar, nada é gravado.
    Com ``schema``, as tabelas vão para esse schema, criado se não existir;
    sem ele, vão para o schema padrão da conexão.
    """
    with engine.begin() as conexao:
        if schema:
            conexao.execute(CreateSchema(schema, if_not_exists=True))
        for nome, tabela in modelo.tabelas().items():
            tabela.to_sql(
                nome, conexao, schema=schema, if_exists="replace", index=False
            )
            logger.info("Tabela %s carregada com %s linha(s).", nome, len(tabela))


# ---------------------------------------------------------------------------
# Carga do TabNet nas tabelas criadas pelo SQL (sql/schema.sql)
# ---------------------------------------------------------------------------


def dim_localidade_para_banco(modelo: ModeloEstrela) -> DataFrame:
    """Converte a dim_localidade do Python para as colunas da tabela no banco."""
    dim = modelo.dim_localidade
    return DataFrame(
        {
            "codigo_uf": dim["sigla_uf"].map(SIGLA_PARA_CODIGO_UF),
            "uf": dim["sigla_uf"],
            "nome_uf": dim["nome_uf"],
            "regiao": dim["regiao"],
        }
    )


def dim_vacina_para_banco(modelo: ModeloEstrela) -> DataFrame:
    """Converte a dim_vacina do Python para as colunas da tabela no banco."""
    dim = modelo.dim_vacina
    codigos = dim["codigo_imunobiologico"]
    return DataFrame(
        {
            "codigo_imuno": codigos,
            "nome_vacina": dim["nome_vacina"].fillna(codigos),
            "meta_cobertura_pct": [
                90.0 if codigo in METAS_90 else 95.0 for codigo in codigos
            ],
        }
    )


def fato_com_chaves_naturais(modelo: ModeloEstrela) -> DataFrame:
    """Troca os ids gerados no Python por ano, sigla da UF e código da vacina.

    Os ids do banco são criados pelo próprio PostgreSQL, então a fato precisa
    das chaves naturais para ser ligada às dimensões depois da carga delas.
    """
    fato = (
        modelo.fato_cobertura_vacinal.merge(modelo.dim_tempo, on="id_tempo")
        .merge(modelo.dim_localidade[["id_localidade", "sigla_uf"]], on="id_localidade")
        .merge(
            modelo.dim_vacina[["id_vacina", "codigo_imunobiologico"]], on="id_vacina"
        )
    )
    return fato[
        [
            "ano",
            "sigla_uf",
            "codigo_imunobiologico",
            "cobertura_percentual",
            "doses_aplicadas",
        ]
    ].rename(columns={"codigo_imunobiologico": "codigo_imuno"})


def ligar_fato_aos_ids(
    fato: DataFrame,
    ids_tempo: DataFrame,
    ids_localidade: DataFrame,
    ids_vacina: DataFrame,
) -> DataFrame:
    """Troca as chaves naturais pelos ids do banco e confere se nada se perdeu."""
    ligada = (
        fato.merge(ids_tempo, on="ano")
        .merge(ids_localidade, left_on="sigla_uf", right_on="uf")
        .merge(ids_vacina, on="codigo_imuno")
    )
    if len(ligada) != len(fato):
        raise ValueError(
            f"{len(fato) - len(ligada)} linha(s) da fato sem correspondência nas "
            "dimensões do banco."
        )
    return ligada[
        [
            "id_tempo",
            "id_localidade",
            "id_vacina",
            "cobertura_percentual",
            "doses_aplicadas",
        ]
    ].rename(columns={"cobertura_percentual": "cobertura_vacinal_pct"})


def _validar_schema(schema: str) -> str:
    """Aceita só nomes simples de schema, pois o nome entra no texto do SQL."""
    if not re.fullmatch(r"[a-z_][a-z0-9_]*", schema):
        raise ValueError(f"Nome de schema inválido: {schema!r}")
    return schema


def _ler_ids(conexao: Connection, sql: str) -> DataFrame:
    return pd.read_sql(text(sql), conexao)


def carregar_tabnet(modelo: ModeloEstrela, engine: Engine, schema: str = "dw") -> None:
    """Carrega o modelo do TabNet nas tabelas já criadas no banco.

    Diferente de ``carregar_dados``, não recria as tabelas: mantém as chaves,
    CHECKs e a view criados pelo SQL. Tudo roda numa única transação; se algo
    falhar, o banco volta a ficar como estava.

    - dim_tempo: só acrescenta anos que faltam (os já cadastrados ficam).
    - dim_localidade, dim_vacina e fato: são esvaziadas e carregadas de novo.
    """
    s = _validar_schema(schema)
    fato = fato_com_chaves_naturais(modelo)

    with engine.begin() as conexao:
        conexao.execute(
            text(
                f"TRUNCATE {s}.fato_cobertura_vacinal, {s}.dim_localidade, "
                f"{s}.dim_vacina RESTART IDENTITY"
            )
        )

        anos = [{"ano": int(ano)} for ano in modelo.dim_tempo["ano"]]
        conexao.execute(
            text(
                f"INSERT INTO {s}.dim_tempo (ano) VALUES (:ano) "
                "ON CONFLICT (ano) DO NOTHING"
            ),
            anos,
        )

        localidades = dim_localidade_para_banco(modelo)
        localidades.to_sql(
            "dim_localidade", conexao, schema=s, if_exists="append", index=False
        )
        vacinas = dim_vacina_para_banco(modelo)
        vacinas.to_sql("dim_vacina", conexao, schema=s, if_exists="append", index=False)

        fato_banco = ligar_fato_aos_ids(
            fato,
            _ler_ids(conexao, f"SELECT id_tempo, ano FROM {s}.dim_tempo"),
            _ler_ids(conexao, f"SELECT id_localidade, uf FROM {s}.dim_localidade"),
            _ler_ids(conexao, f"SELECT id_vacina, codigo_imuno FROM {s}.dim_vacina"),
        )
        fato_banco.to_sql(
            "fato_cobertura_vacinal",
            conexao,
            schema=s,
            if_exists="append",
            index=False,
        )

    logger.info(
        "Carga TabNet concluída: %d UF(s), %d vacina(s), %d linha(s) na fato.",
        len(localidades),
        len(vacinas),
        len(fato_banco),
    )
