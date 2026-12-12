"""Validated paper/Seed joins, filtering and aggregate-only statistics."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path

from .schema import ERROR_MARKS, MARKS, Paper, Seed, Variant, require


class Registry:
    def __init__(self, papers: list[Paper], seeds: list[Seed]):
        self.papers = {p.paper_id: p for p in papers}
        self.seeds = {s.seed_id: s for s in seeds}
        require(len(self.papers) == len(papers), "duplicate paper IDs")
        require(len(self.seeds) == len(seeds), "duplicate Seed IDs")
        require(bool(papers), "no papers")
        locations = set()
        for s in seeds:
            require(s.source_paper_id in self.papers, f"unknown paper: {s.seed_id}")
            p = self.papers[s.source_paper_id]
            for key in ("unit_number", "unit_label"):
                require(getattr(s, key) == getattr(p, key), f"Seed paper {key} mismatch")
            require(s.source_image == p.image_for_page(s.evidence["page"]), "Seed paper source_image mismatch")
            require(s.source_paper_title == p.paper_title, "Seed title mismatch")
            section = next((x for x in p.sections if x.section_id == s.section_id), None)
            require(section is not None and section.section_title == s.section_title, "Seed section mismatch")
            layout = next(x for x in p.layout_format["sections"] if x["section_id"] == s.section_id)
            require(s.evidence["page"] in (layout["page"], layout["continuation_page"]), "Seed page mismatch")
            location = (s.source_paper_id, s.section_id, s.question_number)
            require(location not in locations, "duplicate Seed question")
            locations.add(location)
        for p in papers:
            for section in p.sections:
                group = [s for s in seeds if s.source_paper_id == p.paper_id and s.section_id == section.section_id]
                flagged = sum(s.error_mark_type == "red_triangle_warning" for s in group)
                require(flagged == section.triangle_warning_count, "warning count/Seed mismatch")
                require(len(group) - flagged == section.wrong_count, "wrong count/Seed mismatch")
                for mark in ERROR_MARKS:
                    require(sum(s.evidence["raw_error_marks"][mark] for s in group) == section.raw_mark_counts[mark],
                            f"raw mark/Seed mismatch {p.paper_id}/{section.section_id}/{mark}")

    @classmethod
    def load(cls, root: str | Path = "data"):
        root = Path(root)
        papers = [Paper.from_dict(json.loads(p.read_text(encoding="utf-8"))) for p in sorted((root / "papers").glob("*.json"))]
        seeds = []
        for path in sorted((root / "seeds").glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            require(isinstance(data, list), "Seed files must be arrays")
            seeds.extend(Seed.from_dict(s) for s in data)
        return cls(papers, seeds)

    def query(self, *, unit_number=None, paper_id=None, error_mark_type=None):
        return [s for s in self.seeds.values()
                if (unit_number is None or s.unit_number == unit_number)
                and (paper_id is None or s.source_paper_id == paper_id)
                and (error_mark_type is None or s.error_mark_type == error_mark_type)]

    def validate_variant(self, item: Variant):
        Variant.from_dict(item.to_dict())
        require(item.parent_seed_id in self.seeds, "unknown parent Seed")
        parent = self.seeds[item.parent_seed_id]
        for key in ("source_paper_id", "source_paper_title", "source_image", "unit_number", "unit_label", "section_id", "section_title", "question_number"):
            require(getattr(item, key) == getattr(parent, key), f"variant provenance mismatch: {key}")
        return item

    def report(self):
        def aggregate(papers):
            result = {key: sum(p.counts[key] for p in papers) for key in
                      ("question_count", "answer_slot_count", "correct_count", "wrong_count", "triangle_warning_count",
                       "flagged_count", "raw_correct_mark_count", "raw_wrong_mark_count")}
            result["total_papers"] = len(papers)
            result["raw_mark_counts"] = {m: sum(p.counts["raw_mark_counts"][m] for p in papers) for m in MARKS}
            return result
        photos_by_paper = {p.paper_id: sorted({p.source_image, *(p.page_images or {}).values()})
                           for p in self.papers.values()}
        guides = [p for p in self.papers.values() if p.layout_format.get("document_type") == "guide_sheet"]
        corpus = {
            "uploaded_photo_count": len({image for group in photos_by_paper.values() for image in group}),
            "physical_paper_count": len(self.papers),
            "classroom_exercise_count": len(self.papers) - len(guides),
            "guide_spread_count": len(guides),
            "individual_guide_sheet_count": sum(p.layout_format["page_count"] for p in guides),
            "multi_photo_papers": {pid: len(images) for pid, images in photos_by_paper.items() if len(images) > 1},
        }
        return {"schema_version": 1, "counting_policy": "numbered_leaf_tasks_v1", "corpus": corpus,
                "counting_notes": [
                    "A numbered leaf task is one question. Separately posed subparts and separate arithmetic/diagram panels are separate tasks.",
                    "Multiple blanks in one sentence remain one question; answer_slot_count records the additional blanks.",
                    "wrong_count excludes triangle warnings; flagged_count includes both. A correction check never makes an erroneous task a correct task.",
                    "Raw counts are manually classified visible grading symbols, including checks on intermediate work/corrections. Crosses count as one symbol, not two pen segments.",
                    "A red circle with a correction or inline red-pen correction without a standalone cross/question mark counts as red_circle_correction. Count each distinct correction intervention once; its linked circle, brackets, underline and note are not separate marks. Decorative circles/underlines, unrelated teacher text, top-margin grades, stamps and adjacent papers are excluded.",
                    "When a task has a primary error mark and a triangle, count it once in wrong_count and retain both raw symbols; triangle_warning_count counts triangle-only tasks. A slash/check on corrected work remains a raw correct mark, without changing the task's error classification.",
                    "Correct-item text and answers are never retained; no machine grading is inferred from mask components."],
                "totals": aggregate(list(self.papers.values())),
                "papers": [{"paper_id": p.paper_id, "paper_title": p.paper_title, "unit_number": p.unit_number,
                            "unit_label": p.unit_label, **p.counts, "sections": p.to_dict()["sections"]}
                           for p in self.papers.values()],
                "units": [{"unit_number": n, "unit_label": next(p.unit_label for p in self.papers.values() if p.unit_number == n),
                           **aggregate([p for p in self.papers.values() if p.unit_number == n])}
                          for n in sorted({p.unit_number for p in self.papers.values()})],
                "seed_error_types": dict(Counter(s.error_mark_type for s in self.seeds.values())),
                "seed_index": [s.to_dict() for s in self.seeds.values()]}

    def write_report(self, output_dir="outputs"):
        target = Path(output_dir)
        target.mkdir(parents=True, exist_ok=True)
        report = self.report()
        (target / "summary_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        totals = report["totals"]
        corpus = report["corpus"]
        multi = "、".join(f'{pid}使用{count}张照片' for pid, count in corpus["multi_photo_papers"].items())
        lines = [f'# {totals["total_papers"]} 张数学练习与导学单审计报告', "",
                 f'{corpus["uploaded_photo_count"]} 张上传照片对应 {corpus["physical_paper_count"]} 张实物卷：'
                 f'{corpus["classroom_exercise_count"]} 张课堂练习（{multi or "每卷一张照片"}），'
                 f'{corpus["guide_spread_count"]} 张双页导学单，共 {corpus["individual_guide_sheet_count"]} 份导学单。', "",
                 "正确题仅保留分卷、分节计数。错题与 △ 警示保存为永久 Seed。", "",
                 f'共 {totals["question_count"]} 题，正确 {totals["correct_count"]} 题，错误 {totals["wrong_count"]} 题，'
                 f'△ 警示 {totals["triangle_warning_count"]} 题；Seeds {totals["flagged_count"]} 个。', "",
                 "| 卷 | 单元 | 题数 | 正确 | 错误（×/又/?/圈改） | △ | 原始正确符号 | 原始错误符号 |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for p in report["papers"]:
            lines.append(f'| {p["paper_id"]} {p["paper_title"]} | {p["unit_number"]} | {p["question_count"]} | {p["correct_count"]} | {p["wrong_count"]} | {p["triangle_warning_count"]} | {p["raw_correct_mark_count"]} | {p["raw_wrong_mark_count"]} |')
        lines += ["", "## 分单元统计", "",
                  "| 单元 | 卷数 | 题数 | 正确 | 错误 | △ | Seeds |", "|---|---:|---:|---:|---:|---:|---:|"]
        for u in report["units"]:
            lines.append(f'| {u["unit_label"]} | {u["total_papers"]} | {u["question_count"]} | '
                         f'{u["correct_count"]} | {u["wrong_count"]} | {u["triangle_warning_count"]} | {u["flagged_count"]} |')
        lines += ["", "## 计数口径", ""] + [f"- {x}" for x in report["counting_notes"]]
        lines += ["", "## 全部错题与警示题", ""]
        for seed in self.seeds.values():
            lines += [f"### {seed.seed_id} — {seed.section_title} 第 {seed.question_number} 题", "",
                      f"来源：{seed.unit_label}，{seed.source_paper_title}；标记：{seed.error_mark_type}。", "",
                      seed.printed_stem, "", f"铅笔原答：{seed.pencil_student_answer['original_wrong_answer']}", "",
                      f"铅笔订正：{seed.pencil_student_answer['pencil_correction'] or '未见明确铅笔订正'}", "",
                      f"教师批注：{seed.red_teacher_note or '无文字批注'}", "",
                      f"核验答案：{seed.verified_correct_answer}", ""]
            lines += [f"- {x}" for x in seed.solution_steps] + [""]
        (target / "summary_report.md").write_text("\n".join(lines), encoding="utf-8")
        return report
