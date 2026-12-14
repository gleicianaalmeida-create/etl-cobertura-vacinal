import pytest
from pydantic import ValidationError

from etl_cobertura_vacinal.config import Settings


def test_valores_padrao():
    config = Settings(_env_file=None)

    assert config.db_name == "cobertura_vacinal"
    assert config.db_schema == "dw"
    assert config.anos == [2024]
    assert config.api_tamanho_pagina == 1000


def test_le_variaveis_de_ambiente(monkeypatch):
    monkeypatch.setenv("DB_HOST", "banco")
    monkeypatch.setenv("ANOS", "[2022, 2023]")

    config = Settings(_env_file=None)

    assert config.db_host == "banco"
    assert config.anos == [2022, 2023]


def test_database_url_escapa_senha():
    config = Settings(_env_file=None, db_password="s@nha:1")

    url = config.database_url

    assert url.drivername == "postgresql+psycopg2"
    assert url.password == "s@nha:1"
    assert "s%40nha%3A1" in url.render_as_string(hide_password=False)


def test_rejeita_pagina_maior_que_o_limite_da_api():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, api_tamanho_pagina=5000)
