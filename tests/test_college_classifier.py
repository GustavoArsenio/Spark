"""Testes unitários da lógica e CLI do college_classifier (stdlib apenas, sem PySpark).

O módulo é importável sem PySpark instalado; estes testes exercitam funções
puras, argumentos e contratos de erro/sucesso da interface CLI.
"""

import io
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

# Garante que o diretório raiz do repositório esteja no path, independentemente
# de onde o unittest discover seja executado.
_SRC_ROOT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"
)
if _SRC_ROOT not in sys.path:
    sys.path.insert(0, _SRC_ROOT)

from spark_portfolio import college_classifier as cc


class ImportWithoutPySparkTests(unittest.TestCase):
    def test_module_imports_without_pyspark(self):
        # O módulo foi importado acima; PySpark não deve ter sido carregado.
        self.assertNotIn("pyspark", sys.modules)
        self.assertTrue(hasattr(cc, "run"))
        self.assertTrue(hasattr(cc, "main"))

    def test_root_module_preserves_imported_classifier_api(self):
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "import college_classifier as cc; "
                "from college_classifier import REQUIRED_COLUMNS; "
                "assert REQUIRED_COLUMNS == cc.REQUIRED_COLUMNS; "
                "assert callable(cc.run); assert callable(cc.main)",
            ],
            cwd=os.path.dirname(_SRC_ROOT),
            capture_output=True,
            text=True,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
        )
        self.assertEqual(result.returncode, 0, result.stderr)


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


class CliContractTests(unittest.TestCase):
    def test_module_entry_point_help_and_invalid_arguments(self):
        env = dict(os.environ, PYTHONPATH=_SRC_ROOT, PYTHONDONTWRITEBYTECODE="1")
        help_result = subprocess.run(
            [sys.executable, "-m", "spark_portfolio.college_classifier", "--help"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(help_result.returncode, 0)
        self.assertIn("--csv", help_result.stdout)
        invalid_result = subprocess.run(
            [sys.executable, "-m", "spark_portfolio.college_classifier", "--bad"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(invalid_result.returncode, 2)

    def test_root_launcher_help_from_another_working_directory(self):
        launcher = os.path.join(os.path.dirname(_SRC_ROOT), "college_classifier.py")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        result = subprocess.run(
            [sys.executable, launcher, "--help"], cwd=tempfile.gettempdir(),
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("--csv", result.stdout)

    def test_missing_csv_is_rejected_before_any_pyspark_import(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = os.path.join(directory, "missing.csv")
            imported_pyspark = []
            original_import = __import__

            def import_spy(name, globals=None, locals=None, fromlist=(), level=0):
                if name == "pyspark" or name.startswith("pyspark."):
                    imported_pyspark.append(name)
                return original_import(name, globals, locals, fromlist, level)

            with mock.patch("builtins.__import__", side_effect=import_spy):
                with self.assertRaises(FileNotFoundError):
                    cc.run(csv_path)

        self.assertEqual(imported_pyspark, [])

    def test_main_returns_one_and_reports_missing_csv_to_stderr(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = os.path.join(directory, "missing.csv")
            captured = io.StringIO()
            with mock.patch.object(sys, "stderr", captured):
                result = cc.main(["--csv", csv_path])

        self.assertEqual(result, 1)
        self.assertIn("erro:", captured.getvalue())
        self.assertIn(csv_path, captured.getvalue())

    def test_main_returns_one_and_reports_schema_validation_error(self):
        captured = io.StringIO()
        with mock.patch.object(
            cc, "run", side_effect=ValueError("schema inválido")
        ) as run:
            with mock.patch.object(sys, "stderr", captured):
                result = cc.main(["--csv", "synthetic.csv"])

        self.assertEqual(result, 1)
        self.assertIn("schema inválido", captured.getvalue())
        run.assert_called_once_with("synthetic.csv")

    def test_main_returns_zero_when_run_succeeds(self):
        with mock.patch.object(cc, "run", return_value={"DecisionTree": 0.9}) as run:
            result = cc.main(["--csv", "synthetic.csv"])

        self.assertEqual(result, 0)
        run.assert_called_once_with("synthetic.csv")


if __name__ == "__main__":
    unittest.main()
