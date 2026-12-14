"""Roda a transformação do TabNet sobre as planilhas reais de data/raw.

Lê os arquivos cobertura_*_uf.csv, monta o esquema estrela e mostra um resumo
de cada tabela, para conferir o resultado antes de carregar no banco.

Uso:
    poetry run python scripts/testar_transform.py
    poetry run python scripts/testar_transform.py --pasta data/raw --linhas 10
"""

import argparse
import sys
from pathlib import Path

from pandas import DataFrame

from etl_cobertura_vacinal.transform_tabnet import (
    PADRAO_ARQUIVOS,
    ler_coberturas,
    transformar_tabnet,
)

PASTA_RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def secao(titulo: str) -> None:
    """Imprime um título de seção."""
    print(f"\n{'=' * 80}\n{titulo}\n{'=' * 80}")


def resumir(nome: str, tabela: DataFrame, linhas: int) -> None:
    """Mostra dimensões, tipos, nulos e as primeiras linhas de uma tabela."""
    secao(f"{nome}: {len(tabela):,} linhas x {tabela.shape[1]} colunas")
    print(
        DataFrame(
            {"tipo": tabela.dtypes.astype(str), "nulos": tabela.isna().sum()}
        ).to_string()
    )
    print()
    print(tabela.head(linhas).to_string(index=False))


def main() -> None:
    """Lê os argumentos, executa a transformação e imprime o resumo."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--pasta", type=Path, default=PASTA_RAW, help="Pasta com as planilhas."
    )
    parser.add_argument(
        "--linhas", type=int, default=5, help="Quantidade de linhas de exemplo."
    )
    args = parser.parse_args()

    try:
        coberturas = ler_coberturas(args.pasta, PADRAO_ARQUIVOS)
    except FileNotFoundError as erro:
        print(erro)
        sys.exit(1)

    secao("Coberturas (formato longo)")
    print(f"{len(coberturas):,} registros")
    print(coberturas.groupby("codigo_vacina").size().to_string())
    print(f"Anos: {coberturas['ano'].min()} a {coberturas['ano'].max()}")
    print(f"UFs: {coberturas['sigla_uf'].nunique()}")

    modelo = transformar_tabnet(coberturas)
    resumir("dim_tempo", modelo.dim_tempo, args.linhas)
    resumir("dim_localidade", modelo.dim_localidade, args.linhas)
    resumir("dim_vacina", modelo.dim_vacina, args.linhas)
    resumir("fato_cobertura_vacinal", modelo.fato_cobertura_vacinal, args.linhas)


if __name__ == "__main__":
    main()
