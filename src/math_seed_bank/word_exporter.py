"""Editable classroom-style DOCX, with visible and machine-readable provenance."""
from __future__ import annotations

from io import BytesIO
import json
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.shared import Cm, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

from .schema import CN, Paper, Seed, Variant, require
from .progression import FORMAT_TO_BUCKET, SECTION_BUCKETS, create_manifest, manifest_path, save_manifest


def provenance_tag(item: Seed | Variant):
    kind = "Seed" if item.item_type == "seed" else f"变式 #{item.variant_number}"
    title = ("课堂练习" + item.source_paper_title.split("课堂练习", 1)[1]
             if "课堂练习" in item.source_paper_title else item.source_paper_title)
    return f"[第{item.unit_number}单元 | {title} | {kind}]"


def inline_provenance_tag(item: Seed | Variant) -> str:
    """Trailing parenthetical provenance naming source paper, question number, and unit."""
    suffix = f"，变式 #{item.variant_number}" if item.item_type == "variant" else ""
    return f"（来源：{item.source_paper_title} {item.section_title} 第{item.question_number}题，{item.unit_label}{suffix}）"


def _font(run, size=11, bold=False):
    run.font.name = "宋体"
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "宋体")
    run.font.size = Pt(size)
    run.bold = bold
    return run


def _paragraph(container, text="", size=11, bold=False):
    p = container.add_paragraph()
    p.paragraph_format.space_after = Pt(5)
    _font(p.add_run(text), size, bold)
    return p


def _border(cell, style="dashed"):
    borders = OxmlElement("w:tcBorders")
    for name in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{name}")
        for key, value in (("val", style), ("sz", "7"), ("color", "666666")):
            el.set(qn(f"w:{key}"), value)
        borders.append(el)
    cell._tc.get_or_add_tcPr().append(borders)


