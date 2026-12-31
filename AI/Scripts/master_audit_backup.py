"""Create and SHA-256-verify a complete recoverable backup of AI Data before master audit."""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parent.parent
DATA_ROOT = AI_ROOT.parent / "AI Data"
BACKUP_DIR = DATA_ROOT / "Metadata" / "_master_audit_backup_20261230"
BACKUP_MANIFEST = BACKUP_DIR / "backup_sha256_manifest.json"

COPY_DIRS = (
    "Cleaned",
    "Verified",
    "Knowledge",
    "Training",
    "Validation",
    "Evaluation",
    "Quarantine",
    "Schemas",
    "Sources",
)
RAW_IMMUTABLE_DIR = "Raw"
META_INDIA_DIR = Path("Metadata") / "India"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def run_backup() -> int:
    started = time.monotonic()
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    if BACKUP_MANIFEST.is_file():
        print(f"Backup manifest already exists at {BACKUP_MANIFEST}; verifying integrity only.", flush=True)
        manifest = json.loads(BACKUP_MANIFEST.read_text(encoding="utf-8"))
        errors = 0
        for rel, meta in manifest["backed_up_files"].items():
            dst = BACKUP_DIR / rel
            if not dst.is_file() or sha256_file(dst) != meta["sha256"]:
                print(f"  BACKUP MISMATCH: {rel}", flush=True)
                errors += 1
        print(f"Verified {len(manifest['backed_up_files'])} backup files; errors={errors}")
        return 0 if errors == 0 else 1

    backed_up: dict[str, dict[str, object]] = {}
    total_bytes = 0

    def copy_tree_verified(src_root: Path, rel_base: Path) -> None:
        nonlocal total_bytes
        for src in sorted(src_root.rglob("*")):
            if not src.is_file():
                continue
            rel = rel_base / src.relative_to(src_root)
            dst = BACKUP_DIR / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            src_sha = sha256_file(src)
            dst_sha = sha256_file(dst)
            if src_sha != dst_sha:
                raise RuntimeError(f"Backup SHA-256 mismatch on {rel}: {src_sha} != {dst_sha}")
            sz = src.stat().st_size
            backed_up[str(rel).replace("\\", "/")] = {"size_bytes": sz, "sha256": dst_sha}
            total_bytes += sz

    for dname in COPY_DIRS:
        src_dir = DATA_ROOT / dname
        if src_dir.is_dir():
            print(f"[Backup] Copying & verifying {dname}/ ...", flush=True)
            copy_tree_verified(src_dir, Path(dname))

    meta_india = DATA_ROOT / META_INDIA_DIR
    if meta_india.is_dir():
        print("[Backup] Copying & verifying Metadata/India/ (manifests, reports, caches) ...", flush=True)
        copy_tree_verified(meta_india, META_INDIA_DIR)

    # Record immutable Raw/ checksums (Raw/ is never modified by the audit pipeline).
    raw_hashes: dict[str, dict[str, object]] = {}
    raw_bytes = 0
    raw_root = DATA_ROOT / RAW_IMMUTABLE_DIR
    print("[Backup] Recording immutable SHA-256 checksums for Raw/ ...", flush=True)
    for src in sorted(raw_root.rglob("*")):
        if not src.is_file():
            continue
        rel = Path(RAW_IMMUTABLE_DIR) / src.relative_to(raw_root)
        sz = src.stat().st_size
        raw_hashes[str(rel).replace("\\", "/")] = {"size_bytes": sz, "sha256": sha256_file(src)}
        raw_bytes += sz

    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "backup_dir": str(BACKUP_DIR),
        "duration_sec": round(time.monotonic() - started, 2),
        "backed_up_file_count": len(backed_up),
        "backed_up_bytes": total_bytes,
        "raw_immutable_file_count": len(raw_hashes),
        "raw_immutable_bytes": raw_bytes,
        "backed_up_files": backed_up,
        "raw_immutable_files": raw_hashes,
    }
    BACKUP_MANIFEST.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(
        f"[Backup] DONE in {manifest['duration_sec']}s: "
        f"{len(backed_up)} files ({total_bytes / 1048576:.1f} MB) copied & SHA-256 verified; "
        f"{len(raw_hashes)} Raw/ files ({raw_bytes / 1048576:.1f} MB) locked by SHA-256."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(run_backup())
