# Pipeline ETL: Análise da Cobertura Vacinal no Brasil

Pipeline de Engenharia de Dados desenvolvido em Python para extração, tratamento, modelagem dimensional e carga de indicadores históricos de cobertura vacinal (PNI / DATASUS) em banco de dados analítico PostgreSQL.

## Objetivo
Consolidar e estruturar dados públicos de imunização por estado, ano e tipo de vacina em um modelo dimensional (**Esquema Estrela**), permitindo análises de tendência e identificação de quedas na cobertura vacinal brasileira.

## Arquitetura & Stack Tecnológica
- **Linguagem:** Python 3.14.2+
- **Gerenciamento de Dependências:** Poetry (`src` layout)
- **Extração e Transformação:** Pandas, Requests, Pydantic Settings
- **Banco de Dados & Modelagem:** PostgreSQL, SQLAlchemy, Psycopg2 (Star Schema: `dim_tempo`, `dim_localidade`, `dim_vacina`, `fato_cobertura_vacinal`)
- **Qualidade & Testes:** Pytest, Pytest-Cov, Ruff, Taskipy

## Estrutura do Projeto
```text
etl-cobertura-vacinal/
├── src/
│   └── etl_cobertura_vacinal/   # Código-fonte do pipeline (extract, transform, load)
├── tests/                       # Testes unitários e de integração
├── .gitignore
├── pyproject.toml
└── README.md