def _diagram(item: Seed) -> BytesIO | None:
    if not item.diagram:
        return None
    im = Image.new("RGB", (600, 210), "white")
    draw = ImageDraw.Draw(im)
    if item.diagram["kind"] == "wire_folds":
        for x, offsets in ((20, [0,60,120,180,240]), (325,[0,75,120,195,240])):
            draw.line((x,95,x+240,95), fill="black", width=3)
            for dx in offsets[1:-1]:
                draw.line((x+dx,85,x+dx,95), fill="black", width=3)
    elif item.diagram["kind"] == "subway_line":
        draw.line((65, 110, 535, 110), fill="black", width=3)
        for index, label in enumerate("ABCDEF"):
            x = 65 + index * 94
            draw.line((x, 95, x, 110), fill="black", width=3)
            draw.text((x-5, 120), label, fill="black", font_size=20)
        draw.text((25, 65), "West", fill="black", font_size=18)
        draw.text((525, 65), "East", fill="black", font_size=18)
        draw.text((135, 50), "<-- -->", fill="black", font_size=18)
        draw.rectangle((140, 73, 180, 91), outline="black", width=2)
    elif item.diagram["kind"] == "number_line":
        # Reproduce only the printed reference points; the student places the
        # two possible homes. Never draw the solution into the exercise.
        points = [(int(x * 600), int(y * 210)) for x, y in item.diagram["vertices"]]
        y = points[0][1]
        draw.line((20, y, 580, y), fill="black", width=3)
        font = None
        for path in ("C:/Windows/Fonts/simsun.ttc", "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
            if Path(path).exists():
                font = ImageFont.truetype(path, 22)
                break
        labels = ("小明家", "学校") if font else ("Xiaoming", "School")
        for (x, _), label in zip(points, labels):
            draw.line((x, y-7, x, y+7), fill="black", width=2)
            draw.text((x, y-35), label, fill="black", font=font, anchor="mm")
        left, right = points[0][0], points[1][0]
        draw.line((left, y+16, left, y+25, right, y+25, right, y+16), fill="black", width=2)
        draw.text(((left+right)//2, y+43), "1000 m", fill="black", font=font, anchor="mm")
    elif item.diagram["kind"] == "shuttlecock_stack":
        # One 9 cm shuttlecock with a solid 2 cm head; nested heads add height.
        def shuttle(x, top, bottom):
            head_top = bottom - 24
            draw.line((x-30, top, x-12, head_top, x+12, head_top, x+30, top), fill="black", width=2)
            draw.line((x-30, top, x+30, top), fill="black", width=2)
            for dx in (-20, -10, 0, 10, 20):
                draw.line((x+dx, top, x+dx/3, head_top), fill="black", width=1)
            draw.rectangle((x-12, head_top, x+12, bottom), outline="black", width=2)
        shuttle(150, 55, 163)
        for top, bottom in ((55, 163), (31, 139), (7, 115)):
            shuttle(360, top, bottom)
        for x, top, bottom, label in ((95, 55, 163, "9 cm"), (205, 139, 163, "2 cm"),
                                      (475, 7, 163, "? cm")):
            draw.line((x, top, x, bottom), fill="black", width=2)
            for y in (top, bottom):
                draw.line((x-6, y, x+6, y), fill="black", width=2)
            label_x = x-48 if x == 95 else x+9
            draw.text((label_x, (top+bottom)//2-8), label, fill="black", font_size=17)
        draw.text((100, 180), "solid head", fill="black", font_size=16)
    elif item.diagram["kind"] == "paper_strip_overlap":
        # Preserve the two strips actually printed, even when the stem says four.
        draw.rectangle((75, 90, 310, 135), outline="black", width=3)
        draw.rectangle((290, 90, 525, 135), outline="black", width=3)
        for x in (180, 405):
            draw.text((x, 65), "1 dm", fill="black", anchor="mm", font_size=22)
        draw.line((290, 145, 290, 155, 310, 155, 310, 145), fill="black", width=2)
        draw.text((300, 180), "1 cm", fill="black", anchor="mm", font_size=22)
    elif item.diagram["kind"] == "place_value_blocks":
        for row, (key, label) in enumerate((("hundreds", "100s"), ("tens", "10s"), ("ones", "1s"))):
            y = 25 + row * 65
            draw.text((10, y), label, fill="black", font_size=18)
            for i in range(item.diagram[key]):
                x = 70 + i * 22
                if key == "hundreds":
                    draw.rectangle((x, y, x+15, y+15), outline="black", width=2)
                elif key == "tens":
                    draw.line((x, y+7, x+15, y+7), fill="black", width=3)
                else:
                    draw.ellipse((x+5, y+5, x+10, y+10), fill="black")
        count = item.diagram["recipients"]
        columns = min(3, count)
        rows = (count + columns - 1) // columns
        for i in range(count):
            x, y = 310 + i % columns * (280 / columns), 10 + i // columns * (190 / rows)
            draw.rectangle((x, y, x+280/columns-10, y+190/rows-10), outline="black", width=2)
            draw.text((x+8, y+8), str(i+1), fill="black", font_size=18)
    elif item.diagram["kind"] == "perimeter_shape" and "edge_labels" in item.diagram:
        vertices = item.diagram["vertices"]
        low_x, low_y = min(v[0] for v in vertices), min(v[1] for v in vertices)
        width = max(v[0] for v in vertices) - low_x
        height = max(v[1] for v in vertices) - low_y
        scale = min(460 / width, 150 / height)

        def pixel(v):
            return (300 + (v[0]-low_x-width/2)*scale, 105 + (v[1]-low_y-height/2)*scale)

        points = [pixel(v) for v in vertices]
        draw.line(points + points[:1], fill="black", width=3)
        for segment in item.diagram["internal_segments"]:
            a, b = map(pixel, segment)
            length = max(abs(a[0]-b[0]), abs(a[1]-b[1]))
            for start in range(0, int(length), 12):
                end = min(start+6, length)
                draw.line([(a[0]+(b[0]-a[0])*t/length, a[1]+(b[1]-a[1])*t/length)
                           for t in (start, end)], fill="black", width=2)
        area = sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(points, points[1:]+points[:1]))
        for label in item.diagram["edge_labels"]:
            i = label["edge"]
            a, b = points[i], points[(i+1) % len(points)]
            dx, dy = b[0]-a[0], b[1]-a[1]
            length = (dx*dx+dy*dy)**.5
            side = 1 if area < 0 else -1
            bounds = draw.textbbox((0, 0), label["text"], font_size=19)
            # Keep the entire label outside the edge, including longer units.
            gap = 8 + (abs(dy)*(bounds[2]-bounds[0]) + abs(dx)*(bounds[3]-bounds[1]))/(2*length)
            center = ((a[0]+b[0])/2-side*dy/length*gap, (a[1]+b[1])/2+side*dx/length*gap)
            draw.text(center, label["text"], fill="black", anchor="mm", font_size=19)
    elif item.diagram["kind"] in {"route_graph", "angle_figure", "perimeter_shape",
                                   "clock_faces", "segment_diagram", "dot_grid"}:
        # These legacy-shaped records have no edges, clock times or grid spacing.
        # Render their authoritative description rather than inventing geometry
        # or falling through to draw.polygon([]). Rich renderers can be added
        # when each kind has a structured, validated drawing contract.
        font = None
        for path in ("C:/Windows/Fonts/simsun.ttc", "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
            if Path(path).exists():
                font = ImageFont.truetype(path, 20)
                break
        description = item.diagram["description"] if font else "Diagram: see the description below."
        draw.rectangle((4, 4, 595, 205), outline="black", width=2)
        for row, start in enumerate(range(0, min(len(description), 140), 28)):
            draw.text((15, 15 + row * 35), description[start:start+28], fill="black", font=font)
    else:
        vertices = [(int(x*190+195), int(y*190)) for x,y in item.diagram["vertices"]]
        draw.polygon(vertices, outline="black", width=3)
    stream = BytesIO()
    im.save(stream, format="PNG")
    stream.seek(0)
    return stream


def _question(container, item, index, work_cm=1.6, *, inline_provenance: bool = False):
    if inline_provenance:
        p = _paragraph(container, f"{index}. {item.printed_stem}")
        tag_run = _font(p.add_run(inline_provenance_tag(item)), 9)
        tag_run.font.color.rgb = RGBColor.from_string("555555")
    else:
        _paragraph(container, f"{index}. {item.printed_stem}")
        p = _paragraph(container, provenance_tag(item), 8)
        for r in p.runs:
            r.font.color.rgb = RGBColor.from_string("555555")
    if isinstance(item, Seed) and item.diagram:
        p = container.add_paragraph()
        p.add_run().add_picture(_diagram(item), width=Cm(6.0))
        if item.diagram["kind"] in {"route_graph", "angle_figure", "perimeter_shape",
                                    "clock_faces", "segment_diagram", "dot_grid"}:
            _paragraph(container, item.diagram["description"], 9)
    p = container.add_paragraph()
    p.paragraph_format.space_after = Cm(work_cm)


def _setup_a4_section(section) -> None:
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.top_margin, section.bottom_margin = Cm(1.5), Cm(1.5)
    section.left_margin, section.right_margin = Cm(1.6), Cm(1.6)
    section.footer_distance = Cm(.7)


def _add_page_footer(section) -> None:
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _font(footer.add_run("第"), 9)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    r = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = "1"
    r.append(t)
    field.append(r)
    footer._p.append(field)
    _font(footer.add_run("页"), 9)


def _render_consolidated_sheet(doc, items, title: str | None) -> list[Seed | Variant]:
    section = doc.sections[0]
    _setup_a4_section(section)
    sheet_title = title or "三年级数学第一学期错题巩固练习（Round 1）"
    h = _paragraph(doc, sheet_title, 13, True)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = _paragraph(doc, "完成时间：20 分钟（建议）", 10)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = _paragraph(doc, "班级________    姓名________    学号________", 10)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    grouped: dict[str, list] = {bucket: [] for bucket, _ in SECTION_BUCKETS}
    for item in items:
        grouped[FORMAT_TO_BUCKET[item.question_format_type]].append(item)

    sequence = 0
    section_num = 0
    rendered_items = []
    bucket_columns = {"arithmetic": 2, "vertical_arithmetic": 2, "calculation": 2}
    for bucket, label in SECTION_BUCKETS:
        group = grouped[bucket]
        if not group:
            continue
        section_num += 1
        prefix = CN[section_num] if section_num < len(CN) else str(section_num)
        heading = _paragraph(doc, f"{prefix}、{label}。", 11, True)
        heading.paragraph_format.keep_with_next = True
        is_thinking = bucket == "geometry_and_thinking"
        cols = min(bucket_columns.get(bucket, 1), len(group))
        table = doc.add_table(rows=0, cols=cols)
        table.autofit = False
        for col in table.columns:
            col.width = Cm(17.8 / cols)
        for offset in range(0, len(group), cols):
            cells = table.add_row().cells
            table.rows[-1]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            for column, item in enumerate(group[offset:offset + cols]):
                cell = cells[column]
                cell.text = ""
                cell.paragraphs[0].paragraph_format.space_after = Pt(0)
                if is_thinking:
                    _border(cell)
                sequence += 1
                rendered_items.append(item)
                _question(cell, item, sequence, .65 if item.question_format_type == "geometry_cut" else 1.1,
                          inline_provenance=True)
                if item.question_format_type == "vertical_arithmetic":
                    _paragraph(cell, "列竖式：", 9).paragraph_format.space_after = Cm(.6)
    _add_page_footer(section)
    return rendered_items


def export_docx(items: list[Seed | Variant], papers: dict[str, Paper], output_path: str | Path,
                title: str | None = None, *, manifest_out: str | Path | None = None,
                consolidated: bool = False) -> Path:
    require(bool(items) or hasattr(items, "seed_states"), "no questions selected")
    path = Path(output_path)
    manifest_target = Path(manifest_out) if manifest_out is not None else manifest_path(path)
    require(path.resolve() != manifest_target.resolve(), "manifest cannot overwrite the DOCX")
    seen = set()
    for item in items:
        (Seed if isinstance(item, Seed) else Variant).from_dict(item.to_dict())
        require(item.source_paper_id in papers, "export source paper missing")
        p = papers[item.source_paper_id]
        require(item.source_paper_title == p.paper_title and item.unit_number == p.unit_number and
                item.unit_label == p.unit_label and item.source_image in
                {p.source_image, *(p.page_images or {}).values()}, "export provenance mismatch")
        if isinstance(item, Seed):
            require(item.source_image == p.image_for_page(item.evidence["page"]), "export image page mismatch")
        require(any(s.section_id == item.section_id and s.section_title == item.section_title for s in p.sections),
                "export section mismatch")
        identity = item.seed_id if item.item_type == "seed" else item.variant_id
        require(identity not in seen, "duplicate export item")
        seen.add(identity)
    doc = Document()
    if not items:
        _paragraph(doc, title or "错题练习", 13, True)
        _paragraph(doc, "本轮没有待练习的题目。")
    normal = doc.styles["Normal"]
    normal.font.name = "宋体"
    normal.font.size = Pt(11)
    normal.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "宋体")
    normal.paragraph_format.line_spacing = 1.1
    sequence = 0
    rendered_items = []
    if consolidated and items:
        rendered_items = _render_consolidated_sheet(doc, items, title)
    else:
        source_order = list(dict.fromkeys(i.source_paper_id for i in items))
        for source_index, source_id in enumerate(source_order):
            paper = papers[source_id]
            if source_index:
                section = doc.add_section(WD_SECTION_START.NEW_PAGE)
                section.footer.is_linked_to_previous = False
            else:
                section = doc.sections[0]
            _setup_a4_section(section)
            h = _paragraph(doc, title or paper.paper_title, 13, True)
            h.alignment = WD_ALIGN_PARAGRAPH.CENTER
            minutes = paper.layout_format["header"]["completion_time_minutes"]
            if minutes is not None or paper.layout_format.get("document_type") != "guide_sheet":
                p = _paragraph(doc, f"完成时间：{minutes or 20} 分钟" + ("（建议）" if minutes is None else ""), 10)
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p = _paragraph(doc, "班级________    姓名________    学号________", 10)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            selected = [i for i in items if i.source_paper_id == source_id]
            for counts, blueprint in zip(paper.sections, paper.layout_format["sections"]):
                group = [i for i in selected if i.section_id == counts.section_id]
                if not group:
                    continue
                p = _paragraph(doc, counts.section_title, 11, True)
                p.paragraph_format.keep_with_next = True
                is_thinking = blueprint["presentation"] == "thinking"
                if is_thinking:
                    _paragraph(doc, "☺ 先想一想，再写出你的方法。", 9)
                columns = min(blueprint["columns"], len(group))
                if blueprint["presentation"] in {"word_problem", "thinking", "choice", "fill_blanks", "geometry", "true_false"}:
                    columns = min(columns, 2 if len(group) >= 4 else 1)
                table = doc.add_table(rows=0, cols=columns)
                table.autofit = False
                for col in table.columns:
                    col.width = Cm(17.8/columns)
                for offset in range(0, len(group), columns):
                    cells = table.add_row().cells
                    # Keep each exercise row intact across a page break.
                    trpr = table.rows[-1]._tr.get_or_add_trPr()
                    trpr.append(OxmlElement("w:cantSplit"))
                    for column, item in enumerate(group[offset:offset+columns]):
                        cell = cells[column]
                        cell.text = ""
                        cell.paragraphs[0].paragraph_format.space_after = Pt(0)
                        if is_thinking:
                            _border(cell)
                        sequence += 1
                        rendered_items.append(item)
                        _question(cell, item, sequence, .65 if item.question_format_type == "geometry_cut" else 1.3)
                        if item.question_format_type == "vertical_arithmetic":
                            _paragraph(cell, "列竖式：", 9).paragraph_format.space_after = Cm(.6)
                if "thought_cloud" in blueprint["features"]:
                    tip = doc.add_table(rows=1, cols=1).cell(0,0)
                    _border(tip, "dotted")
                    _paragraph(tip, "想一想：可以借助竖式写一写哦！", 9)
            footer = section.footer.paragraphs[0]
            footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if paper.layout_format["footer"] in ([], ["导学单双页"]):
                if paper.layout_format["footer"]:
                    _font(footer.add_run("导学单双页"), 9)
                continue
            _add_page_footer(section)
    # Full provenance (including parents) accompanies every visible question.
    metadata = [dict(item.to_dict(), export_question_number=n,
                     variant_option_triggered=item.variant_option_triggered,
                     triggered_by_previous_seed_pass=item.triggered_by_previous_seed_pass)
                for n, item in enumerate(rendered_items, 1)]
    manifest = create_manifest(rendered_items, seed_states=getattr(items, "seed_states", {}),
                               previous_worksheet_ids=getattr(items, "previous_worksheet_ids", ()))
    part = Part(PackURI("/customXml/math-seed-bank.json"), "application/json",
                json.dumps(metadata, ensure_ascii=False, indent=2).encode("utf-8"), doc.part.package)
    doc.part.relate_to(part, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXml")
    manifest_part = Part(PackURI("/customXml/math-seed-bank-manifest.json"), "application/json",
                         json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"), doc.part.package)
    doc.part.relate_to(manifest_part, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXml")
    doc.core_properties.title = title or "三年级数学错题与变式练习"
    doc.core_properties.subject = "仅错题与警示题，逐题来源索引"
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(path)
    save_manifest(manifest, manifest_target)
    return path
