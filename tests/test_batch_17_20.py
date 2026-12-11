"""Correction-mark compatibility and reviewed 17–20 corpus regressions.

The original pipeline's initial nine-paper aggregate fixtures are intentionally
left for the final 21–24 batch; these checks cover schema and corpus joins now.
"""
from copy import deepcopy
import json
from pathlib import Path
import runpy

from PIL import Image
import pytest

from math_seed_bank.registry import Registry
from math_seed_bank.schema import (
    ERROR_MARKS, MARKS, PRIMARY_ERROR_MARKS, Paper, Seed, ValidationError,
)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
COUNTS = {
    # questions, correct, wrong, triangle-only, slots, raw correct, raw wrong
    17: (8, 3, 5, 0, 10, 8, 5),
    18: (12, 9, 3, 0, 22, 24, 6),
    19: (25, 21, 4, 0, 28, 28, 6),
    20: (26, 20, 6, 0, 26, 23, 6),
}
LOCATIONS = {
    17: {"s1_q2", "s2_q1(2)", "s2_q2", "s2_q3(1)", "s2_q3(2)"},
    18: {"s1_q2", "s3_q1", "s3_q2"},
    19: {"s2_q1", "s3_q3", "s3_q5", "s5_q1"},
    20: {"s1_q3(3)", "s2_q2", "s3_q3", "s3_q5", "s4_q1", "s4_q2"},
}


@pytest.fixture(scope="module")
def registry():
    return Registry.load(DATA)


@pytest.mark.parametrize("number", range(1, 17))
def test_legacy_jsons_load_with_only_new_mark_defaulted(number):
    paper_data = json.loads((DATA / "papers" / f"paper_{number:02d}.json").read_text(encoding="utf-8"))
    seed_data = json.loads((DATA / "seeds" / f"paper_{number:02d}_seeds.json").read_text(encoding="utf-8"))
    untouched = deepcopy((paper_data, seed_data))
    paper = Paper.from_dict(paper_data)
    seeds = [Seed.from_dict(s) for s in seed_data]
    for raw, section in zip(paper_data["sections"], paper.sections):
        assert "red_circle_correction" not in raw["raw_mark_counts"]
        assert section.raw_mark_counts == {**raw["raw_mark_counts"], "red_circle_correction": 0}
        assert set(section.raw_mark_counts) == set(MARKS)
    for raw, seed in zip(seed_data, seeds):
        assert "red_circle_correction" not in raw["evidence"]["raw_error_marks"]
        assert seed.evidence["raw_error_marks"] == {
            **raw["evidence"]["raw_error_marks"], "red_circle_correction": 0}
        assert set(seed.evidence["raw_error_marks"]) == set(ERROR_MARKS)
    assert (paper_data, seed_data) == untouched
    Registry([paper], seeds)


def test_primary_group_includes_corrections_and_excludes_triangles(registry):
    assert set(PRIMARY_ERROR_MARKS) == {
        "red_cross", "red_you_like", "red_question", "red_circle_correction"}
    assert set(ERROR_MARKS) == {*PRIMARY_ERROR_MARKS, "red_triangle_warning"}
    paper = registry.papers["paper_17"]
    assert paper.counts["raw_wrong_mark_count"] == 5
    assert paper.counts["raw_mark_counts"]["red_circle_correction"] == 2
    data = paper.to_dict()
    marks = data["sections"][0]["raw_mark_counts"]
    marks["red_circle_correction"] = 0
    marks["red_triangle_warning"] = 1
    with pytest.raises(ValidationError, match="missing error marks"):
        Paper.from_dict(data)


@pytest.mark.parametrize("context", ["paper", "seed"])
@pytest.mark.parametrize("case", ["missing_legacy", "unknown", "negative", "boolean"])
def test_optional_new_key_keeps_mark_validation_closed(registry, context, case):
    data = (registry.papers["paper_17"].to_dict() if context == "paper"
            else registry.seeds["paper_17_s2_q1(2)"].to_dict())
    marks = (data["sections"][0]["raw_mark_counts"] if context == "paper"
             else data["evidence"]["raw_error_marks"])
    if case == "missing_legacy":
        del marks["red_cross"]
    elif case == "unknown":
        marks["red_circle_typo"] = 1
    elif case == "negative":
        marks["red_circle_correction"] = -1
    else:
        marks["red_circle_correction"] = True
    with pytest.raises(ValidationError):
        (Paper if context == "paper" else Seed).from_dict(data)


