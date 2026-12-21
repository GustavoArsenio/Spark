#!/usr/bin/env python3
"""Classifica colleges (Private vs Not Private) com PySpark ML.

Exemplo didático corrigido a partir do script original ``Colege``:
carrega o CSV clássico "College", monta o vetor de features, indexa o
rótulo ``Private``, divide os dados de forma determinística e treina/avalia
três classificadores (DecisionTree, RandomForest e GBT) com
``BinaryClassificationEvaluator`` usando a métrica areaUnderROC sobre a
coluna ``rawPrediction``.

O módulo é importável sem PySpark instalado: o PySpark só é importado
dentro de ``run()``, o caminho real de execução. Os helpers puros
(``feature_columns``, ``find_missing_required_columns``, ``validate_columns``)
e o parser de argumentos podem ser testados apenas com a stdlib.

Uso:
    python3 college_classifier.py --csv College.csv
"""

import argparse
import os
import sys

DEFAULT_CSV = "College.csv"
LABEL_COLUMN = "Private"
LABEL_INDEXED_COLUMN = "PrivateIndex"
FEATURES_COLUMN = "features"
RAW_PREDICTION_COLUMN = "rawPrediction"
RANDOM_SPLIT_SEED = 42
TRAIN_FRACTION = 0.7

# Colunas que nunca entram como features numéricas: 'School' é um
# identificador textual e 'Private' é o rótulo a ser previsto.
NON_FEATURE_COLUMNS = frozenset({"School", LABEL_COLUMN})

NUMERIC_FEATURE_COLUMNS = (
    "Apps",
    "Accept",
    "Enroll",
    "Top10perc",
    "Top25perc",
    "F_Undergrad",
    "P_Undergrad",
    "Outstate",
    "Room_Board",
    "Books",
    "Personal",
    "PhD",
    "Terminal",
    "S_F_Ratio",
    "perc_alumni",
    "Expend",
    "Grad_Rate",
)

REQUIRED_COLUMNS = (LABEL_COLUMN,) + NUMERIC_FEATURE_COLUMNS


def feature_columns():
    """Retorna as colunas numéricas de features, excluindo School/Private."""
    return [col for col in NUMERIC_FEATURE_COLUMNS if col not in NON_FEATURE_COLUMNS]


def find_missing_required_columns(columns):
    """Função pura: lista as colunas obrigatórias ausentes em ``columns``.

    ``columns`` deve ser uma coleção (lista/tuple/conjunto) de nomes de
    coluna. Retorna uma lista vazia quando o schema contém todas as
    colunas obrigatórias (``Private`` + features numéricas).
    """
    if columns is None:
        raise TypeError("columns deve ser uma coleção de nomes, não None")
    if isinstance(columns, (str, bytes)):
        raise TypeError(
            "columns deve ser uma coleção de nomes de coluna, não uma string única"
        )
    try:
        names = list(columns)
    except TypeError as exc:
        raise TypeError("columns deve ser iterável de nomes de coluna") from exc
    for name in names:
        if not isinstance(name, str):
            raise TypeError(
                "todos os nomes de coluna devem ser str; encontrado: %r" % (name,)
            )
    present = set(names)
    return [col for col in REQUIRED_COLUMNS if col not in present]


def validate_columns(columns):
    """Função pura: levanta ValueError listando colunas obrigatórias ausentes."""
    missing = find_missing_required_columns(columns)
    if missing:
        raise ValueError(
            "CSV/schema inválido: colunas obrigatórias ausentes: %s"
            % ", ".join(missing)
        )


def build_parser():
    """Constrói o parser de argumentos CLI."""
    parser = argparse.ArgumentParser(
        description=(
            "Classifica colleges (Private vs Not Private) com PySpark ML "
            "(DecisionTree, RandomForest e GBT)."
        )
    )
    parser.add_argument(
        "--csv",
        default=DEFAULT_CSV,
        help="caminho do CSV de entrada (default: %(default)s)",
    )
    return parser


def parse_args(argv=None):
    """Função pura sobre ``argv``: retorna os argumentos parseados."""
    return build_parser().parse_args(argv)


def run(csv_path):
    """Executa o pipeline Spark. PySpark é importado somente aqui.

    Levanta ``FileNotFoundError`` se o CSV não existir e ``ValueError``
    se o schema não tiver as colunas obrigatórias. A SparkSession é
    sempre parada em ``finally``.
    """
    if not os.path.isfile(csv_path):
        raise FileNotFoundError("arquivo CSV não encontrado: %s" % csv_path)

    from pyspark.sql import SparkSession
    from pyspark.ml.classification import (
        DecisionTreeClassifier,
        GBTClassifier,
        RandomForestClassifier,
    )
    from pyspark.ml.evaluation import BinaryClassificationEvaluator
    from pyspark.ml.feature import StringIndexer, VectorAssembler

    spark = SparkSession.builder.appName("college_classifier").getOrCreate()
    try:
        data = spark.read.csv(csv_path, header=True, inferSchema=True)
        validate_columns(data.columns)

        assembler = VectorAssembler(
            inputCols=feature_columns(), outputCol=FEATURES_COLUMN
        )
        assembled = assembler.transform(data)

        indexer = StringIndexer(
            inputCol=LABEL_COLUMN, outputCol=LABEL_INDEXED_COLUMN
        )
        indexed = indexer.fit(assembled).transform(assembled)
        dataset = indexed.select(FEATURES_COLUMN, LABEL_INDEXED_COLUMN)

        train_data, test_data = dataset.randomSplit(
            [TRAIN_FRACTION, 1.0 - TRAIN_FRACTION], seed=RANDOM_SPLIT_SEED
        )

        evaluator = BinaryClassificationEvaluator(
            labelCol=LABEL_INDEXED_COLUMN,
            rawPredictionCol=RAW_PREDICTION_COLUMN,
        )

        classifiers = {
            "DecisionTree": DecisionTreeClassifier(
                labelCol=LABEL_INDEXED_COLUMN, featuresCol=FEATURES_COLUMN
            ),
            "RandomForest": RandomForestClassifier(
                numTrees=100,
                labelCol=LABEL_INDEXED_COLUMN,
                featuresCol=FEATURES_COLUMN,
            ),
            "GBT": GBTClassifier(
                labelCol=LABEL_INDEXED_COLUMN, featuresCol=FEATURES_COLUMN
            ),
        }

        results = {}
        for name, classifier in classifiers.items():
            model = classifier.fit(train_data)
            predictions = model.transform(test_data)
            auc = evaluator.evaluate(predictions)
            results[name] = auc
            print("%s AUC (areaUnderROC): %.4f" % (name, auc))
        return results
    finally:
        spark.stop()


def main(argv=None):
    """Ponto de entrada CLI; retorna código de saída do processo."""
    args = parse_args(argv)
    try:
        run(args.csv)
    except (FileNotFoundError, ValueError) as exc:
        print("erro: %s" % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
