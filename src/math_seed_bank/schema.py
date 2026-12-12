"""Closed schemas prevent accidental retention of correct-item contents."""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields
from typing import Any

PRIMARY_ERROR_MARKS = ("red_cross", "red_you_like", "red_question", "red_circle_correction")
# Append the new key to preserve the positional order used by legacy builders.
ERROR_MARKS = ("red_cross", "red_you_like", "red_question", "red_triangle_warning", "red_circle_correction")
MARKS = ("red_slash", "red_check", *ERROR_MARKS)
CN = ("零", "一", "二", "三", "四", "五", "六", "七", "八", "九", "十")


class ValidationError(ValueError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def closed(data: dict, allowed: set[str], context: str) -> None:
    require(isinstance(data, dict), f"{context}: expected object")
    require(not (set(data) - allowed), f"{context}: forbidden fields {set(data) - allowed}")
    require(allowed <= set(data), f"{context}: missing fields {allowed - set(data)}")


def mark_counts(data: dict, allowed: tuple[str, ...], context: str) -> dict[str, int]:
    """Only the newly introduced correction key is optional in legacy records."""
    require(isinstance(data, dict), f"{context}: expected object")
    result = {"red_circle_correction": 0, **data}
    closed(result, set(allowed), context)
    for key, count in result.items():
        integer(count, key)
    return result


def integer(value: Any, context: str, minimum: int = 0) -> None:
    require(type(value) is int and value >= minimum, f"{context}: invalid integer")


def nonempty(value: Any, context: str) -> None:
    require(isinstance(value, str) and bool(value.strip()), f"{context}: required text")


def unit(number: int, label: str) -> None:
    integer(number, "unit_number", 1)
    require(number < len(CN) and label == f"第{CN[number]}单元", "unit label mismatch")


@dataclass
class SectionCounts:
    section_id: str
    section_title: str
    question_count: int
    correct_count: int
    wrong_count: int
    triangle_warning_count: int
    answer_slot_count: int
    raw_mark_counts: dict[str, int]

    def __post_init__(self):
        nonempty(self.section_id, "section_id")
        nonempty(self.section_title, "section_title")
        for key in ("question_count", "correct_count", "wrong_count", "triangle_warning_count", "answer_slot_count"):
            integer(getattr(self, key), key)
        require(self.question_count == self.correct_count + self.wrong_count + self.triangle_warning_count,
                "section questions must partition into correct/errors/warnings")
        require(self.answer_slot_count >= self.question_count, "too few answer slots")
        self.raw_mark_counts = mark_counts(self.raw_mark_counts, MARKS, "raw marks")
        require(sum(self.raw_mark_counts[m] for m in PRIMARY_ERROR_MARKS) >= self.wrong_count,
                "missing error marks")
        require(self.raw_mark_counts["red_triangle_warning"] >= self.triangle_warning_count,
                "missing warning marks")
        # A single grading slash can acknowledge an entire matching block.
        require(not self.correct_count or self.raw_mark_counts["red_slash"] + self.raw_mark_counts["red_check"] > 0,
                "missing correct marks")

    @classmethod
    def from_dict(cls, data):
        closed(data, {f.name for f in fields(cls)}, "section")
        return cls(**data)


def validate_layout(layout: dict, sections: list[SectionCounts]) -> None:
    closed(layout, {"page_mode", "page_size", "page_count", "header", "footer", "sections"}
           | ({"document_type"} & set(layout)), "layout")
    document_type = layout.get("document_type", "classroom_exercise")
    require(document_type in {"classroom_exercise", "guide_sheet"}, "invalid document type")
    require(layout["page_mode"] in ("single_page", "two_page_spread", "multi_page"), "invalid page mode")
    integer(layout["page_count"], "page_count", 1)
    expected = {"single_page": 1, "two_page_spread": 2}.get(layout["page_mode"])
    require(layout["page_count"] == expected if expected else layout["page_count"] >= 3, "page mode mismatch")
    require(layout["page_size"] == "A4 portrait", "unknown page size")
    closed(layout["header"], {"title", "completion_time_minutes", "identity_fields", "title_alignment"}, "header")
    require(layout["header"]["identity_fields"] == ["班级", "姓名", "学号"], "identity fields mismatch")
    require(layout["header"]["title_alignment"] == "center", "title alignment")
    time = layout["header"]["completion_time_minutes"]
    if time is not None:
        integer(time, "completion time", 1)
    numbered = [[str(n) for n in range(1, layout["page_count"] + 1)],
                [f"第{n}页" for n in range(1, layout["page_count"] + 1)]]
    require(layout["footer"] in numbered or document_type == "guide_sheet"
            and layout["page_count"] == 2 and layout["footer"] in ([], ["导学单双页"]), "footer mismatch")
    require(isinstance(layout["sections"], list), "layout sections must be a list")
    require(len(layout["sections"]) == len(sections), "layout section mismatch")
    for blueprint, section in zip(layout["sections"], sections):
        closed(blueprint, {"section_id", "page", "continuation_page", "columns", "presentation", "features"}, "section layout")
        require(blueprint["section_id"] == section.section_id, "layout section identity")
        integer(blueprint["page"], "page", 1)
        require(blueprint["page"] <= layout["page_count"], "page out of range")
        if blueprint["continuation_page"] is not None:
            integer(blueprint["continuation_page"], "continuation page", 1)
            require(blueprint["page"] < blueprint["continuation_page"] <= layout["page_count"], "continuation page")
        integer(blueprint["columns"], "columns", 1)
        require(blueprint["presentation"] in {"arithmetic", "combined_expression", "vertical_arithmetic",
                "calculation", "fill_blanks", "choice", "word_problem", "thinking", "matching",
                "true_false", "geometry"}, "unknown presentation")
        require(isinstance(blueprint["features"], list) and all(x in {"inline_boxes", "vertical_templates",
                "dashed_box", "smiley", "thought_cloud", "geometry_diagrams", "route_diagram", "table_callout"}
                for x in blueprint["features"]), "unknown layout feature")


@dataclass
class Paper:
    paper_id: str
    paper_title: str
    source_image: str
    unit_number: int
    unit_label: str
    counting_policy: str
    sections: list[SectionCounts]
    layout_format: dict
    # Page-specific photographs supplement the cover/spread without weakening joins.
    page_images: dict[str, str] | None = None

    def __post_init__(self):
        for name in ("paper_id", "paper_title", "source_image"):
            nonempty(getattr(self, name), name)
        unit(self.unit_number, self.unit_label)
        require(self.counting_policy == "numbered_leaf_tasks_v1", "unknown counting policy")
        require(bool(self.sections), "empty sections")
        require(len({s.section_id for s in self.sections}) == len(self.sections), "duplicate sections")
        validate_layout(self.layout_format, self.sections)
        require(self.layout_format["header"]["title"] == self.paper_title, "header title mismatch")
        if self.page_images is not None:
            require(isinstance(self.page_images, dict) and bool(self.page_images), "page images")
            for page, source in self.page_images.items():
                require(page in {str(n) for n in range(1, self.layout_format["page_count"] + 1)}, "image page out of range")
                nonempty(source, "page image")

    @classmethod
    def from_dict(cls, data):
        closed(data, {f.name for f in fields(cls)} - ({"page_images"} - set(data)), "paper (correct-item contents forbidden)")
        require(isinstance(data["sections"], list), "sections must be a list")
        return cls(**{**data, "sections": [SectionCounts.from_dict(s) for s in data["sections"]]})

    @property
    def counts(self):
        result = {k: sum(getattr(s, k) for s in self.sections) for k in
                  ("question_count", "correct_count", "wrong_count", "triangle_warning_count", "answer_slot_count")}
        result["flagged_count"] = result["wrong_count"] + result["triangle_warning_count"]
        result["raw_mark_counts"] = {m: sum(s.raw_mark_counts[m] for s in self.sections) for m in MARKS}
        result["raw_correct_mark_count"] = sum(result["raw_mark_counts"][m] for m in MARKS[:2])
        result["raw_wrong_mark_count"] = sum(result["raw_mark_counts"][m] for m in PRIMARY_ERROR_MARKS)
        return result

    def to_dict(self):
        result = asdict(self)
        if self.page_images is None:
            result.pop("page_images")
        return result

    def image_for_page(self, page: int) -> str:
        return (self.page_images or {}).get(str(page), self.source_image)


@dataclass
class Seed:
    seed_id: str
    item_type: str
    parent_seed_id: str
    source_paper_id: str
    source_paper_title: str
    source_image: str
    unit_number: int
    unit_label: str
    section_id: str
    section_title: str
    question_number: str
    error_mark_type: str
    red_teacher_note: str
    printed_stem: str
    pencil_student_answer: dict
    verified_correct_answer: str
    solution_steps: list[str]
    knowledge_point: str
    question_format_type: str
    evidence: dict
    diagram: dict | None
    variant_option_triggered: bool = False
    triggered_by_previous_seed_pass: bool = False

    def __post_init__(self):
        require(type(self.variant_option_triggered) is bool and type(self.triggered_by_previous_seed_pass) is bool,
                "progression flags must be boolean")
        require(not self.variant_option_triggered and not self.triggered_by_previous_seed_pass,
                "Seeds cannot be triggered variants")
        for key in ("seed_id", "parent_seed_id", "source_paper_id", "source_paper_title", "source_image",
                    "section_id", "section_title", "question_number", "printed_stem", "verified_correct_answer",
                    "knowledge_point", "question_format_type"):
            nonempty(getattr(self, key), key)
        require(self.item_type == "seed", "seed item_type must be seed")
        require(self.parent_seed_id == self.seed_id, "seed must parent itself")
        unit(self.unit_number, self.unit_label)
        require(self.error_mark_type in ERROR_MARKS, "only wrong/flagged items may be Seeds")
        require(isinstance(self.red_teacher_note, str), "teacher note must be text")
        closed(self.pencil_student_answer, {"original_wrong_answer", "pencil_correction", "transcription_note"}, "pencil")
        nonempty(self.pencil_student_answer["original_wrong_answer"], "original answer")
        correction = self.pencil_student_answer["pencil_correction"]
        require(correction is None or isinstance(correction, str) and bool(correction.strip()), "invalid correction")
        require(isinstance(self.pencil_student_answer["transcription_note"], str), "transcription note")
        require(isinstance(self.solution_steps, list) and bool(self.solution_steps), "solution steps required")
        for step in self.solution_steps:
            nonempty(step, "solution step")
        closed(self.evidence, {"page", "bbox", "raw_error_marks", "review_note"}, "evidence")
        integer(self.evidence["page"], "evidence page", 1)
        box = self.evidence["bbox"]
        require(isinstance(box, list) and len(box) == 4 and all(type(v) is int and v >= 0 for v in box)
                and box[2] > box[0] and box[3] > box[1], "invalid image bbox")
        require(isinstance(self.evidence["review_note"], str), "review note")
        self.evidence = {**self.evidence, "raw_error_marks": mark_counts(
            self.evidence["raw_error_marks"], ERROR_MARKS, "seed error marks")}
        require(self.evidence["raw_error_marks"][self.error_mark_type] > 0, "primary mark missing")
        if self.diagram is not None:
            kind = self.diagram.get("kind")
            structured_perimeter = kind == "perimeter_shape" and "edge_labels" in self.diagram
            extra = ({"hundreds", "tens", "ones", "recipients"} if kind == "place_value_blocks" else
                     {"edge_labels", "internal_segments"} if structured_perimeter else set())
            closed(self.diagram, {"kind", "vertices", "description"} | extra, "diagram")
            require(self.diagram["kind"] in {"triangle", "square", "pentagon", "wire_folds",
                    "subway_line", "shuttlecock_stack", "number_line", "paper_strip_overlap",
                    "route_graph", "angle_figure", "perimeter_shape", "clock_faces",
                    "segment_diagram", "dot_grid", "place_value_blocks"}, "diagram kind")
            nonempty(self.diagram["description"], "diagram description")
            vertices = self.diagram["vertices"]
            require(isinstance(vertices, list), "diagram vertices")
            for v in vertices:
                require(isinstance(v, list) and len(v) == 2 and all(type(n) in (int, float) for n in v), "vertex")
            if self.diagram["kind"] == "number_line":
                require(len(vertices) == 2 and all(0 <= n <= 1 for v in vertices for n in v)
                        and vertices[0][0] < vertices[1][0] and vertices[0][1] == vertices[1][1],
                        "number line requires two ordered, aligned normalized reference points")
            if kind == "place_value_blocks":
                require(vertices == [], "place value blocks use counts, not vertices")
                for key in ("hundreds", "tens", "ones"):
                    integer(self.diagram[key], f"place value {key}")
                    require(self.diagram[key] <= 9, "place value count exceeds one digit")
                require(self.diagram["hundreds"] > 0, "place value requires a three-digit quantity")
                integer(self.diagram["recipients"], "place value recipients", 2)
                require(self.diagram["recipients"] <= 9, "place value recipients exceeds drawing limit")
            if structured_perimeter:
                def point(v):
                    return (isinstance(v, list) and len(v) == 2 and
                            all(type(n) in (int, float) and 0 <= n <= 1 for n in v))

                require(len(vertices) >= 4 and all(point(v) for v in vertices) and
                        len({tuple(v) for v in vertices}) == len(vertices), "perimeter vertices")
                edges = list(zip(vertices, vertices[1:] + vertices[:1]))
                require(all((a[0] == b[0]) != (a[1] == b[1]) for a, b in edges),
                        "perimeter edges must be nonzero and axis aligned")
                require(abs(sum(a[0]*b[1] - b[0]*a[1] for a, b in edges)) > 0,
                        "perimeter area")
                # Non-neighboring edges must not cross or touch.
                for i, (a, b) in enumerate(edges):
                    for j, (c, d) in enumerate(edges[i+1:], i+1):
                        if j == i+1 or i == 0 and j == len(edges)-1:
                            continue
                        overlap = all(max(min(a[k], b[k]), min(c[k], d[k])) <=
                                      min(max(a[k], b[k]), max(c[k], d[k])) for k in (0, 1))
                        require(not overlap, "perimeter must be a simple polygon")
                labels = self.diagram["edge_labels"]
                require(isinstance(labels, list) and bool(labels), "perimeter labels")
                seen = set()
                for label in labels:
                    closed(label, {"edge", "text"}, "perimeter label")
                    integer(label["edge"], "perimeter label edge")
                    require(label["edge"] < len(vertices) and label["edge"] not in seen,
                            "perimeter label edge")
                    nonempty(label["text"], "perimeter label text")
                    seen.add(label["edge"])
                segments = self.diagram["internal_segments"]
                require(isinstance(segments, list), "perimeter internal segments")
                for segment in segments:
                    require(isinstance(segment, list) and len(segment) == 2 and all(point(v) for v in segment)
                            and segment[0] != segment[1], "perimeter internal segment")

    @classmethod
    def from_dict(cls, data):
        closed(data, {f.name for f in fields(cls)} -
               ({"variant_option_triggered", "triggered_by_previous_seed_pass"} - set(data)), "seed")
        return cls(**data)

    def to_dict(self):
        return _progression_dict(self)


@dataclass
class Variant:
    variant_id: str
    item_type: str
    parent_seed_id: str
    source_paper_id: str
    source_paper_title: str
    source_image: str
    unit_number: int
    unit_label: str
    section_id: str
    section_title: str
    question_number: str
    printed_stem: str
    verified_correct_answer: str
    solution_steps: list[str]
    knowledge_point: str
    question_format_type: str
    variant_number: int
    generation: dict
    variant_option_triggered: bool = False
    triggered_by_previous_seed_pass: bool = False

    def __post_init__(self):
        require(type(self.variant_option_triggered) is bool and type(self.triggered_by_previous_seed_pass) is bool,
                "progression flags must be boolean")
        require(self.item_type == "variant", "variant item_type")
        unit(self.unit_number, self.unit_label)
        integer(self.variant_number, "variant_number", 1)
        for f in fields(self):
            if f.name not in {"unit_number", "variant_number", "generation", "solution_steps",
                              "variant_option_triggered", "triggered_by_previous_seed_pass"}:
                nonempty(getattr(self, f.name), f.name)
        require(isinstance(self.solution_steps, list) and bool(self.solution_steps)
                and all(isinstance(x, str) and x.strip() for x in self.solution_steps), "variant steps")
        require(isinstance(self.generation, dict) and bool(self.generation), "generation required")

    @classmethod
    def from_dict(cls, data):
        closed(data, {f.name for f in fields(cls)} -
               ({"variant_option_triggered", "triggered_by_previous_seed_pass"} - set(data)), "variant")
        return cls(**data)

    def to_dict(self):
        return _progression_dict(self)


def _progression_dict(item):
    """Keep historical Seed/Variant JSON byte-shapes when flags are unset."""
    result = asdict(item)
    for key in ("variant_option_triggered", "triggered_by_previous_seed_pass"):
        if not result[key]:
            result.pop(key)
    return result
