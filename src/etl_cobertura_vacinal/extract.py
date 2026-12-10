"""Extração das doses aplicadas na API de Dados Abertos do Ministério da Saúde."""

import logging
from typing import Any

import requests
from pandas import DataFrame

from etl_cobertura_vacinal.config import Settings

logger = logging.getLogger(__name__)

CHAVE_REGISTROS = "doses_aplicadas_pni"

Registro = dict[str, Any]


def buscar_pagina(
    sessao: requests.Session, url: str, limit: int, offset: int, timeout: float
) -> list[Registro]:
    """Busca uma página de registros e valida o formato da resposta."""
    resposta = sessao.get(
        url, params={"limit": limit, "offset": offset}, timeout=timeout
    )
    resposta.raise_for_status()

    corpo = resposta.json()
    registros = corpo.get(CHAVE_REGISTROS) if isinstance(corpo, dict) else None
    if not isinstance(registros, list):
        raise ValueError(f"Resposta sem a chave '{CHAVE_REGISTROS}' em {url}.")
    return registros


def extrair_ano(sessao: requests.Session, config: Settings, ano: int) -> list[Registro]:
    """Percorre as páginas de um ano até acabar os dados ou o limite de páginas."""
    url = config.api_url_base.format(ano=ano)
    tamanho = config.api_tamanho_pagina
    registros: list[Registro] = []

    for pagina in range(config.api_max_paginas):
        lote = buscar_pagina(sessao, url, tamanho, pagina * tamanho, config.api_timeout)
        registros.extend(lote)
        if len(lote) < tamanho:
            break

    logger.info("Ano %s: %s registro(s) extraído(s).", ano, len(registros))
    return registros


def extrair_dados(
    config: Settings, sessao: requests.Session | None = None
) -> DataFrame:
    """Extrai as doses aplicadas de todos os anos configurados."""
    if sessao is None:
        with requests.Session() as nova_sessao:
            return extrair_dados(config, nova_sessao)

    registros: list[Registro] = []
    for ano in config.anos:
        registros.extend(extrair_ano(sessao, config, ano))
    return DataFrame(registros)
