"""Reviewed photos 30, 29, 28, 39, 38. Correct tasks retain counts only."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from math_seed_bank.corpus_paths import source_image_path
from math_seed_bank.schema import ERROR_MARKS, MARKS, Paper, Seed
from math_seed_bank.registry import Registry


def build():
    papers, seeds = {}, {}

    def paper(n, photo, title, unit):
        source = source_image_path(ROOT, photo).relative_to(ROOT).as_posix()
        p = dict(paper_id=f"paper_{n}", paper_title=title, source_image=source,
            unit_number=unit, unit_label={2: "第二单元", 3: "第三单元", 4: "第四单元"}[unit],
            counting_policy="numbered_leaf_tasks_v1", sections=[],
            layout_format=dict(page_mode="two_page_spread", page_size="A4 portrait", page_count=2,
                header=dict(title=title, completion_time_minutes=None,
                    identity_fields=["班级", "姓名", "学号"], title_alignment="center"),
                footer=[], sections=[], document_type="guide_sheet"))
        papers[n], seeds[n] = p, []
        return p

    def section(p, title, q, correct, wrong, slots, slash=0, check=0, cross=0,
                question=0, circle=0, *, page=1, columns=1, style="fill_blanks", features=()):
        sid = f"s{len(p['sections']) + 1}"
        p["sections"].append(dict(section_id=sid, section_title=title,
            question_count=q, correct_count=correct, wrong_count=wrong,
            triangle_warning_count=0, answer_slot_count=slots,
            raw_mark_counts=dict(zip(MARKS, (slash, check, cross, 0, question, 0, circle)))))
        p["layout_format"]["sections"].append(dict(section_id=sid, page=page,
            continuation_page=None, columns=columns, presentation=style, features=list(features)))

    def add(n, sec, q, stem, pencil, answer, steps, knowledge, box, *, page=2,
            mark="red_cross", extra=None, correction=None, note="", transcription="",
            review="", diagram=None, fmt="fill_blanks"):
        p = papers[n]
        sid = f"paper_{n}_s{sec}_q{q}"
        marks = {m: int(m == mark) for m in ERROR_MARKS}
        marks.update(extra or {})
        seeds[n].append(dict(seed_id=sid, item_type="seed", parent_seed_id=sid,
            source_paper_id=p["paper_id"], source_paper_title=p["paper_title"],
            source_image=p["source_image"], unit_number=p["unit_number"], unit_label=p["unit_label"],
            section_id=f"s{sec}", section_title=p["sections"][sec-1]["section_title"], question_number=q,
            error_mark_type=mark, red_teacher_note=note, printed_stem=stem,
            pencil_student_answer=dict(original_wrong_answer=pencil, pencil_correction=correction,
                transcription_note=transcription), verified_correct_answer=answer,
            solution_steps=steps, knowledge_point=knowledge, question_format_type=fmt,
            evidence=dict(page=page, bbox=box, raw_error_marks=marks, review_note=review), diagram=diagram))

    p = paper(29, 30, "三年级第一学期数学导学单 (5)-(6) —— 一位数乘三位数② / 一位数乘三位数③", 2)
    # Detailed and compact vertical templates are separate response tasks.
    # 12 partial/product digit boxes + 6 factor blanks + 3 carry boxes + 4 product boxes.
    section(p, "导学单(5) ★ 填一填。", 2, 2, 0, 25, slash=3, columns=2,
            style="vertical_arithmetic", features=("inline_boxes", "vertical_templates"))
    section(p, "导学单(5) ★★ 选一选：把正确的序号填入括号中。", 1, 1, 0, 1, slash=1, style="choice")
    section(p, "导学单(5) ★★★ 算一算。", 2, 2, 0, 2, slash=2, features=("inline_boxes",))
    section(p, "导学单(6) ★ 算一算，比一比。", 2, 2, 0, 9, slash=4,
            page=2, columns=2, style="vertical_arithmetic", features=("inline_boxes", "vertical_templates"))
    section(p, "导学单(6) ★★ 填一填。", 3, 3, 0, 4, slash=4, page=2, features=("inline_boxes",))
    section(p, "导学单(6) ★★★ 解决问题。", 1, 1, 0, 2, slash=3,
            page=2, style="word_problem", features=("dashed_box",))

    p = paper(30, 29, "三年级第一学期数学导学单 (7)-(8) —— 千米的认识 / 路线的长度", 3)
    section(p, "导学单(7) ★ 填一填。", 5, 5, 0, 5, slash=5)
    section(p, "导学单(7) ★★ 算一算，比一比。", 5, 5, 0, 6, slash=6, columns=3)
    section(p, "导学单(7) ★★★ 小实践。", 1, 1, 0, 3, check=1, style="word_problem")
    section(p, "导学单(8) ★ 画一画，填一填。", 3, 2, 1, 7, slash=6, cross=1,
            page=2, style="geometry", features=("route_diagram",))
    section(p, "导学单(8) ★★ 综合应用。", 1, 0, 1, 1, slash=2, cross=1, page=2, style="word_problem")
    add(30, 4, "1", "往括号里填空：数轴从0向右依次标出1千米、2000米及下一等距点。在1千米上方填（ ）米，在2000米下方填（ ）千米，在下一点上、下分别填（ ）米、（ ）千米；从1千米到第三个标注点的括线长（ ）千米。",
        "五空依次填1000、2、3000、3、1（最后一空被红叉覆盖，较淡）。",
        "依次填1000、2、3000、3、2；括线长2千米。",
        ["1千米＝1000米，2000米＝2千米。", "相邻标注点相隔1千米，第三点为3千米＝3000米。",
         "括线起点为1千米，终点为3千米，长度3－1＝2千米。"],
        "千米与米的换算及数轴上两点间距离", [546, 350, 975, 506],
        transcription="最后一空受叉遮挡，按可辨的竖笔记为1；其余四空有认可斜线。",
        review="整幅数轴的五空为一道关联作答题，最后一空的红叉使整题入Seed；不拆建四道正确题。",
        diagram=dict(kind="number_line", vertices=[[0.1, 0.55], [0.9, 0.55]],
            description="水平数轴从左至右有0、1千米、2000米及第三个等距标注点；1千米至第三点下方有括线。各标注点相邻距离均为1千米。"), fmt="geometry")
    add(30, 5, "1", "如果出租车的收费标准如下：3公里以内12元，超过3公里部分，每公里3元（不足1公里按1公里计算），每次还要加收2元燃油费。那么乐乐周末打算乘坐出租车去离家5公里远的图书馆，至少需要花费多少钱？",
        "12＋2×3＋2＝12＋6＋2＝20（元）；答句写至少需要花费20元。", "20元",
        ["超过起步里程的部分为5－3＝2公里。", "超出部分收费2×3＝6元。", "总费用12＋6＋2＝20元。"],
        "分段计费与列式说明超出里程", [549, 528, 1024, 768],
        correction="右侧另写5－3＝2（km）、2×3＝6（元）、12＋6＋2＝20（元），并补答句（底部部分被照片裁切）。",
        note="原式中的2被红圈强调，原式右侧有一个大×；右侧补列步骤有认可斜线。",
        review="原式与金额20在数学上成立，仍按明确红叉保留教师批改记录；疑点可能与未先列出超出里程有关，但不把猜测当成教师文字或算术错误。圈2是同一叉题的定位强调，不另计圈改。", fmt="word_problem")

    p = paper(31, 28, "三年级第一学期数学导学单 (9)-(10) —— 角的初步认识① / 角的初步认识②", 3)
    section(p, "导学单(9) ★ 在下方空白处画一个角，并标出它的顶点和两条边。", 1, 0, 1, 1,
            slash=1, question=1, style="geometry", features=("geometry_diagrams",))
    section(p, "导学单(9) ★★ 下面说法对吗？对的在括号里打‘✓’，错的打‘×’。", 2, 2, 0, 2, slash=2, style="true_false")
    section(p, "导学单(9) ★★★ 填一填（填序号）。", 1, 1, 0, 1, slash=1,
            style="geometry", features=("geometry_diagrams",))
    section(p, "导学单(10) ★ 填空。", 2, 2, 0, 3, slash=3, page=2, features=("geometry_diagrams",))
    section(p, "导学单(10) ★★ 判断（正确的打‘✓’，错误的打‘×’）。", 3, 3, 0, 3, slash=3, page=2, style="true_false")
    section(p, "导学单(10) ★★★ 动脑筋。", 1, 1, 0, 3, slash=3, page=2,
            style="geometry", features=("geometry_diagrams",))
    add(31, 1, "1", "在下方空白处画一个角，并标出它的顶点和两条边。",
        "画了一个向左张开的角；交会点右侧写‘顶点’，上、下两条线旁分别写‘边’。",
        "画两条从同一点出发的直边构成角，在公共端点处明确标注‘顶点’，并分别标注两条‘边’。",
        ["先确定一个公共端点。", "从该点向两个不同方向画出直边。", "把‘顶点’明确指向公共端点，并为两条边分别标注‘边’。"],
        "角的顶点和两条边及图形标注", [105, 341, 478, 439], page=1, mark="red_question",
        note="教师圈出‘并标出它的顶点和两条边’，旁写红色?；作图区另有一条认可斜线。",
        review="即使图中可见顶点、边的铅笔标签，教师问号仍须保留为Seed。问号未附文字说明，不武断认定缺标、边长或张口方向错误；红圈是问号关联的指令强调，不重复计圈改。",
        diagram=dict(kind="angle_figure", vertices=[], description="原学生图的两条边在右侧公共点相交，向左上和左下张开；顶点标签在交点右侧，两条边分别有标签。用于练习时应留白供重新作图与标注。"), fmt="geometry")

    p = paper(32, 39, "三年级第一学期数学导学单 (11)-(12) —— 三角形与四边形① / 三角形与四边形②", 3)
    section(p, "导学单(11) ★ 填一填（在课本P31找一找）。", 2, 2, 0, 6, slash=6)
    section(p, "导学单(11) ★★ 辨一辨（对的打‘✓’，错的打‘×’）。", 3, 3, 0, 3, slash=3, style="true_false")
    section(p, "导学单(11) ★★★ 数一数。", 1, 1, 0, 1, slash=1, style="geometry", features=("geometry_diagrams",))
    section(p, "导学单(12) ★ 填一填。", 3, 3, 0, 3, slash=3, page=2)
    section(p, "导学单(12) ★★ 辨一辨（对的打‘✓’，错的打‘×’）。", 3, 3, 0, 3, slash=3, page=2, style="true_false")
    section(p, "导学单(12) ★★★ 想一想（填‘一定’‘可能’或‘不可能’）。", 2, 2, 0, 2,
            slash=2, page=2, columns=2, style="geometry", features=("geometry_diagrams",))

    p = paper(33, 38, "三年级第一学期数学导学单 (13)-(14) —— 用一位数除① / 用一位数除②", 4)
    section(p, "导学单(13) ★ 填一填，算一算。", 2, 2, 0, 4, slash=4)
    section(p, "导学单(13) ★★ 选一选：把正确字母填入括号中。", 1, 1, 0, 1, slash=1, style="choice")
    section(p, "导学单(13) ★★★ 解决问题。", 1, 1, 0, 2, slash=2, style="word_problem")
    section(p, "导学单(14) ★ 圈一圈，填一填。", 1, 0, 1, 5, slash=3, cross=1, circle=1,
            page=2, features=("geometry_diagrams",))
    section(p, "导学单(14) ★★ 算一算，填一填。", 2, 2, 0, 6, slash=6, page=2, style="calculation")
    section(p, "导学单(14) ★★★ 想一想。（括号里填选项前的字母）", 1, 1, 0, 1, slash=1,
            page=2, style="choice", features=("vertical_templates",))
    add(33, 4, "1", "圈一圈，填一填。图中有5捆铅笔（每捆10支）和2支单支铅笔。52支铅笔4人平分。先分整捆：40÷4＝（ ），每人分到（ ）捆。再分单支：12÷4＝（ ），每人分到（ ）支。",
        "图中未见分组圈线；40÷4填10，每人分到填10捆（末位受红笔覆盖）；12÷4填3，每人分到填3支。",
        "先圈出4捆用于整捆分配，每人1捆；剩下1捆拆为10支，与2支合为12支。四空依次为10、1、3、3，每人共13支。",
        ["先把4个整捆平均分给4人，每人1捆，也就是10支，所以40÷4＝10。",
         "余下1捆拆开，加上原有2支，共12支。", "12÷4＝3，每人再得3支；合计10＋3＝13支。",
         "按指令在图中圈出用于先分整捆的4捆，并区分剩余待拆的一捆和2支。"],
        "两位数除以一位数的分步分配、捆与支的单位对应", [563, 245, 978, 409],
        extra={"red_circle_correction": 1}, correction="‘每人分到（ ）捆’右侧另写1，旁有红色括弧状笔迹。",
        note="教师红圈‘圈一圈’以提醒漏圈；‘每人分到’的整捆数处有叉状订正，右侧另写1；其余三处有认可斜线。",
        transcription="单独的1颜色偏灰，按铅笔补写保留；旁边红笔像括弧或短斜笔，不作为另一个错误标记或认可斜线。",
        review="同一题同时有漏圈指令的红圈和整捆数量的红叉，合并为一个错误Seed；raw_error_marks分别保留1个×与1处圈改。图上未见学生圈组，不把红圈指令误当作已经完成圈图。")

    Registry([Paper.from_dict(p) for p in papers.values()],
             [Seed.from_dict(s) for group in seeds.values() for s in group])
    return papers, seeds


if __name__ == "__main__":
    papers, seeds = build()
    for n, p in papers.items():
        (ROOT / "data/papers" / f"paper_{n}.json").write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (ROOT / "data/seeds" / f"paper_{n}_seeds.json").write_text(json.dumps(seeds[n], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Created papers 29–33 (Batch 3B).")
