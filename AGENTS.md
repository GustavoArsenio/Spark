# AGENTS.md — Orientações para agentes neste repositório

Repositório de portfólio com exemplos didáticos de Apache Spark (PySpark) e um módulo principal bem estruturado. Branch padrão: `master`.

## Estrutura do repositório

```
college_classifier.py                 # Launcher de compatibilidade
src/spark_portfolio/                  # Pacote mantido e implementação do classificador
pyproject.toml                        # Metadata, extra spark e console script
MANIFEST.in                           # Manifesto explícito da distribuição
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
- A implementação mantida reside em `src/spark_portfolio/`. Preserve o launcher `college_classifier.py`, que resolve `src` relativo ao próprio arquivo e suporta execução a partir de outro cwd.
- Os entry points suportados são `python3 college_classifier.py`, `PYTHONPATH=src python3 -m spark_portfolio.college_classifier` e, após instalação, `college-classifier`.
- Metadata e distribuição são declarados em `pyproject.toml`; somente o pacote `spark_portfolio` deve ser incluído. `requirements-ci.txt` referencia o extra opcional `[spark]` definido no metadata.
- Os arquivos sem extensão incluem scripts Python (`Fisrt Streaming`, `teste`) e logs de sessão REPL (`testes`, `clustering_exemple`, `KMeansCluster`, etc.), conforme verificado pelo conteúdo. Não são módulos importáveis.
- Nenhum dataset (`.csv`) está presente no repositório; os exemplos referenciam datasets externos (`College.csv`, `titanic.csv`, `SMSSpamCollection`, `seeds_dataset.csv`).

## CI — GitHub Actions (`.github/workflows/tests.yml`)

O job isolado `package` usa Python 3.10, instala `setuptools==79.0.1` e `wheel==0.45.1` e chama `tests/verify_distribution.py`. O helper valida allowlists para wheel/sdist, extração segura de sdist e funcionamento do console script instalado sem PySpark. Mantê-lo sem leitura de datasets, logs ou scanner. Os cinco testes de privacidade existentes continuam no job `test`.

Workflow atual, com as seguintes características:

- **Gatilhos:** `push` e `pull_request`.
- **Permissões:** `contents: read` (mínimas).
- **Job `package`:** Python 3.10, `setuptools==79.0.1` e `wheel==0.45.1`; verifica wheel, sdist, reconstrução e instalação isolada fora do checkout.
- **Job 1 — `test` (stdlib):** runner `ubuntu-latest`, matriz de Python `['3.10', '3.12']`. Passos: checkout (SHA-pinned v7.0.1), setup-python (SHA-pinned v7.1.0), `py_compile` com cache em `$RUNNER_TEMP/spark-pycache`, 23 testes do classificador/entry points e 5 testes do gate de privacidade dos logs.
- **Job 2 — `integration`:** runner `ubuntu-latest`, timeout de 20 minutos, Python 3.10, Java 17 (Temurin) via `actions/setup-java` (SHA-pinned v6.3.0). Instala pins de `requirements-ci.txt` (`numpy==1.26.4`, `pyspark==3.5.9`). Define `SPARK_CI_REQUIRE_PYSPARK=1` e configura Spark com `local[2]`, 2 shuffle partitions, UI desligada e bind/IP `127.0.0.1`. Executa `python -m unittest tests.test_college_classifier_integration -v`.

**Ações fixadas por SHA:** as três ações externas são referenciadas por commit SHA (não por tag mutável):
- `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1` (v7.0.1)
- `actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` (v7.1.0)
- `actions/setup-java@d1374f8ac74474200d16ef8ecee22c7ae7a51880` (v6.3.0)

Manter essa prática ao adicionar novas ações.

**Limitações do CI (não alegar mais do que isso):**
- O job de integração instala PySpark e usa `SPARK_CI_REQUIRE_PYSPARK=1`, portanto o teste de integração **deve executar** (não pode pular). Se PySpark falhar na instalação ou o teste falhar, o job inteiro falha.
- A execução remota do commit `107a382` foi confirmada no [run 51132206858](https://github.com/GustavoArsenio/Spark/actions/runs/51132206858): os 25 testes stdlib passaram em Python 3.10 e 3.12, e a integração PySpark obrigatória passou sem skip.
- O CI executa o classificador/testes e inspeciona os quatro logs somente quanto aos identificadores ambientais definidos. Ele **não executa** a funcionalidade dos scripts/logs legados e não prova ausência geral de dados sensíveis.

## Comandos de validação

### Testes unitários (stdlib apenas, sem PySpark)
```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_college_classifier tests.test_legacy_log_privacy -v
```
São 28 testes stdlib: 23 para funções puras, parser, compatibilidade de importação e contratos dos entry points, e 5 para os placeholders de privacidade nos logs legados. **Não requerem PySpark instalado.** São os mesmos executados no job `test` do CI.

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
PYTHONPYCACHEPREFIX=/tmp/spark-pycache python3 -m py_compile college_classifier.py src/spark_portfolio/__init__.py src/spark_portfolio/college_classifier.py tests/test_college_classifier.py tests/test_legacy_log_privacy.py tests/test_college_classifier_integration.py
```
**Nota:** `PYTHONPYCACHEPREFIX` redireciona os artefatos de compilação para `/tmp`, evitando criação de `__pycache__` no repositório. O CI faz o equivalente com `PYTHONPYCACHEPREFIX: ${{ runner.temp }}/spark-pycache`.

