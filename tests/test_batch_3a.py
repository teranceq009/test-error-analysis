"""Page-image provenance, guide sheets and reviewed Batch 3A ambiguities."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
from zipfile import ZipFile

from PIL import Image
import pytest

from math_seed_bank.registry import Registry
from math_seed_bank.schema import Paper, Seed, ValidationError
from math_seed_bank.variant_engine import arithmetic_variant
from math_seed_bank.word_exporter import _diagram, export_docx, provenance_tag

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def registry():
    return Registry.load(ROOT / "data")


def test_reviewed_builder_and_preserved_first_two_pages(registry):
    papers, seeds = runpy.run_path(str(ROOT / "scripts/build_batch_3a.py"))["build"]()
    for n in range(24, 29):
        pid = f"paper_{n}"
        assert papers[n] == registry.papers[pid].to_dict()
        assert seeds[n] == [s.to_dict() for s in registry.query(paper_id=pid)]
    old_papers, old_seeds = runpy.run_path(str(ROOT / "scripts/build_batch_21_24.py"))["build"]()
    assert papers[24]["sections"][:3] == old_papers[24]["sections"]
    assert papers[24]["layout_format"]["sections"][:3] == old_papers[24]["layout_format"]["sections"]
    assert seeds[24][:3] == old_seeds[24]


def test_paper_strip_preserves_both_readings_and_student_arithmetic(registry):
    seed = registry.seeds["paper_24_s4_q1"]
    paper = registry.papers["paper_24"]
    assert paper.layout_format["page_count"] == 3
    assert paper.layout_format["footer"] == ["第1页", "第2页", "第3页"]
    assert seed.source_image.startswith("upright_images/25_")
    assert seed.evidence["page"] == 3
    assert seed.evidence["raw_error_marks"]["red_cross"] == 2
    assert "四张" in seed.printed_stem
    assert "10×4－3＝34" in seed.pencil_student_answer["original_wrong_answer"]
    assert "19" in seed.pencil_student_answer["pencil_correction"]
    assert "37厘米" in seed.verified_correct_answer and "19厘米" in seed.verified_correct_answer
    assert "两张" in seed.diagram["description"]


@pytest.mark.parametrize("mutation", ["source", "page", "mapping"])
def test_page_specific_photo_cannot_be_substituted(registry, mutation, tmp_path):
    paper = deepcopy(registry.papers["paper_24"])
    seeds = deepcopy(registry.query(paper_id="paper_24"))
    last = next(s for s in seeds if s.section_id == "s4")
    if mutation == "source":
        last.source_image = paper.source_image
    elif mutation == "page":
        last.evidence["page"] = 1
    else:
        paper.page_images["3"] = paper.source_image
    with pytest.raises(ValidationError):
        Registry([paper], seeds)
    with pytest.raises(ValidationError):
        export_docx([last], {paper.paper_id: paper}, tmp_path / "invalid_3a.docx")


@pytest.mark.parametrize("field,value", [
    ("page_count", 2), ("page_count", True), ("page_mode", "two_page_spread"),
    ("footer", ["第1页", "第2页"]), ("footer", []),
])
def test_multi_page_layout_rejects_mismatches(registry, field, value):
    data = registry.papers["paper_24"].to_dict()
    data["layout_format"][field] = value
    with pytest.raises(ValidationError):
        Paper.from_dict(data)


@pytest.mark.parametrize("footer", [[], ["导学单双页"], ["第1页", "第2页"]])
def test_guide_sheet_footers_are_explicit_and_closed(registry, footer):
    data = registry.papers["paper_27"].to_dict()
    data["layout_format"]["footer"] = footer
    paper = Paper.from_dict(data)
    assert paper.to_dict() == data
    data["layout_format"]["questions"] = "must not retain correct-item contents"
    with pytest.raises(ValidationError, match="forbidden fields"):
        Paper.from_dict(data)


def test_guide_correction_and_triangles_are_separate(registry):
    guide = registry.papers["paper_27"]
    assert guide.unit_number == 2
    assert guide.counts["wrong_count"] == 2
    assert guide.counts["triangle_warning_count"] == 2
    puzzles = [s for s in registry.query(paper_id="paper_27") if s.section_id == "s6"]
    assert len(puzzles) == 2
    assert all(s.error_mark_type == "red_triangle_warning" for s in puzzles)
    assert "322" in puzzles[0].verified_correct_answer
    # Independently enumerate the right puzzle's valid assignments.
    solutions = {f"{10*a+6}×{b}＝{(10*a+6)*b}" for a in range(1, 10) for b in range(1, 10)
                 if 100 <= (10*a+6)*b < 200 and (10*a+6)*b % 10 == 2}
    assert len(solutions) == 7
    assert all(solution in puzzles[1].verified_correct_answer for solution in solutions)
    mixed = registry.seeds["paper_28_s3_q1"]
    assert mixed.error_mark_type == "red_cross"
    assert mixed.evidence["raw_error_marks"]["red_cross"] == 2
    assert mixed.evidence["raw_error_marks"]["red_triangle_warning"] == 1
    assert registry.papers["paper_28"].counts["triangle_warning_count"] == 0


@pytest.mark.parametrize("kind", ["paper_strip_overlap", "route_graph", "angle_figure",
    "perimeter_shape", "clock_faces", "segment_diagram", "dot_grid"])
def test_extended_diagrams_render_without_polygon_fallthrough(registry, tmp_path, kind):
    data = registry.seeds["paper_24_s4_q1"].to_dict()
    data["diagram"] = dict(kind=kind, vertices=[], description="印刷图说明；保留已核验的图形条件。")
    seed = Seed.from_dict(data)
    with Image.open(_diagram(seed)) as image:
        assert image.size == (600, 210)
        assert image.convert("L").getextrema() == (0, 255)
    path = export_docx([seed], registry.papers, tmp_path / f"{kind}.docx")
    with ZipFile(path) as archive:
        metadata = json.loads(archive.read("customXml/math-seed-bank.json"))
        assert metadata[0]["diagram"] == seed.diagram
        assert metadata[0]["source_image"] == seed.source_image


def test_guide_export_omits_absent_footer_and_uses_guide_provenance(registry, tmp_path):
    seed = registry.seeds["paper_27_s6_q1"]
    path = export_docx([seed], registry.papers, tmp_path / "guide.docx")
    with ZipFile(path) as archive:
        document = archive.read("word/document.xml").decode("utf-8")
        assert "完成时间" not in document
        assert "课堂练习" not in provenance_tag(seed)
        footers = [p for p in archive.namelist() if p.startswith("word/footer") and p.endswith(".xml")]
        assert footers
        assert all("PAGE" not in archive.read(p).decode("utf-8") for p in footers)


def test_page_three_variant_retains_photo_and_exports(registry, tmp_path):
    seed = registry.seeds["paper_24_s4_q1"]
    variant = registry.validate_variant(arithmetic_variant(seed, "10×4－3"))
    assert variant.source_image == seed.source_image
    export_docx([variant], registry.papers, tmp_path / "third_page_variant.docx")
