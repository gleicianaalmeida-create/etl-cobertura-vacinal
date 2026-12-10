---
name: engenharia-dados-etl
description: Padrões de arquitetura, código, testes e documentação para o pipeline ETL de Cobertura Vacinal.
---

# Regras do Projeto (`etl-cobertura-vacinal`)

- **Ambiente e Gerenciador:** Python 3.15+ gerenciado exclusivamente via `poetry` com estrutura `src/etl_cobertura_vacinal/`.
- **Qualidade de Código:** Seguir regras do `ruff` (tipagem clara, docstrings objetivas, imports organizados).
- **Banco de Dados:** PostgreSQL (`vacinacao_db`) via `SQLAlchemy` + `psycopg2-binary`, lendo credenciais via `pydantic-settings` (`.env`).
- **Modelagem:** Respeitar o Esquema Estrela (`dim_tempo`, `dim_localidade`, `dim_vacina`, `fato_cobertura_vacinal`).
- **Testes:** Todo módulo em `src/` deve possuir testes correspondentes em `tests/` usando `pytest` e `pytest-cov` (meta mínima de 50% de cobertura).
- **Documentação:** Atualizar `docs/` (`mkdocs-material`) sempre que novos módulos ou fluxos forem adicionados.