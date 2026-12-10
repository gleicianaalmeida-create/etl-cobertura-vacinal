"""Verifica a disponibilidade da API de Dados Abertos do Ministério da Saúde.

Faz uma requisição ao endpoint de doses aplicadas do PNI e confere se a API
responde, se o JSON tem a estrutura esperada e se os campos usados no modelo
dimensional estão presentes.

Uso:
    poetry run python scripts/verificar_api.py
    poetry run python scripts/verificar_api.py --ano 2023 --limit 5
"""

import argparse
import logging
import sys
import time
from datetime import date

import requests

URL_BASE = "https://apidadosabertos.saude.gov.br/vacinacao/doses-aplicadas-pni-{ano}"
CHAVE_REGISTROS = "doses_aplicadas_pni"

# Campos necessários para montar dim_tempo, dim_localidade e dim_vacina.
CAMPOS_ESPERADOS = (
    "data_vacina",
    "sigla_uf_paciente",
    "nome_uf_paciente",
    "codigo_vacina",
    "codigo_dose_vacina",
    "codigo_documento",
)

logger = logging.getLogger(__name__)


def verificar_api(ano: int, limit: int = 1, timeout: float = 30.0) -> bool:
    """Consulta a API para o ano informado e retorna True se estiver tudo certo."""
    url = URL_BASE.format(ano=ano)
    params = {"limit": limit, "offset": 0}
    logger.info("Consultando %s com parâmetros %s", url, params)

    inicio = time.perf_counter()
    try:
        resposta = requests.get(url, params=params, timeout=timeout)
    except requests.RequestException as erro:
        logger.error("Falha de conexão com a API: %s", erro)
        return False
    duracao = time.perf_counter() - inicio

    logger.info("Status HTTP %s em %.2f s", resposta.status_code, duracao)
    if resposta.status_code != 200:
        logger.error("A API respondeu com status %s.", resposta.status_code)
        return False

    try:
        corpo = resposta.json()
    except ValueError:
        logger.error("A resposta não é um JSON válido.")
        return False

    registros = corpo.get(CHAVE_REGISTROS) if isinstance(corpo, dict) else None
    if not isinstance(registros, list):
        logger.error("Chave '%s' ausente ou fora do formato esperado.", CHAVE_REGISTROS)
        return False
    if not registros:
        logger.error("A API não retornou registros para o ano %s.", ano)
        return False

    logger.info("%s registro(s) recebido(s).", len(registros))

    faltantes = [campo for campo in CAMPOS_ESPERADOS if campo not in registros[0]]
    if faltantes:
        logger.error("Campos esperados ausentes: %s", ", ".join(faltantes))
        return False

    exemplo = {campo: registros[0][campo] for campo in CAMPOS_ESPERADOS}
    logger.info("Campos esperados presentes. Exemplo: %s", exemplo)
    return True


def main() -> None:
    """Lê os argumentos da linha de comando e executa a verificação."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--ano", type=int, default=date.today().year, help="Ano a consultar."
    )
    parser.add_argument("--limit", type=int, default=1, help="Quantidade de registros.")
    parser.add_argument(
        "--timeout", type=float, default=30.0, help="Tempo limite em segundos."
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    if verificar_api(args.ano, args.limit, args.timeout):
        logger.info("API OK.")
        sys.exit(0)

    logger.error("API com problemas.")
    sys.exit(1)


if __name__ == "__main__":
    main()
