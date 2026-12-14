"""Gera o gráfico da cobertura vacinal por vacina a partir das planilhas do TabNet.

Desenha um painel por vacina com a cobertura ano a ano, a linha da meta
(90% para BCG e Rotavírus, 95% para as demais) e o período da pandemia
(2020-2021) destacado. Por padrão usa a linha "Total" de cada planilha, que é a
cobertura nacional; com --uf, usa a cobertura da UF escolhida.

Uso:
    poetry run python scripts/grafico_cobertura.py
    poetry run python scripts/grafico_cobertura.py --uf MG
    poetry run python scripts/grafico_cobertura.py --saida graficos/brasil.png
"""

import argparse
import logging
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # Só salva em arquivo; não precisa de janela.

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from pandas import DataFrame  # noqa: E402

from etl_cobertura_vacinal.load import METAS_90  # noqa: E402
from etl_cobertura_vacinal.transform_tabnet import (  # noqa: E402
    CODIGOS_IBGE,
    COLUNA_UF,
    PADRAO_ARQUIVOS,
    VACINAS,
    codigo_vacina_do_arquivo,
    ler_coberturas,
    ler_tabnet,
)

RAIZ = Path(__file__).resolve().parents[1]
PASTA_RAW = RAIZ / "data" / "raw"
PASTA_GRAFICOS = RAIZ / "graficos"
ANOS_PANDEMIA = (2020, 2021)

# Cores de tinta, grade e série (paleta neutra de referência).
COR_SERIE = "#257de0"
COR_META = "#ec4647"
COR_PANDEMIA = "#f2f2f2"
COR_TEXTO = "#191919"
COR_TEXTO_SECUNDARIO = "#666666"
COR_GRADE = "#e7e7e7"
COR_EIXO = "#c2c2c2"

NOMES_VACINAS = dict(VACINAS.values())

logger = logging.getLogger(__name__)


def cobertura_nacional(pasta: Path, padrao: str = PADRAO_ARQUIVOS) -> DataFrame:
    """Lê a linha "Total" de cada planilha: a cobertura do Brasil por ano.

    Devolve as colunas ano, codigo_vacina e cobertura_percentual.
    """
    arquivos = sorted(pasta.glob(padrao))
    if not arquivos:
        raise FileNotFoundError(f"Nenhum arquivo '{padrao}' em {pasta}.")

    partes = []
    for arquivo in arquivos:
        tabela = ler_tabnet(arquivo).rename(columns=lambda c: str(c).strip())
        total = tabela[tabela[COLUNA_UF].str.strip() == "Total"]
        anos = [coluna for coluna in tabela.columns if coluna.isdigit()]
        longo = total.melt(
            value_vars=anos, var_name="ano", value_name="cobertura_percentual"
        )
        valores = longo["cobertura_percentual"].str.strip().str.replace(",", ".")
        partes.append(
            DataFrame(
                {
                    "ano": longo["ano"].astype("int64"),
                    "codigo_vacina": codigo_vacina_do_arquivo(arquivo),
                    "cobertura_percentual": pd.to_numeric(valores, errors="coerce"),
                }
            )
        )
    return pd.concat(partes, ignore_index=True).dropna()


def cobertura_da_uf(pasta: Path, sigla_uf: str) -> DataFrame:
    """Cobertura por ano e vacina de uma UF, com as mesmas colunas da nacional."""
    coberturas = ler_coberturas(pasta)
    da_uf = coberturas[coberturas["sigla_uf"] == sigla_uf]
    if da_uf.empty:
        raise ValueError(f"Nenhum dado para a UF {sigla_uf}.")
    return da_uf[["ano", "codigo_vacina", "cobertura_percentual"]].astype(
        {"codigo_vacina": "object", "cobertura_percentual": "float64"}
    )


def meta_da_vacina(codigo_vacina: str) -> float:
    """Meta de cobertura do PNI: 90% para BCG e Rotavírus, 95% para as demais."""
    return 90.0 if codigo_vacina in METAS_90 else 95.0


