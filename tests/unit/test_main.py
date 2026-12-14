from unittest.mock import MagicMock

import pytest

from etl_cobertura_vacinal import main as modulo
from etl_cobertura_vacinal.config import Settings


def test_executar_pipeline_chama_etapas_em_ordem(monkeypatch):
    config = Settings(_env_file=None)
    dados_brutos = MagicMock(name="brutos")
    modelo = MagicMock(name="modelo")
    engine = MagicMock(name="engine")
    carregar = MagicMock()

    monkeypatch.setattr(
        modulo, "extrair_dados", lambda cfg: dados_brutos if cfg is config else None
    )
    monkeypatch.setattr(
        modulo,
        "transformar_dados",
        lambda dados: modelo if dados is dados_brutos else None,
    )
    monkeypatch.setattr(modulo, "criar_engine", lambda cfg: engine)
    monkeypatch.setattr(modulo, "carregar_dados", carregar)

    modulo.executar_pipeline(config)

    carregar.assert_called_once_with(modelo, engine, schema="dw")


def test_main_sai_com_codigo_1_e_loga_erro_em_falha(monkeypatch, caplog):
    def falha():
        raise RuntimeError("erro simulado")

    monkeypatch.setattr(modulo, "executar_pipeline", falha)

    with pytest.raises(SystemExit) as exc:
        modulo.main()

    assert exc.value.code == 1
    assert "Falha no pipeline ETL." in caplog.text
