"""Testes unitários do college_classifier (stdlib apenas, sem PySpark).

O módulo college_classifier é importável sem PySpark instalado; estes
testes exercitam apenas as funções puras e o parser de argumentos.
"""

import os
import sys
import unittest

# Garante que o diretório raiz do repositório esteja no path, independentemente
# de onde o unittest discover seja executado.
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import college_classifier as cc


class ImportWithoutPySparkTests(unittest.TestCase):
    def test_module_imports_without_pyspark(self):
        # O módulo foi importado acima; PySpark não deve ter sido carregado.
        self.assertNotIn("pyspark", sys.modules)
        self.assertTrue(hasattr(cc, "run"))
        self.assertTrue(hasattr(cc, "main"))


class FeatureColumnsTests(unittest.TestCase):
    def test_excludes_school_and_private(self):
        features = cc.feature_columns()
        self.assertNotIn("School", features)
        self.assertNotIn("Private", features)

    def test_contains_all_numeric_features(self):
        self.assertEqual(
            sorted(cc.feature_columns()), sorted(cc.NUMERIC_FEATURE_COLUMNS)
        )

    def test_required_columns_include_label_and_features(self):
        self.assertEqual(
            cc.REQUIRED_COLUMNS, (cc.LABEL_COLUMN,) + cc.NUMERIC_FEATURE_COLUMNS
        )


class SchemaValidationTests(unittest.TestCase):
    def _full_schema(self):
        return list(cc.REQUIRED_COLUMNS) + ["School"]

    def test_valid_schema_has_no_missing_columns(self):
        self.assertEqual(
            cc.find_missing_required_columns(self._full_schema()), []
        )

    def test_validate_columns_accepts_valid_schema(self):
        # Não deve levantar exceção.
        cc.validate_columns(self._full_schema())

    def test_missing_label_is_reported(self):
        columns = [c for c in self._full_schema() if c != cc.LABEL_COLUMN]
        self.assertEqual(
            cc.find_missing_required_columns(columns), [cc.LABEL_COLUMN]
        )

    def test_missing_feature_is_reported(self):
        columns = [c for c in self._full_schema() if c != "Grad_Rate"]
        self.assertEqual(
            cc.find_missing_required_columns(columns), ["Grad_Rate"]
        )

    def test_empty_columns_reports_all_required(self):
        missing = cc.find_missing_required_columns([])
        self.assertEqual(missing, list(cc.REQUIRED_COLUMNS))

    def test_validate_columns_raises_value_error_with_missing_names(self):
        columns = [c for c in self._full_schema() if c not in ("Private", "Apps")]
        with self.assertRaises(ValueError) as ctx:
            cc.validate_columns(columns)
        message = str(ctx.exception)
        self.assertIn("Private", message)
        self.assertIn("Apps", message)

    def test_none_input_raises_type_error(self):
        with self.assertRaises(TypeError):
            cc.find_missing_required_columns(None)

    def test_string_input_raises_type_error(self):
        # Uma string única é iterável, mas não é uma coleção de colunas.
        with self.assertRaises(TypeError):
            cc.find_missing_required_columns("Private")

    def test_non_string_element_raises_type_error(self):
        with self.assertRaises(TypeError):
            cc.find_missing_required_columns(["Private", 42])


class ArgumentParserTests(unittest.TestCase):
    def test_default_csv_path(self):
        args = cc.parse_args([])
        self.assertEqual(args.csv, cc.DEFAULT_CSV)
        self.assertEqual(cc.DEFAULT_CSV, "College.csv")

    def test_custom_csv_path(self):
        args = cc.parse_args(["--csv", "/tmp/college_data.csv"])
        self.assertEqual(args.csv, "/tmp/college_data.csv")

    def test_parser_rejects_unknown_option(self):
        with self.assertRaises(SystemExit):
            cc.parse_args(["--nao-existe"])


if __name__ == "__main__":
    unittest.main()
