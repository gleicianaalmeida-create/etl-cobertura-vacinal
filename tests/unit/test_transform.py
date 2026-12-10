import pandas as pd
import pytest
from pandas import DataFrame

from etl_cobertura_vacinal.transform import (
    ModeloEstrela,
    preparar_doses,
    transformar_dados,
)


def registro(documento, data="2024-01-18 00:00:00-03", uf="SP", vacina="74"):
    return {
        "codigo_documento": documento,
        "data_vacina": data,
        "sigla_uf_paciente": uf,
        "codigo_vacina": vacina,
    }


@pytest.fixture
def dados_brutos():
    return DataFrame(
        [
            registro("a"),
            registro("b"),
            registro("b"),  # duplicado
            registro("c", uf=" rj "),
            registro("d", vacina="9"),
            registro("e", data="2023-12-31 00:00:00-03"),
            registro("f", uf=None),  # sem UF
            registro("g", uf="XX"),  # UF inválida
            registro("h", vacina=None),  # sem vacina
            registro("i", data=None),  # sem data
        ]
    )


def test_preparar_doses_limpa_e_padroniza(dados_brutos):
    doses = preparar_doses(dados_brutos)

    assert len(doses) == 5
    assert list(doses.columns) == ["ano", "sigla_uf", "codigo_vacina"]
    assert set(doses["sigla_uf"]) == {"SP", "RJ"}
    assert set(doses["ano"]) == {2023, 2024}


def test_preparar_doses_exige_colunas_de_origem():
    with pytest.raises(ValueError, match="codigo_vacina"):
        preparar_doses(DataFrame([{"codigo_documento": "a", "data_vacina": "x"}]))


def test_transformar_dados_monta_dimensoes(dados_brutos):
    modelo = transformar_dados(dados_brutos)

    assert modelo.dim_tempo.to_dict("records") == [
        {"id_tempo": 1, "ano": 2023},
        {"id_tempo": 2, "ano": 2024},
    ]
    assert modelo.dim_localidade[["sigla_uf", "nome_uf", "regiao"]].values.tolist() == [
        ["RJ", "Rio de Janeiro", "Sudeste"],
        ["SP", "São Paulo", "Sudeste"],
    ]
    assert modelo.dim_vacina["codigo_imunobiologico"].tolist() == ["9", "74"]
    assert modelo.dim_vacina["nome_vacina"].isna().all()


def test_transformar_dados_conta_doses_na_fato(dados_brutos):
    modelo = transformar_dados(dados_brutos)

    fato = (
        modelo.fato_cobertura_vacinal.merge(modelo.dim_tempo, on="id_tempo")
        .merge(modelo.dim_localidade, on="id_localidade")
        .merge(modelo.dim_vacina, on="id_vacina")
    )
    contagem = {
        (linha.ano, linha.sigla_uf, linha.codigo_imunobiologico): linha.doses_aplicadas
        for linha in fato.itertuples()
    }
    assert contagem == {
        (2023, "SP", "74"): 1,
        (2024, "SP", "74"): 2,
        (2024, "SP", "9"): 1,
        (2024, "RJ", "74"): 1,
    }
    assert modelo.fato_cobertura_vacinal["doses_aplicadas"].sum() == 5
    assert modelo.fato_cobertura_vacinal["cobertura_percentual"].isna().all()


def test_transformar_dados_vazios_gera_tabelas_vazias():
    vazio = DataFrame(
        columns=[
            "codigo_documento",
            "data_vacina",
            "sigla_uf_paciente",
            "codigo_vacina",
        ]
    )

    modelo = transformar_dados(vazio)

    assert all(tabela.empty for tabela in modelo.tabelas().values())


def test_tabelas_lista_dimensoes_antes_da_fato():
    vazio = pd.DataFrame()
    modelo = ModeloEstrela(vazio, vazio, vazio, vazio)

    assert list(modelo.tabelas()) == [
        "dim_tempo",
        "dim_localidade",
        "dim_vacina",
        "fato_cobertura_vacinal",
    ]
