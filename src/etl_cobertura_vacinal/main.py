import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def executar_pipeline() -> None:
    """Orquestra as etapas de Extração, Transformação e Carga (ETL)."""
    logger.info("Iniciando pipeline ETL de Cobertura Vacinal (Brasil)...")
    # 1. TODO: Extrair dados brutos (extract)
    # 2. TODO: Transformar e validar dados (transform)
    # 3. TODO: Carregar no PostgreSQL vacinacao_db (load)
    logger.info("Pipeline finalizado com sucesso.")


if __name__ == "__main__":
    executar_pipeline()