def desenhar(coberturas: DataFrame, local: str) -> plt.Figure:
    """Monta a figura com um painel por vacina, todos na mesma escala."""
    codigos = sorted(coberturas["codigo_vacina"].unique())
    colunas = 3
    linhas = -(-len(codigos) // colunas)
    figura, eixos = plt.subplots(
        linhas,
        colunas,
        figsize=(4 * colunas, 3 * linhas + 0.8),
        sharex=True,
        sharey=True,
        squeeze=False,
    )

    anos = sorted(coberturas["ano"].unique())
    topo = max(110.0, coberturas["cobertura_percentual"].max() + 5)

    for eixo, codigo in zip(eixos.flat, codigos):
        serie = coberturas[coberturas["codigo_vacina"] == codigo].sort_values("ano")
        meta = meta_da_vacina(codigo)

        eixo.axvspan(
            ANOS_PANDEMIA[0] - 0.5,
            ANOS_PANDEMIA[1] + 0.5,
            color=COR_PANDEMIA,
            zorder=0,
        )
        eixo.axhline(meta, color=COR_META, linewidth=1.2, linestyle="--", zorder=1)
        eixo.plot(
            serie["ano"],
            serie["cobertura_percentual"],
            color=COR_SERIE,
            linewidth=2,
            marker="o",
            markersize=4,
            markeredgecolor="white",
            markeredgewidth=1,
            zorder=3,
        )

        # Meta e último valor no cabeçalho, para não cobrir a linha.
        ultimo = serie.iloc[-1]
        eixo.set_title(
            NOMES_VACINAS.get(codigo, codigo), fontsize=10, color=COR_TEXTO, loc="left"
        )
        eixo.set_title(
            f"meta {meta:.0f}%  ·  {ultimo['ano']}: "
            f"{ultimo['cobertura_percentual']:.1f}%".replace(".", ","),
            fontsize=8,
            color=COR_TEXTO_SECUNDARIO,
            loc="right",
        )
        eixo.set_ylim(0, topo)
        eixo.set_xticks(anos)
        eixo.set_xticklabels([str(ano)[2:] for ano in anos])
        eixo.grid(axis="y", color=COR_GRADE, linewidth=0.8)
        eixo.set_axisbelow(True)
        eixo.tick_params(colors=COR_TEXTO_SECUNDARIO, labelsize=8, length=0)
        for lado in ("top", "right", "left"):
            eixo.spines[lado].set_visible(False)
        eixo.spines["bottom"].set_color(COR_EIXO)

    for eixo in list(eixos.flat)[len(codigos) :]:
        eixo.set_visible(False)
    for eixo in eixos[:, 0]:
        eixo.set_ylabel("Cobertura (%)", fontsize=8, color=COR_TEXTO_SECUNDARIO)

    figura.suptitle(
        f"Cobertura vacinal por vacina - {local}, {anos[0]} a {anos[-1]}",
        x=0.01,
        ha="left",
        fontsize=13,
        color=COR_TEXTO,
    )
    figura.text(
        0.01,
        0.005,
        "Fonte: TabNet / SI-PNI (DATASUS). Área cinza: pandemia (2020-2021). "
        "Linha tracejada: meta do PNI. Coberturas acima de 100% ocorrem nos dados.",
        fontsize=7.5,
        color=COR_TEXTO_SECUNDARIO,
    )
    figura.tight_layout(rect=(0, 0.03, 1, 0.96))
    return figura


def main() -> None:
    """Lê os argumentos, monta o gráfico e salva em PNG."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--pasta", type=Path, default=PASTA_RAW, help="Pasta com as planilhas."
    )
    parser.add_argument(
        "--uf",
        type=str.upper,
        choices=sorted(CODIGOS_IBGE.values()),
        help="Sigla da UF. Padrão: Brasil (linha Total das planilhas).",
    )
    parser.add_argument(
        "--saida",
        type=Path,
        help="Arquivo PNG de saída. Padrão: graficos/cobertura_<brasil|uf>.png.",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    local = args.uf or "Brasil"
    saida = args.saida or PASTA_GRAFICOS / f"cobertura_{local.lower()}.png"

    try:
        if args.uf:
            coberturas = cobertura_da_uf(args.pasta, args.uf)
        else:
            coberturas = cobertura_nacional(args.pasta)
        figura = desenhar(coberturas, local)
        saida.parent.mkdir(parents=True, exist_ok=True)
        figura.savefig(saida, dpi=150, facecolor="white")
        plt.close(figura)
    except Exception:
        logger.exception("Falha ao gerar o gráfico.")
        sys.exit(1)

    logger.info("Gráfico salvo em %s.", saida)


if __name__ == "__main__":
    main()
