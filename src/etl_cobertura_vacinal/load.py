"""Carga das tabelas do esquema estrela no banco de dados."""

import logging

from sqlalchemy import Engine, create_engine

from etl_cobertura_vacinal.config import Settings
from etl_cobertura_vacinal.transform import ModeloEstrela

logger = logging.getLogger(__name__)


def criar_engine(config: Settings) -> Engine:
    """Cria a conexão do SQLAlchemy com o PostgreSQL configurado."""
    return create_engine(config.database_url)


def carregar_dados(modelo: ModeloEstrela, engine: Engine) -> None:
    """Grava todas as tabelas numa única transação, recriando-as a cada carga.

    Como as chaves substitutas são geradas a cada execução, as tabelas são
    substituídas por inteiro (carga completa). Se algo falhar, nada é gravado.
    """
    with engine.begin() as conexao:
        for nome, tabela in modelo.tabelas().items():
            tabela.to_sql(nome, conexao, if_exists="replace", index=False)
            logger.info("Tabela %s carregada com %s linha(s).", nome, len(tabela))
