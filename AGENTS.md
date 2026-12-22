# AGENTS.md — Orientações para agentes neste repositório

Repositório de portfólio com exemplos didáticos de Apache Spark (PySpark) e um módulo principal bem estruturado. Branch padrão: `master`.

## Estrutura do repositório

```
college_classifier.py                 # Módulo principal: classificação Private vs Not Private com PySpark ML
tests/
  test_college_classifier.py          # Testes unitários (stdlib apenas, sem PySpark)
  test_college_classifier_integration.py  # Teste de integração (pula se PySpark ausente e sem SPARK_CI_REQUIRE_PYSPARK=1)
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
- Não há `requirements.txt` geral nem `pyproject.toml`. `requirements-ci.txt` fixa as dependências usadas pela integração; existe um workflow de CI em `.github/workflows/tests.yml`.
- Os arquivos sem extensão incluem scripts Python (`Fisrt Streaming`, `teste`) e logs de sessão REPL (`testes`, `clustering_exemple`, `KMeansCluster`, etc.), conforme verificado pelo conteúdo. Não são módulos importáveis.
- Nenhum dataset (`.csv`) está presente no repositório; os exemplos referenciam datasets externos (`College.csv`, `titanic.csv`, `SMSSpamCollection`, `seeds_dataset.csv`).

## CI — GitHub Actions (`.github/workflows/tests.yml`)

Workflow atual, com as seguintes características:

- **Gatilhos:** `push` e `pull_request`.
- **Permissões:** `contents: read` (mínimas).
- **Job 1 — `test` (unitários):** runner `ubuntu-latest`, matriz de Python `['3.10', '3.12']`. Passos: checkout (SHA-pinned v7.0.1), setup-python (SHA-pinned v7.1.0), `py_compile` com cache em `$RUNNER_TEMP/spark-pycache`, e execução dos testes unitários (`python -m unittest tests.test_college_classifier -v`).
- **Job 2 — `integration`:** runner `ubuntu-latest`, timeout de 20 minutos, Python 3.10, Java 17 (Temurin) via `actions/setup-java` (SHA-pinned v6.3.0). Instala pins de `requirements-ci.txt` (`numpy==1.26.4`, `pyspark==3.5.9`). Define `SPARK_CI_REQUIRE_PYSPARK=1` e configura Spark com `local[2]`, 2 shuffle partitions, UI desligada e bind/IP `127.0.0.1`. Executa `python -m unittest tests.test_college_classifier_integration -v`.

**Ações fixadas por SHA:** as três ações externas são referenciadas por commit SHA (não por tag mutável):
- `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1` (v7.0.1)
- `actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` (v7.1.0)
- `actions/setup-java@d1374f8ac74474200d16ef8ecee22c7ae7a51880` (v6.3.0)

Manter essa prática ao adicionar novas ações.

**Limitações do CI (não alegar mais do que isso):**
- O job de integração instala PySpark e usa `SPARK_CI_REQUIRE_PYSPARK=1`, portanto o teste de integração **deve executar** (não pode pular). Se PySpark falhar na instalação ou o teste falhar, o job inteiro falha.
- A execução remota do commit `4e0423c` foi confirmada no [run 51040861426](https://github.com/GustavoArsenio/Spark/actions/runs/51040861426): unitários Python 3.10 e 3.12 e integração passaram. Limitar a alegação a esse commit e aos arquivos cobertos pelo workflow.
- O CI cobre apenas `college_classifier.py` e os arquivos em `tests/`. Os scripts/logs legados (arquivos sem extensão) **não são cobertos** pelo workflow; não inventar cobertura desses arquivos.

## Comandos de validação

### Testes unitários (stdlib apenas, sem PySpark)
```bash
python3 -m unittest tests.test_college_classifier -v
```
Estes testes exercitam apenas as funções puras (`feature_columns`, `find_missing_required_columns`, `validate_columns`) e o parser de argumentos. **Não requerem PySpark instalado.** São os mesmos executados no job `test` do CI.

### Teste de integração (requer PySpark)
```bash
python3 -m unittest tests.test_college_classifier_integration -v
```
**Comportamento local:** se `pyspark` não estiver instalado, o teste é automaticamente pulado (`@unittest.skipUnless`). Ele exercita o caminho real de treino/avaliação com um CSV sintético temporário gerado pela stdlib.

**Modo obrigatório (como no CI):** quando a variável de ambiente `SPARK_CI_REQUIRE_PYSPARK=1` está definida e PySpark não está instalado, o teste **falha explicitamente** em vez de pular:
```bash
SPARK_CI_REQUIRE_PYSPARK=1 python3 -m unittest tests.test_college_classifier_integration -v
```

**Instalação opcional para execução local de integração (não executada automaticamente):**
```bash
python -m pip install -r requirements-ci.txt
```
A configuração adotada para o CI usa Java 17; consulte a compatibilidade oficial antes de escolher outra versão local.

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

- **Integração:** usa `requirements-ci.txt` com NumPy e PySpark pinados. PySpark é compatível com Python 3.8+ e Java 8/11/17; o job usa Python 3.10 e Java 17. O teste unitário `test_module_imports_without_pyspark` verifica explicitamente que o módulo é importável sem PySpark.
- **Python:** O workflow testa Python 3.10 e 3.12 nos testes unitários e Python 3.10 no job de integração. No run 51040861426 do commit `4e0423c`, os jobs unitários em Python 3.10 e 3.12 e a integração passaram. A execução local equivalente continua indisponível sem Java/PySpark.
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

2. **Preservar alterações existentes:** Verificar o estado do branch com `git status` antes de qualquer operação git. Não fazer force-push, não reescrever histórico sem necessidade explícita.

3. **Não fazer alegações sem evidência:** Ao documentar ou modificar código, verificar que as afirmações são verdadeiras (ex.: não afirmar que um teste passa sem executá-lo; não assumir que PySpark está instalado sem verificar; não afirmar que o CI está verde sem verificação remota).

4. **Logs de sessão contêm informações de ambiente:** Os arquivos `clustering_exemple`, `KMeansCluster`, `hack_test`, `tree_test` contêm logs de REPL com hostnames, IPs locais e caminhos de instalação do Spark. Antes de qualquer exposição pública (ex.: repositório remoto, portfólio aberto), esses valores devem ser revisados e redigidos. Não repetir nem documentar os valores específicos encontrados. Não expandir esses arquivos com mais dados sensíveis.

## Convenções de código

- O módulo principal (`college_classifier.py`) segue PEP 8 básico: docstrings em português, constantes em UPPER_SNAKE_CASE, funções puras separadas de I/O.
- Testes usam `unittest` (não pytest), com nomes descritivos e mensagens de falha claras.
- Imports de PySpark são feitos dentro de `run()` para permitir importação sem PySpark instalado.

## Limitações conhecidas

- **CI:** há `.github/workflows/tests.yml` (push/pull_request; unitários Python 3.10/3.12 e integração Python 3.10 + Java 17 + dependências em `requirements-ci.txt`). O run 51040861426 no commit `4e0423c` passou nos três jobs. A cobertura não inclui scripts/logs legados.
- **Dependências:** não há manifesto geral (`requirements.txt`, `Pipfile` ou `pyproject.toml`); `requirements-ci.txt` é específico para a integração e fixa dependências diretas, mas não bloqueia transitivas por hash. Instalação local: `python -m pip install -r requirements-ci.txt` e Java 17.
- **Arquivos sem extensão:** Os arquivos `Fisrt Streaming` e `teste` são scripts Python; `testes`, `clustering_exemple`, `KMeansCluster`, etc. são logs de sessão REPL. Nenhum possui shebang ou permissão de execução garantida; executar diretamente depende do tipo de conteúdo. Não tentar importá-los como módulos. Não são cobertos pelo CI.
- **Datasets ausentes:** Qualquer execução que dependa de CSVs externos falhará até que os datasets sejam fornecidos manualmente.

## Próximos passos sugeridos para manutenção

1. Considerar travar hashes das dependências transitivas de integração para builds reprodutíveis, após validar o fluxo de atualização.
2. Considerar migrar logs de sessão (`clustering_exemple`, etc.) para notebooks `.ipynb` ou documentação Markdown.
3. Se Java/PySpark forem instalados localmente, executar também a suíte de integração antes de commitar.
