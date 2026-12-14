# Instalação e uso

## Pré-requisitos

- Python 3.14.2 ou superior
- [Poetry](https://python-poetry.org/) 2.x
- PostgreSQL

## Instalação

```bash
poetry install
```

## Configuração

Copie o arquivo de exemplo e preencha com os dados do seu banco:

```bash
cp .env.example .env
```

| Variável | Descrição | Exemplo |
|---|---|---|
| `DB_HOST` | Endereço do servidor PostgreSQL | `localhost` |
| `DB_PORT` | Porta do PostgreSQL | `5432` |
| `DB_NAME` | Nome do banco de dados | `cobertura_vacinal` |
| `DB_USER` | Usuário do banco | `postgres` |
| `DB_PASSWORD` | Senha do usuário | — |
| `DB_SCHEMA` | Schema onde as tabelas são gravadas (criado se não existir) | `dw` (padrão) |
| `ANOS` | Anos a extrair, em formato JSON | `[2023, 2024]` (padrão: `[2024]`) |
| `API_MAX_PAGINAS` | Páginas de 1000 registros por ano | `10` (padrão) |
| `API_TAMANHO_PAGINA` | Registros por página (máximo 1000) | `1000` (padrão) |
| `API_TIMEOUT` | Tempo limite de cada requisição, em segundos | `30` (padrão) |

!!! warning
    O arquivo `.env` contém credenciais e não deve ser versionado.

## Execução do pipeline

```bash
poetry run python -m etl_cobertura_vacinal.main
```

Em caso de falha, o erro é registrado no log e o processo termina com código de saída `1`.

## Testes e qualidade

| Comando | O que faz |
|---|---|
| `poetry run task test` | Roda os testes com relatório de cobertura |
| `poetry run task lint` | Verifica estilo e formatação com Ruff |
| `poetry run task format` | Corrige estilo e formatação com Ruff |

## Documentação

```bash
poetry run mkdocs serve
```

A documentação fica disponível em `http://127.0.0.1:8000`.
