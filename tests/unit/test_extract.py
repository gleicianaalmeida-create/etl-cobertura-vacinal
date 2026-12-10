from unittest.mock import MagicMock

import pytest
import requests

from etl_cobertura_vacinal.config import Settings
from etl_cobertura_vacinal.extract import CHAVE_REGISTROS, buscar_pagina, extrair_dados


def resposta_fake(corpo, status=200):
    resposta = MagicMock()
    resposta.json.return_value = corpo
    if status >= 400:
        resposta.raise_for_status.side_effect = requests.HTTPError(str(status))
    return resposta


def sessao_com_paginas(*paginas):
    sessao = MagicMock()
    sessao.get.side_effect = [
        resposta_fake({CHAVE_REGISTROS: pagina}) for pagina in paginas
    ]
    return sessao


def config_teste(**kwargs):
    return Settings(_env_file=None, api_tamanho_pagina=2, **kwargs)


def test_buscar_pagina_envia_limit_e_offset():
    sessao = sessao_com_paginas([{"a": 1}])

    registros = buscar_pagina(sessao, "http://api/2024", 10, 20, 5.0)

    assert registros == [{"a": 1}]
    sessao.get.assert_called_once_with(
        "http://api/2024", params={"limit": 10, "offset": 20}, timeout=5.0
    )


def test_buscar_pagina_falha_com_formato_inesperado():
    sessao = MagicMock()
    sessao.get.return_value = resposta_fake({"outra_chave": []})

    with pytest.raises(ValueError):
        buscar_pagina(sessao, "http://api/2024", 10, 0, 5.0)


def test_buscar_pagina_propaga_erro_http():
    sessao = MagicMock()
    sessao.get.return_value = resposta_fake({}, status=404)

    with pytest.raises(requests.HTTPError):
        buscar_pagina(sessao, "http://api/1990", 10, 0, 5.0)


def test_extrair_dados_para_quando_a_pagina_vem_incompleta():
    sessao = sessao_com_paginas([{"id": 1}, {"id": 2}], [{"id": 3}])

    dados = extrair_dados(config_teste(anos=[2024]), sessao)

    assert dados["id"].tolist() == [1, 2, 3]
    assert sessao.get.call_count == 2
    offsets = [chamada.kwargs["params"]["offset"] for chamada in sessao.get.mock_calls]
    assert offsets == [0, 2]


def test_extrair_dados_respeita_limite_de_paginas():
    sessao = sessao_com_paginas([{"id": 1}, {"id": 2}], [{"id": 3}, {"id": 4}])

    dados = extrair_dados(config_teste(anos=[2024], api_max_paginas=1), sessao)

    assert len(dados) == 2
    assert sessao.get.call_count == 1


def test_extrair_dados_percorre_todos_os_anos():
    sessao = sessao_com_paginas([{"id": 1}], [{"id": 2}])

    dados = extrair_dados(config_teste(anos=[2023, 2024]), sessao)

    urls = [chamada.args[0] for chamada in sessao.get.mock_calls]
    assert urls[0].endswith("pni-2023")
    assert urls[1].endswith("pni-2024")
    assert len(dados) == 2
