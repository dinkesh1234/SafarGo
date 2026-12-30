"""Privacy and secret filtering for SafarGo AI datasets."""

from __future__ import annotations

import re
from typing import Any

_FORBIDDEN_KEY_SUBSTRINGS = (
    "password",
    "secret",
    "api_key",
    "apikey",
    "token",
    "card_number",
    "cardnumber",
    "cvv",
    "ssn",
    "aadhaar",
    "passport",
    "phone",
    "email",
    "private_location",
    "booking_id",
    "payment",
)

_SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("email_pii", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("phone_pii", re.compile(r"(?:\+\d{1,3}[\s-]?)?\b\d{10}\b")),
    ("google_api_key", re.compile(r"AIza[0-9A-Za-z\-_]{35}")),
    ("openai_like_key", re.compile(r"\bsk-[0-9A-Za-z]{20,}\b")),
    ("aws_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private_key", re.compile(r"-----BEGIN (?:RSA |EC )?PRIVATE KEY-----")),
)


# Machine-generated open-data entity IDs/URLs (e.g. 10-digit OSM node IDs) must not
# trigger the 10-digit phone number heuristic; real text fields remain fully scanned.
_EXEMPT_ID_PREFIXES = (
    "$.id",
    "$.source_identifiers.osm_id",
    "$.source_identifiers.geonames_id",
    "$.source_identifiers.ourairports_id",
    "$.source_identifiers.wikidata_qid",
    "$.source_identifiers.overture_id",
    "$.source_urls[",
)


def _scan_value(value: Any, path: str, findings: list[str]) -> None:
    if isinstance(value, dict):
        for k, v in value.items():
            lower_k = str(k).lower()
            if any(sub in lower_k for sub in _FORBIDDEN_KEY_SUBSTRINGS):
                findings.append(f"forbidden_key:{path}.{k}")
            _scan_value(v, f"{path}.{k}", findings)
    elif isinstance(value, list):
        for idx, item in enumerate(value):
            _scan_value(item, f"{path}[{idx}]", findings)
    elif isinstance(value, str):
        is_machine_id = any(path == p or path.startswith(p) for p in _EXEMPT_ID_PREFIXES) or (
            path.startswith("$.verification_evidence[") and path.endswith((".ref_id", ".url"))
        )
        for label, pattern in _SECRET_PATTERNS:
            if label == "phone_pii" and is_machine_id:
                continue
            if pattern.search(value):
                findings.append(f"{label}:{path}")


def redact_pii_text(text: str) -> tuple[str, bool]:
    """Redact phone/email/secret PII substrings inside free-text metadata fields."""
    changed = False
    out = text
    for _, pattern in _SECRET_PATTERNS:
        replaced = pattern.sub("[REDACTED]", out)
        if replaced != out:
            changed = True
            out = replaced
    return out, changed


def scan_and_filter_privacy(record: dict[str, Any]) -> tuple[bool, list[str]]:
    """Return (is_clean, findings). Any finding flags the record for quarantine."""
    findings: list[str] = []
    _scan_value(record, "$", findings)
    return (len(findings) == 0, findings)
