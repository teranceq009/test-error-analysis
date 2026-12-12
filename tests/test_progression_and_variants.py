"""Corpus coverage, independent math oracles, and persistent worksheet rounds."""
from __future__ import annotations

import ast
from copy import deepcopy
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile
import xml.etree.ElementTree as ET

import pytest

from math_seed_bank.cli import main
from math_seed_bank.progression import (
    create_manifest, grade_worksheet, load_manifest, manifest_path,
    plan_next_worksheet, save_manifest, select_average_round_items,
)
from math_seed_bank.registry import Registry
from math_seed_bank.schema import Seed, Variant, ValidationError
from math_seed_bank.variant_engine import generate_variant_for_seed
from math_seed_bank.word_exporter import export_docx, inline_provenance_tag, provenance_tag

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SEED_IDS = sorted(s["seed_id"] for path in (DATA / "seeds").glob("*.json")
                  for s in json.loads(path.read_text(encoding="utf-8")))
PROVENANCE = ("unit_number", "unit_label", "source_paper_id", "source_paper_title", "source_image",
              "section_id", "section_title", "question_number", "parent_seed_id")


@pytest.fixture(scope="module")
def registry():
    return Registry.load(DATA)


def rational_oracle(expression):
    """Evaluate trusted generated test expressions using Python's Fraction ops.

    Replacing literals in the AST gives an independent exact-arithmetic oracle
    without using the generator's evaluator or rounding any intermediate values.
    """
    class RationalLiterals(ast.NodeTransformer):
        def visit_Constant(self, node):
            assert type(node.value) is int
            return ast.copy_location(ast.Call(func=ast.Name(id="Fraction", ctx=ast.Load()),
                                              args=[node], keywords=[]), node)
    tree = ast.fix_missing_locations(RationalLiterals().visit(ast.parse(expression, mode="eval")))
    return eval(compile(tree, "<trusted-generated-expression>", "eval"), {"__builtins__": {}, "Fraction": Fraction})


@pytest.mark.parametrize("seed_id", SEED_IDS)
def test_every_seed_has_two_fresh_verified_variants(registry, seed_id):
    assert len(SEED_IDS) == 146
    seed = registry.seeds[seed_id]
    before = deepcopy(seed.to_dict())
    generated = [generate_variant_for_seed(seed, n) for n in (1, 2)]
    assert seed.to_dict() == before
    assert len({v.printed_stem for v in generated}) == 2
    assert re.findall(r"\d+", generated[0].printed_stem) != re.findall(r"\d+", generated[1].printed_stem)
    for n, variant in enumerate(generated, 1):
        assert Variant.from_dict(variant.to_dict()) == variant
        assert registry.validate_variant(variant) == variant
        assert variant.item_type == "variant"
        assert variant.variant_id == f"{seed_id}_v{n}" and variant.variant_number == n
        assert all(getattr(variant, key) == getattr(seed, key) for key in PROVENANCE)
        assert variant.knowledge_point == seed.knowledge_point
        assert variant.question_format_type == seed.question_format_type
        assert variant.printed_stem != seed.printed_stem
        assert re.findall(r"\d+", variant.printed_stem) != re.findall(r"\d+", seed.printed_stem)
        assert variant.generation["target"]["pencil_student_answer"] == seed.pencil_student_answer
        assert variant.solution_steps and variant.verified_correct_answer
        assert variant.generation["checks"]
        for check in variant.generation["checks"]:
            assert rational_oracle(check["expression"]) == check["result"]
        if variant.generation["method"] == "exact_expression":
            assert int(variant.verified_correct_answer) == rational_oracle(variant.generation["checks"][-1]["expression"])
        if seed.diagram:
            assert variant.generation["diagram_adaptation"]["mode"] == "self_contained_text"
            assert variant.generation["diagram_adaptation"]["description"] == variant.printed_stem
        assert generate_variant_for_seed(seed, n).to_dict() == variant.to_dict()


