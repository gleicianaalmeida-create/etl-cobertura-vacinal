"""Configurações do pipeline, lidas de variáveis de ambiente e do arquivo .env."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    """Parâmetros de conexão com a API de origem e com o banco de destino."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "cobertura_vacinal"
    db_user: str = "postgres"
    db_password: str = ""
    db_schema: str = "dw"

    api_url_base: str = (
        "https://apidadosabertos.saude.gov.br/vacinacao/doses-aplicadas-pni-{ano}"
    )
    api_timeout: float = Field(default=30.0, gt=0)
    # A API devolve no máximo 1000 registros por página.
    api_tamanho_pagina: int = Field(default=1000, ge=1, le=1000)
    api_max_paginas: int = Field(default=10, ge=1)
    anos: list[int] = Field(default_factory=lambda: [2024], min_length=1)

    @property
    def database_url(self) -> URL:
        """URL de conexão do SQLAlchemy com o PostgreSQL."""
        return URL.create(
            drivername="postgresql+psycopg2",
            username=self.db_user,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )
