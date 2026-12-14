# Pipeline ETL — Cobertura Vacinal no Brasil

Documentação técnica do pipeline de extração, transformação e carga (ETL) de indicadores históricos de imunização no Brasil (**PNI / DATASUS**) em banco relacional **PostgreSQL** modelado em **Esquema Estrela (*Star Schema*)**.

!!! info "Status"
    Projeto em desenvolvimento: extração, transformação e carga estão implementadas. Ainda faltam o nome das vacinas e o percentual de cobertura, que dependem de fontes além da API (veja [Modelo de dados](modelo-dados.md)).

## Visão geral

- **Extração:** coleta de dados públicos de doses aplicadas e cobertura vacinal por UF e ano.
- **Transformação:** padronização de siglas de estados, regiões, códigos de imunobiológicos e tratamento de nulos com `pandas`.
- **Carga:** persistência no banco `cobertura_vacinal` (schema `dw`), no modelo dimensional (`dim_tempo`, `dim_localidade`, `dim_vacina` e `fato_cobertura_vacinal`).

## Navegação

- [Instalação e uso](instalacao.md): como configurar o ambiente, rodar o pipeline e os testes.
- [Arquitetura](arquitetura.md): etapas do pipeline e organização do código.
- [Modelo de dados](modelo-dados.md): esquema estrela com tabela fato e dimensões.
