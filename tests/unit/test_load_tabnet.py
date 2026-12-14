from unittest.mock import MagicMock

import pandas as pd
import pytest
from pandas import DataFrame

from etl_cobertura_vacinal import load
from etl_cobertura_vacinal.load import (
    carregar_tabnet,
    dim_localidade_para_banco,
    dim_vacina_para_banco,
    fato_com_chaves_naturais,
    ligar_fato_aos_ids,
)
from etl_cobertura_vacinal.transform_tabnet import transformar_tabnet


@pytest.fixture
def modelo():
    coberturas = DataFrame(
        {
            "ano": pd.Series([2021, 2022, 2021], dtype="int64"),
            "sigla_uf": pd.Series(["RO", "RO", "SP"], dtype="string"),
            "codigo_vacina": pd.Series(["BCG", "BCG", "HEPB"], dtype="string"),
            "cobertura_percentual": pd.Series(
                [72.99, 102.79, 68.76], dtype="Float64"
            ),
        }
    )
    return transformar_tabnet(coberturas)


@pytest.fixture
def ids_banco():
    """Ids como o PostgreSQL os devolveria, diferentes dos gerados no Python."""
    return (
        DataFrame({"id_tempo": [10, 20], "ano": [2021, 2022]}),
        DataFrame({"id_localidade": [7, 8], "uf": ["RO", "SP"]}),
        DataFrame({"id_vacina": [3, 4], "codigo_imuno": ["BCG", "HEPB"]}),
    )


def test_dim_localidade_para_banco(modelo):
    dim = dim_localidade_para_banco(modelo)

    assert list(dim.columns) == ["codigo_uf", "uf", "nome_uf", "regiao"]
    assert dim["codigo_uf"].tolist() == ["11", "35"]
    assert dim["uf"].tolist() == ["RO", "SP"]
    assert dim["nome_uf"].tolist() == ["Rondônia", "São Paulo"]
    assert dim["regiao"].tolist() == ["Norte", "Sudeste"]


def test_dim_vacina_para_banco_aplica_metas_e_nome_padrao(modelo):
    dim = dim_vacina_para_banco(modelo)

    assert list(dim.columns) == ["codigo_imuno", "nome_vacina", "meta_cobertura_pct"]
    assert dim.values.tolist() == [
        ["BCG", "BCG", 90.0],
        # Vacina sem nome conhecido usa o próprio código e a meta padrão.
        ["HEPB", "HEPB", 95.0],
    ]


def test_fato_com_chaves_naturais(modelo):
    fato = fato_com_chaves_naturais(modelo)

    assert list(fato.columns) == [
        "ano",
        "sigla_uf",
        "codigo_imuno",
        "cobertura_percentual",
        "doses_aplicadas",
    ]
    registros = {
        (linha.ano, linha.sigla_uf, linha.codigo_imuno): linha.cobertura_percentual
        for linha in fato.itertuples()
    }
    assert registros == {
        (2021, "RO", "BCG"): 72.99,
        (2022, "RO", "BCG"): 102.79,
        (2021, "SP", "HEPB"): 68.76,
    }


def test_ligar_fato_aos_ids_usa_ids_do_banco(modelo, ids_banco):
    fato = ligar_fato_aos_ids(fato_com_chaves_naturais(modelo), *ids_banco)

    assert list(fato.columns) == [
        "id_tempo",
        "id_localidade",
        "id_vacina",
        "cobertura_vacinal_pct",
        "doses_aplicadas",
    ]
    chaves = sorted(
        zip(fato["id_tempo"], fato["id_localidade"], fato["id_vacina"])
    )
    assert chaves == [(10, 7, 3), (10, 8, 4), (20, 7, 3)]


def test_ligar_fato_aos_ids_falha_sem_correspondencia(modelo, ids_banco):
    ids_tempo, ids_localidade, ids_vacina = ids_banco

    with pytest.raises(ValueError, match="1 linha"):
        ligar_fato_aos_ids(
            fato_com_chaves_naturais(modelo),
            ids_tempo,
            ids_localidade[ids_localidade["uf"] != "SP"],
            ids_vacina,
        )


@pytest.mark.parametrize("schema", ["DW", "dw;drop", "1dw", "dw.x", ""])
def test_carregar_tabnet_rejeita_schema_invalido(modelo, schema):
    engine = MagicMock()

    with pytest.raises(ValueError, match="schema inválido"):
        carregar_tabnet(modelo, engine, schema=schema)

    engine.begin.assert_not_called()


@pytest.fixture
def carga_simulada(monkeypatch, ids_banco):
    """Simula o banco: o SQLite não tem TRUNCATE nem schemas como o PostgreSQL."""
    engine = MagicMock()
    conexao = engine.begin.return_value.__enter__.return_value
    gravadas = {}

    def to_sql_falso(tabela, nome, con, *, schema, if_exists, index):
        assert con is conexao
        assert (schema, if_exists, index) == ("dw", "append", False)
        gravadas[nome] = tabela.copy()

    ids_por_tabela = dict(zip(["dim_tempo", "dim_localidade", "dim_vacina"], ids_banco))

    def ler_ids_falso(con, sql):
        assert con is conexao
        return next(ids for nome, ids in ids_por_tabela.items() if f"dw.{nome}" in sql)

    monkeypatch.setattr(DataFrame, "to_sql", to_sql_falso)
    monkeypatch.setattr(load, "_ler_ids", ler_ids_falso)
    return engine, conexao, gravadas


def test_carregar_tabnet_esvazia_tabelas_e_acrescenta_anos(modelo, carga_simulada):
    engine, conexao, _ = carga_simulada

    carregar_tabnet(modelo, engine)

    truncate, insert = conexao.execute.call_args_list
    sql_truncate = str(truncate.args[0])
    assert sql_truncate.startswith("TRUNCATE dw.fato_cobertura_vacinal")
    assert "dw.dim_localidade" in sql_truncate
    assert "dw.dim_vacina" in sql_truncate
    assert "dw.dim_tempo" not in sql_truncate
    assert "RESTART IDENTITY" in sql_truncate

    assert "ON CONFLICT (ano) DO NOTHING" in str(insert.args[0])
    assert insert.args[1] == [{"ano": 2021}, {"ano": 2022}]


def test_carregar_tabnet_grava_dimensoes_e_fato(modelo, carga_simulada):
    engine, _, gravadas = carga_simulada

    carregar_tabnet(modelo, engine)

    assert list(gravadas) == ["dim_localidade", "dim_vacina", "fato_cobertura_vacinal"]
    assert gravadas["dim_localidade"]["uf"].tolist() == ["RO", "SP"]
    assert gravadas["dim_vacina"]["codigo_imuno"].tolist() == ["BCG", "HEPB"]
    fato = gravadas["fato_cobertura_vacinal"]
    assert len(fato) == 3
    assert set(fato["id_tempo"]) == {10, 20}
    assert fato["cobertura_vacinal_pct"].sum() == pytest.approx(
        72.99 + 102.79 + 68.76
    )


def test_carregar_tabnet_propaga_falha_dentro_da_transacao(modelo, monkeypatch):
    engine = MagicMock()
    contexto = engine.begin.return_value
    conexao = contexto.__enter__.return_value
    conexao.execute.side_effect = RuntimeError("falha simulada")
    monkeypatch.setattr(DataFrame, "to_sql", MagicMock())

    with pytest.raises(RuntimeError):
        carregar_tabnet(modelo, engine)

    # A exceção chega ao __exit__ do engine.begin(), que desfaz a transação.
    exc_type = contexto.__exit__.call_args.args[0]
    assert exc_type is RuntimeError
