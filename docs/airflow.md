# Airflow no Docker Compose

O Airflow é o orquestrador dos pipelines de dados. Ele roda no ambiente local, com a DAG de exemplo, a `ingestao_receitas` e a `enriquecimento_receitas`. Como ligar e desligar está no [Como rodar](como-rodar.md#airflow-opcional).

## Serviços do perfil `airflow`
| Serviço | Função |
|---|---|
| `airflow-db-init` | confere os segredos e prepara o banco e os usuários; termina em seguida |
| `airflow-init` | cria ou atualiza as tabelas do Airflow e o usuário do painel; termina em seguida |
| `airflow-apiserver` | painel e API, em `127.0.0.1:8080` |
| `airflow-scheduler` | agenda e executa as tarefas |
| `airflow-dag-processor` | lê os arquivos das DAGs |

## Decisões
Partimos do [compose oficial](https://airflow.apache.org/docs/apache-airflow/stable/howto/docker-compose/index.html), na versão 3.4.0, que é para desenvolvimento local.

| Decisão | Motivo |
|---|---|
| Perfil do Compose | sem o perfil, sobem só `db` e `api` |
| `LocalExecutor` em vez de Celery | dispensa Redis e *workers* |
| Sem `triggerer` | só é necessário para tarefas adiáveis |
| Mesmo servidor Postgres, banco `airflow` separado | um servidor só, sem misturar tabelas |
| Sem `env_file` | o Airflow recebe só as variáveis listadas, não todos os segredos do `.env` |
| Segredos sem valor padrão | evita chaves conhecidas por todos; faltando uma, a preparação para com a lista do que falta |
| Inicialização própria | o script padrão da imagem ignora erros de migração e de criação do usuário (`\|\| true`) |
| Painel só em `127.0.0.1` | não fica exposto na rede |
| `restart: on-failure` | o Airflow não volta sozinho ao reiniciar o computador |
| DAGs e código montados como somente leitura | editar o arquivo não exige reconstruir a imagem |

## Usuários do banco
| Usuário | Usado por | Pode |
|---|---|---|
| usuário da aplicação (`POSTGRES_USER`) | aplicação e `airflow-db-init` | tudo (é administrador na imagem padrão) |
| `airflow` | o próprio Airflow | ser dono do banco `airflow`; não conecta ao banco da aplicação |
| `airflow_leitura` | DAGs, pela conexão `despensa_db` | só ler as tabelas do esquema `public` da aplicação |
| `airflow_receitas` | DAGs de receitas, pela conexão `receitas_db` | ser dono das tabelas de receitas e de enriquecimento (`receitas`, `alimentos_nutricao`, `mapa_ingredientes`, `classificacoes_llm`) e criar tabelas no esquema `public`; não toca em despensa nem em notas |

Verificado conectando pela rede: `airflow` não conecta ao banco da aplicação nem cria bancos ou papéis. `airflow_receitas` reaplicou as cinco migrações de `src/rag/sql` e leu as 6.405 receitas; as tabelas que ele cria ficam legíveis por `airflow_leitura`. `airflow_leitura` teve negadas as tentativas de alterar, apagar e criar, mesmo com o modo somente leitura desligado na sessão.

**Atenção:**
- A preparação **remove as permissões gerais (`PUBLIC`) do banco da aplicação**. Um novo usuário sem privilégios de administrador precisará de `GRANT CONNECT`.
- A leitura vale também para tabelas que `POSTGRES_USER` criar depois, como despensa e notas. Revisar quando elas existirem.
- `airflow` ainda conecta aos bancos padrão `postgres` e `template1`.
- O dono das tabelas de receitas é `airflow_receitas` porque as migrações (`CREATE INDEX`, `ALTER TABLE`) exigem ser dono. A preparação transfere a posse das tabelas que já existirem.

## DAG de exemplo
[`exemplo_contar_receitas`](../src/airflow/dags/exemplo_contar_receitas.py) conta as receitas e falha com mensagem clara se a tabela estiver vazia. A DAG só orquestra; a lógica está em [`tarefas/exemplo.py`](../src/airflow/tarefas/exemplo.py).

## DAG `ingestao_receitas`
Baixa, valida e carrega as receitas de forma idempotente. Detalhes e resultado em [Receitas](receitas.md#dag-ingestao_receitas-s2-09). Ela usa a conexão `receitas_db` e a pasta `data/raw`, montada com escrita. No Linux, `AIRFLOW_UID` no `.env` deve ser o seu uid (`id -u`) para o Airflow conseguir gravar nessa pasta.

## DAG `qualidade_ocr`
Mede as correções dos usuários ao OCR (S3-06), grava um relatório por dia e falha quando a taxa de itens corrigidos passa do limite. Detalhes em [Qualidade do OCR](airflow-qualidade-ocr.md). Os relatórios ficam em `relatorios/`, na raiz do repositório, montada no container e fora do Git.

## Segredos e manutenção
- Os valores ficam só no `.env`. `AIRFLOW_DB_PASSWORD`, `AIRFLOW_LEITURA_PASSWORD` e `AIRFLOW_RECEITAS_PASSWORD` vão em URLs: use letras, números, `_` e `-`.
- A preparação redefine as senhas do painel e dos usuários do banco a cada execução, a partir do `.env`. Para trocá-las, mude o `.env` e ligue o perfil de novo (a troca por um valor diferente ainda não foi testada).
- **Não troque `AIRFLOW_FERNET_KEY`** sem o procedimento de rotação: credenciais já cifradas pelo Airflow podem ficar ilegíveis.
- Uma biblioteca nova para as tarefas entra em [`requirements.txt`](../src/airflow/requirements.txt), seguida de `up --build`.

## O que foi testado
- Em Linux: banco já existente e projeto Compose novo, com volume vazio e sem a imagem do Airflow marcada (o cache de camadas existia).
- No projeto novo, a DAG falhou sem a tabela e com a tabela vazia, e teve sucesso com uma receita inserida depois da preparação.
- No banco com 6.405 receitas, a DAG teve sucesso e os dados da aplicação não mudaram.
- A CI valida o Compose, constrói a imagem e importa as DAGs. **Ela não sobe o Airflow, não executa DAGs nem testa o script do banco** (só a sintaxe).

## Recursos
A documentação oficial pede pelo menos 4 GB de memória para o Docker. Logo após uma execução da DAG de exemplo, os três serviços ativos somavam cerca de 930 MiB; é uma única medição e não vale para DAGs pesadas. A imagem tinha cerca de 3,2 GB; com o `torch` de CPU e o `sentence-transformers` para os embeddings da `enriquecimento_receitas` (S2-12), passou a 4,6 GB.

## Limitações
- Não testado em macOS nem em Windows.
- Ambiente de desenvolvimento: não há configuração de produção, e o Airflow não vai para a AWS.
- Os logs ficam num volume do Docker.
