"""Command-line evaluator for annotated BPM and beat-time predictions."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from beatgrid.bpm_evaluation import evaluate_dataset


def _read_jsonl(path: Path) -> list[dict]:
    records = []
    with path.open("r", encoding="utf-8-sig") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise ValueError(f"{path}:{line_number}: {error}") from error
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate BPM and beat-time predictions against reviewed annotations.")
    parser.add_argument("--reference", required=True, type=Path, help="Reference annotation JSONL")
    parser.add_argument("--prediction", required=True, type=Path, help="Prediction JSONL, one .bga.json project, or a directory of projects")
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    parser.add_argument("--tolerance-ms", type=float, default=70.0, help="Beat match tolerance in milliseconds (default: 70)")
    args = parser.parse_args()
    if args.tolerance_ms <= 0:
        parser.error("--tolerance-ms must be positive")
    try:
        report = evaluate_dataset(
            _read_jsonl(args.reference),
            _read_predictions(args.prediction),
            beat_tolerance_sec=args.tolerance_ms / 1000.0,
        )
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    rendered = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