@pytest.mark.parametrize("number", COUNTS)
def test_reviewed_paper_counts_locations_and_source_boxes(registry, number):
    paper_id = f"paper_{number}"
    paper = registry.papers[paper_id]
    assert tuple(paper.counts[k] for k in (
        "question_count", "correct_count", "wrong_count", "triangle_warning_count",
        "answer_slot_count", "raw_correct_mark_count", "raw_wrong_mark_count")) == COUNTS[number]
    assert {s.seed_id.removeprefix(paper_id + "_") for s in registry.query(paper_id=paper_id)} == LOCATIONS[number]
    assert Paper.from_dict(paper.to_dict()) == paper
    for seed in registry.query(paper_id=paper_id):
        assert Seed.from_dict(seed.to_dict()) == seed
        assert seed.source_image == paper.source_image
        left, top, right, bottom = seed.evidence["bbox"]
        assert 0 <= left < right and 0 <= top < bottom
        if (ROOT / "upright_images").exists():
            with Image.open(ROOT / seed.source_image) as image:
                assert right <= image.width and bottom <= image.height


def test_contested_marks_and_corrections_remain_separate_from_verified_answers(registry):
    choice = registry.seeds["paper_17_s1_q2"]
    assert choice.error_mark_type == "red_circle_correction"
    assert "（1）" in choice.red_teacher_note
    assert choice.verified_correct_answer == "2个，选C（①、③）。"
    assert "铅笔C" in choice.pencil_student_answer["original_wrong_answer"]
    omission = registry.seeds["paper_18_s3_q1"]
    assert omission.error_mark_type == "red_circle_correction"
    assert omission.evidence["raw_error_marks"]["red_circle_correction"] == 2
    assert registry.seeds["paper_18_s3_q2"].evidence["raw_error_marks"]["red_cross"] == 2
    both = registry.seeds["paper_19_s3_q5"]
    assert both.error_mark_type == "red_cross"
    assert both.evidence["raw_error_marks"]["red_triangle_warning"] == 1
    assert registry.papers["paper_19"].counts["triangle_warning_count"] == 0
    assert registry.seeds["paper_19_s3_q3"].evidence["raw_error_marks"]["red_cross"] == 3
    vertical = registry.seeds["paper_20_s2_q2"]
    assert "横式写3900" in vertical.pencil_student_answer["original_wrong_answer"]
    assert vertical.error_mark_type == "red_cross"
    assert registry.seeds["paper_20_s3_q3"].verified_correct_answer == "284"
    assert registry.seeds["paper_20_s3_q5"].verified_correct_answer == "1500"
    assert registry.seeds["paper_20_s4_q1"].verified_correct_answer == "198"
    assert registry.seeds["paper_20_s4_q2"].verified_correct_answer == "819"


def test_reviewed_builder_reproduces_new_jsons_without_writing():
    build = runpy.run_path(str(ROOT / "scripts/build_batch_17_20.py"))["build"]
    papers, seeds = build()
    for number in COUNTS:
        assert papers[number] == json.loads((DATA / "papers" / f"paper_{number}.json").read_text(encoding="utf-8"))
        assert seeds[number] == json.loads((DATA / "seeds" / f"paper_{number}_seeds.json").read_text(encoding="utf-8"))


def test_report_counts_new_marks_and_mixed_triangle_without_double_count(registry, tmp_path):
    selected = [registry.papers[f"paper_{n}"] for n in COUNTS]
    seeds = [s for n in COUNTS for s in registry.query(paper_id=f"paper_{n}")]
    report = Registry(selected, seeds).write_report(tmp_path)
    assert report["totals"]["flagged_count"] == 18
    assert report["totals"]["wrong_count"] == 18
    assert report["totals"]["triangle_warning_count"] == 0
    assert report["totals"]["raw_mark_counts"]["red_triangle_warning"] == 1
    assert report["totals"]["raw_mark_counts"]["red_circle_correction"] == 4
    assert report["totals"]["raw_wrong_mark_count"] == 23
    assert report["seed_error_types"]["red_circle_correction"] == 3
    assert "圈改" in (tmp_path / "summary_report.md").read_text(encoding="utf-8")
