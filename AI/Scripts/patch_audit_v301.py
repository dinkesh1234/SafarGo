"""Surgical v3.0.0 patcher for the two defects caught by double independent audit Pass 1.

Fixes without re-running the 17-minute nationwide dedup:
  1. Cross-state border merge district assignments (`wd_Q31582459` Tayankallu Betta -> Karnataka/Kodagu;
     `osm_n7881946197` Baradhaja Pahar -> Chhattisgarh/Mahasamund), preserving `shared_states` and
     removing stale `Kerala/by_district/kodagu.jsonl` and `Odisha/by_district/mahasamund.jsonl`.
  2. Removes native Indic/CJK scripts falsely placed into `localized_names["en"]` (and non-Latin
     `name_en` fallback copies), re-routing them to their real BCP-47 language key via
     `build_localized_names()` while preserving `name` and existing OSM-cache `name:<lang>` provenance.

Atomically updates affected state JSONLs, CSVs, by_district, verified, knowledge, splits,
permissive exports, audit_report.json, dataset_manifest.json, and master_manifest.json.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

AI_ROOT = Path(__file__).resolve().parent.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from Config.paths import AIDataPaths
from Processing.multilingual_schema import (
    _CJK_RE,
    build_localized_names,
    compute_field_verification_and_uncertainty,
    compute_legal_eligibility,
    detect_script_lang,
)
from Processing.regional_pipeline import score_regional_quality
from Processing.storage import (
    CanonicalRegionPaths,
    atomic_write_jsonl,
    atomic_write_text,
    sha256_file,
    update_dataset_manifest,
)
from Scripts.run_master_audit import build_knowledge_record, write_csv_v3

DATA_ROOT = AI_ROOT.parent / "AI Data"
META_INDIA = DATA_ROOT / "Metadata" / "India"
AUDIT_DIR = DATA_ROOT / "Metadata" / "_master_audit"

_NON_LATIN_EN_RE = re.compile(r"[\u0900-\u0DFF\u0F00-\u0FFF\uABC0-\uABFF\u4E00-\u9FFF]")

# Cross-state records whose polygon-verified district came from the partner state during merge.
_MOVE_HOME_STATE: dict[str, tuple[str, str, str]] = {
    "wd_Q31582459": ("Karnataka", "Kodagu", "Mysuru Division"),
    "osm_n7881946197": ("Chhattisgarh", "Mahasamund", "Raipur Division"),
}


def _extract_osm_cache_hints(rec: dict[str, Any]) -> dict[str, str]:
    hints: dict[str, str] = {}
    loc = rec.get("localized_names") or {}
    prov = rec.get("localized_names_provenance") or {}
    for lang, meta in prov.items():
        if lang != "en" and isinstance(meta, dict) and meta.get("method") == "raw_osm_cache_name_tag":
            val = loc.get(lang)
            if isinstance(val, str) and val.strip():
                hints[lang] = val
    return hints


def _patch_record(r: dict[str, Any], now_iso: str) -> tuple[bool, bool, bool]:
    """Return `(en_fixed, name_en_cleared, moved_state)`."""
    en_fixed = name_en_cleared = moved = False
    rid = str(r.get("id") or "")
    st = str(r.get("state") or "")

    if rid in _MOVE_HOME_STATE:
        tgt_st, tgt_dist, tgt_div = _MOVE_HOME_STATE[rid]
        if st != tgt_st or r.get("district") != tgt_dist:
            shared = sorted(set((r.get("shared_states") or []) + [st, tgt_st]))
            r["state"] = tgt_st
            r["district"] = tgt_dist
            r["division"] = tgt_div
            r["shared_states"] = shared
            r["verification_evidence"] = list(r.get("verification_evidence") or []) + [{
                "type": "master_audit_fix",
                "reason": "cross_state_merge_home_state_alignment",
                "details": f"Aligned canonical home state to {tgt_st} ({tgt_dist} district) matching polygon-verified district; preserved shared_states={shared}.",
                "checked_at": now_iso,
            }]
            moved = True

    loc = r.get("localized_names") or {}
    en_loc = loc.get("en")
    raw_name_en = r.get("name_en")
    needs_lang_fix = (
        (isinstance(en_loc, str) and bool(_NON_LATIN_EN_RE.search(en_loc)))
        or (isinstance(raw_name_en, str) and bool(_NON_LATIN_EN_RE.search(raw_name_en)))
    )
    if needs_lang_fix:
        # Preserve any authentic native OSM-cache hints before rebuilding localized_names.
        osm_hints = _extract_osm_cache_hints(r)
        if isinstance(raw_name_en, str) and _NON_LATIN_EN_RE.search(raw_name_en):
            # Ensure native label stays preserved in alternative_names if not already present.
            inferred = detect_script_lang(raw_name_en, str(r.get("state") or ""))
            if inferred and inferred not in osm_hints and not _CJK_RE.search(raw_name_en):
                pass
            alts = list(r.get("alternative_names") or [])
            if raw_name_en.strip() and raw_name_en.strip() not in alts:
                alts.append(raw_name_en.strip())
            r["alternative_names"] = alts
            r["name_en"] = None
            name_en_cleared = True
        new_loc, new_prov = build_localized_names(r, osm_hints or None)
        if new_loc != loc:
            r["localized_names"] = new_loc
            r["localized_names_provenance"] = new_prov
            en_fixed = True
        r["data_quality_score"] = score_regional_quality(r)
        fv, uflags, conf = compute_field_verification_and_uncertainty(r)
        r["field_verification"] = fv
        # Preserve audit-specific flags attached during Pass 3
        old_extra = [
            fl for fl in (r.get("uncertainty_flags") or [])
            if fl in (
                "shared_or_mislabeled_wikidata_qid",
                "possible_interstate_admin_mismatch_uttarakhand",
                "possible_interstate_admin_mismatch_uttar_pradesh",
                "possible_interstate_border_delhi_up",
                "historical_or_eroded_coastal_feature",
                "restricted_defense_facility_not_public_tourism",
            )
        ]
        r["uncertainty_flags"] = sorted(set(uflags) | set(old_extra))
        r["verification_confidence"] = conf
        r["legal_eligibility"] = compute_legal_eligibility(r)
    return en_fixed, name_en_cleared, moved


def main() -> int:
    t0 = time.monotonic()
    now_iso = datetime.now(timezone.utc).isoformat()
    paths = AIDataPaths.from_root()
    states = sorted(p.name for p in META_INDIA.iterdir() if p.is_dir())

    # First pass: read split membership so existing leakage-free split assignments stay 100% preserved!
    cid_to_split: dict[str, str] = {}
    for sp, folder, fname in (
        ("train", "Training", "train.jsonl"),
        ("validation", "Validation", "validation.jsonl"),
        ("evaluation", "Evaluation", "evaluation.jsonl"),
    ):
        for st in states:
            fp = DATA_ROOT / folder / "India" / st / fname
            if fp.is_file():
                with fp.open("r", encoding="utf-8") as fh:
                    for line in fh:
                        if line.strip():
                            cid_to_split[str(json.loads(line)["canonical_id"])] = sp

    # Scan & patch all 28 states, capturing any moved cross-state records
    moved_incoming: dict[str, list[dict[str, Any]]] = defaultdict(list)
    total_en_fixed = total_name_en_cleared = total_moved = 0
    per_state_rows: dict[str, list[dict[str, Any]]] = {}
    dirty_states: set[str] = set()

    for st in states:
        rp = CanonicalRegionPaths.for_region(paths, "India", st)
        rows: list[dict[str, Any]] = []
        st_dirty = False
        st_en_fix = st_clr = st_mov = 0
        with rp.master_jsonl.open("r", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                r = json.loads(line)
                ef, nc, mv = _patch_record(r, now_iso)
                if ef:
                    st_en_fix += 1; total_en_fixed += 1; st_dirty = True
                if nc:
                    st_clr += 1; total_name_en_cleared += 1; st_dirty = True
                if mv:
                    st_mov += 1; total_moved += 1; st_dirty = True
                    moved_incoming[r["state"]].append(r)
                    dirty_states.add(r["state"])
                    continue
                rows.append(r)
        if st_dirty:
            dirty_states.add(st)
        per_state_rows[st] = rows
        if st_dirty:
            print(f"  [Scan] {st:18s} | en_fixed={st_en_fix:5d} | name_en_cleared={st_clr:5d} | moved_out={st_mov}", flush=True)

    for tgt_st, inc in moved_incoming.items():
        per_state_rows[tgt_st].extend(inc)
        per_state_rows[tgt_st].sort(key=lambda x: x["canonical_id"])
        print(f"  [MoveIn] {tgt_st:18s} | +{len(inc)} ({[x['id'] for x in inc]})", flush=True)

    # Rewrite ONLY dirty states atomically + update manifests
    master_man = json.loads((AUDIT_DIR / "master_manifest.json").read_text(encoding="utf-8"))
    for st in sorted(dirty_states):
        rp = CanonicalRegionPaths.for_region(paths, "India", st)
        rows = per_state_rows[st]
        cfg = json.loads((AI_ROOT / "Config" / "regions" / f"{st.lower().replace(' ', '_')}.json").read_text(encoding="utf-8"))
        official_dists = [d["name"] for d in cfg["districts"]]

        atomic_write_jsonl(rp.master_jsonl, rows)
        write_csv_v3(rp.master_csv, rows)
        atomic_write_jsonl(rp.verified_jsonl, [r for r in rows if r["verification_status"] in ("CROSS_SOURCE_VERIFIED", "MANUALLY_VERIFIED")])

        k_tmp = rp.knowledge_jsonl.with_name(f".{rp.knowledge_jsonl.name}.tmp")
        tr_tmp = rp.train_jsonl.with_name(f".{rp.train_jsonl.name}.tmp")
        va_tmp = rp.validation_jsonl.with_name(f".{rp.validation_jsonl.name}.tmp")
        ev_tmp = rp.evaluation_jsonl.with_name(f".{rp.evaluation_jsonl.name}.tmp")
        st_sp_cnt: Counter[str] = Counter()
        with (
            k_tmp.open("w", encoding="utf-8") as fk,
            tr_tmp.open("w", encoding="utf-8") as ft,
            va_tmp.open("w", encoding="utf-8") as fv,
            ev_tmp.open("w", encoding="utf-8") as fe,
        ):
            fh_map = {"train": ft, "validation": fv, "evaluation": fe}
            for r in rows:
                sp = cid_to_split[str(r["canonical_id"])]
                fk.write(json.dumps(build_knowledge_record(r), ensure_ascii=False) + "\n")
                fh_map[sp].write(json.dumps(r, ensure_ascii=False) + "\n")
                st_sp_cnt[sp] += 1
        os.replace(k_tmp, rp.knowledge_jsonl)
        os.replace(tr_tmp, rp.train_jsonl)
        os.replace(va_tmp, rp.validation_jsonl)
        os.replace(ev_tmp, rp.evaluation_jsonl)

        # Clean & rebuild by_district atomically (removes kodagu.jsonl from Kerala & mahasamund.jsonl from Odisha!)
        if rp.by_district_dir.is_dir():
            for old_f in rp.by_district_dir.glob("*.jsonl"):
                old_f.unlink()
        dist_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in rows:
            d = r.get("district") or "UNMAPPED"
            dslug = re.sub(r"[^a-z0-9]+", "_", d.lower()).strip("_") or "unmapped"
            dist_groups[dslug].append(r)
        for dslug, drows in dist_groups.items():
            atomic_write_jsonl(rp.by_district_dir / f"{dslug}.jsonl", drows)

        # Update audit_report.json & dataset_manifest.json SHA-256 checksums
        audit = json.loads(rp.audit_report_json.read_text(encoding="utf-8"))
        st_cats = Counter(r["category"] for r in rows)
        st_lics = Counter(r["data_license"] for r in rows)
        st_status = Counter(r["verification_status"] for r in rows)
        st_dists = Counter((r.get("district") or "UNMAPPED") for r in rows)
        missing_dists = [d for d in official_dists if st_dists.get(d, 0) == 0]
        csv_n = st_status.get("CROSS_SOURCE_VERIFIED", 0) + st_status.get("MANUALLY_VERIFIED", 0)
        audit["generated_at"] = now_iso
        audit["totals"]["unique_travel_entities"] = len(rows)
        audit["totals"]["geographically_validated"] = st_status.get("GEOGRAPHICALLY_VALIDATED", 0)
        audit["totals"]["cross_source_verified"] = st_status.get("CROSS_SOURCE_VERIFIED", 0)
        audit["totals"]["manually_verified"] = st_status.get("MANUALLY_VERIFIED", 0)
        audit["totals"]["schema_validated_only"] = st_status.get("SCHEMA_VALIDATED", 0)
        audit["totals"]["verification_pct"] = round(100.0 * csv_n / max(1, len(rows)), 2)
        audit["totals"]["ml_training_eligible"] = sum(1 for r in rows if r["legal_eligibility"]["ml_training_eligible"])
        audit["totals"]["rag_eligible"] = sum(1 for r in rows if r["legal_eligibility"]["rag_eligible"])
        audit["district_coverage"]["covered_count"] = len(official_dists) - len(missing_dists)
        audit["district_coverage"]["missing_districts"] = missing_dists
        audit["district_coverage"]["unmapped_count"] = st_dists.get("UNMAPPED", 0)
        audit["district_coverage"]["by_district"] = dict(sorted(st_dists.items()))
        audit["by_category"] = dict(st_cats.most_common())
        audit["license_distribution"] = dict(st_lics.most_common())
        audit["splits"] = {"train": st_sp_cnt["train"], "validation": st_sp_cnt["validation"], "evaluation": st_sp_cnt["evaluation"]}
        atomic_write_text(rp.audit_report_json, json.dumps(audit, indent=2, ensure_ascii=False))

        raw_files = sorted(rp.raw_dir.glob("*_raw.jsonl"))
        tracked = [
            *raw_files,
            rp.master_jsonl, rp.master_csv, rp.verified_jsonl, rp.knowledge_jsonl,
            rp.train_jsonl, rp.validation_jsonl, rp.evaluation_jsonl, rp.quarantined_jsonl,
            rp.audit_report_json,
        ]
        update_dataset_manifest(rp, "3.0.0", tracked, audit["totals"])
        master_man["states"][st] = {"version": "3.0.0", "entities": len(rows), "manifest_sha256": sha256_file(rp.manifest_json)}
        print(f"  [Wrote] {st:18s} | n={len(rows):6d} | unm={st_dists.get('UNMAPPED', 0):2d}", flush=True)

    # Stream updated permissive_non_odbl.jsonl and _ml_permissive splits in one pass
    perm_final = paths.verified / "India" / "_exports" / "permissive_non_odbl.jsonl"
    perm_tmp = perm_final.with_name(f".{perm_final.name}.tmp")
    ml_tmps: dict[str, tuple[Path, Path]] = {}
    for sp_name, folder in (("train", "Training"), ("validation", "Validation"), ("evaluation", "Evaluation")):
        fp = paths.root / folder / "India" / "_ml_permissive" / f"{sp_name}.jsonl"
        ml_tmps[sp_name] = (fp.with_name(f".{fp.name}.tmp"), fp)

    perm_n = 0
    with (
        perm_tmp.open("w", encoding="utf-8") as f_perm,
        ml_tmps["train"][0].open("w", encoding="utf-8") as f_tr,
        ml_tmps["validation"][0].open("w", encoding="utf-8") as f_va,
        ml_tmps["evaluation"][0].open("w", encoding="utf-8") as f_ev,
    ):
        fhs = {"train": f_tr, "validation": f_va, "evaluation": f_ev}
        for st in states:
            for r in per_state_rows[st]:
                if r["legal_eligibility"]["ml_training_eligible"]:
                    line = json.dumps(r, ensure_ascii=False) + "\n"
                    f_perm.write(line)
                    fhs[cid_to_split[str(r["canonical_id"])]].write(line)
                    perm_n += 1
    os.replace(perm_tmp, perm_final)
    for tmp_p, fin_p in ml_tmps.values():
        os.replace(tmp_p, fin_p)

    master_man["generated_at"] = now_iso
    master_man["final_canonical_total"] = sum(len(v) for v in per_state_rows.values())
    master_man["permissive_ml_eligible_total"] = perm_n
    master_man["corrections"]["non_latin_localized_en_fixed"] = total_en_fixed
    master_man["corrections"]["non_latin_name_en_cleared"] = total_name_en_cleared
    master_man["corrections"]["cross_state_home_state_aligned"] = total_moved
    master_man["exports"]["permissive_non_odbl_sha256"] = sha256_file(perm_final)
    atomic_write_text(AUDIT_DIR / "master_manifest.json", json.dumps(master_man, indent=2, ensure_ascii=False))
    print(
        f"\n[PatchV301] DONE in {time.monotonic()-t0:.1f}s | dirty_states={len(dirty_states)} | "
        f"en_fixed={total_en_fixed:,} | name_en_cleared={total_name_en_cleared:,} | moved={total_moved} | permissive_ml={perm_n:,}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
