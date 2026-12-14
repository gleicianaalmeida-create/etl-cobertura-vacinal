from pathlib import Path

import pytest
from pandas import DataFrame

from etl_cobertura_vacinal.transform_tabnet import (
    codigo_vacina_do_arquivo,
    ler_coberturas,
    preparar_coberturas,
    transformar_tabnet,
)

CSV_TABNET = (
    '"Unidade da Federação";"2021";"2022";" Total"\r\n'
    '"11 Rondônia";"72,99";"102,79";"93,19"\r\n'
    '"35 São Paulo";"68,76";"-";"88,32"\r\n'
    '"Total";"74,97";"90,09";"90,95"\r\n'
)


@pytest.fixture
def planilha():
    return DataFrame(
        {
            "Unidade da Federação": ["11 Rondônia", "35 São Paulo", "Total"],
            "2021": ["72,99", "68,76", "74,97"],
            "2022": ["102,79", "-", "90,09"],
            " Total": ["93,19", "88,32", "90,95"],
        },
        dtype="string",
    )


def test_codigo_vacina_do_arquivo():
    assert codigo_vacina_do_arquivo(Path("cobertura_febreA_uf.csv")) == "FEBRE_AMARELA"
    assert codigo_vacina_do_arquivo(Path("cobertura_hepb_uf.csv")) == "HEPB"


def test_preparar_coberturas_converte_para_formato_longo(planilha):
    coberturas = preparar_coberturas(planilha, "BCG")

    assert list(coberturas.columns) == [
        "ano",
        "sigla_uf",
        "codigo_vacina",
        "cobertura_percentual",
    ]
    registros = {
        (linha.ano, linha.sigla_uf): linha.cobertura_percentual
        for linha in coberturas.itertuples()
    }
    # Sem linha/coluna de total e sem o valor ausente ("-").
    assert registros == {
        (2021, "RO"): 72.99,
        (2022, "RO"): 102.79,
        (2021, "SP"): 68.76,
    }


def test_preparar_coberturas_exige_coluna_uf():
    with pytest.raises(ValueError, match="Unidade da Federação"):
        preparar_coberturas(DataFrame({"2021": ["1,0"]}), "BCG")


def test_ler_coberturas_le_arquivos_do_tabnet(tmp_path):
    (tmp_path / "cobertura_bcg_uf.csv").write_bytes(CSV_TABNET.encode("latin-1"))

    coberturas = ler_coberturas(tmp_path)

    assert len(coberturas) == 3
    assert set(coberturas["codigo_vacina"]) == {"BCG"}


def test_ler_coberturas_sem_arquivos(tmp_path):
    with pytest.raises(FileNotFoundError):
        ler_coberturas(tmp_path)


def test_transformar_tabnet_monta_esquema_estrela(planilha):
    coberturas = preparar_coberturas(planilha, "BCG")

    modelo = transformar_tabnet(coberturas)

    assert modelo.dim_tempo["ano"].tolist() == [2021, 2022]
    assert modelo.dim_localidade["sigla_uf"].tolist() == ["RO", "SP"]
    vacinas = modelo.dim_vacina[["codigo_imunobiologico", "nome_vacina"]]
    assert vacinas.values.tolist() == [["BCG", "BCG"]]
    fato = modelo.fato_cobertura_vacinal
    assert list(fato.columns) == [
        "id_tempo",
        "id_localidade",
        "id_vacina",
        "doses_aplicadas",
        "cobertura_percentual",
    ]
    assert len(fato) == 3
    assert fato["doses_aplicadas"].isna().all()
    assert fato["cobertura_percentual"].sum() == pytest.approx(72.99 + 102.79 + 68.76)
