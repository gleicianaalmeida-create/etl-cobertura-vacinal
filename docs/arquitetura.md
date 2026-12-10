# Arquitetura

## Fluxo do pipeline

```mermaid
flowchart LR
    A[API de Dados Abertos<br/>Ministério da Saúde] -->|extract.py| B[DataFrame bruto]
    B -->|transform.py| C[ModeloEstrela<br/>dimensões + fato]
    C -->|load.py| D[(PostgreSQL<br/>vacinacao_db)]
```

| Etapa | Módulo | Função | Responsabilidade |
|---|---|---|---|
| Configuração | `config.py` | `Settings` | Ler `.env` e variáveis de ambiente (banco, API, anos) |
| Extração | `extract.py` | `extrair_dados()` | Buscar as doses aplicadas na API, página a página, para cada ano configurado |
| Transformação | `transform.py` | `transformar_dados()` | Limpar os registros e montar `dim_tempo`, `dim_localidade`, `dim_vacina` e a fato |
| Carga | `load.py` | `carregar_dados()` | Gravar as quatro tabelas no PostgreSQL numa única transação |

A função `executar_pipeline()`, em `main.py`, coordena as etapas, e `main()` configura o logging e trata falhas.

### Lógica pura × sistemas externos

O código separa o que é regra de negócio do que acessa sistemas externos:

- **`transform.py` é puro:** recebe e devolve DataFrames, sem rede nem banco. É onde fica a lógica do esquema estrela, testada só com dados em memória.
- **`extract.py` e `load.py` falam com sistemas externos:** a API e o PostgreSQL. Ficam finos, e nos testes a API é simulada e o banco é um SQLite em memória.

### Transformação

1. Remove registros duplicados (`codigo_documento`).
2. Extrai o ano de `data_vacina` e padroniza a sigla da UF de residência do paciente (`sigla_uf_paciente`).
3. Descarta registros sem data, sem vacina ou com UF inválida.
4. Monta as dimensões com chaves substitutas sequenciais e conta as doses por ano, UF e vacina na fato.

### Carga

Cada execução **substitui** as quatro tabelas (carga completa), porque as chaves substitutas são geradas de novo a cada vez. Tudo acontece numa única transação: se uma tabela falhar, nenhuma é alterada.

## Organização do código

```text
etl-cobertura-vacinal/
├── src/
│   └── etl_cobertura_vacinal/
│       ├── __init__.py
│       ├── config.py        # Configurações (pydantic-settings)
│       ├── extract.py       # Extração da API
│       ├── transform.py     # Montagem do esquema estrela (lógica pura)
│       ├── load.py          # Carga no PostgreSQL
│       └── main.py          # Orquestração do ETL
├── scripts/
│   └── verificar_api.py     # Checa se a API está no ar e no formato esperado
├── tests/
│   └── unit/                # Um arquivo de teste por módulo
├── docs/                    # Esta documentação (MkDocs Material)
├── .env.example             # Modelo das variáveis de ambiente
├── mkdocs.yml
└── pyproject.toml
```

## Fonte dos dados

Dados públicos de doses aplicadas do Programa Nacional de Imunizações (PNI), pela [API de Dados Abertos do Ministério da Saúde](https://apidadosabertos.saude.gov.br/v1/):

```text
GET https://apidadosabertos.saude.gov.br/vacinacao/doses-aplicadas-pni-{ano}?limit=1000&offset=0
```

- Cada registro é **uma dose aplicada**. A API devolve no máximo 1000 registros por página.
- Um ano tem milhões de registros, então a extração é limitada por `API_MAX_PAGINAS`. Com o padrão (10 páginas), o pipeline processa uma **amostra** de até 10 mil doses por ano.
- A API **não traz** o nome da vacina (só o código) nem a população-alvo. Por isso `nome_vacina` e `cobertura_percentual` ficam nulos por enquanto.

Para checar se a API está respondendo:

```bash
poetry run python scripts/verificar_api.py --ano 2024
```
