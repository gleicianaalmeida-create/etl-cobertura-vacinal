"""Transformação das doses aplicadas no esquema estrela.

Todas as funções deste módulo são puras: recebem DataFrames e devolvem
DataFrames, sem acessar API nem banco de dados.
"""

from dataclasses import dataclass

import pandas as pd
from pandas import DataFrame

COLUNAS_ORIGEM = (
    "codigo_documento",
    "data_vacina",
    "sigla_uf_paciente",
    "codigo_vacina",
)

# Sigla -> (nome da UF, região). Tabela fixa para não depender da grafia da API.
UFS: dict[str, tuple[str, str]] = {
    "AC": ("Acre", "Norte"),
    "AL": ("Alagoas", "Nordeste"),
    "AM": ("Amazonas", "Norte"),
    "AP": ("Amapá", "Norte"),
    "BA": ("Bahia", "Nordeste"),
    "CE": ("Ceará", "Nordeste"),
    "DF": ("Distrito Federal", "Centro-Oeste"),
    "ES": ("Espírito Santo", "Sudeste"),
    "GO": ("Goiás", "Centro-Oeste"),
    "MA": ("Maranhão", "Nordeste"),
    "MG": ("Minas Gerais", "Sudeste"),
    "MS": ("Mato Grosso do Sul", "Centro-Oeste"),
    "MT": ("Mato Grosso", "Centro-Oeste"),
    "PA": ("Pará", "Norte"),
    "PB": ("Paraíba", "Nordeste"),
    "PE": ("Pernambuco", "Nordeste"),
    "PI": ("Piauí", "Nordeste"),
    "PR": ("Paraná", "Sul"),
    "RJ": ("Rio de Janeiro", "Sudeste"),
    "RN": ("Rio Grande do Norte", "Nordeste"),
    "RO": ("Rondônia", "Norte"),
    "RR": ("Roraima", "Norte"),
    "RS": ("Rio Grande do Sul", "Sul"),
    "SC": ("Santa Catarina", "Sul"),
    "SE": ("Sergipe", "Nordeste"),
    "SP": ("São Paulo", "Sudeste"),
    "TO": ("Tocantins", "Norte"),
}


@dataclass(frozen=True)
class ModeloEstrela:
    """Tabelas do esquema estrela prontas para carga."""

    dim_tempo: DataFrame
    dim_localidade: DataFrame
    dim_vacina: DataFrame
    fato_cobertura_vacinal: DataFrame

    def tabelas(self) -> dict[str, DataFrame]:
        """Tabelas por nome, com as dimensões antes da fato."""
        return {
            "dim_tempo": self.dim_tempo,
            "dim_localidade": self.dim_localidade,
            "dim_vacina": self.dim_vacina,
            "fato_cobertura_vacinal": self.fato_cobertura_vacinal,
        }


def preparar_doses(dados: DataFrame) -> DataFrame:
    """Padroniza os registros brutos em colunas ano, sigla_uf e codigo_vacina.

    Remove registros duplicados, sem data, sem vacina ou com UF inválida.
    """
    faltantes = [coluna for coluna in COLUNAS_ORIGEM if coluna not in dados.columns]
    if faltantes:
        raise ValueError(f"Colunas ausentes nos dados extraídos: {faltantes}")

    unicos = dados.drop_duplicates(subset="codigo_documento")
    data = unicos["data_vacina"].astype("string").str.slice(0, 10)
    doses = DataFrame(
        {
            "ano": pd.to_datetime(data, format="%Y-%m-%d", errors="coerce").dt.year,
            "sigla_uf": unicos["sigla_uf_paciente"]
            .astype("string")
            .str.strip()
            .str.upper(),
            "codigo_vacina": unicos["codigo_vacina"].astype("string").str.strip(),
        }
    )
    doses = doses.dropna()
    doses = doses[doses["sigla_uf"].isin(list(UFS)) & (doses["codigo_vacina"] != "")]
    return doses.astype({"ano": "int64"}).reset_index(drop=True)


def _com_chave(tabela: DataFrame, coluna_id: str) -> DataFrame:
    """Adiciona uma chave substituta sequencial (1, 2, 3...) como primeira coluna."""
    tabela = tabela.reset_index(drop=True)
    tabela.insert(0, coluna_id, range(1, len(tabela) + 1))
    return tabela


def montar_dim_tempo(doses: DataFrame) -> DataFrame:
    """Uma linha por ano presente nas doses."""
    anos = sorted(doses["ano"].unique())
    return _com_chave(DataFrame({"ano": pd.Series(anos, dtype="int64")}), "id_tempo")


def montar_dim_localidade(doses: DataFrame) -> DataFrame:
    """Uma linha por UF presente nas doses, com nome e região."""
    siglas = sorted(doses["sigla_uf"].unique())
    tabela = DataFrame(
        {
            "sigla_uf": siglas,
            "nome_uf": [UFS[sigla][0] for sigla in siglas],
            "regiao": [UFS[sigla][1] for sigla in siglas],
        },
        dtype="string",
    )
    return _com_chave(tabela, "id_localidade")


def montar_dim_vacina(doses: DataFrame) -> DataFrame:
    """Uma linha por código de vacina presente nas doses.

    A API não informa o nome da vacina, então nome_vacina fica nulo.
    """
    codigos = sorted(doses["codigo_vacina"].unique(), key=lambda c: (len(c), c))
    tabela = DataFrame(
        {
            "codigo_imunobiologico": pd.Series(codigos, dtype="string"),
            "nome_vacina": pd.Series(pd.NA, index=range(len(codigos)), dtype="string"),
        }
    )
    return _com_chave(tabela, "id_vacina")


def montar_fato(
    doses: DataFrame,
    dim_tempo: DataFrame,
    dim_localidade: DataFrame,
    dim_vacina: DataFrame,
) -> DataFrame:
    """Conta as doses por ano, UF e vacina e troca os valores pelas chaves.

    cobertura_percentual fica nulo: a API não traz a população-alvo necessária
    para calcular o percentual.
    """
    contagem = (
        doses.groupby(["ano", "sigla_uf", "codigo_vacina"])
        .size()
        .reset_index(name="doses_aplicadas")
    )
    fato = (
        contagem.merge(dim_tempo, on="ano")
        .merge(dim_localidade[["id_localidade", "sigla_uf"]], on="sigla_uf")
        .merge(
            dim_vacina[["id_vacina", "codigo_imunobiologico"]],
            left_on="codigo_vacina",
            right_on="codigo_imunobiologico",
        )
    )
    fato = fato[["id_tempo", "id_localidade", "id_vacina", "doses_aplicadas"]]
    fato = fato.astype({"doses_aplicadas": "int64"})
    fato["cobertura_percentual"] = pd.Series(pd.NA, index=fato.index, dtype="Float64")
    return fato.sort_values(["id_tempo", "id_localidade", "id_vacina"]).reset_index(
        drop=True
    )


def transformar_dados(dados: DataFrame) -> ModeloEstrela:
    """Transforma os registros brutos nas tabelas do esquema estrela."""
    doses = preparar_doses(dados)
    dim_tempo = montar_dim_tempo(doses)
    dim_localidade = montar_dim_localidade(doses)
    dim_vacina = montar_dim_vacina(doses)
    fato = montar_fato(doses, dim_tempo, dim_localidade, dim_vacina)
    return ModeloEstrela(dim_tempo, dim_localidade, dim_vacina, fato)