# Independently worked answers for the nontrivial method families. These catch
# answers that have valid arithmetic checks but solve the wrong word problem.
@pytest.mark.parametrize("seed_id,first,second", [
    ("paper_01_s2_q3", "19＋5×8＝59", "20＋6×8＝68"),
    ("paper_02_s2_q2", "A（12）；B（64）", "A（15）；B（125）"),
    ("paper_02_s3_q2_2", "11箱", "12箱"),
    ("paper_04_s6_q1", "718和71", "728和72"),
    ("paper_05_s3_q2", "44米；255步", "48米；260步"),
    ("paper_10_s4_q2", "96", "118"),
    ("paper_11_s3_q3", "6；161", "7；195"),
    ("paper_11_s5_q1", "16厘米", "19厘米"),
    ("paper_12_s4_q1", "720元", "726元"),
    ("paper_12_s4_q3", "2元", "2元"),
    ("paper_12_s5_q1", "E站", "D站"),
    ("paper_15_s4_q4", "8190元", "8280元"),
    ("paper_16_s5_q1", "24个", "27个"),
    ("paper_17_s2_q2", "23袋；6盒", "24袋；7盒"),
    ("paper_17_s2_q3(2)", "338字", "340字"),
    ("paper_18_s3_q1", "231斤；11箱", "288斤；12箱"),
    ("paper_19_s3_q5", "7月26日", "7月27日"),
    ("paper_21_s1_q4", "商26余6", "商27余4"),
    ("paper_21_s1_q8(2)", "13套；88支", "14套；88支"),
    ("paper_23_s4_q2", "94元", "100元"),
    ("paper_23_s4_q3", "1680米；1千米680米", "1760米；1千米760米"),
    ("paper_24_s4_q1", "46厘米", "55厘米"),
    ("paper_25_s1_q5", "26元", "30元"),
    ("paper_33_s4_q1", "圈8捆，每人2捆；再分3支，共23支。", "圈12捆，每人3捆；再分3支，共33支。"),
    ("paper_34_s3_q1", "322棵", "329棵"),
    ("paper_35_s7_q2", "4、8；再算商20余1。", "5；再算商30余1。"),
    ("paper_38_s3_q1", "96厘米", "102厘米"),
    ("paper_38_s5_q1", "52厘米", "60厘米"),
])
def test_method_specific_answer_oracles(registry, seed_id, first, second):
    assert generate_variant_for_seed(registry.seeds[seed_id], 1).verified_correct_answer == first
    assert generate_variant_for_seed(registry.seeds[seed_id], 2).verified_correct_answer == second


