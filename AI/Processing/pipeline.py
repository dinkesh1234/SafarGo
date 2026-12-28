"""End-to-end SafarGo dataset preparation pipeline (local, free, zero external deps)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from Config.paths import AIDataPaths

from .deduplicator import deduplicate_records
from .normalizer import normalize_record
from .privacy_filter import scan_and_filter_privacy
from .quality import score_record_quality
from .schema_validator import load_schema, validate_record
from .splitter import split_dataset


@dataclass(frozen=True)
class PipelineReport:
    run_at: str
    schema_version: str
    input_count: int
    cleaned_count: int
    duplicate_count: int
    quarantined_count: int
    train_count: int
    validation_count: int
    evaluation_count: int
    avg_quality_score: float


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line_no, raw in enumerate(fh, start=1):
            text = raw.strip()
            if not text:
                continue
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError as exc:
                records.append({"__parse_error__": f"line {line_no}: {exc.msg}", "__raw__": text})
                continue
            records.append(parsed)
    return records


def _write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def run_pipeline(
    input_jsonl: Path,
    data_paths: AIDataPaths | None = None,
    schema_name: str = "travel_destination.schema.json",
    write_outputs: bool = True,
) -> PipelineReport:
    """Validate, privacy-filter, normalize, deduplicate, score, quarantine, and split."""
    paths = data_paths or AIDataPaths.from_root()
    schema = load_schema(paths.schemas / schema_name)
    raw_records = _read_jsonl(input_jsonl)

    valid_normalized: list[dict[str, Any]] = []
    quarantined: list[dict[str, Any]] = []

    for rec in raw_records:
        if "__parse_error__" in rec:
            quarantined.append({"reason": "json_parse_error", "details": [rec["__parse_error__"]], "record": rec})
            continue

        is_clean, privacy_findings = scan_and_filter_privacy(rec)
        if not is_clean:
            quarantined.append({"reason": "privacy_violation", "details": privacy_findings, "record": rec})
            continue

        normalized = normalize_record(rec)
        errors = validate_record(normalized, schema)
        if errors:
            quarantined.append({"reason": "schema_validation_failed", "details": errors, "record": normalized})
            continue

        score, quality_status = score_record_quality(normalized)
        normalized["data_quality_score"] = score
        normalized["data_quality_status"] = quality_status
        valid_normalized.append(normalized)

    cleaned, duplicates = deduplicate_records(valid_normalized)
    for dup in duplicates:
        quarantined.append({"reason": "duplicate_record", "details": [f"id={dup.get('id')}"], "record": dup})

    splits = split_dataset(cleaned)
    avg_score = (
        round(sum(r.get("data_quality_score", 0) for r in cleaned) / len(cleaned), 2)
        if cleaned
        else 0.0
    )

    report = PipelineReport(
        run_at=datetime.now(timezone.utc).isoformat(),
        schema_version=str(schema.get("version", "unknown")),
        input_count=len(raw_records),
        cleaned_count=len(cleaned),
        duplicate_count=len(duplicates),
        quarantined_count=len(quarantined),
        train_count=len(splits["train"]),
        validation_count=len(splits["validation"]),
        evaluation_count=len(splits["evaluation"]),
        avg_quality_score=avg_score,
    )

    if write_outputs:
        paths.ensure_dirs()
        _write_jsonl(paths.cleaned / "destinations_cleaned.jsonl", cleaned)
        _write_jsonl(paths.training / "destinations_train.jsonl", splits["train"])
        _write_jsonl(paths.validation / "destinations_validation.jsonl", splits["validation"])
        _write_jsonl(paths.evaluation / "destinations_evaluation.jsonl", splits["evaluation"])
        _write_jsonl(paths.quarantine / "destinations_quarantine.jsonl", quarantined)
        meta_path = paths.metadata / "latest_pipeline_report.json"
        meta_path.write_text(json.dumps(asdict(report), indent=2), encoding="utf-8")

    return report
