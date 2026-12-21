# AGENTS.md — Orientações para agentes neste repositório

Repositório de portfólio com exemplos didáticos de Apache Spark (PySpark) e um módulo principal bem estruturado. Branch padrão: `master`.

## Estrutura do repositório

```
college_classifier.py                 # Módulo principal: classificação Private vs Not Private com PySpark ML
tests/
  test_college_classifier.py          # Testes unitários (stdlib apenas, sem PySpark)
  test_college_classifier_integration.py  # Teste de integração (pula se PySpark ausente)
.github/workflows/tests.yml           # Workflow GitHub Actions: testes em push/pull_request
Fisrt Streaming                       # Script Python Spark Streaming (NetworkWordCount)
teste                                 # Script Python Titanic com LogisticRegression (requer titanic.csv)
testes                                # Log de sessão REPL SMSSpamCollection com NaiveBayes (requer dataset externo)
clustering_exemple                    # Log de sessão REPL com KMeans sobre seeds_dataset.csv
KMeansCluster                         # Log de sessão REPL com KMeans
hack_test                             # Log de sessão REPL com KMeans/hackathon
tree_test                             # Log de sessão REPL com DecisionTree/GBT/RandomForest
```

**Observações importantes:**
- Não há `requirements.txt`, `pyproject.toml` ou qualquer arquivo de configuração de dependências. Existe um `README.md` e um workflow de CI em `.github/workflows/tests.yml`.
- Os arquivos sem extensão incluem scripts Python (`Fisrt Streaming`, `teste`) e logs de sessão REPL (`testes`, `clustering_exemple`, `KMeansCluster`, etc.), conforme verificado pelo conteúdo. Não são módulos importáveis.
- Nenhum dataset (`.csv`) está presente no repositório; os exemplos referenciam datasets externos (`College.csv`, `titanic.csv`, `SMSSpamCollection`, `seeds_dataset.csv`).

## CI — GitHub Actions (`.github/workflows/tests.yml`)

Workflow recém-adicionado, com as seguintes características exatas:

- **Gatilhos:** `push` e `pull_request`.
- **Job:** único job `test` em `ubuntu-latest`, com matriz de Python `['3.10', '3.12']`.
- **Permissões:** `contents: read` (mínimas).
- **Passos, na ordem:**
  1. Checkout via `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1` (v7.0.1), com `persist-credentials: false`.
  2. Setup do Python da matriz via `actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` (v7.1.0).
  3. `py_compile` de sintaxe em `college_classifier.py`, `tests/test_college_classifier.py` e `tests/test_college_classifier_integration.py`, com `PYTHONPYCACHEPREFIX: ${{ runner.temp }}/spark-pycache` (cache de compilação em `$RUNNER_TEMP`, sem criar `__pycache__` no repositório).
  4. Testes unitários: `python -m unittest tests.test_college_classifier -v`.
  5. Teste de integração: `python -m unittest tests.test_college_classifier_integration -v`.

**Ações fixadas por SHA:** as duas ações externas são referenciadas por commit SHA (não por tag mutável). Manter essa prática ao adicionar novas ações.

**Limitações do CI (não alegar mais do que isso):**
- O runner **não instala PySpark**, portanto o teste de integração é **pulado** (`@unittest.skipUnless`). Um skip não é um teste de integração verde/executado — não descrever esse passo como "integração passou".
- A execução remota do workflow **ainda não foi confirmada**. Não afirmar que o CI está verde sem verificar as execuções reais no GitHub Actions.
- O CI cobre apenas `college_classifier.py` e os arquivos em `tests/`. Os scripts/logs legados (arquivos sem extensão) **não são cobertos** pelo workflow; não inventar cobertura desses arquivos.

## Comandos de validação

### Testes unitários (stdlib apenas, sem PySpark)
```bash
python3 -m unittest tests.test_college_classifier -v
```
Estes testes exercitam apenas as funções puras (`feature_columns`, `find_missing_required_columns`, `validate_columns`) e o parser de argumentos. **Não requerem PySpark instalado.** São os mesmos executados no passo 4 do CI.

### Teste de integração (requer PySpark)
```bash
python3 -m unittest tests.test_college_classifier_integration -v
```
**Limitação explícita:** Este teste é automaticamente pulado (`@unittest.skipUnless`) se `pyspark` não estiver instalado no ambiente. Ele exercita o caminho real de treino/avaliação com um CSV sintético temporário gerado pela stdlib. No CI, como PySpark não é instalado, este teste é pulado (skip ≠ verde).

### Execução do módulo principal (requer PySpark + dataset)
```bash
python3 college_classifier.py --csv College.csv
```
**Limitação explícita:** Requer PySpark instalado e o arquivo `College.csv` presente no diretório atual ou caminho especificado. O módulo é importável sem PySpark (o import ocorre dentro de `run()`), mas a execução completa depende do ambiente Spark.

