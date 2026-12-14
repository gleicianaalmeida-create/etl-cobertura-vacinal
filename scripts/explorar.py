"""Faz uma exploração inicial dos arquivos de dados brutos em data/raw.

Lê um arquivo CSV ou JSON e mostra um resumo: dimensões, tipos das colunas,
valores nulos, primeiras linhas e os valores mais frequentes das colunas usadas
no modelo dimensional.

Uso:
    poetry run python scripts/explorar.py
    poetry run python scripts/explorar.py --arquivo data/raw/doses_2024.csv
    poetry run python scripts/explorar.py --linhas 10 --nrows 50000
"""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

PASTA_RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
EXTENSOES = (".csv", ".json")
CHAVE_REGISTROS = "doses_aplicadas_pni"

# Colunas usadas para montar dim_tempo, dim_localidade e dim_vacina.
COLUNAS_INTERESSE = (
    "data_vacina",
    "sigla_uf_paciente",
    "nome_uf_paciente",
    "codigo_vacina",
    "codigo_dose_vacina",
    "codigo_documento",
)


def listar_arquivos(pasta: Path = PASTA_RAW) -> list[Path]:
    """Retorna os arquivos de dados da pasta, do mais recente para o mais antigo."""
    arquivos = [p for p in pasta.glob("*") if p.suffix.lower() in EXTENSOES]
    return sorted(arquivos, key=lambda p: p.stat().st_mtime, reverse=True)


def ler_arquivo(caminho: Path, nrows: int | None = None) -> pd.DataFrame:
    """Lê um CSV (separador detectado automaticamente) ou JSON em um DataFrame."""
    if caminho.suffix.lower() == ".json":
        with caminho.open(encoding="utf-8") as arquivo:
            corpo = json.load(arquivo)
        # A API do PNI devolve os registros dentro da chave "doses_aplicadas_pni".
        if isinstance(corpo, dict) and CHAVE_REGISTROS in corpo:
            corpo = corpo[CHAVE_REGISTROS]
        df = pd.json_normalize(corpo)
        return df.head(nrows) if nrows else df

    for encoding in ("utf-8", "latin-1"):
        try:
            return pd.read_csv(
                caminho,
                sep=None,
                engine="python",
                encoding=encoding,
                nrows=nrows,
                dtype=str,
            )
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Não foi possível decodificar {caminho}.")


def secao(titulo: str) -> None:
    """Imprime um título de seção."""
    print(f"\n{'=' * 80}\n{titulo}\n{'=' * 80}")


def explorar(df: pd.DataFrame, linhas: int = 5) -> None:
    """Imprime um resumo exploratório do DataFrame."""
    secao("Dimensões")
    print(f"{len(df):,} linhas x {df.shape[1]} colunas")

    secao("Colunas, tipos e nulos")
    resumo = pd.DataFrame(
        {
            "tipo": df.dtypes.astype(str),
            "nulos": df.isna().sum(),
            "% nulos": (df.isna().mean() * 100).round(2),
            "distintos": df.nunique(),
        }
    )
    print(resumo.to_string())

    secao(f"Primeiras {linhas} linhas")
    print(df.head(linhas).T.to_string())

    secao("Linhas duplicadas")
    print(f"{df.duplicated().sum():,}")

    presentes = [c for c in COLUNAS_INTERESSE if c in df.columns]
    ausentes = [c for c in COLUNAS_INTERESSE if c not in df.columns]
    if ausentes:
        secao("Colunas de interesse ausentes")
        print(", ".join(ausentes))

    for coluna in presentes:
        secao(f"Valores mais frequentes: {coluna}")
        print(df[coluna].value_counts(dropna=False).head(10).to_string())

    if "data_vacina" in df.columns:
        datas = pd.to_datetime(df["data_vacina"], errors="coerce")
        secao("Intervalo de datas (data_vacina)")
        print(f"De {datas.min()} até {datas.max()}")
        print(f"Datas inválidas: {datas.isna().sum():,}")


def main() -> None:
    """Lê os argumentos da linha de comando e executa a exploração."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--arquivo",
        type=Path,
        help="Arquivo a explorar. Padrão: o mais recente em data/raw.",
    )
    parser.add_argument(
        "--linhas", type=int, default=5, help="Quantidade de linhas de exemplo."
    )
    parser.add_argument(
        "--nrows", type=int, help="Ler apenas as N primeiras linhas do arquivo."
    )
    args = parser.parse_args()

    caminho = args.arquivo
    if caminho is None:
        arquivos = listar_arquivos()
        if not arquivos:
            print(f"Nenhum arquivo {'/'.join(EXTENSOES)} encontrado em {PASTA_RAW}.")
            sys.exit(1)
        caminho = arquivos[0]

    if not caminho.exists():
        print(f"Arquivo não encontrado: {caminho}")
        sys.exit(1)

    print(f"Explorando {caminho}")
    df = ler_arquivo(caminho, args.nrows)
    explorar(df, args.linhas)


if __name__ == "__main__":
    main()