## Dependências do ambiente

- **Pacote base:** Python >=3.10; import e ajuda da CLI não requerem PySpark.
- **Integração:** o extra `spark` fixa `numpy==1.26.4` e `pyspark==3.5.9`; `requirements-ci.txt` aponta para esse extra. O CI usa Python 3.10 e Java 17. A integração PySpark local está **NOT VERIFIED** quando não houver execução comprovada.
- **Python:** O workflow testa Python 3.10 e 3.12 no job stdlib e Python 3.10 no job de integração. No run 51127597859 do commit `b8690e8`, os dois jobs da matriz e a integração passaram. A execução local equivalente da integração continua indisponível sem Java/PySpark.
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

4. **Logs de sessão sanitizados no estado atual:** Os arquivos `clustering_exemple`, `KMeansCluster`, `hack_test` e `tree_test` usam placeholders explícitos (`USER`, `HOSTNAME`, `PRIVATE_IP` e `INTERFACE`) no lugar de identificadores do ambiente original. Não substituir esses placeholders por valores reais nem expandir os logs com novos dados sensíveis. Revisões antigas do histórico podem conservar os valores anteriores; a sanitização atual não equivale a uma reescrita do histórico.

## Convenções de código

- O módulo principal (`college_classifier.py`) segue PEP 8 básico: docstrings em português, constantes em UPPER_SNAKE_CASE, funções puras separadas de I/O.
- Testes usam `unittest` (não pytest), com nomes descritivos e mensagens de falha claras.
- Imports de PySpark são feitos dentro de `run()` para permitir importação sem PySpark instalado.

## Limitações conhecidas

- **CI:** há `.github/workflows/tests.yml` (push/pull_request; 28 testes stdlib em Python 3.10/3.12, gate de distribuição e integração Python 3.10 + Java 17 + dependências do extra `spark`). O run 51132206858 do commit `107a382` passou nos três jobs da época, incluindo o gate de privacidade. Os logs legados são inspecionados somente quanto aos placeholders definidos; sua funcionalidade não é executada.
- **Dependências:** o pacote base declara Python >=3.10 em `pyproject.toml`; o extra opcional `spark` fixa NumPy e PySpark diretos, enquanto `requirements-ci.txt` referencia esse extra. Dependências transitivas não estão bloqueadas por hash. Instalação do pipeline: `python -m pip install '.[spark]'` e Java 17.
- **Arquivos sem extensão:** Os arquivos `Fisrt Streaming` e `teste` são scripts Python; `testes`, `clustering_exemple`, `KMeansCluster`, etc. são logs de sessão REPL. Nenhum possui shebang ou permissão de execução garantida; executar diretamente depende do tipo de conteúdo. Não tentar importá-los como módulos. Não são cobertos pelo CI.
- **Datasets ausentes:** Qualquer execução que dependa de CSVs externos falhará até que os datasets sejam fornecidos manualmente.

## Próximos passos sugeridos para manutenção

1. Considerar travar hashes das dependências transitivas de integração para builds reprodutíveis, após validar o fluxo de atualização.
2. Considerar migrar logs de sessão (`clustering_exemple`, etc.) para notebooks `.ipynb` ou documentação Markdown.
3. Se Java/PySpark forem instalados localmente, executar também a suíte de integração antes de commitar.
