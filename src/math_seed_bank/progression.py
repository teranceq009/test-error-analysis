"""Persistent, worksheet-driven Seed -> Variant -> mastery progression.

Manifests are plain JSON, ordered by exported question number. Each carries a
snapshot of earlier Seed states, so excluded/mastered Seeds survive subsequent
rounds without a database or a second mutable progress file.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import json
import os
from pathlib import Path
import tempfile
from uuid import uuid4
from zipfile import ZipFile

from .schema import require
from .variant_engine import generate_variant_for_seed

RESULTS = {"pending", "correct", "wrong"}


class WorksheetPlan(list):
    """A list of exportable models with a portable prior-state snapshot."""

    def __init__(self, items, seed_states=None, previous_worksheet_ids=()):
        super().__init__(items)
        self.seed_states = deepcopy(seed_states or {})
        self.previous_worksheet_ids = list(previous_worksheet_ids)

    @property
    def mastered_seed_ids(self):
        return {key for key, state in self.seed_states.items() if state["status"] == "mastered"}


def manifest_path(path):
    path = Path(path)
    return path.with_suffix(".manifest.json") if path.suffix.lower() == ".docx" else path


def save_manifest(manifest, path):
    """Replace only complete, valid JSON; works with closed handles on Windows."""
    validate_manifest(manifest)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                         dir=path.parent, suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(manifest, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        if temporary and temporary.exists():
            temporary.unlink()
    return path


def validate_manifest(manifest):
    require(isinstance(manifest, dict) and manifest.get("schema_version") == 1,
            "unsupported worksheet manifest")
    require(isinstance(manifest.get("worksheet_id"), str) and bool(manifest["worksheet_id"]),
            "worksheet_id required")
    require(isinstance(manifest.get("items"), list), "manifest items must be a list")
    seen = set()
    for number, item in enumerate(manifest["items"], 1):
        require(isinstance(item, dict), "invalid manifest item")
        require(type(item.get("export_question_number")) is int and item["export_question_number"] == number,
                "manifest question numbers must be consecutive in document order")
        require(item.get("item_type") in {"seed", "variant"}, "invalid manifest item_type")
        require(item.get("result") in RESULTS, "invalid worksheet result")
        for key in ("parent_seed_id", "source_paper_id", "source_paper_title"):
            require(isinstance(item.get(key), str) and bool(item[key]), f"manifest {key} required")
        require(type(item.get("unit_number")) is int and item["unit_number"] > 0, "invalid manifest unit")
        for key in ("variant_option_triggered", "triggered_by_previous_seed_pass"):
            require(type(item.get(key)) is bool, f"invalid manifest {key}")
        if item["item_type"] == "seed":
            identity = item.get("seed_id")
            require(identity == item["parent_seed_id"] and item.get("variant_number") is None,
                    "invalid manifest Seed lineage")
            require(not item["variant_option_triggered"] and not item["triggered_by_previous_seed_pass"],
                    "Seed cannot trigger a variant option")
        else:
            identity = item.get("variant_id")
            require(type(item.get("variant_number")) is int and item["variant_number"] > 0,
                    "invalid manifest variant number")
            require(identity == f"{item['parent_seed_id']}_v{item['variant_number']}",
                    "invalid manifest Variant lineage")
        require(isinstance(identity, str) and bool(identity) and identity not in seen,
                "missing or duplicate manifest identity")
        seen.add(identity)
    states = manifest.get("seed_states", {})
    require(isinstance(states, dict), "invalid manifest state snapshot")
    for key, state in states.items():
        require(isinstance(key, str) and bool(key) and isinstance(state, dict), "invalid Seed state")
        require(state.get("status") in {"seed", "variant", "mastered"}, "invalid mastery status")
        require(type(state.get("last_variant_number")) is int and state["last_variant_number"] >= 0,
                "invalid state variant number")
        require(state.get("last_item_type") in {"seed", "variant"} and state.get("last_result") in RESULTS,
                "invalid state result")
    return manifest


def load_manifest(source):
    if isinstance(source, dict):
        return validate_manifest(deepcopy(source))
    path = manifest_path(source)
    if not path.exists() and Path(source).suffix.lower() == ".docx":
        with ZipFile(source) as package:
            return validate_manifest(json.loads(package.read("customXml/math-seed-bank-manifest.json")))
    return validate_manifest(json.loads(path.read_text(encoding="utf-8-sig")))


def create_manifest(items, *, seed_states=None, previous_worksheet_ids=None):
    if seed_states is None:
        seed_states = getattr(items, "seed_states", {})
    if previous_worksheet_ids is None:
        previous_worksheet_ids = getattr(items, "previous_worksheet_ids", ())
    records = []
    for number, item in enumerate(items, 1):
        record = {key: getattr(item, key) for key in
                  ("item_type", "parent_seed_id", "unit_number", "source_paper_id", "source_paper_title",
                   "variant_option_triggered", "triggered_by_previous_seed_pass")}
        record.update(export_question_number=number, result="pending",
                      variant_number=getattr(item, "variant_number", None))
        record["seed_id" if item.item_type == "seed" else "variant_id"] = (
            item.seed_id if item.item_type == "seed" else item.variant_id)
        records.append(record)
    manifest = {"schema_version": 1, "worksheet_id": uuid4().hex,
                "previous_worksheet_ids": list(previous_worksheet_ids),
                "seed_states": deepcopy(seed_states or {}), "items": records}
    states = {}
    _replay(manifest, states)
    manifest["seed_states"] = states
    return validate_manifest(manifest)


def grade_worksheet(manifest, results, output_path=None):
    """Record a partial/full grade mapping by question number or exact item ID.

    Unspecified items remain unchanged (initially pending). A path is updated
    atomically unless output_path requests a separate graded copy. Dict inputs
    return a new dict, and are saved only when output_path is specified.
    """
    graded = load_manifest(manifest)
    require(isinstance(results, dict), "grades must be an object mapping question number or item ID to result")
    lookup = {}
    for item in graded["items"]:
        identity = item.get("seed_id", item.get("variant_id"))
        lookup[str(item["export_question_number"])] = item
        lookup[identity] = item
    updates = {}
    for key, result in results.items():
        require(str(key) in lookup, f"unknown worksheet item: {key}")
        require(isinstance(result, str) and result in {"correct", "wrong"}, "grade must be correct or wrong")
        item = lookup[str(key)]
        number = item["export_question_number"]
        require(number not in updates or updates[number] == result, "conflicting grades for the same item")
        updates[number] = result
    for number, result in updates.items():
        graded["items"][number-1]["result"] = result
    states = {}
    _replay(graded, states)
    graded["seed_states"] = states
    destination = output_path if output_path is not None else (
        manifest_path(manifest) if not isinstance(manifest, dict) else None)
    if destination is not None:
        save_manifest(graded, destination)
    return graded


def _replay(manifest, states):
    # Incoming manifests are chronological; snapshots also preserve items absent
    # from a filtered sheet. Explicit current item results override prior states.
    states.update(deepcopy(manifest.get("seed_states", {})))
    for item in manifest["items"]:
        seed_id = item["parent_seed_id"]
        old = states.get(seed_id, {})
        result = item["result"]
        number = item.get("variant_number") or 0
        status = ("mastered" if result == "correct" or result == "pending" and old.get("status") == "mastered"
                  else "variant") if item["item_type"] == "variant" else (
                      "variant" if result == "correct" else "seed")
        states[seed_id] = {"status": status, "last_item_type": item["item_type"], "last_result": result,
                           "last_variant_number": max(number, old.get("last_variant_number", 0))}


def plan_next_worksheet(registry, previous_manifests=(), *, include_mastered=False,
                        seed_ids=None, unit_number=None, paper_id=None, error_mark_type=None):
    """Replay oldest -> newest sheets; return one exercise per selected Seed.

    A pending Variant is retained with the same number. A wrong Variant advances
    the number, and a correct Variant graduates the Seed. A correct Seed enables
    Variant #1, while wrong/pending/unseen Seeds stay original Seeds.
    """
    if previous_manifests is None:
        previous_manifests = ()
    elif isinstance(previous_manifests, (str, Path, dict)):
        previous_manifests = [previous_manifests]
    states, previous_ids = {}, []
    for source in previous_manifests:
        manifest = load_manifest(source)
        if manifest["worksheet_id"] in previous_ids:
            continue
        for record in manifest["items"]:
            require(record["parent_seed_id"] in registry.seeds, "manifest references unknown Seed")
            seed = registry.seeds[record["parent_seed_id"]]
            for key in ("unit_number", "source_paper_id", "source_paper_title"):
                require(record[key] == getattr(seed, key), f"manifest provenance mismatch: {key}")
        require(set(manifest.get("seed_states", {})) <= set(registry.seeds), "unknown Seed in state snapshot")
        _replay(manifest, states)
        previous_ids.append(manifest["worksheet_id"])
    selected = registry.query(unit_number=unit_number, paper_id=paper_id, error_mark_type=error_mark_type)
    if seed_ids is not None:
        seed_ids = set(seed_ids)
        require(seed_ids <= set(registry.seeds), "unknown selected Seed")
        selected = [seed for seed in selected if seed.seed_id in seed_ids]
    items = []
    for seed in selected:
        state = states.get(seed.seed_id)
        if state is None or state["status"] == "seed":
            items.append(replace(seed))
        elif state["status"] != "mastered" or include_mastered:
            seed_pass = state["last_item_type"] == "seed" and state["last_result"] == "correct"
            number = state["last_variant_number"]
            if seed_pass:
                number = max(1, number+1)
            elif state["last_result"] != "pending":
                number += 1
            item = generate_variant_for_seed(seed, max(1, number))
            item.variant_option_triggered = True
            item.triggered_by_previous_seed_pass = seed_pass
            items.append(registry.validate_variant(item))
    return WorksheetPlan(items, states, previous_ids)


SECTION_BUCKETS = (
    ("arithmetic", "直接写出得数"),
    ("vertical_arithmetic", "竖式计算"),
    ("calculation", "递等式计算（能巧算的要巧算）"),
    ("fill_and_convert", "填空与单位换算"),
    ("choice_and_judge", "选择与判断"),
    ("word_problem", "解决问题"),
    ("geometry_and_thinking", "图形与思维广场"),
)

FORMAT_TO_BUCKET = {
    "arithmetic": "arithmetic",
    "vertical_arithmetic": "vertical_arithmetic",
    "calculation": "calculation",
    "fill_blanks": "fill_and_convert",
    "unit_conversion": "fill_and_convert",
    "combined_expression": "fill_and_convert",
    "table_fill": "fill_and_convert",
    "ordering": "fill_and_convert",
    "choice": "choice_and_judge",
    "multiple_choice": "choice_and_judge",
    "true_false": "choice_and_judge",
    "unit_selection": "choice_and_judge",
    "word_problem": "word_problem",
    "geometry": "geometry_and_thinking",
    "geometry_cut": "geometry_and_thinking",
    "thinking": "geometry_and_thinking",
}


def apportion_counts(counts: dict[str, int], target: int) -> dict[str, int]:
    """Allocate target slots proportionally using Hamilton largest-remainder."""
    require(target >= 0, "target count must be nonnegative")
    total = sum(counts.values())
    if not target or not total:
        return {}
    exact = {key: count * target / total for key, count in counts.items()}
    floor = {key: int(exact[key]) for key in counts}
    remainder = target - sum(floor.values())
    ranked = sorted(counts, key=lambda key: (exact[key] - floor[key], counts[key], key), reverse=True)
    for key in ranked[:remainder]:
        floor[key] += 1
    return {key: value for key, value in floor.items() if value > 0}


def select_average_round_items(
    registry,
    previous_manifests=(),
    *,
    include_mastered: bool = False,
    target_count: int | None = None,
    unit_number: int | None = None,
    paper_id: str | None = None,
    error_mark_type: str | None = None,
) -> WorksheetPlan:
    """Select an average-length, proportionally typed worksheet with broad unit coverage."""
    papers = list(registry.papers.values())
    if target_count is None:
        avg = sum(paper.counts["question_count"] for paper in papers) / len(papers)
        target_count = max(1, round(avg))

    base_plan = plan_next_worksheet(
        registry,
        previous_manifests,
        include_mastered=include_mastered,
        unit_number=unit_number,
        paper_id=paper_id,
        error_mark_type=error_mark_type,
    )
    if len(base_plan) <= target_count:
        return base_plan

    pool_by_bucket: dict[str, list] = {bucket: [] for bucket, _ in SECTION_BUCKETS}
    for item in base_plan:
        bucket = FORMAT_TO_BUCKET[item.question_format_type]
        pool_by_bucket[bucket].append(item)

    bucket_counts = {bucket: len(items) for bucket, items in pool_by_bucket.items() if items}
    quotas = apportion_counts(bucket_counts, target_count)

    # Pick round-robin across units so the round stays balanced across the corpus.
    chosen = []
    unit_usage: dict[int, int] = {}
    paper_usage: dict[str, int] = {}
    for bucket, _ in SECTION_BUCKETS:
        need = quotas.get(bucket, 0)
        candidates = list(pool_by_bucket[bucket])
        for _ in range(need):
            candidates.sort(
                key=lambda item: (
                    unit_usage.get(item.unit_number, 0),
                    paper_usage.get(item.source_paper_id, 0),
                    item.unit_number,
                    item.source_paper_id,
                    item.section_id,
                    item.question_number,
                )
            )
            picked = candidates.pop(0)
            chosen.append(picked)
            unit_usage[picked.unit_number] = unit_usage.get(picked.unit_number, 0) + 1
            paper_usage[picked.source_paper_id] = paper_usage.get(picked.source_paper_id, 0) + 1
    return WorksheetPlan(chosen, base_plan.seed_states, base_plan.previous_worksheet_ids)