### Verificação de sintaxe (sem executar)
```bash
PYTHONPYCACHEPREFIX=/tmp/spark-pycache python3 -m py_compile college_classifier.py tests/test_college_classifier.py tests/test_college_classifier_integration.py
```
**Nota:** `PYTHONPYCACHEPREFIX` redireciona os artefatos de compilação para `/tmp`, evitando criação de `__pycache__` no repositório. O CI faz o equivalente com `PYTHONPYCACHEPREFIX: ${{ runner.temp }}/spark-pycache`.

## Dependências do ambiente

- **PySpark:** Não está instalado no ambiente padrão deste repositório (nem no runner do CI). Os testes de integração e a execução do módulo principal dependem dele. O teste unitário `test_module_imports_without_pyspark` verifica explicitamente que o módulo é importável sem PySpark.
- **Python:** Versão 3.6+ (os logs de sessão usam Python 3.6.8; o ambiente atual tem Python 3.10.20). O CI usa matriz Python 3.10 e 3.12.
- **Datasets:** Nenhum dataset está versionado. Os exemplos referenciam:
  - `College.csv` (dataset clássico UCI para classificação)
  - `titanic.csv` (dataset Titanic)
  - `SMSSpamCollection` (dataset de spam SMS)
  - `seeds_dataset.csv` (dataset de sementes de trigo)

## Segurança e privacidade de dados

1. **Não ignorar dados em massa com padrões genéricos:** Os datasets referenciados (`College.csv`, `titanic.csv`, etc.) podem conter informações sensíveis ou pessoais. Ao trabalhar com eles:
   - Não assumir que são públicos ou anônimos sem verificação.
   - Não commitar datasets reais no repositório sem revisão de privacidade.
   - Tratar qualquer CSV com dados de indivíduos como potencialmente sensível.

2. **Preservar alterações existentes:** O repositório tem histórico git limpo (`master` branch, 1 commit à frente de `origin/master`). Não fazer force-push, não reescrever histórico sem necessidade explícita.

3. **Não fazer alegações sem evidência:** Ao documentar ou modificar código, verificar que as afirmações são verdadeiras (ex.: não afirmar que um teste passa sem executá-lo; não assumir que PySpark está instalado sem verificar; não afirmar que o CI está verde sem verificação remota).

4. **Logs de sessão contêm informações de ambiente:** Os arquivos `clustering_exemple`, `KMeansCluster`, `hack_test`, `tree_test` contêm logs de REPL com hostnames, IPs locais e caminhos de instalação do Spark. Antes de qualquer exposição pública (ex.: repositório remoto, portfólio aberto), esses valores devem ser revisados e redigidos. Não repetir nem documentar os valores específicos encontrados. Não expandir esses arquivos com mais dados sensíveis.

## Convenções de código

- O módulo principal (`college_classifier.py`) segue PEP 8 básico: docstrings em português, constantes em UPPER_SNAKE_CASE, funções puras separadas de I/O.
- Testes usam `unittest` (não pytest), com nomes descritivos e mensagens de falha claras.
- Imports de PySpark são feitos dentro de `run()` para permitir importação sem PySpark instalado.

## Limitações conhecidas

- **CI recém-adicionado, execução remota não confirmada:** existe `.github/workflows/tests.yml` (push/pull_request; matriz Python 3.10/3.12; py_compile com cache em `$RUNNER_TEMP`; testes unitários e de integração com skip sem PySpark), mas ainda não há confirmação de execução remota bem-sucedida. Não alegar CI verde.
- **Sem gerenciamento de dependências:** Não há `requirements.txt`, `Pipfile` ou `pyproject.toml`. A instalação de PySpark é manual. O runner do CI também não instala PySpark (por isso o skip da integração).
- **Arquivos sem extensão:** Os arquivos `Fisrt Streaming` e `teste` são scripts Python; `testes`, `clustering_exemple`, `KMeansCluster`, etc. são logs de sessão REPL. Nenhum possui shebang ou permissão de execução garantida; executar diretamente depende do tipo de conteúdo. Não tentar importá-los como módulos. Não são cobertos pelo CI.
- **Datasets ausentes:** Qualquer execução que dependa de CSVs externos falhará até que os datasets sejam fornecidos manualmente.

## Próximos passos sugeridos para manutenção

1. Adicionar `requirements.txt` com versão mínima do PySpark (se o ambiente for padronizado).
2. Considerar migrar logs de sessão (`clustering_exemple`, etc.) para notebooks `.ipynb` ou documentação Markdown.
3. Confirmar a primeira execução remota do workflow `.github/workflows/tests.yml` no GitHub Actions e, só então, documentar o status real do CI.
4. Se PySpark for adicionado ao ambiente (local ou runner), verificar que os testes de integração passam antes de commitar.
