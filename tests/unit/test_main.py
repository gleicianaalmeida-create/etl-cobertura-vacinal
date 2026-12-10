from unittest.mock import MagicMock

import pytest

from etl_cobertura_vacinal import main as modulo


def test_executar_pipeline_chama_etapas_em_ordem(monkeypatch):
    dados_brutos = MagicMock(name="brutos")
    dados_transformados = MagicMock(name="transformados")
    carregar = MagicMock()

    monkeypatch.setattr(modulo, "extrair_dados", lambda: dados_brutos)
    monkeypatch.setattr(
        modulo,
        "transformar_dados",
        lambda dados: dados_transformados if dados is dados_brutos else None,
    )
    monkeypatch.setattr(modulo, "carregar_dados", carregar)

    modulo.executar_pipeline()

    carregar.assert_called_once_with(dados_transformados)


def test_main_sai_com_codigo_1_e_loga_erro_em_falha(monkeypatch, caplog):
    def falha():
        raise RuntimeError("erro simulado")

    monkeypatch.setattr(modulo, "executar_pipeline", falha)

    with pytest.raises(SystemExit) as exc:
        modulo.main()

    assert exc.value.code == 1
    assert "Falha no pipeline ETL." in caplog.text
