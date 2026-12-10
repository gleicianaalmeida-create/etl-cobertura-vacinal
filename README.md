# Pipeline ETL: Análise da Cobertura Vacinal no Brasil

Pipeline de Engenharia de Dados desenvolvido em Python para extração, tratamento, modelagem dimensional e carga de indicadores históricos de cobertura vacinal (PNI / DATASUS) em um banco de dados analítico PostgreSQL.

## Por que este projeto

Trabalhei mais de 4 anos na área da saúde e acompanhei de perto como a queda da cobertura vacinal afeta a população. Este projeto une essa vivência com a Engenharia de Dados: transformar dados públicos de imunização em indicadores confiáveis, que mostrem onde e quando a cobertura caiu.

## Objetivo

Consolidar e estruturar dados públicos de imunização por estado, ano e tipo de vacina em um modelo dimensional (**Esquema Estrela**), permitindo análises de tendência e a identificação de quedas na cobertura vacinal brasileira.

## Status

🚧 **Em desenvolvimento**

- [x] Estrutura do projeto, configurações tipadas, logging e testes (22 testes unitários, 98% de cobertura)
- [ ] Modelagem física das tabelas no PostgreSQL (esquema estrela)
- [ ] Extração e ingestão dos dados reais do OpenDataSUS / DATASUS
- [ ] Consolidação dos indicadores por estado e imunizante
- [ ] Análises e visualização dos resultados

## Arquitetura & Stack Tecnológica

- **Linguagem:** Python 3.14+
- **Gerenciamento de Dependências:** Poetry
- **Extração e Transformação:** Pandas, Requests
- **Configuração e Logs:** Pydantic Settings (configurações tipadas), logging estruturado
- **Banco de Dados & Modelagem:** PostgreSQL, SQLAlchemy, Psycopg2
- **Qualidade & Testes:** Pytest, Pytest-Cov, Ruff, Taskipy
- **Documentação:** MkDocs
- **Versionamento:** Git, com branches `main` (estável) e `develop` (desenvolvimento)

## Fluxo do pipeline

```mermaid
flowchart LR
    A[OpenDataSUS / DATASUS] -->|extract| B[Dados brutos]
    B -->|transform| C[Dados limpos e padronizados]
    C -->|load| D[(PostgreSQL<br/>Esquema Estrela)]
    D --> E[Análises de cobertura vacinal]
```

## Modelo de dados

A tabela fato guarda os indicadores de cobertura e se conecta a três dimensões:

```mermaid
erDiagram
    dim_tempo ||--o{ fato_cobertura_vacinal : "período"
    dim_localidade ||--o{ fato_cobertura_vacinal : "estado"
    dim_vacina ||--o{ fato_cobertura_vacinal : "imunizante"
```

## Estrutura do Projeto

O código segue o **src layout**, separando o pacote do pipeline dos testes e das configurações.

```text
etl-cobertura_vacinal/
├── src/
│   └── etl_cobertura_vacinal/   # Código-fonte do pipeline (config, extract, transform, load, main)
├── tests/                       # Testes unitários
├── .gitignore
├── pyproject.toml
└── README.md
```

## Como executar

Pré-requisitos: Python 3.14+ e [Poetry](https://python-poetry.org/) instalados.

```bash
git clone https://github.com/gleicianaalmeida-create/etl-cobertura_vacinal.git
cd etl-cobertura_vacinal
poetry install
```

Rodar os testes com cobertura:

```bash
poetry run task test
```

Verificar o código com o Ruff:

```bash
poetry run task lint
```

## Fonte dos dados

Dados públicos do Programa Nacional de Imunizações (PNI), disponibilizados pelo Ministério da Saúde no [OpenDataSUS](https://opendatasus.saude.gov.br/).

## Autora

**Gleiciana Almeida**: Engenheira de Dados Júnior, com experiência na área da saúde.
[LinkedIn](https://www.linkedin.com/in/gleiciana-almeida/)
