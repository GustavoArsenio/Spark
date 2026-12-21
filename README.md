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

Exercitam apenas funções puras (`feature_columns`, `find_missing_required_columns`, `validate_columns`) e o parser de argumentos. Verificam que o módulo é importável sem PySpark instalado.

```bash
python3 -m unittest tests.test_college_classifier -v
```

### Teste de integração (requer PySpark)

Exercita o caminho real de treino/avaliação com um CSV sintético gerado pela stdlib. **É automaticamente pulado se PySpark não estiver instalado** (`@unittest.skipUnless`). Este teste ainda não foi executado no ambiente desta tarefa, pois PySpark não está disponível.

```bash
python3 -m unittest tests.test_college_classifier_integration -v
```

## CI (GitHub Actions)

O repositório possui um workflow em `.github/workflows/tests.yml` com as seguintes características:

- **Gatilhos:** `push` e `pull_request`.
- **Matriz de Python:** 3.10 e 3.12, executados em `ubuntu-latest`.
- **Passos:**
  1. Checkout do código (`actions/checkout`, fixado por SHA).
  2. Configuração do Python da matriz (`actions/setup-python`, fixado por SHA).
  3. Verificação de sintaxe com `py_compile` nos três arquivos Python (`college_classifier.py` e os dois testes), usando `PYTHONPYCACHEPREFIX=$RUNNER_TEMP/spark-pycache` para não criar `__pycache__` no repositório.
  4. Testes unitários: `python -m unittest tests.test_college_classifier -v`.
  5. Teste de integração: `python -m unittest tests.test_college_classifier_integration -v`.

**Observações importantes:**

- **Ações fixadas por SHA:** todas as ações externas (`actions/checkout`, `actions/setup-python`) são referenciadas por commit SHA, não por tag mutável, com permissões mínimas (`contents: read`).
- **PySpark não é instalado no runner:** como o ambiente do workflow não instala PySpark, o teste de integração será **pulado** (skip) — um skip não equivale a um teste de integração verde/executado. O que esse passo garante é apenas que o módulo e os testes compilam e que os testes unitários passam.
- **Execução remota ainda não confirmada:** o workflow foi recém-adicionado; não há confirmação de que ele já foi executado com sucesso remotamente. Não fazer alegações de build verde sem verificar as execuções reais no GitHub Actions.

## Execução do Módulo Principal

```bash
python3 college_classifier.py --csv College.csv
```

**Requisitos:**
- PySpark instalado (não está no ambiente padrão deste repositório).
- Arquivo CSV com cabeçalhos contendo todas as colunas obrigatórias: `Private`, `Apps`, `Accept`, `Enroll`, `Top10perc`, `Top25perc`, `F_Undergrad`, `P_Undergrad`, `Outstate`, `Room_Board`, `Books`, `Personal`, `PhD`, `Terminal`, `S_F_Ratio`, `perc_alumni`, `Expend`, `Grad_Rate`. A coluna `School` é opcional (usada como identificador, não como feature).

**Nenhum dataset está versionado no repositório.** O arquivo `College.csv` deve ser fornecido manualmente. Os demais exemplos referenciam datasets externos (`titanic.csv`, `SMSSpamCollection`, `seeds_dataset.csv`) que também não estão presentes.

## Dependências

Não há `requirements.txt`, `Pipfile` ou `pyproject.toml`. As dependências não são gerenciadas por manifest. A instalação de PySpark é manual e a versão compatível não está especificada neste repositório — consulte a documentação oficial do Apache Spark para determinar a versão adequada ao seu ambiente Python.

## Segurança e Privacidade

- **Datasets:** os dados de entrada devem ter procedência e licença verificadas antes de uso ou compartilhamento. Não publicar PII (informações pessoalmente identificáveis).
- **Logs versionados:** os arquivos `clustering_exemple`, `KMeansCluster`, `hack_test` e `tree_test` contêm logs de REPL com informações de ambiente (hostnames, IPs locais, caminhos de instalação). Esses valores devem ser revisados e redigidos antes de qualquer exposição pública.
- **Exemplos legados:** os scripts e logs antigos têm dependências e paths externos que não funcionarão em outros ambientes sem ajuste.

## Limitações Conhecidas

- **Scripts/logs legados:** os arquivos sem extensão (`Fisrt Streaming`, `teste`, etc.) são artefatos históricos sem shebang ou permissão de execução garantida. Não são módulos importáveis. O workflow de CI não cobre esses arquivos (apenas `college_classifier.py` e os testes em `tests/`).
- **PySpark ausente no ambiente atual:** os testes de integração e a execução do módulo principal não podem ser verificados neste ambiente. O mesmo vale para o runner do CI, onde o teste de integração é pulado por ausência de PySpark.
- **CI recém-adicionado:** existe o workflow `.github/workflows/tests.yml` (descrito na seção "CI"), mas sua execução remota ainda não foi confirmada. Não há alegações de builds verdes sem verificação real.
- **Validação limitada:** a validação neste repositório restringe-se à documentação e aos testes Python locais/CI. Não há alegações de builds ou integração contínua verdes além do que foi efetivamente verificado.
