"""Teste de integração do caminho college_classifier.run com PySpark.

Este teste usa um CSV sintético temporário, criado apenas pela stdlib, e é
explicitamente pulado localmente quando PySpark não está instalado. O CI pode
definir ``SPARK_CI_REQUIRE_PYSPARK=1`` para tornar a ausência uma falha.
Ele exercita treino/avaliação de DecisionTree, RandomForest e GBT.
"""

import csv
import importlib.util
import os
import sys
import tempfile
import unittest


_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import college_classifier as cc


EXPECTED_MODELS = ("DecisionTree", "RandomForest", "GBT")


def _synthetic_rows(row_count=120):
    """Gera linhas balanceadas com todas as colunas obrigatórias + School."""
    rows = []
    for index in range(row_count):
        private_class = index % 2
        private = "Yes" if private_class else "No"
        base = 1000 + index * 37
        rows.append(
            {
                "School": "College_%03d" % (index + 1),
                "Private": private,
                "Apps": base + private_class * 250,
                "Accept": 650 + private_class * 80 + index % 17,
                "Enroll": 260 + private_class * 45 + index % 13,
                "Top10perc": 25 + private_class * 15 + index % 9,
                "Top25perc": 55 + private_class * 12 + index % 11,
                "F_Undergrad": 4500 + private_class * 1300 + index * 19,
                "P_Undergrad": 6500 + private_class * 700 + index * 11,
                "Outstate": 8500 + private_class * 2600 + index * 23,
                "Room_Board": 4200 + private_class * 900 + index % 29,
                "Books": 420 + private_class * 70 + index % 19,
                "Personal": 1500 + private_class * 360 + index % 23,
                "PhD": 58 + private_class * 18 + index % 7,
                "Terminal": 65 + private_class * 15 + index % 13,
                "S_F_Ratio": 12.0 + private_class * 4.5 + (index % 10) / 10.0,
                "perc_alumni": 8 + private_class * 9 + index % 6,
                "Expend": 5200 + private_class * 2100 + index * 31,
                "Grad_Rate": 58 + private_class * 17 + index % 8,
            }
        )
    return rows


_PYSPARK_AVAILABLE = importlib.util.find_spec("pyspark") is not None
_REQUIRE_PYSPARK = (
    os.environ.get("SPARK_CI_REQUIRE_PYSPARK", "").lower()
    in ("1", "true", "yes")
)


@unittest.skipUnless(
    _PYSPARK_AVAILABLE or _REQUIRE_PYSPARK,
    "PySpark ausente; teste de integração não executado",
)
class CollegeClassifierRunIntegrationTests(unittest.TestCase):
    def setUp(self):
        if not _PYSPARK_AVAILABLE:
            self.fail(
                "PySpark é obrigatório no CI (SPARK_CI_REQUIRE_PYSPARK=1), "
                "mas não está instalado."
            )

    def test_run_returns_three_models_with_auc_between_zero_and_one(self):
        fieldnames = ["School"] + list(cc.REQUIRED_COLUMNS)
        rows = _synthetic_rows()

        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, "college_sintetico.csv")
            with open(csv_path, "w", newline="", encoding="utf-8") as csv_file:
                writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)

            results = cc.run(csv_path)

        self.assertEqual(set(results), set(EXPECTED_MODELS))
        for model_name in EXPECTED_MODELS:
            auc = results[model_name]
            self.assertIsInstance(auc, float)
            self.assertGreaterEqual(auc, 0.0)
            self.assertLessEqual(auc, 1.0)


if __name__ == "__main__":
    unittest.main()
