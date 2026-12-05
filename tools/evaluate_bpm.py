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


def _read_predictions(path: Path) -> list[dict]:
    """Read prediction JSONL or saved .bga.json analysis projects."""
    if path.is_dir():
        project_paths = sorted(path.glob("*.bga.json"))
        if not project_paths:
            raise ValueError(f"No *.bga.json project files found in {path}")
        records = []
        for project_path in project_paths:
            payload = json.loads(project_path.read_text(encoding="utf-8"))
            if not isinstance(payload, dict) or not isinstance(payload.get("analysis"), dict):
                raise ValueError(f"Invalid analysis project: {project_path}")
            analysis = payload["analysis"]
            if (
                not isinstance(analysis.get("path"), str)
                or not analysis["path"].strip()
                or "bpm" not in analysis
                or not isinstance(analysis.get("beat_times"), list)
            ):
                raise ValueError(f"Analysis project is missing valid path/BPM/beat_times: {project_path}")
            record = {
                "id": Path(analysis.get("path", project_path.stem)).name,
                "bpm": analysis["bpm"],
                "beat_times_sec": analysis["beat_times"],
            }
            if analysis.get("raw_bpm") is not None:
                record["raw_bpm"] = analysis["raw_bpm"]
            records.append(record)
        return records
    if path.name.lower().endswith(".bga.json"):
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict) or not isinstance(payload.get("analysis"), dict):
            raise ValueError(f"Invalid analysis project: {path}")
        analysis = payload["analysis"]
        if (
            not isinstance(analysis.get("path"), str)
            or not analysis["path"].strip()
            or "bpm" not in analysis
            or not isinstance(analysis.get("beat_times"), list)
        ):
            raise ValueError(f"Analysis project is missing valid path/BPM/beat_times: {path}")
        record = {
            "id": Path(analysis.get("path", path.stem)).name,
            "bpm": analysis["bpm"],
            "beat_times_sec": analysis["beat_times"],
        }
        if analysis.get("raw_bpm") is not None:
            record["raw_bpm"] = analysis["raw_bpm"]
        return [record]
    return _read_jsonl(path)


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
