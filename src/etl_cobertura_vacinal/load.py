"""Carga das tabelas do esquema estrela no banco de dados."""

import logging

from sqlalchemy import Engine, create_engine
from sqlalchemy.schema import CreateSchema

from etl_cobertura_vacinal.config import Settings
from etl_cobertura_vacinal.transform import ModeloEstrela

logger = logging.getLogger(__name__)


def criar_engine(config: Settings) -> Engine:
    """Cria a conexão do SQLAlchemy com o PostgreSQL configurado."""
    return create_engine(config.database_url)


def carregar_dados(
    modelo: ModeloEstrela, engine: Engine, schema: str | None = None
) -> None:
    """Grava todas as tabelas numa única transação, recriando-as a cada carga.

    Como as chaves substitutas são geradas a cada execução, as tabelas são
    substituídas por inteiro (carga completa). Se algo falhar, nada é gravado.
    Com ``schema``, as tabelas vão para esse schema, criado se não existir;
    sem ele, vão para o schema padrão da conexão.
    """
    with engine.begin() as conexao:
        if schema:
            conexao.execute(CreateSchema(schema, if_not_exists=True))
        for nome, tabela in modelo.tabelas().items():
            tabela.to_sql(
                nome, conexao, schema=schema, if_exists="replace", index=False
            )
            logger.info("Tabela %s carregada com %s linha(s).", nome, len(tabela))
