"""Run with python -m math_seed_bank.cli; no network or OCR dependency."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .image_prep import prepare_images
from .registry import Registry
from .variant_engine import arithmetic_variant, packaging_variant, unit_conversion_variant
from .word_exporter import export_docx


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    sub = root.add_subparsers(dest="command", required=True)
    prep = sub.add_parser("prep-images", help="EXIF + explicit rotation + HSV audit previews")
    prep.add_argument("--input", default="upright_images")
    prep.add_argument("--output", default="outputs/red_masks")
    prep.add_argument("--rotations", type=Path, help='JSON object mapping filename to clockwise 0/90/180/270')
    prep.add_argument("--min-saturation", type=int, default=45)
    for command in ("validate", "report", "export-docx"):
        p = sub.add_parser(command)
        p.add_argument("--data", default="data")
        if command == "report":
            p.add_argument("--output", default="outputs")
        if command == "export-docx":
            p.add_argument("--output", default="outputs/sample_mistake_sheet.docx")
            p.add_argument("--unit-number", type=int)
            p.add_argument("--paper-id")
            p.add_argument("--error-mark-type")
            p.add_argument("--include-variants", action="store_true")
    return root


def main(argv=None):
    args = parser().parse_args(argv)
    if args.command == "prep-images":
        rotations = json.loads(args.rotations.read_text(encoding="utf-8")) if args.rotations else None
        records = prepare_images(args.input, args.output, rotations, min_saturation=args.min_saturation)
        print(f"Prepared {len(records)} images in {args.output}; manual review required.")
        return 0
    registry = Registry.load(args.data)
    if args.command == "validate":
        print(f"Validated {len(registry.papers)} papers and {len(registry.seeds)} Seeds.")
    elif args.command == "report":
        report = registry.write_report(args.output)
        print(json.dumps(report["totals"], ensure_ascii=False))
    elif args.command == "export-docx":
        selected = registry.query(unit_number=args.unit_number, paper_id=args.paper_id, error_mark_type=args.error_mark_type)
        items = list(selected)
        if args.include_variants:
            # Match helper types to reviewed Seed knowledge; preserve lineage.
            helper_seeds = [("arithmetic", arithmetic_variant, ("725＋168－193",)),
                            ("unit_conversion", unit_conversion_variant, (90,"dm","m")),
                            ("word_problem", packaging_variant, (240,8,3))]
            for fmt, helper, params in helper_seeds:
                parent = next((s for s in selected if s.question_format_type == fmt
                               and (helper is not packaging_variant or "包装" in s.knowledge_point)), None)
                if parent:
                    items.append(registry.validate_variant(helper(parent, *params)))
        # Match metadata numbering to the grouped document order.
        order = list(registry.papers)
        items.sort(key=lambda item: (order.index(item.source_paper_id), int(item.section_id[1:])))
        export_docx(items, registry.papers, args.output)
        print(f"Exported {len(items)} questions to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
