"""Carrega as planilhas do TabNet de data/raw nas tabelas do banco.

Lê os arquivos cobertura_*_uf.csv, monta o esquema estrela e grava nas tabelas
já criadas por sql/schema.sql (dim_tempo, dim_localidade, dim_vacina e
fato_cobertura_vacinal), numa única transação.

Uso:
    poetry run python scripts/carregar_tabnet.py
    poetry run python scripts/carregar_tabnet.py --pasta data/raw --schema dw
"""

import argparse
import logging
import sys
from pathlib import Path

from etl_cobertura_vacinal.config import Settings
from etl_cobertura_vacinal.load import carregar_tabnet, criar_engine
from etl_cobertura_vacinal.transform_tabnet import (
    PADRAO_ARQUIVOS,
    ler_coberturas,
    transformar_tabnet,
)

PASTA_RAW = Path(__file__).resolve().parents[1] / "data" / "raw"

logger = logging.getLogger(__name__)


def main() -> None:
    """Lê os argumentos, transforma as planilhas e carrega no banco."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--pasta", type=Path, default=PASTA_RAW, help="Pasta com as planilhas."
    )
    parser.add_argument(
        "--schema", default="dw", help="Schema do banco onde estão as tabelas."
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    try:
        coberturas = ler_coberturas(args.pasta, PADRAO_ARQUIVOS)
        logger.info(
            "%d registro(s) lidos de %s (anos %d a %d).",
            len(coberturas),
            args.pasta,
            coberturas["ano"].min(),
            coberturas["ano"].max(),
        )
        modelo = transformar_tabnet(coberturas)
        carregar_tabnet(modelo, criar_engine(Settings()), schema=args.schema)
    except Exception:
        logger.exception("Falha na carga do TabNet.")
        sys.exit(1)


if __name__ == "__main__":
    main()
