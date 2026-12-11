"""Schema and export contracts for the new non-polygon picture questions."""
import json
from pathlib import Path
from zipfile import ZipFile

from PIL import Image
import pytest

from math_seed_bank.registry import Registry
from math_seed_bank.schema import Seed, ValidationError
from math_seed_bank.word_exporter import _diagram, export_docx

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("seed_id,kind", [
    ("paper_11_s5_q1", "shuttlecock_stack"),
    ("paper_12_s5_q1", "subway_line"),
    ("paper_24_s3_q3", "number_line"),
])
def test_picture_question_round_trip_and_export(tmp_path, seed_id, kind):
    registry = Registry.load(ROOT / "data")
    seed = registry.seeds[seed_id]
    assert seed.diagram["kind"] == kind
    assert seed.diagram["vertices"] == ([[0.4, 0.5], [0.6, 0.5]] if kind == "number_line" else [])
    assert Seed.from_dict(seed.to_dict()) == seed
    with Image.open(_diagram(seed)) as image:
        assert image.size == (600, 210)
        assert image.convert("L").getextrema() == (0, 255)
    path = export_docx([seed], registry.papers, tmp_path / "picture.docx")
    with ZipFile(path) as archive:
        assert len([p for p in archive.namelist() if p.startswith("word/media/")]) == 1
        metadata = json.loads(archive.read("customXml/math-seed-bank.json"))
        assert metadata[0]["diagram"] == seed.diagram
        assert metadata[0]["source_paper_id"] == seed.source_paper_id
    data = seed.to_dict()
    data["diagram"]["kind"] = "unsupported_picture"
    with pytest.raises(ValidationError, match="diagram kind"):
        Seed.from_dict(data)
