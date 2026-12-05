"""Regression checks for the default minimum vocal-run duration."""

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class MinimumRunDefaultTests(unittest.TestCase):
    def test_analysis_model_and_engine_default_to_four_beats(self):
        source = (ROOT / "beatgrid" / "analyzer.py").read_text(encoding="utf-8")
        tree = ast.parse(source)

        analysis_class = next(
            node for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name == "Analysis"
        )
        field = next(
            node for node in analysis_class.body
            if isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "min_run"
        )
        self.assertEqual(ast.literal_eval(field.value), 4)

        analyze_function = next(
            node for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "analyze"
        )
        min_run_index = next(
            index for index, arg in enumerate(analyze_function.args.args)
            if arg.arg == "min_run"
        )
        default_index = min_run_index - (
            len(analyze_function.args.args) - len(analyze_function.args.defaults)
        )
        self.assertEqual(
            ast.literal_eval(analyze_function.args.defaults[default_index]), 4
        )

    def test_gui_initial_value_is_four_beats(self):
        source = (ROOT / "beatgrid" / "gui.py").read_text(encoding="utf-8")
        self.assertIn("self.min_run.setValue(4)", source)


if __name__ == "__main__":
    unittest.main()
