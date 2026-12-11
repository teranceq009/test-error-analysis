"""Reviewed corpus regressions and end-to-end contracts; no OCR/network/Word needed."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from docx import Document
import numpy as np
from PIL import Image, ImageDraw
import pytest

from math_seed_bank.cli import main
from math_seed_bank.image_prep import (
    component_boxes, normalize_upright, overlay_red_ink, prepare_images, red_ink_mask,
)
from math_seed_bank.registry import Registry
from math_seed_bank.schema import ERROR_MARKS, MARKS, Paper, Seed, Variant, ValidationError
from math_seed_bank.variant_engine import (
    arithmetic_variant, make_variant_from_seed, packaging_variant, unit_conversion_variant,
)
from math_seed_bank.word_exporter import _diagram, export_docx, provenance_tag

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
# unit, questions, correct, wrong, triangles, answer slots, raw correct, raw wrong
PAPER_COUNTS = {
    "paper_01": (1, 20, 16, 3, 1, 20, 18, 3),
    "paper_02": (1, 9, 7, 2, 0, 10, 12, 3),
    "paper_03": (2, 15, 14, 1, 0, 15, 24, 1),
    "paper_04": (2, 18, 13, 5, 0, 22, 23, 6),
    "paper_05": (3, 25, 23, 2, 0, 29, 34, 2),
    "paper_06": (1, 9, 7, 2, 0, 11, 18, 2),
    "paper_07": (2, 17, 16, 1, 0, 21, 22, 1),
    "paper_08": (2, 23, 19, 4, 0, 23, 21, 4),
    "paper_09": (3, 21, 15, 2, 4, 23, 34, 3),
    "paper_10": (4, 24, 14, 10, 0, 24, 19, 10),
    "paper_11": (4, 15, 11, 4, 0, 17, 26, 4),
    "paper_12": (4, 10, 5, 5, 0, 22, 15, 6),
    "paper_13": (4, 26, 20, 6, 0, 29, 32, 6),
    "paper_14": (4, 15, 8, 6, 1, 54, 28, 7),
    "paper_15": (4, 21, 11, 10, 0, 26, 25, 10),
    "paper_16": (4, 22, 16, 5, 1, 50, 38, 5),
    "paper_17": (4, 8, 3, 5, 0, 10, 8, 5),
    "paper_18": (5, 12, 9, 3, 0, 22, 24, 6),
    "paper_19": (5, 25, 21, 4, 0, 28, 28, 6),
    "paper_20": (7, 26, 20, 6, 0, 26, 23, 6),
    "paper_21": (5, 16, 8, 8, 0, 21, 21, 11),
    "paper_22": (6, 23, 18, 5, 0, 24, 27, 5),
    "paper_23": (7, 37, 32, 5, 0, 38, 40, 5),
    "paper_24": (7, 24, 20, 4, 0, 32, 28, 5),
    "paper_25": (7, 6, 4, 2, 0, 6, 14, 2),
    "paper_26": (7, 16, 12, 4, 0, 20, 22, 4),
    "paper_27": (2, 15, 11, 2, 2, 29, 22, 2),
    "paper_28": (2, 9, 8, 1, 0, 22, 14, 2),
    "paper_29": (2, 11, 11, 0, 0, 43, 17, 0),
    "paper_30": (3, 15, 13, 2, 0, 22, 20, 2),
    "paper_31": (3, 10, 9, 1, 0, 13, 13, 1),
    "paper_32": (3, 14, 14, 0, 0, 18, 18, 0),
    "paper_33": (4, 8, 7, 1, 0, 19, 17, 2),
    "paper_34": (4, 10, 7, 3, 0, 22, 17, 4),
    "paper_35": (4, 12, 9, 3, 0, 42, 14, 3),
    "paper_36": (4, 10, 6, 3, 1, 19, 18, 5),
    "paper_37": (5, 15, 11, 4, 0, 57, 17, 4),
    "paper_38": (6, 11, 9, 2, 0, 13, 7, 3),
}
# papers, questions, correct, wrong, triangles, slots, raw correct, raw wrong
UNIT_COUNTS = {
    1: (3, 38, 30, 7, 1, 41, 48, 8),
    2: (7, 108, 92, 14, 2, 175, 143, 16),
    3: (5, 85, 74, 7, 4, 105, 119, 8),
    4: (12, 181, 117, 61, 3, 334, 257, 67),
    5: (4, 68, 49, 19, 0, 128, 90, 27),
    6: (2, 34, 27, 7, 0, 37, 34, 8),
    7: (5, 109, 88, 21, 0, 122, 127, 22),
}
NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
      "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
      "ct": "http://schemas.openxmlformats.org/package/2006/content-types"}


@pytest.fixture
def registry():
    return Registry.load(DATA)


@pytest.fixture
def seed(registry):
    return registry.seeds["paper_01_s1_q5"]


@pytest.fixture
def variant(seed):
    return arithmetic_variant(seed, "725＋168－193")


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("paper_id", PAPER_COUNTS)
def test_each_paper_schema_counts_and_seed_partition(registry, paper_id):
    p = registry.papers[paper_id]
    assert Paper.from_dict(p.to_dict()) == p
    c = p.counts
    assert (p.unit_number, *(c[k] for k in (
        "question_count", "correct_count", "wrong_count", "triangle_warning_count",
        "answer_slot_count", "raw_correct_mark_count", "raw_wrong_mark_count"))) == PAPER_COUNTS[paper_id]
    assert c["question_count"] == c["correct_count"] + c["flagged_count"]
    assert len(registry.query(paper_id=paper_id)) == c["flagged_count"]
    for section in p.sections:
        group = [s for s in registry.query(paper_id=paper_id) if s.section_id == section.section_id]
        assert len(group) == section.wrong_count + section.triangle_warning_count
        for mark in ERROR_MARKS:
            assert sum(s.evidence["raw_error_marks"][mark] for s in group) == section.raw_mark_counts[mark]


def test_totals_units_and_mark_types(registry):
    report = registry.report()
    assert set(registry.papers) == set(PAPER_COUNTS)
    assert report["totals"] == {
        "total_papers": 38, "question_count": 623, "answer_slot_count": 942,
        "correct_count": 477, "wrong_count": 136, "triangle_warning_count": 10,
        "flagged_count": 146, "raw_correct_mark_count": 818, "raw_wrong_mark_count": 156,
        "raw_mark_counts": dict(zip(MARKS, (776, 42, 125, 13, 8, 15, 10))),
    }
    assert report["seed_error_types"] == {
        "red_cross": 110, "red_you_like": 11, "red_question": 8, "red_triangle_warning": 10,
        "red_circle_correction": 7,
    }
    assert len(report["seed_index"]) == 146
    assert {u["unit_number"] for u in report["units"]} == set(range(1, 8))
    for u in report["units"]:
        assert tuple(u[k] for k in ("total_papers", "question_count", "correct_count", "wrong_count",
            "triangle_warning_count", "answer_slot_count", "raw_correct_mark_count",
            "raw_wrong_mark_count")) == UNIT_COUNTS[u["unit_number"]]
        assert len(registry.query(unit_number=u["unit_number"])) == u["flagged_count"]
    assert sum(u["raw_mark_counts"]["red_triangle_warning"] for u in report["units"]) == 15


def test_complete_corpus_photos_and_physical_papers(registry, tmp_path):
    report = registry.write_report(tmp_path)
    assert report["corpus"] == {
        "uploaded_photo_count": 39, "physical_paper_count": 38,
        "classroom_exercise_count": 26, "guide_spread_count": 12,
        "individual_guide_sheet_count": 24, "multi_photo_papers": {"paper_24": 2},
    }
    photos = {p.source_image for p in registry.papers.values()}
    photos.update(image for p in registry.papers.values() for image in (p.page_images or {}).values())
    assert len({p.source_image for p in registry.papers.values()}) == 38
    assert len(photos) == 39
    assert all(Path(photo).parts[0] == "upright_images" and
               len(Path(photo).parts) == 2 and Path(photo).suffix == ".jpg" for photo in photos)
    if (ROOT / "upright_images").exists():
        assert photos == {p.relative_to(ROOT).as_posix() for p in (ROOT / "upright_images").glob("*.jpg")}
    markdown = (tmp_path / "summary_report.md").read_text(encoding="utf-8")
    assert "39 张上传照片对应 38 张实物卷" in markdown
    assert "26 张课堂练习（paper_24使用2张照片）" in markdown
    assert "12 张双页导学单，共 24 份导学单" in markdown
    # A filtered registry reports its own inventory, not hard-coded corpus totals.
    subset = Registry([registry.papers["paper_38"]], registry.query(paper_id="paper_38")).report()
    assert subset["corpus"]["uploaded_photo_count"] == subset["corpus"]["physical_paper_count"] == 1
    assert subset["corpus"]["individual_guide_sheet_count"] == 2


def test_batch_3c_rebuild_and_photo_order(registry):
    papers, seeds = runpy.run_path(str(ROOT / "scripts/build_batch_3c.py"))["build"]()
    for n, photo, unit, count in [(34, 37, 4, 3), (35, 36, 4, 3), (36, 27, 4, 4),
                                (37, 35, 5, 4), (38, 34, 6, 2)]:
        p = registry.papers[f"paper_{n}"]
        assert papers[n] == p.to_dict()
        assert seeds[n] == [s.to_dict() for s in registry.query(paper_id=p.paper_id)]
        assert p.unit_number == unit and Path(p.source_image).name.startswith(f"{photo}_")
        assert len(seeds[n]) == count
        assert p.layout_format["document_type"] == "guide_sheet"
        assert p.layout_format["page_count"] == 2 and p.layout_format["footer"] == []


def test_batch_3c_originals_corrections_and_mixed_warning_marks(registry):
    division = registry.seeds["paper_35_s2_q1"]
    assert division.error_mark_type == "red_question"
    assert division.pencil_student_answer["original_wrong_answer"] == "234÷2＝47。"
    assert "117" in division.verified_correct_answer
    assert division.evidence["raw_error_marks"]["red_question"] == 1
    for key, expected in [("paper_35_s7_q1", [0, 1, 2]), ("paper_35_s7_q2", [3, 6, 9])]:
        quotients = {digit: (602 + digit*10)//3 for digit in range(10)}
        actual = [d for d, q in quotients.items() if (str(q)[1] == "0" if key.endswith("q1")
                  else str(q).endswith("0") and not str(q).endswith("00"))]
        assert actual == expected
        assert "……" in registry.seeds[key].verified_correct_answer
    time = registry.seeds["paper_37_s3_q1"]
    assert time.error_mark_type == "red_cross"
    assert "21:00" in time.pencil_student_answer["original_wrong_answer"]
    assert "9:00" in time.pencil_student_answer["pencil_correction"]
    assert time.evidence["raw_error_marks"]["red_triangle_warning"] == 1
    assert registry.papers["paper_37"].counts["triangle_warning_count"] == 0
    assert "12月" in registry.seeds["paper_37_s5_q1"].verified_correct_answer
    assert "4、6、9、11" in registry.seeds["paper_37_s5_q2"].verified_correct_answer
    assert "无法" in registry.seeds["paper_37_s5_q2"].pencil_student_answer["transcription_note"]
    # Accepted calendar cells and annual-day calculations retain counts only.
    assert not any(s.section_id in {"s4", "s6"} for s in registry.query(paper_id="paper_37"))
    table = registry.papers["paper_37"].sections[3]
    assert (table.question_count, table.answer_slot_count) == (1, 36)
    thermos = registry.seeds["paper_36_s3_q1"]
    assert thermos.error_mark_type == "red_triangle_warning" and "23" in thermos.verified_correct_answer
    yogurt = registry.seeds["paper_36_s3_q2"]
    assert yogurt.evidence["raw_error_marks"]["red_cross"] == 1
    assert yogurt.evidence["raw_error_marks"]["red_circle_correction"] == 1
    assert registry.seeds["paper_34_s6_q2"].evidence["raw_error_marks"]["red_cross"] == 2
    assert registry.seeds["paper_36_s5_q1"].error_mark_type == "red_circle_correction"


@pytest.mark.parametrize("seed_id", ["paper_35_s2_q1", "paper_38_s3_q1", "paper_38_s5_q1"])
def test_batch_3c_diagrams_render_and_preserve_metadata(registry, tmp_path, seed_id):
    seed = registry.seeds[seed_id]
    assert Seed.from_dict(seed.to_dict()) == seed
    with Image.open(_diagram(seed)) as image:
        assert image.size == (600, 210)
        assert image.convert("L").getextrema() == (0, 255)
    path = export_docx([seed], registry.papers, tmp_path / "diagram.docx")
    with ZipFile(path) as package:
        assert any(name.startswith("word/media/") for name in package.namelist())
        metadata = json.loads(package.read("customXml/math-seed-bank.json"))
        assert metadata[0]["diagram"] == seed.diagram
    if seed.diagram["kind"] == "place_value_blocks":
        d = seed.diagram
        assert (d["hundreds"]*100+d["tens"]*10+d["ones"])/d["recipients"] == 117
    else:
        v = seed.diagram["vertices"]
        perimeter = sum(abs(a[0]-b[0])+abs(a[1]-b[1]) for a, b in zip(v, v[1:]+v[:1]))
        scale, answer = (30, 90) if seed_id.endswith("s3_q1") else (12, 44)
        assert perimeter*scale == pytest.approx(answer)
        if answer == 44:
            label = next(l for l in seed.diagram["edge_labels"] if l["text"] == "4")
            a, b = v[label["edge"]], v[(label["edge"]+1) % len(v)]
            assert a[0] == b[0] and abs(a[1]-b[1])*scale == pytest.approx(4)


@pytest.mark.parametrize("field,value", [("hundreds", 0), ("hundreds", True), ("tens", 10),
    ("ones", -1), ("recipients", 1), ("recipients", 10), ("vertices", [[0, 0]])])
def test_place_value_diagram_rejects_invalid_counts(registry, field, value):
    data = registry.seeds["paper_35_s2_q1"].to_dict()
    data["diagram"][field] = value
    with pytest.raises(ValidationError, match="place value"):
        Seed.from_dict(data)


@pytest.mark.parametrize("case", ["few_vertices", "out_of_range", "boolean", "diagonal", "repeated",
    "self_intersection", "label_edge", "duplicate_label", "empty_label", "label_extra",
    "missing_segments", "invalid_segment", "extra"])
def test_structured_perimeter_schema_rejects_bad_geometry(registry, case):
    data = registry.seeds["paper_38_s5_q1"].to_dict()
    d = data["diagram"]
    if case == "few_vertices": d["vertices"] = []
    elif case == "out_of_range": d["vertices"][0][0] = -0.1
    elif case == "boolean": d["vertices"][0][0] = True
    elif case == "diagonal": d["vertices"][0][0] = .1
    elif case == "repeated": d["vertices"][1] = d["vertices"][0]
    elif case == "self_intersection":
        d["vertices"] = [[0, 0], [.8, 0], [.8, .8], [.2, .8], [.2, .2], [1, .2], [1, 1], [0, 1]]
    elif case == "label_edge": d["edge_labels"][0]["edge"] = 8
    elif case == "duplicate_label": d["edge_labels"].append(deepcopy(d["edge_labels"][0]))
    elif case == "empty_label": d["edge_labels"][0]["text"] = ""
    elif case == "label_extra": d["edge_labels"][0]["answer"] = 44
    elif case == "missing_segments": del d["internal_segments"]
    elif case == "invalid_segment": d["internal_segments"] = [[[0, 0], [0, 0]]]
    elif case == "extra": d["answer"] = 44
    with pytest.raises(ValidationError):
        Seed.from_dict(data)


def test_reviewed_crop_regressions(registry):
    assert "paper_05_s3_q1_2" not in registry.seeds
    s3 = registry.papers["paper_05"].sections[2]
    assert (s3.correct_count, s3.wrong_count, s3.raw_mark_counts["red_cross"]) == (9, 2, 2)
    assert s3.raw_mark_counts["red_slash"] == 15
    warnings = [s for s in registry.query(paper_id="paper_09") if s.section_id == "s5"]
    assert {s.question_number for s in warnings} == {
        "1(正方形②)", "1(正方形③)", "1(五边形①)", "1(五边形②)",
    }
    assert all(s.error_mark_type == "red_triangle_warning" for s in warnings)
    s5 = registry.papers["paper_09"].sections[4]
    assert (s5.correct_count, s5.triangle_warning_count) == (4, 4)
    assert s5.raw_mark_counts["red_slash"] == 16
    assert s5.raw_mark_counts["red_triangle_warning"] == 4


def test_reviewed_batch_21_24_seeds_and_ambiguous_marks(registry):
    locations = {
        21: {"2(2)", "3", "4", "5", "6", "7", "8(1)", "8(2)"},
        22: {"s1_q3", "s2_q2", "s2_q3", "s5_q2", "s6_q1"},
        23: {"s1_q3(1)", "s2_q4", "s4_q1", "s4_q2", "s4_q3"},
        24: {"s1_q4", "s3_q2", "s3_q3", "s4_q1"},
    }
    for number, expected in locations.items():
        pid = f"paper_{number}"
        group = registry.query(paper_id=pid)
        actual = ({s.question_number for s in group} if number == 21 else
                  {s.seed_id.removeprefix(pid + "_") for s in group})
        assert actual == expected
        assert all("数学" not in s.source_paper_title for s in group)
        assert all(s.evidence["raw_error_marks"]["red_question"] == 0 and
                   s.evidence["raw_error_marks"]["red_triangle_warning"] == 0 for s in group)
    circle = registry.seeds["paper_21_s1_q7"]
    assert circle.error_mark_type == "red_circle_correction"
    assert circle.pencil_student_answer["original_wrong_answer"] == "4:30～21:00"
    assert circle.pencil_student_answer["pencil_correction"] == "16:30～21:00（表格下方）"
    assert circle.verified_correct_answer == "16:30～21:00"
    assert "午市" not in circle.printed_stem
    assert registry.seeds["paper_21_s1_q5"].verified_correct_answer == "4、8；1、3"
    assert registry.seeds["paper_21_s1_q5"].evidence["raw_error_marks"]["red_you_like"] == 2
    assert registry.seeds["paper_21_s1_q6"].verified_correct_answer == "114厘米；钝角"
    assert registry.seeds["paper_21_s1_q8(1)"].verified_correct_answer == "12组"
    assert registry.seeds["paper_21_s1_q8(2)"].verified_correct_answer == "88支"
    vertical = registry.seeds["paper_22_s1_q3"]
    assert "横式2160" in vertical.pencil_student_answer["original_wrong_answer"]
    assert vertical.error_mark_type == "red_cross"
    saw = registry.seeds["paper_22_s6_q1"]
    assert saw.verified_correct_answer == "20厘米" and saw.diagram is None
    assert registry.seeds["paper_22_s5_q2"].verified_correct_answer == "832千克"
    assert registry.seeds["paper_23_s4_q1"].verified_correct_answer == "194本"
    assert registry.seeds["paper_23_s4_q2"].verified_correct_answer == "88元"
    omission = registry.seeds["paper_23_s4_q3"]
    assert omission.error_mark_type == "red_circle_correction"
    assert "漏答" in omission.pencil_student_answer["original_wrong_answer"]
    assert "答：" in omission.red_teacher_note
    line = registry.seeds["paper_24_s3_q3"]
    assert line.diagram["kind"] == "number_line"
    assert line.verified_correct_answer == "两种位置；与小明家相距4千米或2千米。"
    assert registry.papers["paper_24"].layout_format["sections"][1]["continuation_page"] == 2


def test_batch_21_24_builder_reproduces_reviewed_records(registry):
    papers, seeds = runpy.run_path(str(ROOT / "scripts/build_batch_21_24.py"))["build"]()
    # paper_24's complete three-page record is now maintained by Batch 3A.
    for number in range(21, 24):
        pid = f"paper_{number}"
        assert papers[number] == registry.papers[pid].to_dict()
        assert seeds[number] == [s.to_dict() for s in registry.query(paper_id=pid)]


@pytest.mark.parametrize("vertices", [[], [[.4, .5]], [[.6, .5], [.4, .5]],
    [[.4, .5], [.6, .7]], [[-.1, .5], [.6, .5]], [[.4, .5], [1.1, .5]]])
def test_number_line_rejects_invalid_reference_points(registry, vertices):
    data = registry.seeds["paper_24_s3_q3"].to_dict()
    data["diagram"]["vertices"] = vertices
    with pytest.raises(ValidationError, match="number line"):
        Seed.from_dict(data)


def test_all_seeds_and_image_provenance(registry):
    for seed in registry.seeds.values():
        assert Seed.from_dict(seed.to_dict()) == seed
        assert seed.item_type == "seed" and seed.parent_seed_id == seed.seed_id
        assert seed.error_mark_type in ERROR_MARKS
        paper = registry.papers[seed.source_paper_id]
        assert seed.source_image == (paper.page_images or {}).get(
            str(seed.evidence["page"]), paper.source_image)
        left, top, right, bottom = seed.evidence["bbox"]
        assert 0 <= left < right and 0 <= top < bottom
        if (ROOT / "upright_images").exists():
            with Image.open(ROOT / seed.source_image) as image:
                assert right <= image.width and bottom <= image.height
    assert len(list((DATA / "papers").glob("*.json"))) == 38
    assert len(list((DATA / "seeds").glob("*.json"))) == 38


def test_correct_items_retain_counts_only(registry):
    forbidden = {"printed_stem", "pencil_student_answer", "student_answer", "correct_items", "questions"}

    def check_counts_only(value):
        if isinstance(value, dict):
            assert not forbidden.intersection(value)
            for child in value.values():
                check_counts_only(child)
        elif isinstance(value, list):
            for child in value:
                check_counts_only(child)

    for path in (DATA / "papers").glob("*.json"):
        check_counts_only(load_json(path))
    for path in (DATA / "seeds").glob("*.json"):
        assert all(s["item_type"] == "seed" and s["error_mark_type"] in ERROR_MARKS for s in load_json(path))
    for p in registry.report()["papers"]:
        check_counts_only(p)


@pytest.mark.parametrize("field", ["printed_stem", "pencil_student_answer", "correct_items", "questions"])
@pytest.mark.parametrize("level", ["paper", "section", "layout", "header", "blueprint"])
def test_forbid_correct_item_content_at_every_counts_level(registry, field, level):
    data = registry.papers["paper_03"].to_dict()
    target = {"paper": data, "section": data["sections"][0], "layout": data["layout_format"],
              "header": data["layout_format"]["header"],
              "blueprint": data["layout_format"]["sections"][0]}[level]
    target[field] = "correct item content must be rejected"
    with pytest.raises(ValidationError, match="forbidden fields"):
        Paper.from_dict(data)


@pytest.mark.parametrize("field", ["unit_number", "unit_label", "source_paper_id", "source_paper_title",
    "source_image", "parent_seed_id", "item_type", "printed_stem", "pencil_student_answer"])
def test_required_seed_fields(seed, field):
    data = seed.to_dict()
    del data[field]
    with pytest.raises(ValidationError, match="missing fields"):
        Seed.from_dict(data)


@pytest.mark.parametrize("field,value", [
    ("unit_number", 0), ("unit_number", True), ("unit_number", "1"), ("unit_label", "第二单元"),
    ("item_type", "correct"), ("item_type", "variant"), ("parent_seed_id", "other"),
    ("error_mark_type", "red_slash"), ("error_mark_type", "red_check"),
    ("error_mark_type", "triangle_warning"), ("printed_stem", " "),
    ("solution_steps", []), ("solution_steps", "a string is not a list"),
    ("solution_steps", [""]), ("red_teacher_note", None),
])
def test_invalid_seed_schema(seed, field, value):
    data = seed.to_dict()
    data[field] = value
    with pytest.raises(ValidationError):
        Seed.from_dict(data)


@pytest.mark.parametrize("field,value", [
    ("bbox", [2, 2, 1, 5]), ("bbox", [0, 0, 10]), ("bbox", [0, 0, 10.5, 11]),
    ("page", 0), ("page", True), ("review_note", None),
])
def test_invalid_seed_evidence(seed, field, value):
    data = seed.to_dict()
    data["evidence"][field] = value
    with pytest.raises(ValidationError):
        Seed.from_dict(data)


def test_invalid_pencil_and_primary_mark(seed):
    data = seed.to_dict()
    data["pencil_student_answer"]["pencil_correction"] = ""
    with pytest.raises(ValidationError, match="correction"):
        Seed.from_dict(data)
    data = seed.to_dict()
    data["evidence"]["raw_error_marks"]["red_cross"] = 0
    with pytest.raises(ValidationError, match="primary mark"):
        Seed.from_dict(data)


@pytest.mark.parametrize("case", ["partition", "negative", "boolean", "slots", "missing_marks",
    "no_correct_marks", "unknown_marks", "footer", "page", "columns", "continuation", "sections_type"])
def test_invalid_counts_and_layout(registry, case):
    data = registry.papers["paper_01"].to_dict()
    s = data["sections"][0]
    layout = data["layout_format"]
    if case == "partition": s["correct_count"] += 1
    elif case == "negative": s["correct_count"] = -1
    elif case == "boolean": s["correct_count"] = True
    elif case == "slots": s["answer_slot_count"] = 0
    elif case == "missing_marks": s["raw_mark_counts"]["red_cross"] = 0
    elif case == "no_correct_marks": s["raw_mark_counts"]["red_slash"] = 0
    elif case == "unknown_marks": s["raw_mark_counts"]["stamp"] = 1
    elif case == "footer": layout["footer"] = ["1", "2"]
    elif case == "page": layout["sections"][0]["page"] = 2
    elif case == "columns": layout["sections"][0]["columns"] = 0
    elif case == "continuation": layout["sections"][0]["continuation_page"] = True
    elif case == "sections_type": data["sections"] = {}
    with pytest.raises(ValidationError):
        Paper.from_dict(data)


@pytest.mark.parametrize("case", ["duplicate_paper", "duplicate_seed", "duplicate_question", "unknown_paper",
    "unit", "title", "image", "section", "page", "missing_seed", "wrong_mark_count", "empty"])
def test_registry_rejects_inconsistent_joins(registry, case):
    papers = deepcopy(list(registry.papers.values()))
    seeds = deepcopy(list(registry.seeds.values()))
    if case == "duplicate_paper": papers.append(deepcopy(papers[0]))
    elif case == "duplicate_seed": seeds.append(deepcopy(seeds[0]))
    elif case == "duplicate_question":
        extra = deepcopy(seeds[0])
        extra.seed_id = extra.parent_seed_id = "different_id_same_question"
        seeds.append(extra)
    elif case == "unknown_paper": seeds[0].source_paper_id = "missing"
    elif case == "unit": seeds[0].unit_number, seeds[0].unit_label = 2, "第二单元"
    elif case == "title": seeds[0].source_paper_title = "different title"
    elif case == "image": seeds[0].source_image = "different.jpg"
    elif case == "section": seeds[0].section_title = "different section"
    elif case == "page": seeds[0].evidence["page"] = 2
    elif case == "missing_seed": seeds.pop()
    elif case == "wrong_mark_count": seeds[0].evidence["raw_error_marks"]["red_cross"] += 1
    elif case == "empty": papers, seeds = [], []
    with pytest.raises(ValidationError):
        Registry(papers, seeds)


def test_registry_accepts_seed_on_declared_continuation_page(registry):
    papers = deepcopy(list(registry.papers.values()))
    seeds = deepcopy(list(registry.seeds.values()))
    continued = next(s for s in seeds if s.seed_id == "paper_06_s2_q3")
    continued.evidence["page"] = 2
    assert Registry(papers, seeds).seeds[continued.seed_id].evidence["page"] == 2


@pytest.mark.parametrize("filters,count", [({}, 146), ({"unit_number": 1}, 8),
    ({"paper_id": "paper_05"}, 2), ({"error_mark_type": "red_triangle_warning"}, 10),
    ({"unit_number": 3, "error_mark_type": "red_triangle_warning"}, 4),
    ({"unit_number": 1, "paper_id": "paper_05"}, 0), ({"paper_id": "missing"}, 0)])
def test_registry_filters(registry, filters, count):
    assert len(registry.query(**filters)) == count


def test_report_round_trip_and_dynamic_paper_count(registry, tmp_path):
    report = registry.write_report(tmp_path)
    assert load_json(tmp_path / "summary_report.json") == report
    markdown = (tmp_path / "summary_report.md").read_text(encoding="utf-8")
    assert "623" in markdown and "Seeds 146" in markdown
    assert all(p.paper_title in markdown for p in registry.papers.values())
    assert all(s.seed_id in markdown for s in registry.seeds.values())
    assert "分单元统计" in markdown
    p = registry.papers["paper_03"]
    Registry([p], registry.query(paper_id=p.paper_id)).write_report(tmp_path)
    assert (tmp_path / "summary_report.md").read_text(encoding="utf-8").startswith("# 1 张")


def test_initial_builder_reproduces_all_reviewed_data(tmp_path, capsys, registry):
    # Isolate every write; never run this regression against the workspace corpus.
    (tmp_path / "upright_images").mkdir()
    for paper in registry.papers.values():
        if (ROOT / "upright_images").exists():
            assert (ROOT / paper.source_image).is_file()
        (tmp_path / paper.source_image).touch()
    build = runpy.run_path(str(ROOT / "scripts" / "build_initial_data.py"))
    build["main"].__globals__["ROOT"] = tmp_path
    build["main"]()
    for directory in ("papers", "seeds"):
        for source in (DATA / directory).glob("paper_0*.json"):
            # The initial builder now emits the optional correction-mark zero;
            # archived 01–09 JSONs intentionally retain their legacy encoding.
            actual, expected = load_json(tmp_path / "data" / directory / source.name), load_json(source)
            if directory == "papers":
                assert Paper.from_dict(actual) == Paper.from_dict(expected)
            else:
                assert [Seed.from_dict(s) for s in actual] == [Seed.from_dict(s) for s in expected]
    assert Registry.load(tmp_path / "data").report()["totals"]["flagged_count"] == 27
    assert '"correct_count": 130' in capsys.readouterr().out


@pytest.mark.parametrize("angle,size", [(0, (3, 2)), (90, (2, 3)), (180, (3, 2)), (270, (2, 3))])
def test_upright_rotation(angle, size):
    source = Image.new("RGB", (3, 2), "white")
    source.putpixel((0, 0), (255, 0, 0))
    upright = normalize_upright(source, angle)
    assert upright.size == size
    positions = {0: (0, 0), 90: (1, 0), 180: (2, 1), 270: (0, 2)}
    assert upright.getpixel(positions[angle]) == (255, 0, 0)
    assert source.size == (3, 2)


def test_exif_orientation_applied_once(tmp_path):
    image = Image.new("RGB", (6, 4), "white")
    exif = image.getexif()
    exif[274] = 6
    source = tmp_path / "phone.jpg"
    image.save(source, exif=exif)
    normalized = normalize_upright(source)
    assert normalized.size == (4, 6)
    assert normalize_upright(normalized).size == (4, 6)
    assert normalized.mode == "RGB"


@pytest.mark.parametrize("rotation", [-90, 45, 360])
def test_invalid_rotation(rotation):
    with pytest.raises(ValueError, match="rotation"):
        normalize_upright(Image.new("RGB", (5, 3)), rotation)


def test_red_mask_separates_ink_and_both_hue_wrap_ends():
    colors = [(210, 30, 20), (210, 20, 30), (255, 255, 255), (0, 0, 0),
              (100, 100, 100), (245, 230, 210), (0, 255, 0), (0, 0, 255), (35, 0, 0)]
    image = Image.new("RGB", (len(colors), 1))
    image.putdata(colors)
    mask = red_ink_mask(image)
    assert mask.mode == "L"
    assert np.asarray(mask).ravel().tolist() == [255, 255, 0, 0, 0, 0, 0, 0, 0]


@pytest.mark.parametrize("kwargs", [{"hue_width": -1}, {"hue_width": 128},
    {"min_saturation": 256}, {"min_value": -1}, {"min_red_excess": 256}])
def test_invalid_hsv_thresholds(kwargs):
    with pytest.raises(ValueError, match="thresholds"):
        red_ink_mask(Image.new("RGB", (3, 3)), **kwargs)


def test_eight_connected_components_and_overlay():
    image = Image.new("RGB", (10, 10), "white")
    for pos in [(1, 1), (2, 2), (3, 3), (8, 8)]:
        image.putpixel(pos, (210, 20, 20))
    mask = red_ink_mask(image)
    assert component_boxes(mask, min_pixels=3) == [[1, 1, 4, 4]]
    overlay = overlay_red_ink(image, mask, boxes=[])
    assert overlay.getpixel((1, 1)) != image.getpixel((1, 1))
    assert overlay.getpixel((0, 0)) == image.getpixel((0, 0))
    assert overlay_red_ink(image, mask).size == image.size
    with pytest.raises(ValueError, match="dimensions"):
        overlay_red_ink(image, Image.new("L", (1, 1)))


def test_prepare_real_crop_with_audit_manifest(tmp_path):
    source = tmp_path / "input"
    source.mkdir()
    crops = ROOT / "outputs" / "crops"
    if crops.exists():
        with Image.open(crops / "audit_05_0.png") as image:
            image.save(source / "crop.png")
    else:
        image = Image.new("RGB", (120, 80), "white")
        ImageDraw.Draw(image).line((20, 20, 90, 60), fill="red", width=6)
        image.save(source / "crop.png")
    output = tmp_path / "prepared"
    records = prepare_images(source, output, {"crop.png": 90})
    assert load_json(output / "manifest.json") == records
    assert len(records) == 1
    record = records[0]
    assert record["rotation_clockwise"] == 90
    assert record["requires_manual_review"] is True
    assert record["red_pixel_count"] > 0 and record["candidate_boxes"]
    for suffix in ("upright", "mask", "overlay"):
        with Image.open(output / f"crop_{suffix}.png") as image:
            assert list(image.size) == record["size"]


@pytest.mark.parametrize("case", ["same_directory", "empty", "unknown_rotation", "colliding_names"])
def test_prepare_images_rejects_ambiguous_inputs(tmp_path, case):
    source = tmp_path / "input"
    source.mkdir()
    output = tmp_path / "output"
    rotations = None
    if case != "empty":
        Image.new("RGB", (4, 4), "white").save(source / "sheet.png")
    if case == "same_directory": output = source
    elif case == "unknown_rotation": rotations = {"absent.png": 90}
    elif case == "colliding_names": Image.new("RGB", (4, 4)).save(source / "sheet.jpg")
    with pytest.raises(ValueError):
        prepare_images(source, output, rotations)


def test_variant_inherits_full_provenance_without_changing_parent(seed, registry):
    original = seed.to_dict()
    steps = ["Reviewed worked solution"]
    variant = make_variant_from_seed(seed, printed_stem="New reviewed question",
        verified_correct_answer="700", solution_steps=steps, variant_number=2)
    steps.append("caller mutation")
    assert variant.solution_steps == ["Reviewed worked solution"]
    assert seed.to_dict() == original
    assert variant.item_type == "variant" and variant.parent_seed_id == seed.seed_id
    assert variant.variant_id == f"{seed.seed_id}_v2"
    assert variant.variant_number == 2
    for field in ("source_paper_id", "source_paper_title", "source_image", "unit_number", "unit_label",
                  "section_id", "section_title", "question_number", "knowledge_point"):
        assert getattr(variant, field) == getattr(seed, field)
    assert registry.validate_variant(Variant.from_dict(variant.to_dict())) == variant
    assert provenance_tag(seed) == "[第1单元 | 课堂练习Ⅰ② | Seed]"
    assert provenance_tag(variant) == "[第1单元 | 课堂练习Ⅰ② | 变式 #2]"


@pytest.mark.parametrize("field,value", [("item_type", "seed"), ("variant_number", 0),
    ("variant_number", True), ("solution_steps", "wrong type"), ("solution_steps", []),
    ("generation", {}), ("printed_stem", ""), ("unit_label", "第二单元")])
def test_invalid_variant_schema(variant, field, value):
    data = variant.to_dict()
    data[field] = value
    with pytest.raises(ValidationError):
        Variant.from_dict(data)


@pytest.mark.parametrize("field", ["source_paper_id", "source_paper_title", "source_image", "unit_number",
    "unit_label", "section_id", "section_title", "question_number", "parent_seed_id"])
def test_variant_join_rejects_lineage_changes(registry, variant, field):
    setattr(variant, field, 2 if field == "unit_number" else "different")
    with pytest.raises(ValidationError):
        registry.validate_variant(variant)


@pytest.mark.parametrize("expression,answer", [("725＋168－193", "700"),
    ("（18＋4）×8", "176"), ("180÷6÷3", "10"), ("1－1", "0")])
def test_arithmetic_variants(seed, expression, answer):
    assert arithmetic_variant(seed, expression).verified_correct_answer == answer


@pytest.mark.parametrize("expression", ["__import__('os')", "2**8", "1/0", "1/2", "1-2",
    "100001", "True", "1.5+2", "x+2", "+1", "9" * 201])
def test_arithmetic_variants_reject_unsafe_or_unsuitable_expressions(seed, expression):
    with pytest.raises(ValueError):
        arithmetic_variant(seed, expression)


def test_unit_and_packaging_variant_answers_and_lineage(registry):
    length = registry.seeds["paper_05_s3_q1_1"]
    conversion = unit_conversion_variant(length, 90, "dm", "m")
    assert conversion.verified_correct_answer == "9"
    assert conversion.parent_seed_id == length.seed_id
    assert registry.validate_variant(conversion) == conversion
    packaging = registry.seeds["paper_02_s3_q2_2"]
    packed = packaging_variant(packaging, 240, 8, 3)
    assert packed.verified_correct_answer == "10箱"
    assert packed.parent_seed_id == packaging.seed_id
    assert packed.generation["method"] == "packaging"


@pytest.mark.parametrize("args", [(-1, "m", "cm"), (True, "m", "cm"),
    (1, "cm", "m"), (1, "kg", "m"), (1, "m", "unknown")])
def test_invalid_conversion_parameters(seed, args):
    with pytest.raises(ValueError):
        unit_conversion_variant(seed, *args)


@pytest.mark.parametrize("args", [(0, 8, 3), (240, 0, 3), (240, 8, -1),
    (241, 8, 3), (True, 1, 1), (240.0, 8, 3)])
def test_invalid_packaging_parameters(seed, args):
    with pytest.raises(ValueError):
        packaging_variant(seed, *args)


def inspect_docx(path, items, registry):
    with ZipFile(path) as package:
        document = ET.fromstring(package.read("word/document.xml"))
        visible = "\n".join(t.text or "" for t in document.findall(".//w:t", NS))
        metadata = json.loads(package.read("customXml/math-seed-bank.json"))
        assert len(metadata) == len(items)
        expected = {getattr(i, "seed_id", None) or i.variant_id: i for i in items}
        assert {r.get("seed_id", r.get("variant_id")) for r in metadata} == set(expected)
        for n, record in enumerate(metadata, 1):
            assert record["export_question_number"] == n
            model = Seed.from_dict({k: v for k, v in record.items() if k != "export_question_number"}) \
                if record["item_type"] == "seed" else registry.validate_variant(Variant.from_dict(
                    {k: v for k, v in record.items() if k != "export_question_number"}))
            identity = getattr(model, "seed_id", None) or model.variant_id
            assert model.to_dict() == expected[identity].to_dict()
            assert f"{n}. {model.printed_stem}" in visible
            assert provenance_tag(model) in visible
        # Visible question numbering must agree with customXml despite regrouping.
        stems = [t.text for t in document.findall(".//w:t", NS) if t.text and re.match(r"^\d+\. ", t.text) and
                 any(t.text.endswith(i.printed_stem) for i in items)]
        assert stems == [f'{r["export_question_number"]}. {r["printed_stem"]}' for r in metadata]
        relations = ET.fromstring(package.read("word/_rels/document.xml.rels"))
        assert any(r.attrib["Type"].endswith("/customXml") and
                   r.attrib["Target"] == "../customXml/math-seed-bank.json" for r in relations)
        types = ET.fromstring(package.read("[Content_Types].xml"))
        assert any(t.attrib.get("PartName") == "/customXml/math-seed-bank.json" and
                   t.attrib["ContentType"] == "application/json" for t in types)
        assert "班级" in visible and "姓名" in visible and "学号" in visible
        assert "完成时间" in visible
        footers = [name for name in package.namelist() if name.startswith("word/footer") and name.endswith(".xml")]
        assert footers
        # Empty source footers are intentional on double-spread guide sheets.
        assert sum("PAGE" in package.read(name).decode("utf-8") for name in footers) == len({
            i.source_paper_id for i in items if registry.papers[i.source_paper_id].layout_format["footer"]
            not in ([], ["导学单双页"])})
    return document, metadata, visible


def test_docx_export_all_seeds_and_variants_with_customxml(registry, tmp_path):
    variants = [arithmetic_variant(registry.seeds["paper_01_s1_q5"], "725＋168－193"),
        unit_conversion_variant(registry.seeds["paper_05_s3_q1_1"], 90, "dm", "m"),
        packaging_variant(registry.seeds["paper_02_s3_q2_2"], 240, 8, 3)]
    items = list(reversed([*registry.seeds.values(), *variants]))
    output = export_docx(items, registry.papers, tmp_path / "nested" / "worksheet.docx")
    document, metadata, visible = inspect_docx(output, items, registry)
    assert len(metadata) == 149
    assert Counter(r["item_type"] for r in metadata) == {"seed": 146, "variant": 3}
    assert "Seed" in visible and "变式 #1" in visible
    assert len(Document(output).sections) == 36
    assert any(border.attrib.get(f'{{{NS["w"]}}}val') == "dashed" for border in
               document.findall(".//w:tcBorders/w:top", NS))
    assert document.findall(".//w:drawing", NS)
    assert document.findall(".//w:cantSplit", NS)
    represented_papers = {item.source_paper_id for item in items}
    assert all(p.paper_title in visible for pid, p in registry.papers.items() if pid in represented_papers)
    assert all(p.paper_title not in visible for pid, p in registry.papers.items() if pid not in represented_papers)


@pytest.mark.parametrize("case", ["empty", "duplicate", "missing_paper", "provenance", "section"])
def test_docx_rejects_invalid_selection(registry, seed, tmp_path, case):
    items = [deepcopy(seed)]
    papers = registry.papers.copy()
    if case == "empty": items = []
    elif case == "duplicate": items *= 2
    elif case == "missing_paper": papers.pop(seed.source_paper_id)
    elif case == "provenance": items[0].source_paper_title = "different"
    elif case == "section": items[0].section_id = "missing"
    output = tmp_path / "bad.docx"
    with pytest.raises(ValidationError):
        export_docx(items, papers, output)
    assert not output.exists()


def test_cli_validate_report_and_export(registry, tmp_path, capsys):
    assert main(["validate", "--data", str(DATA)]) == 0
    assert "38 papers and 146 Seeds" in capsys.readouterr().out
    assert main(["report", "--data", str(DATA), "--output", str(tmp_path)]) == 0
    assert load_json(tmp_path / "summary_report.json") == registry.report()
    output = tmp_path / "sample.docx"
    assert main(["export-docx", "--data", str(DATA), "--output", str(output), "--include-variants"]) == 0
    assert "Exported 149 questions" in capsys.readouterr().out
    with ZipFile(output) as package:
        metadata = json.loads(package.read("customXml/math-seed-bank.json"))
    packed = next(r for r in metadata if r.get("generation", {}).get("method") == "packaging")
    assert packed["parent_seed_id"] == "paper_02_s3_q2_2"
    output = tmp_path / "unit3.docx"
    assert main(["export-docx", "--data", str(DATA), "--output", str(output),
                 "--unit-number", "3", "--error-mark-type", "red_triangle_warning"]) == 0
    inspect_docx(output, registry.query(unit_number=3, error_mark_type="red_triangle_warning"), registry)


def test_cli_image_preparation_and_batch_entrypoint(tmp_path, capsys):
    source = tmp_path / "input"
    source.mkdir()
    image = Image.new("RGB", (20, 10), "white")
    ImageDraw.Draw(image).line((2, 2, 15, 8), fill="red", width=2)
    image.save(source / "new.png")
    rotations = tmp_path / "rotations.json"
    rotations.write_text('{"new.png": 90}', encoding="utf-8")
    output = tmp_path / "output"
    assert main(["prep-images", "--input", str(source), "--output", str(output),
                 "--rotations", str(rotations)]) == 0
    assert "Prepared 1 images" in capsys.readouterr().out
    assert load_json(output / "manifest.json")[0]["size"] == [10, 20]
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    result = subprocess.run([sys.executable, "-m", "math_seed_bank.batch_30_ingest",
        "--input", str(source), "--output", str(tmp_path / "batch")],
        cwd=ROOT, env=env, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert load_json(tmp_path / "batch" / "manifest.json")[0]["requires_manual_review"]


def test_cli_module_entrypoint():
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    result = subprocess.run([sys.executable, "-m", "math_seed_bank.cli", "validate", "--data", str(DATA)],
        cwd=ROOT, env=env, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert "38 papers and 146 Seeds" in result.stdout
