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

### Transformação das planilhas do TabNet

`transform_tabnet.py` monta o mesmo `ModeloEstrela` a partir das planilhas de cobertura exportadas do TabNet (`data/raw/cobertura_<vacina>_uf.csv`, em latin-1, separadas por `;` e com vírgula decimal):

1. `ler_coberturas()` lê cada arquivo e identifica a vacina pelo nome do arquivo.
2. `preparar_coberturas()` passa a planilha do formato largo (uma coluna por ano) para o longo, converte o código IBGE da UF na sigla e descarta a linha e a coluna de total e os valores ausentes.
3. `transformar_tabnet()` monta as dimensões e a fato. Aqui `cobertura_percentual` vem preenchida e `doses_aplicadas` fica nula, porque a planilha traz só o percentual.

### Carga

Cada execução **substitui** as quatro tabelas (carga completa), porque as chaves substitutas são geradas de novo a cada vez. Tudo acontece numa única transação: se uma tabela falhar, nenhuma é alterada.

Esse é o comportamento de `carregar_dados()`, usada pelo fluxo da API.

Para o TabNet, `carregar_tabnet()` grava nas tabelas criadas por `sql/schema.sql`, sem recriá-las, para manter as chaves, os `CHECK` e a view `vw_cobertura`:

1. Esvazia `fato_cobertura_vacinal`, `dim_localidade` e `dim_vacina` (`TRUNCATE ... RESTART IDENTITY`).
2. Acrescenta à `dim_tempo` só os anos que faltam.
3. Carrega as dimensões, deixando o PostgreSQL gerar os ids.
4. Lê os ids gerados e liga a fato a eles pelas chaves naturais (ano, UF e vacina).

Tudo roda numa única transação. A meta de cobertura é 90% para BCG e Rotavírus e 95% para as demais vacinas.

### Qualidade

O workflow `.github/workflows/ci.yml` roda o lint (Ruff) e os testes (Pytest) a cada push e Pull Request nas branches `main` e `develop`.
## Organização do código

```text
etl-cobertura-vacinal/
├── .github/
│   └── workflows/
│       └── ci.yml               # Lint e testes no GitHub Actions
├── src/
│   └── etl_cobertura_vacinal/
│       ├── __init__.py
│       ├── config.py            # Configurações (pydantic-settings)
│       ├── extract.py           # Extração da API
│       ├── transform.py         # Montagem do esquema estrela (lógica pura)
│       ├── transform_tabnet.py  # Esquema estrela a partir das planilhas do TabNet
│       ├── load.py              # Carga no PostgreSQL
│       └── main.py              # Orquestração do ETL
├── sql/
│   └── schema.sql               # Criação do schema dw: dimensões, fato e view
├── scripts/
│   ├── verificar_api.py         # Checa se a API está no ar e no formato esperado
│   ├── explorar.py              # Exploração inicial dos arquivos de data/raw
│   ├── testar_transform.py      # Mostra o resultado da transformação do TabNet
│   └── carregar_tabnet.py       # Roda o ETL do TabNet (extrai, transforma e carrega)
├── data/
│   └── raw/                     # CSVs do TabNet (fora do Git)
├── tests/
│   └── unit/                    # Um arquivo de teste por módulo
├── docs/                        # Esta documentação (MkDocs Material)
├── .env.example                 # Modelo das variáveis de ambiente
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
