import logging
import sys

from etl_cobertura_vacinal.config import Settings
from etl_cobertura_vacinal.extract import extrair_dados
from etl_cobertura_vacinal.load import carregar_dados, criar_engine
from etl_cobertura_vacinal.transform import transformar_dados

logger = logging.getLogger(__name__)


def executar_pipeline(config: Settings | None = None) -> None:
    """Orquestra as etapas de Extração, Transformação e Carga (ETL)."""
    config = config or Settings()
    logger.info("Iniciando pipeline ETL de Cobertura Vacinal (Brasil)...")

    dados_brutos = extrair_dados(config)
    modelo = transformar_dados(dados_brutos)
    carregar_dados(modelo, criar_engine(config), schema=config.db_schema)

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
