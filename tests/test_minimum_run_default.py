"""Regression checks for the default minimum vocal-run duration."""

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class MinimumRunDefaultTests(unittest.TestCase):
    def test_analysis_model_and_engine_default_to_two_beats(self):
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
        self.assertEqual(ast.literal_eval(field.value), 2)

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
            ast.literal_eval(analyze_function.args.defaults[default_index]), 2
        )

    def test_gui_initial_value_is_two_beats(self):
        source = (ROOT / "beatgrid" / "gui.py").read_text(encoding="utf-8")
        self.assertIn("self.min_run.setValue(2)", source)

    def test_display_group_default_is_four_beats_and_min_run_is_separate(self):
        source = (ROOT / "beatgrid" / "gui.py").read_text(encoding="utf-8")
        self.assertIn('self.group_beats.addItem("4박", 4)', source)
        self.assertIn("self.group_beats.findData(4)", source)
        self.assertIn('("한 줄 표시 칸 수", self.beats, "묶음당 원본 박 수", self.group_beats)', source)
        self.assertIn('("보컬 민감도", self.sensitivity, None, None)', source)
        self.assertNotIn('"최소 유지 박 수", self.min_run', source)
        self.assertIn('self.settings["group_beats"]', source)

    def test_group_size_reaches_preview_lyrics_and_final_burn_in(self):
        preview = (ROOT / "beatgrid" / "preview.py").read_text(encoding="utf-8")
        lyrics = (ROOT / "beatgrid" / "lyrics.py").read_text(encoding="utf-8")
        burner = (ROOT / "beatgrid" / "subtitle_burner.py").read_text(encoding="utf-8")
        self.assertIn('output_settings.get("group_beats", 4)', preview)
        self.assertIn("group_beats,", lyrics)
        self.assertIn('output_settings.get("group_beats", 4)', burner)


if __name__ == "__main__":
    unittest.main()
