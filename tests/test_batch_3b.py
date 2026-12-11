"""Photo-reviewed Batch 3B regressions: selection and ambiguous teacher marks."""
from pathlib import Path
import runpy

from math_seed_bank.registry import Registry

ROOT = Path(__file__).resolve().parents[1]


def test_batch_3b_rebuild_and_empty_seed_files():
    registry = Registry.load(ROOT / "data")
    papers, seeds = runpy.run_path(str(ROOT / "scripts/build_batch_3b.py"))["build"]()
    for n, photo, unit in [(29, 30, 2), (30, 29, 3), (31, 28, 3), (32, 39, 3), (33, 38, 4)]:
        p = registry.papers[f"paper_{n}"]
        assert papers[n] == p.to_dict()
        assert seeds[n] == [s.to_dict() for s in registry.query(paper_id=p.paper_id)]
        assert p.unit_number == unit and Path(p.source_image).name.startswith(f"{photo}_")
        assert p.layout_format["document_type"] == "guide_sheet"
        assert p.layout_format["footer"] == []
    assert seeds[29] == seeds[32] == []
    assert {s.seed_id for n in range(29, 34) for s in registry.query(paper_id=f"paper_{n}")} == {
        "paper_30_s4_q1", "paper_30_s5_q1", "paper_31_s1_q1", "paper_33_s4_q1"}


def test_question_mark_and_mathematically_valid_cross_are_preserved():
    registry = Registry.load(ROOT / "data")
    angle = registry.seeds["paper_31_s1_q1"]
    assert angle.error_mark_type == "red_question"
    assert angle.evidence["raw_error_marks"]["red_question"] == 1
    assert angle.evidence["raw_error_marks"]["red_circle_correction"] == 0
    assert "顶点" in angle.pencil_student_answer["original_wrong_answer"]
    assert "不武断认定" in angle.evidence["review_note"]
    taxi = registry.seeds["paper_30_s5_q1"]
    assert taxi.error_mark_type == "red_cross"
    assert taxi.verified_correct_answer == "20元"
    assert "20" in taxi.pencil_student_answer["original_wrong_answer"]
    assert "数学上成立" in taxi.evidence["review_note"]
    assert taxi.pencil_student_answer["pencil_correction"] is not None
    distance = registry.seeds["paper_30_s4_q1"]
    assert distance.diagram["kind"] == "number_line"
    assert "括线长2千米" in distance.verified_correct_answer


def test_circle_instruction_and_bundle_correction_share_one_seed():
    registry = Registry.load(ROOT / "data")
    group = registry.query(paper_id="paper_33")
    assert len(group) == 1
    seed = group[0]
    assert seed.evidence["raw_error_marks"] == {
        "red_cross": 1, "red_you_like": 0, "red_question": 0,
        "red_triangle_warning": 0, "red_circle_correction": 1}
    assert "未见分组圈线" in seed.pencil_student_answer["original_wrong_answer"]
    assert "另写1" in seed.pencil_student_answer["pencil_correction"]
    assert "10、1、3、3" in seed.verified_correct_answer
    counts = registry.papers["paper_33"].sections[3]
    assert (counts.question_count, counts.wrong_count, counts.raw_mark_counts["red_slash"]) == (1, 1, 3)
