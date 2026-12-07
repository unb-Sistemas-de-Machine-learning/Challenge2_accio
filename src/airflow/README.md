# airflow

Orquestração dos pipelines de dados com **Apache Airflow**.

## DAGs previstas
1. `ingestao_receitas`: carrega e padroniza as receitas.
2. `enriquecimento_receitas`: nutrição (TACO), culinária, categoria, tempo, porções, embeddings e verificação de qualidade. Roda sozinha depois da `ingestao_receitas`, pelo Asset `receitas`.
3. `geracao_notas_sinteticas`: gera notas sintéticas em lote e **termina publicando a versão do dataset**. O LLM aqui é uma chamada em lote, **não** é um agente.
4. `qualidade_ocr`: mede a qualidade do OCR.

O **treino do OCR é manual** (Colab ou Kaggle), não é uma DAG.

**Já existe:** Airflow no Compose, uma DAG de exemplo, a `ingestao_receitas` (S2-09) e a `enriquecimento_receitas` ([S2-12](../../docs/receitas.md#dag-enriquecimento_receitas-s2-12)). **Ainda não:** as DAGs 3 e 4. Como ligar e desligar está no [README da raiz](../../README.md#airflow-opcional).

## Organização
| Caminho | Conteúdo |
|---|---|
| `dags/` | definições das DAGs (só orquestração) |
| `tarefas/` | lógica das tarefas em funções Python |
| `scripts/` | preparação do banco e verificação das DAGs |
| `Dockerfile`, `requirements.txt` | imagem do Airflow |

Testes, sem precisar do Airflow:
```bash
cd src/airflow
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
ruff check . && ruff format --check . && pytest
```
A imagem usa Python 3.13 e a CI testa as funções em 3.11: o código das tarefas precisa rodar nos dois.

## O que esta camada cobre
- Pasta `dags/` com as definições das DAGs (só orquestração).
- A lógica de cada tarefa em **funções Python testáveis**, para rodar sem o Airflow. A DAG só chama essas funções.
- Configuração do Airflow para Docker Compose (issue S1-07).

## Ferramentas
- Apache Airflow em Docker Compose.
- PostgreSQL (o mesmo do projeto).
- pytest para testar as funções das tarefas.

## Requisito de máquina
O Airflow em Docker pede 4 a 8 GB de RAM. Ele roda no Mac do Ângelo e no notebook do Matheus. Quem tem menos memória desenvolve as funções e valida o Airflow numa dessas máquinas.

## Princípios
- Tarefas **idempotentes**: rodar duas vezes dá o mesmo resultado.
- Sem segredos nas DAGs; use variáveis e conexões do Airflow.

## Frente
Engenharia de Dados (Yan). Ambiente: Ângelo.
