"""SafarGo AI independent data processing pipeline (standard-library Python)."""

from .deduplicator import deduplicate_records
from .normalizer import normalize_record
from .pipeline import PipelineReport, run_pipeline
from .privacy_filter import scan_and_filter_privacy
from .quality import score_record_quality
from .schema_validator import load_schema, validate_record
from .splitter import split_dataset

__all__ = [
    "PipelineReport",
    "deduplicate_records",
    "load_schema",
    "normalize_record",
    "run_pipeline",
    "scan_and_filter_privacy",
    "score_record_quality",
    "split_dataset",
    "validate_record",
]
