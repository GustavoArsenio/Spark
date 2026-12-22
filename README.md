# Spark Portfolio — Exemplos Didáticos de Machine Learning com PySpark

Repositório de portfólio com exemplos didáticos de Apache Spark (PySpark), incluindo um módulo principal bem estruturado para classificação binária e vários scripts/logs legados de sessões REPL.

## Objetivo e História

Este repositório nasceu como uma coleção de experimentos didáticos com PySpark. O módulo principal `college_classifier.py` foi corrigido e refatorado a partir do script original, seguindo boas práticas de Python (PEP 8 básico, separação entre funções puras e I/O, imports tardios). Os demais arquivos são artefatos legados: scripts Python avulsos e logs de sessão REPL que documentam o processo de aprendizado.

**Aviso honesto:** os exemplos didáticos foram criados para fins educacionais. O módulo principal serve como demonstração de pipeline Spark ML, mas não valida qualidade de modelo ou faz seleção robusta de features/hiperparâmetros.

## Pipeline do Módulo Principal (`college_classifier.py`)

O módulo classifica colleges em **Private vs Not Private** usando PySpark ML:

1. **Leitura e validação:** carrega CSV com `inferSchema=True` e valida que todas as colunas obrigatórias estão presentes (label + features numéricas).
2. **Features:** exclui `School` (identificador textual) e `Private` (rótulo); usa apenas as 17 colunas numéricas restantes.
3. **Indexação:** converte o rótulo categórico em índice numérico via `StringIndexer`.
4. **Split:** divide os dados deterministicamente com `randomSplit([0.7, 0.3], seed=42)`.
5. **Modelos:** treina três classificadores — DecisionTree, RandomForest (100 árvores) e GBT.
6. **Avaliação:** calcula AUC ROC (`areaUnderROC`) com `BinaryClassificationEvaluator` para cada modelo.

**Importante:** este pipeline é um exemplo didático. Não há validação cruzada, tuning de hiperparâmetros ou métricas além de AUC. Os resultados não devem ser interpretados como benchmark de qualidade.

## Estrutura do Repositório

```
college_classifier.py                          # Módulo principal (PySpark ML)
tests/
  test_college_classifier.py                   # Testes unitários (stdlib apenas)
  test_college_classifier_integration.py       # Teste de integração (requer PySpark)
.github/workflows/tests.yml                    # Workflow GitHub Actions (ver seção CI)
Fisrt Streaming                                # Script Spark Streaming (NetworkWordCount)
teste                                          # Script Titanic com LogisticRegression
testes                                         # Log REPL: SMSSpamCollection + NaiveBayes
clustering_exemple                             # Log REPL: KMeans sobre seeds_dataset.csv
KMeansCluster                                  # Log REPL: KMeans
hack_test                                      # Log REPL: KMeans/hackathon
tree_test                                      # Log REPL: DecisionTree/GBT/RandomForest
```

## Testes

### Testes unitários (não requerem PySpark)

Os 20 testes do classificador exercitam funções puras (`feature_columns`, `find_missing_required_columns`, `validate_columns`), parser e contratos da CLI. Outros 5 testes protegem os quatro logs legados contra a reintrodução de usuário, hostname, IP RFC1918, interface e diretório pessoal sem placeholder. Todos usam somente a biblioteca padrão e não exigem PySpark.

```bash
python3 -m unittest tests.test_college_classifier tests.test_legacy_log_privacy -v
```

### Teste de integração (requer PySpark)

Exercita o caminho real de treino/avaliação com um CSV sintético gerado pela stdlib. **É automaticamente pulado se PySpark não estiver instalado** (`@unittest.skipUnless`). Este teste ainda não foi executado com PySpark no ambiente local, pois PySpark não está disponível.

```bash
python3 -m unittest tests.test_college_classifier_integration -v
```

**Modo obrigatório (CI):** quando a variável de ambiente `SPARK_CI_REQUIRE_PYSPARK=1` está definida e o PySpark não está instalado, o teste **falha explicitamente** em vez de pular. Esse é o comportamento do job de integração no CI:

```bash
SPARK_CI_REQUIRE_PYSPARK=1 python3 -m unittest tests.test_college_classifier_integration -v
```

## CI (GitHub Actions)

O repositório possui um workflow em `.github/workflows/tests.yml` com dois jobs:

### Job `test` — Testes unitários

- **Runner:** `ubuntu-latest`.
- **Matriz de Python:** 3.10 e 3.12.
- **Passos:**
  1. Checkout do código (`actions/checkout`, fixado por SHA).
  2. Configuração do Python da matriz (`actions/setup-python`, fixado por SHA).
  3. Verificação de sintaxe com `py_compile` no módulo e nos três arquivos de teste, usando `PYTHONPYCACHEPREFIX=$RUNNER_TEMP/spark-pycache`.
  4. 25 testes stdlib: 20 do classificador/CLI e 5 do gate de privacidade dos logs.

### Job `integration` — Teste de integração com PySpark

