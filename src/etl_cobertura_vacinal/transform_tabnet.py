"""Transformação das planilhas de cobertura vacinal do TabNet no esquema estrela.

O TabNet (SI-PNI/DATASUS) exporta uma planilha por vacina, no formato largo:
uma linha por UF ("11 Rondônia") e uma coluna por ano, com a cobertura em
percentual ("110,77"). A última linha e a última coluna trazem o total.

Só ``ler_tabnet`` e ``ler_coberturas`` acessam arquivos; as demais funções
recebem e devolvem DataFrames.
"""

from pathlib import Path

import pandas as pd
from pandas import DataFrame

from etl_cobertura_vacinal.transform import (
    ModeloEstrela,
    _com_chave,
    montar_dim_localidade,
    montar_dim_tempo,
)

COLUNA_UF = "Unidade da Federação"
ENCODING_TABNET = "latin-1"
PADRAO_ARQUIVOS = "cobertura_*_uf.csv"

# Código IBGE da UF -> sigla. O TabNet identifica a UF como "<código> <nome>".
CODIGOS_IBGE: dict[str, str] = {
    "11": "RO",
    "12": "AC",
    "13": "AM",
    "14": "RR",
    "15": "PA",
    "16": "AP",
    "17": "TO",
    "21": "MA",
    "22": "PI",
    "23": "CE",
    "24": "RN",
    "25": "PB",
    "26": "PE",
    "27": "AL",
    "28": "SE",
    "29": "BA",
    "31": "MG",
    "32": "ES",
    "33": "RJ",
    "35": "SP",
    "41": "PR",
    "42": "SC",
    "43": "RS",
    "50": "MS",
    "51": "MT",
    "52": "GO",
    "53": "DF",
}

# Trecho do nome do arquivo (cobertura_<trecho>_uf.csv) -> (código, nome da vacina).
VACINAS: dict[str, tuple[str, str]] = {
    "bcg": ("BCG", "BCG"),
    "febreA": ("FEBRE_AMARELA", "Febre Amarela"),
    "penta": ("PENTA", "Pentavalente"),
    "polio": ("POLIO", "Poliomielite"),
    "rota": ("ROTA", "Rotavírus Humano"),
    "triplice": ("TRIPLICE_VIRAL", "Tríplice Viral"),
}


def codigo_vacina_do_arquivo(caminho: Path) -> str:
    """Código da vacina a partir do nome do arquivo (cobertura_<vacina>_uf.csv).

    Vacinas fora de ``VACINAS`` usam o próprio trecho do nome, em maiúsculas.
    """
    trecho = caminho.stem.removeprefix("cobertura_").removesuffix("_uf")
    if trecho in VACINAS:
        return VACINAS[trecho][0]
    return trecho.upper()


def ler_tabnet(caminho: Path) -> DataFrame:
    """Lê uma planilha exportada do TabNet mantendo todos os valores como texto."""
    return pd.read_csv(caminho, sep=";", encoding=ENCODING_TABNET, dtype="string")


def _para_numero(valores: pd.Series) -> pd.Series:
    """Converte "110,77" em 110.77; traços e vazios do TabNet viram nulo."""
    texto = valores.astype("string").str.strip().str.replace(",", ".", regex=False)
    return pd.to_numeric(texto, errors="coerce").astype("Float64")


def preparar_coberturas(tabela: DataFrame, codigo_vacina: str) -> DataFrame:
    """Converte uma planilha do TabNet no formato longo.

    Devolve as colunas ano, sigla_uf, codigo_vacina e cobertura_percentual,
    sem as linhas e colunas de total e sem valores ausentes.
    """
    tabela = tabela.rename(columns=lambda coluna: str(coluna).strip())
    if COLUNA_UF not in tabela.columns:
        raise ValueError(f"Coluna '{COLUNA_UF}' ausente na planilha do TabNet.")

    anos = [coluna for coluna in tabela.columns if coluna.isdigit()]
    longo = tabela.melt(
        id_vars=COLUNA_UF,
        value_vars=anos,
        var_name="ano",
        value_name="cobertura_percentual",
    )
    codigo_uf = longo[COLUNA_UF].astype("string").str.strip().str.slice(0, 2)
    coberturas = DataFrame(
        {
            "ano": longo["ano"].astype("int64"),
            "sigla_uf": codigo_uf.map(CODIGOS_IBGE).astype("string"),
            "codigo_vacina": pd.Series(
                codigo_vacina, index=longo.index, dtype="string"
            ),
            "cobertura_percentual": _para_numero(longo["cobertura_percentual"]),
        }
    )
    return coberturas.dropna().reset_index(drop=True)


def ler_coberturas(diretorio: Path, padrao: str = PADRAO_ARQUIVOS) -> DataFrame:
    """Lê todas as planilhas do diretório e junta as coberturas no formato longo."""
    arquivos = sorted(diretorio.glob(padrao))
    if not arquivos:
        raise FileNotFoundError(f"Nenhum arquivo '{padrao}' em {diretorio}.")
    return pd.concat(
        [
            preparar_coberturas(ler_tabnet(arquivo), codigo_vacina_do_arquivo(arquivo))
            for arquivo in arquivos
        ],
        ignore_index=True,
    )


def montar_dim_vacina_tabnet(coberturas: DataFrame) -> DataFrame:
    """Uma linha por vacina presente nas coberturas, com o nome quando conhecido."""
    nomes = dict(VACINAS.values())
    codigos = sorted(coberturas["codigo_vacina"].unique())
    tabela = DataFrame(
        {
            "codigo_imunobiologico": pd.Series(codigos, dtype="string"),
            "nome_vacina": pd.Series(
                [nomes.get(codigo, pd.NA) for codigo in codigos], dtype="string"
            ),
        }
    )
    return _com_chave(tabela, "id_vacina")


def montar_fato_tabnet(
    coberturas: DataFrame,
    dim_tempo: DataFrame,
    dim_localidade: DataFrame,
    dim_vacina: DataFrame,
) -> DataFrame:
    """Troca ano, UF e vacina pelas chaves e mantém a cobertura informada.

    doses_aplicadas fica nulo: o TabNet exportado traz só o percentual.
    """
    fato = (
        coberturas.merge(dim_tempo, on="ano")
        .merge(dim_localidade[["id_localidade", "sigla_uf"]], on="sigla_uf")
        .merge(
            dim_vacina[["id_vacina", "codigo_imunobiologico"]],
            left_on="codigo_vacina",
            right_on="codigo_imunobiologico",
        )
    )
    fato = fato[["id_tempo", "id_localidade", "id_vacina", "cobertura_percentual"]]
    fato.insert(3, "doses_aplicadas", pd.Series(pd.NA, index=fato.index, dtype="Int64"))
    return fato.sort_values(["id_tempo", "id_localidade", "id_vacina"]).reset_index(
        drop=True
    )


def transformar_tabnet(coberturas: DataFrame) -> ModeloEstrela:
    """Monta o esquema estrela a partir das coberturas no formato longo."""
    coberturas = coberturas.drop_duplicates(
        subset=["ano", "sigla_uf", "codigo_vacina"], keep="last"
    )
    dim_tempo = montar_dim_tempo(coberturas)
    dim_localidade = montar_dim_localidade(coberturas)
    dim_vacina = montar_dim_vacina_tabnet(coberturas)
    fato = montar_fato_tabnet(coberturas, dim_tempo, dim_localidade, dim_vacina)
    return ModeloEstrela(dim_tempo, dim_localidade, dim_vacina, fato)
