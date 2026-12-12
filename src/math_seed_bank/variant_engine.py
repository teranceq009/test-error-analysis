"""Explicitly parameterized variants; provenance always comes from a validated Seed."""
from __future__ import annotations

import ast
from copy import deepcopy
from fractions import Fraction

from .schema import Seed, Variant


def generate_variant_for_seed(seed: Seed, variant_number: int = 1) -> Variant:
    """Generate a fresh, verified exercise using this Seed's reviewed method.

    Deterministic numbering makes manifests reproducible. Unknown methods fail
    explicitly rather than producing an unrelated generic practice question.
    """
    from .variant_specs import build

    if type(variant_number) is not int or variant_number < 1:
        raise ValueError("variant_number must be a positive integer")
    Seed.from_dict(seed.to_dict())
    stem, answer, steps, generation = build(seed.seed_id, variant_number)
    if stem == seed.printed_stem:
        raise ValueError("variant must change the problem")
    generation["target"] = {
        "knowledge_point": seed.knowledge_point,
        "question_format_type": seed.question_format_type,
        "pencil_student_answer": deepcopy(seed.pencil_student_answer),
    }
    if seed.diagram:
        generation["diagram_adaptation"] = {
            "source_kind": seed.diagram["kind"],
            "mode": "self_contained_text",
            "description": stem,
        }
    return make_variant_from_seed(seed, printed_stem=stem, verified_correct_answer=answer,
                                  solution_steps=steps, variant_number=variant_number,
                                  generation=generation)


def make_variant_from_seed(seed: Seed, *, printed_stem: str, verified_correct_answer: str,
                           solution_steps: list[str], variant_number: int = 1,
                           generation: dict | None = None, question_format_type: str | None = None) -> Variant:
    Seed.from_dict(seed.to_dict())
    provenance = {key: getattr(seed, key) for key in ("source_paper_id", "source_paper_title", "source_image",
                  "unit_number", "unit_label", "section_id", "section_title", "question_number", "knowledge_point")}
    return Variant(**provenance, variant_id=f"{seed.seed_id}_v{variant_number}", item_type="variant",
                   parent_seed_id=seed.seed_id, printed_stem=printed_stem,
                   verified_correct_answer=verified_correct_answer, solution_steps=list(solution_steps),
                   question_format_type=question_format_type or seed.question_format_type,
                   variant_number=variant_number, generation=generation or {"method": "explicit_reviewed_content"})


def arithmetic_variant(seed: Seed, expression: str, variant_number=1) -> Variant:
    """Small integer expressions only, safely evaluated without Python eval()."""
    if len(expression) > 200:
        raise ValueError("expression too long")
    normalized = expression.translate(str.maketrans({"×": "*", "÷": "/", "＋": "+", "－": "-", "（": "(", "）": ")"}))
    tree = ast.parse(normalized, mode="eval")

    def calculate(node):
        if isinstance(node, ast.Constant) and type(node.value) is int and abs(node.value) <= 100000:
            return Fraction(node.value)
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            a, b = calculate(node.left), calculate(node.right)
            if isinstance(node.op, ast.Add): return a + b
            if isinstance(node.op, ast.Sub): return a - b
            if isinstance(node.op, ast.Mult): return a * b
            if not b: raise ValueError("division by zero")
            return a / b
        raise ValueError("only positive integer literals and + - × ÷ parentheses are supported")
    answer = calculate(tree.body)
    if answer.denominator != 1 or answer < 0 or answer > 1000000:
        raise ValueError("Grade 3 variants must have a nonnegative integer answer")
    result = str(answer.numerator)
    return make_variant_from_seed(seed, printed_stem=f"{expression}＝", verified_correct_answer=result,
        solution_steps=[f"按先乘除后加减、括号优先计算：{expression}＝{result}。"], variant_number=variant_number,
        generation={"method": "integer_arithmetic", "expression": expression}, question_format_type="arithmetic")


LENGTH_MM = {"mm": 1, "cm": 10, "dm": 100, "m": 1000, "km": 1000000}


def unit_conversion_variant(seed: Seed, amount: int, from_unit: str, to_unit: str, variant_number=1):
    if type(amount) is not int or amount < 0 or from_unit not in LENGTH_MM or to_unit not in LENGTH_MM:
        raise ValueError("unsupported length conversion")
    answer = Fraction(amount * LENGTH_MM[from_unit], LENGTH_MM[to_unit])
    if answer.denominator != 1:
        raise ValueError("conversion must yield an integer")
    return make_variant_from_seed(seed, printed_stem=f"{amount} {from_unit}＝（ ）{to_unit}",
        verified_correct_answer=str(answer.numerator), solution_steps=[f"统一为毫米：{amount}×{LENGTH_MM[from_unit]}÷{LENGTH_MM[to_unit]}＝{answer.numerator}。"],
        variant_number=variant_number, generation={"method": "length_conversion", "amount": amount, "from_unit": from_unit, "to_unit": to_unit},
        question_format_type="unit_conversion")


def packaging_variant(seed: Seed, total: int, per_box: int, boxes_per_case: int, variant_number=1):
    if not all(type(n) is int and n > 0 for n in (total, per_box, boxes_per_case)):
        raise ValueError("packing parameters must be positive integers")
    capacity = per_box * boxes_per_case
    if total % capacity:
        raise ValueError("total must fill whole cases")
    result = total // capacity
    return make_variant_from_seed(seed, printed_stem=f"每盒装{per_box}支笔，每箱装{boxes_per_case}盒，{total}支笔可以装几箱？",
        verified_correct_answer=f"{result}箱", solution_steps=[f"每箱{per_box}×{boxes_per_case}＝{capacity}支。", f"{total}÷{capacity}＝{result}（箱）。"],
        variant_number=variant_number, generation={"method": "packaging", "total": total, "per_box": per_box, "boxes_per_case": boxes_per_case}, question_format_type="word_problem")