- **Runner:** `ubuntu-latest`, timeout de 20 minutos.
- **Python:** 3.10.
- **Java:** 17 (Temurin) via `actions/setup-java`, fixado por SHA.
- **Dependências de integração:** instaladas com pins em `requirements-ci.txt` (`numpy==1.26.4`, `pyspark==3.5.9`).
- **Compatibilidade:** PySpark 3.5.9 suporta Python 3.8+ e Java 8/11/17 ([documentação oficial](https://spark.apache.org/docs/3.5.9/api/python/getting_started/install.html)).
- **Recursos limitados:** Spark executa com `local[2]`, 2 shuffle partitions, UI desligada e bind/IP `127.0.0.1`.
- **Modo obrigatório:** a variável `SPARK_CI_REQUIRE_PYSPARK=1` garante que o teste falhe se PySpark não estiver instalado (sem skip).
- **Passos:** checkout, setup-python, setup-java, verificação de versão Java, instalação das dependências de integração, execução do teste de integração.

**Observações importantes:**

- **Ações fixadas por SHA:** todas as ações externas (`actions/checkout`, `actions/setup-python`, `actions/setup-java`) são referenciadas por commit SHA, não por tag mutável, com permissões mínimas (`contents: read`).
- **Execução remota anterior:** os jobs unitários em Python 3.10 e 3.12 e o job de integração com Java 17/PySpark passaram no [run 51127597859](https://github.com/GustavoArsenio/Spark/actions/runs/51127597859) do commit `b8690e8`. O novo gate de privacidade ainda precisa de execução remota no commit que o introduzir. O gate verifica somente identificadores ambientais definidos; não executa a funcionalidade dos logs legados nem prova ausência geral de dados sensíveis.

## Execução do Módulo Principal

```bash
python3 college_classifier.py --csv College.csv
```

**Requisitos:**
- PySpark instalado (não está no ambiente padrão deste repositório).
- Arquivo CSV com cabeçalhos contendo todas as colunas obrigatórias: `Private`, `Apps`, `Accept`, `Enroll`, `Top10perc`, `Top25perc`, `F_Undergrad`, `P_Undergrad`, `Outstate`, `Room_Board`, `Books`, `Personal`, `PhD`, `Terminal`, `S_F_Ratio`, `perc_alumni`, `Expend`, `Grad_Rate`. A coluna `School` é opcional (usada como identificador, não como feature).

**Nenhum dataset está versionado no repositório.** O arquivo `College.csv` deve ser fornecido manualmente. Os demais exemplos referenciam datasets externos (`titanic.csv`, `SMSSpamCollection`, `seeds_dataset.csv`) que também não estão presentes.

## Dependências

Não há `requirements.txt`, `Pipfile` ou `pyproject.toml` geral. `requirements-ci.txt` fixa as dependências usadas pela integração. Para reproduzi-la localmente, instale esse arquivo com Java 17; o conjunto também fornece NumPy requerido pelo caminho ML do PySpark.

Para instalar as dependências da integração localmente (não executado automaticamente):

```bash
python -m pip install -r requirements-ci.txt
```

A configuração adotada para o CI usa Java 17; consulte a compatibilidade oficial antes de escolher outra versão local.
O manifesto fixa dependências diretas, mas não usa hashes nem trava todas as dependências transitivas.

## Segurança e Privacidade

- **Datasets:** os dados de entrada devem ter procedência e licença verificadas antes de uso ou compartilhamento. Não publicar PII (informações pessoalmente identificáveis).
- **Logs versionados:** no estado atual, `clustering_exemple`, `KMeansCluster`, `hack_test` e `tree_test` substituem usuário, hostname, IP privado, interface e raiz de diretório pessoal por placeholders explícitos. O conteúdo didático e as versões observadas foram preservados. Revisões antigas podem conservar os valores anteriores; esta alteração não reescreve o histórico Git.
- **Exemplos legados:** os scripts e logs antigos têm dependências e paths externos que não funcionarão em outros ambientes sem ajuste.

## Limitações Conhecidas

- **Scripts/logs legados:** os arquivos sem extensão (`Fisrt Streaming`, `teste`, etc.) são artefatos históricos sem shebang ou permissão de execução garantida. Não são módulos importáveis. O workflow não executa esses exemplos; o gate stdlib apenas verifica os placeholders ambientais nos quatro logs sanitizados.
- **PySpark ausente no ambiente local:** PySpark e Java não estão instalados no ambiente padrão deste repositório. Os testes de integração e a execução do módulo principal não podem ser verificados localmente sem instalação manual.
- **Integração remota:** o run 51127597859, no commit `b8690e8`, passou nos três jobs, incluindo integração com PySpark instalada. O ambiente local padrão continua sem Java/PySpark, portanto a integração não foi repetida localmente. O commit que introduzir o gate de privacidade precisa de uma nova confirmação remota.
- **Validação limitada:** os jobs unitários cobrem Python 3.10 e 3.12; o job de integração cobre Python 3.10 + Java 17 + PySpark. Scripts e logs legados continuam fora dessa cobertura.