@pytest.mark.parametrize("n", [1, 2, 3, 7])
def test_puzzles_are_exhaustively_solved(registry, n):
    for seed_id in ("paper_27_s6_q1", "paper_27_s6_q2"):
        variant = generate_variant_for_seed(registry.seeds[seed_id], n)
        puzzle = re.search(r"竖式谜([^，]+)", variant.printed_stem)[1]
        answers = {tuple(map(int, match)) for match in re.findall(r"(\d+)×(\d+)＝(\d+)", variant.verified_correct_answer)}
        pattern = puzzle.replace("□", r"\d").replace("×", "x").replace("＝", "=")
        expected = {(a,b,a*b) for a in range(10,100) for b in range(1,10)
                    if re.fullmatch(pattern, f"{a}x{b}={a*b}")}
        assert answers == expected
    variant = generate_variant_for_seed(registry.seeds["paper_14_s5_q1"], n)
    hundred = 3+n
    expected = {(a,d,a//d,a%d) for a in range(hundred*100,(hundred+1)*100) for d in (7,8,9)
                if a%d == 6 and 10 <= a//d <= 99 and 30 <= a//d%10*d <= 39}
    actual = {tuple(map(int, m)) for m in re.findall(r"(\d+)÷(\d+)＝(\d+)……(\d+)", variant.verified_correct_answer)}
    assert actual == expected


def test_calendar_and_geometric_adaptations(registry):
    # n=4 exercises leap-year February, not the Seed's static 28/29 answer.
    variant = generate_variant_for_seed(registry.seeds["paper_18_s1_q2"], 4)
    assert "2028" in variant.printed_stem and "2月29天" in variant.verified_correct_answer
    variant = generate_variant_for_seed(registry.seeds["paper_19_s3_q3"], 4)
    assert variant.verified_correct_answer.startswith("182；184")
    for suffix, corners in (("正方形②",5),("正方形③",4),("五边形①",4),("五边形②",5)):
        variant = generate_variant_for_seed(registry.seeds[f"paper_09_s5_q1_{suffix}"], 1)
        assert variant.verified_correct_answer == f"{corners}个角。"
        assert "剪掉" in variant.printed_stem
    angle = generate_variant_for_seed(registry.seeds["paper_31_s1_q1"], 2)
    assert "32°" in angle.printed_stem and "射线OA和OB" in angle.verified_correct_answer


@pytest.mark.parametrize("number", [0, -1, True, 1.5, "2"])
def test_bad_variant_numbers(registry, number):
    with pytest.raises(ValueError):
        generate_variant_for_seed(next(iter(registry.seeds.values())), number)


def test_unknown_seed_does_not_silently_change_method(registry):
    seed = deepcopy(next(iter(registry.seeds.values())))
    seed.seed_id = seed.parent_seed_id = "future_seed_without_spec"
    with pytest.raises(KeyError):
        generate_variant_for_seed(seed)


def test_multi_round_progression_persists_mastery(registry, tmp_path):
    a,b = list(registry.seeds)[:2]
    plan1 = plan_next_worksheet(registry, seed_ids=[a,b])
    assert all(isinstance(s, Seed) and not s.variant_option_triggered for s in plan1)
    path1 = export_docx(plan1, registry.papers, tmp_path / "r1.docx")
    grade_worksheet(path1, {a: "correct", b: "wrong"})

    plan2 = plan_next_worksheet(registry, [path1], seed_ids=[a,b])
    assert isinstance(plan2[0], Variant) and plan2[0].variant_number == 1
    assert plan2[0].variant_option_triggered and plan2[0].triggered_by_previous_seed_pass
    assert isinstance(plan2[1], Seed) and plan2[1].seed_id == b
    path2 = export_docx(plan2, registry.papers, tmp_path / "r2.docx")
    grade_worksheet(path2, {plan2[0].variant_id: "wrong"})

    # Only the most recent manifest is needed after a process restart.
    plan3 = plan_next_worksheet(registry, [path2], seed_ids=[a,b])
    assert plan3[0].variant_number == 2 and plan3[0].variant_option_triggered
    assert not plan3[0].triggered_by_previous_seed_pass
    assert plan3[0].printed_stem != plan2[0].printed_stem
    path3 = export_docx(plan3, registry.papers, tmp_path / "r3.docx")
    grade_worksheet(path3, {"1": "correct"})
    assert load_manifest(path3)["seed_states"][a]["status"] == "mastered"
    plan4 = plan_next_worksheet(registry, [path3], seed_ids=[a,b])
    assert [s.seed_id for s in plan4] == [b] and a in plan4.mastered_seed_ids
    path4 = export_docx(plan4, registry.papers, tmp_path / "r4.docx")
    assert a in plan_next_worksheet(registry, path4, seed_ids=[a,b]).mastered_seed_ids
    included = plan_next_worksheet(registry, path4, seed_ids=[a,b], include_mastered=True)
    assert included[0].parent_seed_id == a and included[0].variant_number == 3
    replayed = plan_next_worksheet(registry, [path1,path2,path3], seed_ids=[a,b])
    assert [s.to_dict() for s in replayed] == [s.to_dict() for s in plan4]


def test_pending_items_and_atomic_partial_grading(registry, tmp_path):
    a,b = list(registry.seeds)[:2]
    original = create_manifest(plan_next_worksheet(registry, seed_ids=[a,b]))
    untouched = deepcopy(original)
    path = save_manifest(original, tmp_path / "sheet.json")
    with pytest.raises(ValidationError, match="unknown worksheet item"):
        grade_worksheet(path, {"1": "correct", "missing": "wrong"})
    assert load_manifest(path) == untouched
    with pytest.raises(ValidationError, match="conflicting"):
        grade_worksheet(path, {"1": "correct", a: "wrong"})
    with pytest.raises(ValidationError, match="correct or wrong"):
        grade_worksheet(path, {"1": "pending"})
    graded = grade_worksheet(original, {a:"correct"}, output_path=tmp_path / "graded.json")
    assert original == untouched
    assert graded["items"][1]["result"] == "pending"
    plan = plan_next_worksheet(registry, graded, seed_ids=[a,b])
    pending_variant = create_manifest(plan, seed_states=plan.seed_states)
    retry = plan_next_worksheet(registry, pending_variant, seed_ids=[a,b])
    assert retry[0].variant_number == 1 and retry[0].printed_stem == plan[0].printed_stem
    assert isinstance(retry[1], Seed)


def test_docx_metadata_manifest_order_and_explicit_destination(registry, tmp_path):
    ids = ["paper_38_s5_q1", "paper_01_s1_q5", "paper_01_s2_q3"]
    initial = create_manifest([registry.seeds[s] for s in ids])
    previous = grade_worksheet(initial, {s: "correct" for s in ids})
    plan = plan_next_worksheet(registry, previous, seed_ids=ids)
    plan.reverse()
    manifest_out = tmp_path / "json" / "round.json"
    docx = export_docx(plan, registry.papers, tmp_path / "round.docx", manifest_out=manifest_out)
    manifest = load_manifest(manifest_out)
    with ZipFile(docx) as package:
        metadata = json.loads(package.read("customXml/math-seed-bank.json"))
        assert json.loads(package.read("customXml/math-seed-bank-manifest.json")) == manifest
        xml = ET.fromstring(package.read("word/document.xml"))
        visible = "\n".join(xml.itertext())
    assert len(metadata) == len(manifest["items"]) == 3
    for record,item in zip(metadata,manifest["items"]):
        assert record["export_question_number"] == item["export_question_number"]
        assert record["variant_id"] == item["variant_id"]
        assert record["variant_option_triggered"] and record["triggered_by_previous_seed_pass"]
        variant = registry.validate_variant(Variant.from_dict({k:v for k,v in record.items() if k != "export_question_number"}))
        assert provenance_tag(variant) in visible
        assert item["result"] == "pending"
    # An explicitly named external manifest does not make the DOCX unreadable.
    assert load_manifest(docx) == manifest
    assert not manifest_path(docx).exists()
    with pytest.raises(ValidationError, match="overwrite"):
        export_docx(plan, registry.papers, docx, manifest_out=docx)


def test_full_corpus_roundtrip_and_all_mastered_sheet(registry, tmp_path):
    first = create_manifest(plan_next_worksheet(registry))
    graded = grade_worksheet(first, {str(n):"correct" for n in range(1,147)})
    plan = plan_next_worksheet(registry, graded)
    assert len(plan) == 146 and all(isinstance(v, Variant) and v.variant_number == 1 for v in plan)
    path = export_docx(plan, registry.papers, tmp_path / "all_variants.docx")
    second = load_manifest(path)
    assert len(second["items"]) == 146
    grade_worksheet(path, {str(n):"correct" for n in range(1,147)})
    completed = plan_next_worksheet(registry, path)
    assert not completed and len(completed.mastered_seed_ids) == 146
    empty = export_docx(completed, registry.papers, tmp_path / "complete.docx")
    assert load_manifest(empty)["items"] == []
    assert len(plan_next_worksheet(registry, empty, include_mastered=True)) == 146


def test_cli_grade_and_next_sheet_in_separate_processes(tmp_path):
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"}
    def cli(*args):
        run = subprocess.run([sys.executable,"-m","math_seed_bank.cli",*map(str,args)],
                             cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", timeout=30)
        assert run.returncode == 0, run.stderr
        return run.stdout
    first = tmp_path / "first.docx"
    assert "Exported 4 questions" in cli("next-sheet", "--data",DATA,"--paper-id","paper_01","--output",first)
    grades = tmp_path / "grades.json"
    grades.write_text('{"1":"correct","2":"wrong"}', encoding="utf-8-sig")
    assert "Recorded results" in cli("grade-sheet","--sheet",first,"--results",grades)
    second = tmp_path / "second.docx"
    cli("next-sheet","--data",DATA,"--paper-id","paper_01","--previous-sheet",first,"--output",second)
    records = load_manifest(second)["items"]
    assert records[0]["item_type"] == "variant" and records[0]["variant_number"] == 1
    assert all(r["item_type"] == "seed" for r in records[1:])
    # The legacy command also opts into progression when --previous-sheet is supplied.
    output = tmp_path / "legacy.docx"
    assert main(["export-docx","--data",str(DATA),"--paper-id","paper_01",
                 "--previous-sheet",str(first),"--manifest-out",str(tmp_path / "custom.json"),
                 "--output",str(output)]) == 0
    assert load_manifest(tmp_path / "custom.json")["items"] == records


@pytest.mark.parametrize("field,value", [("parent_seed_id","absent"),("unit_number",9),
                                         ("source_paper_title","wrong title")])
def test_progression_rejects_forged_lineage(registry, field, value):
    manifest = create_manifest([next(iter(registry.seeds.values()))])
    manifest["items"][0][field] = value
    with pytest.raises(ValidationError):
        plan_next_worksheet(registry, manifest)


def test_average_round1_sheet_without_dependencies_and_inline_parentheses(registry, tmp_path):
    round1_docx = tmp_path / "round1_avg.docx"
    assert main(["next-sheet", "--data", str(DATA), "--average-sheet", "--output", str(round1_docx)]) == 0
    manifest = load_manifest(round1_docx)
    items = manifest["items"]
    expected_avg = round(sum(p.counts["question_count"] for p in registry.papers.values()) / len(registry.papers))
    assert len(items) == expected_avg == 16
    assert all(r["item_type"] == "seed" and not r["triggered_by_previous_seed_pass"] for r in items)
    assert len({r["unit_number"] for r in items}) == 7

    with ZipFile(round1_docx) as package:
        xml = ET.fromstring(package.read("word/document.xml"))
        visible = "\n".join(xml.itertext())
        metadata = json.loads(package.read("customXml/math-seed-bank.json"))
    assert len(metadata) == 16
    for idx, record in enumerate(metadata, 1):
        seed = registry.seeds[record["seed_id"]]
        tag = inline_provenance_tag(seed)
        assert tag.startswith("（来源：") and tag.endswith("）")
        assert seed.source_paper_title in tag
        assert f"第{seed.question_number}题" in tag
        assert seed.unit_label in tag
        assert f"{idx}. {seed.printed_stem}" in visible
        assert tag in visible

    # Grading a Seed correct on Round 1 triggers its Variant on Round 2 average sheet.
    passed_seed = metadata[0]["seed_id"]
    grade_worksheet(round1_docx, {passed_seed: "correct"})
    round2_docx = tmp_path / "round2_avg.docx"
    assert main(["next-sheet", "--data", str(DATA), "--average-sheet",
                 "--previous-sheet", str(round1_docx), "--output", str(round2_docx)]) == 0
    r2_items = {r["parent_seed_id"]: r for r in load_manifest(round2_docx)["items"]}
    assert r2_items[passed_seed]["item_type"] == "variant"
    assert r2_items[passed_seed]["triggered_by_previous_seed_pass"] is True
