# Pipeline ETL — Cobertura Vacinal no Brasil

Documentação técnica do pipeline de extração, transformação e carga (ETL) de indicadores históricos de imunização no Brasil (**PNI / DATASUS**) em banco relacional **PostgreSQL** modelado em **Esquema Estrela (*Star Schema*)**.

## Arquitetura do Projeto
- **Extração (`extract`):** Coleta de dados públicos de doses aplicadas e cobertura vacinal por UF e ano.
- **Transformação (`transform`):** Padronização de siglas de estados, regiões, códigos de imunobiológicos e tratamento de nulos com `pandas`.
- **Carga (`load`):** Persistência relacional no banco `vacinacao_db` (`dim_tempo`, `dim_localidade`, `dim_vacina` e `fato_cobertura_vacinal`).