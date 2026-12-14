from unittest.mock import MagicMock

import pandas as pd
import pytest
from pandas import DataFrame
from sqlalchemy import create_engine
from sqlalchemy.schema import CreateSchema

from etl_cobertura_vacinal.config import Settings
from etl_cobertura_vacinal.load import carregar_dados, criar_engine
from etl_cobertura_vacinal.transform import transformar_dados


@pytest.fixture
def modelo():
    return transformar_dados(
        DataFrame(
            [
                {
                    "codigo_documento": "a",
                    "data_vacina": "2024-01-18 00:00:00-03",
                    "sigla_uf_paciente": "SP",
                    "codigo_vacina": "74",
                }
            ]
        )
    )


@pytest.fixture
def sqlite():
    """Cria engines SQLite em memória e fecha todas ao final do teste."""
    engines = []

    def criar(**connect_args):
        engine = create_engine("sqlite://", connect_args=connect_args)
        engines.append(engine)
        return engine

    yield criar
    for engine in engines:
        engine.dispose()


def test_criar_engine_usa_postgresql():
    engine = criar_engine(Settings(_env_file=None))

    assert engine.url.drivername == "postgresql+psycopg2"
    assert engine.url.database == "cobertura_vacinal"


def test_carregar_dados_grava_todas_as_tabelas(modelo, sqlite):
    engine = sqlite()

    carregar_dados(modelo, engine)

    fato = pd.read_sql_table("fato_cobertura_vacinal", engine)
    assert fato["doses_aplicadas"].tolist() == [1]
    assert fato["cobertura_percentual"].isna().all()
    localidade = pd.read_sql_table("dim_localidade", engine)
    assert localidade["nome_uf"].tolist() == ["São Paulo"]


def test_carregar_dados_substitui_carga_anterior(modelo, sqlite):
    engine = sqlite()

    carregar_dados(modelo, engine)
    carregar_dados(modelo, engine)

    assert len(pd.read_sql_table("dim_tempo", engine)) == 1


def test_carregar_dados_cria_schema_e_grava_nele(modelo, monkeypatch):
    # O SQLite não tem CREATE SCHEMA, então a conexão é simulada.
    engine = MagicMock()
    conexao = engine.begin.return_value.__enter__.return_value
    chamadas_to_sql = []
    for nome, tabela in modelo.tabelas().items():
        espiao = MagicMock()
        monkeypatch.setattr(tabela, "to_sql", espiao)
        chamadas_to_sql.append(espiao)

    carregar_dados(modelo, engine, schema="dw")

    instrucao = conexao.execute.call_args.args[0]
    assert isinstance(instrucao, CreateSchema)
    assert instrucao.element == "dw"
    for espiao in chamadas_to_sql:
        assert espiao.call_args.kwargs["schema"] == "dw"


def test_carregar_dados_nao_grava_nada_se_falhar(modelo, monkeypatch, sqlite):
    # autocommit=False faz o SQLite desfazer também os CREATE TABLE, como o
    # PostgreSQL faz; no modo padrão do sqlite3 eles seriam confirmados na hora.
    engine = sqlite(autocommit=False)
    monkeypatch.setattr(
        modelo.fato_cobertura_vacinal,
        "to_sql",
        MagicMock(side_effect=RuntimeError("falha simulada")),
    )

    with pytest.raises(RuntimeError):
        carregar_dados(modelo, engine)

    with engine.connect() as conexao:
        tabelas = conexao.exec_driver_sql(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    assert tabelas == []
