# Modelo de dados

Os dados são carregados no banco `vacinacao_db` em um **esquema estrela**: uma tabela fato com as métricas de vacinação, ligada a três dimensões.

!!! note "Campos ainda sem fonte"
    A API não informa o nome da vacina nem a população-alvo, então `dim_vacina.nome_vacina` e `fato_cobertura_vacinal.cobertura_percentual` são gravados como nulos. `codigo_imunobiologico` é o `codigo_vacina` da API, e a UF é a de residência do paciente.

```mermaid
erDiagram
    dim_tempo ||--o{ fato_cobertura_vacinal : "id_tempo"
    dim_localidade ||--o{ fato_cobertura_vacinal : "id_localidade"
    dim_vacina ||--o{ fato_cobertura_vacinal : "id_vacina"

    dim_tempo {
        int id_tempo PK
        int ano
    }

    dim_localidade {
        int id_localidade PK
        string sigla_uf
        string nome_uf
        string regiao
    }

    dim_vacina {
        int id_vacina PK
        string codigo_imunobiologico
        string nome_vacina
    }

    fato_cobertura_vacinal {
        int id_tempo FK
        int id_localidade FK
        int id_vacina FK
        int doses_aplicadas
        float cobertura_percentual
    }
```

## Tabelas

| Tabela | Tipo | Conteúdo |
|---|---|---|
| `fato_cobertura_vacinal` | Fato | Doses aplicadas e percentual de cobertura por ano, UF e vacina |
| `dim_tempo` | Dimensão | Ano de referência |
| `dim_localidade` | Dimensão | Unidade federativa e região |
| `dim_vacina` | Dimensão | Imunobiológico (código e nome) |

**Granularidade da tabela fato:** uma linha por ano, UF e vacina.
