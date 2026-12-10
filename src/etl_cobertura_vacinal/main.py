import logging
import sys

from pandas import DataFrame

logger = logging.getLogger(__name__)


def extrair_dados() -> DataFrame:
    """Extrai os dados da fonte definida para o projeto."""
    raise NotImplementedError("A etapa de extração ainda não foi implementada.")


def transformar_dados(dados: DataFrame) -> DataFrame:
    """Valida e transforma os dados extraídos."""
    raise NotImplementedError("A etapa de transformação ainda não foi implementada.")


def carregar_dados(dados: DataFrame) -> None:
    """Carrega os dados transformados no banco de dados."""
    raise NotImplementedError("A etapa de carga ainda não foi implementada.")


def executar_pipeline() -> None:
    """Orquestra as etapas de Extração, Transformação e Carga (ETL)."""
    logger.info("Iniciando pipeline ETL de Cobertura Vacinal (Brasil)...")

    dados_brutos = extrair_dados()
    dados_transformados = transformar_dados(dados_brutos)
    carregar_dados(dados_transformados)

    logger.info("Pipeline finalizado com sucesso.")


def main() -> None:
    """Configura o logging e inicia a pipeline."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )
    try:
        executar_pipeline()
    except Exception:
        logger.exception("Falha no pipeline ETL.")

        sys.exit(1)


if __name__ == "__main__":
    main()
