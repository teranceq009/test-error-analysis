"""Human-reviewed papers 17–20; correct tasks retain counts and layout only.

Evidence boxes use the original 1024 x 768 upright spreads. The paper 17
pending record is rebuilt by the preceding batch, then completed here.
The new correction mark is counted once per distinct feedback intervention,
not once per pen stroke, bracket, or associated underline.
"""
from copy import deepcopy
import json
import runpy
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from math_seed_bank.registry import Registry
from math_seed_bank.corpus_paths import source_image_path
from math_seed_bank.schema import ERROR_MARKS, MARKS, Paper, Seed

# heading, questions, correct, wrong, triangle-only, slots, /, check, x, 又,
# question mark, triangle, circle/inline correction. Keep legacy mark order.
SECTIONS = {
    18: [
        ("一、填空。", 7, 6, 1, 0, 15, 14, 0, 2, 0, 0, 0, 0),
        ("二、判断。（对的打‘√’，错的打‘×’）", 3, 3, 0, 0, 3, 3, 0, 0, 0, 0, 0, 0),
        ("三、解决问题。（列综合算式，并用递等式计算）", 2, 0, 2, 0, 4, 7, 0, 2, 0, 0, 0, 2),
    ],
    19: [
        ("一、直接写出得数。", 11, 11, 0, 0, 11, 11, 0, 0, 0, 0, 0, 0),
        ("二、递等式计算。", 3, 2, 1, 0, 3, 3, 0, 1, 0, 0, 0, 0),
        ("三、填空。", 5, 3, 2, 0, 8, 3, 4, 4, 0, 0, 1, 0),
        ("四、判断。（对的打‘√’，错的打‘×’）", 3, 3, 0, 0, 3, 3, 0, 0, 0, 0, 0, 0),
        ("五、解决问题。（列综合算式，并用递等式计算）", 3, 2, 1, 0, 3, 4, 0, 1, 0, 0, 0, 0),
    ],
    20: [
        ("一、直接写出得数。", 15, 14, 1, 0, 15, 14, 0, 1, 0, 0, 0, 0),
        ("二、竖式计算。（打‘*’的要验算）", 3, 2, 1, 0, 3, 5, 0, 1, 0, 0, 0, 0),
        ("三、递等式计算。（能简便的要简便计算）", 6, 4, 2, 0, 6, 4, 0, 2, 0, 0, 0, 0),
        ("四、列综合算式计算。", 2, 0, 2, 0, 2, 0, 0, 2, 0, 0, 0, 0),
    ],
}
TITLES = {
    18: "三年级第一学期第五单元课堂练习Ⅰ①",
    19: "三年级第一学期第五单元课堂练习Ⅰ②",
    20: "三年级第一学期第七单元课堂练习Ⅱ①",
}
# page, continuation, columns, presentation, features
LAYOUTS = {
    18: [(1, 2, 1, "fill_blanks", ["thought_cloud", "table_callout"]),
         (2, None, 1, "true_false", []),
         (2, None, 1, "word_problem", ["geometry_diagrams"])],
    19: [(1, None, 4, "arithmetic", []),
         (1, None, 3, "calculation", []),
         (1, 2, 1, "fill_blanks", []),
         (2, None, 1, "true_false", []),
         (2, None, 1, "word_problem", [])],
    20: [(1, None, 4, "arithmetic", []),
         (1, None, 3, "vertical_arithmetic", ["vertical_templates"]),
         (1, None, 3, "calculation", []),
         (2, None, 1, "word_problem", [])],
}


def build():
    previous_papers, previous_seeds = runpy.run_path(
        str(ROOT / "scripts/build_batch_15_17.py"))["build"](include_pending_17=True)
    p17 = deepcopy(previous_papers[17])
    p17["sections"][0].update(correct_count=2, wrong_count=1)
    p17["sections"][0]["raw_mark_counts"]["red_circle_correction"] = 1
    p17["sections"][1].update(question_count=5, wrong_count=4, answer_slot_count=7)
    p17["sections"][1]["raw_mark_counts"].update(
        red_slash=3, red_check=2, red_circle_correction=1)
    papers = {17: p17}
    seeds = {17: deepcopy(previous_seeds[17])}
    for n, rows in SECTIONS.items():
        sections = [dict(section_id=f"s{j}", section_title=h, question_count=q,
                         correct_count=c, wrong_count=w, triangle_warning_count=t,
                         answer_slot_count=slots, raw_mark_counts=dict(zip(MARKS, marks)))
                    for j, (h, q, c, w, t, slots, *marks) in enumerate(rows, 1)]
        layouts = [dict(section_id=f"s{j}", page=page, continuation_page=cont,
                        columns=cols, presentation=style, features=features)
                   for j, (page, cont, cols, style, features) in enumerate(LAYOUTS[n], 1)]
        number = 7 if n == 20 else 5
        label = "第七单元" if n == 20 else "第五单元"
        papers[n] = dict(paper_id=f"paper_{n}", paper_title=TITLES[n],
            source_image=source_image_path(ROOT, n).relative_to(ROOT).as_posix(),
            unit_number=number, unit_label=label, counting_policy="numbered_leaf_tasks_v1",
            sections=sections, layout_format=dict(page_mode="two_page_spread",
                page_size="A4 portrait", page_count=2, header=dict(title=TITLES[n],
                    completion_time_minutes=20 if n == 20 else None,
                    identity_fields=["班级", "姓名", "学号"], title_alignment="center"),
                footer=["第1页", "第2页"], sections=layouts))
        seeds[n] = []

    def add(n, sec, q, stem, pencil, answer, steps, knowledge, fmt, box, *,
            mark="red_cross", page=1, correction=None, note="", transcription="",
            review="", raw=1, triangles=0):
        p = papers[n]
        sid = f"paper_{n}_s{sec}_q{q}"
        marks = {m: raw if m == mark else 0 for m in ERROR_MARKS}
        if triangles:
            marks["red_triangle_warning"] = triangles
        seeds[n].append(dict(seed_id=sid, item_type="seed", parent_seed_id=sid,
            source_paper_id=p["paper_id"], source_paper_title=p["paper_title"],
            source_image=p["source_image"], unit_number=p["unit_number"], unit_label=p["unit_label"],
            section_id=f"s{sec}", section_title=p["sections"][sec-1]["section_title"],
            question_number=q, error_mark_type=mark, red_teacher_note=note, printed_stem=stem,
            pencil_student_answer=dict(original_wrong_answer=pencil,
                pencil_correction=correction, transcription_note=transcription),
            verified_correct_answer=answer, solution_steps=steps, knowledge_point=knowledge,
            question_format_type=fmt, evidence=dict(page=page, bbox=box,
                raw_error_marks=marks, review_note=review), diagram=None))

    add(17, 1, "2",
        "下面问题中，可以用368÷8这个算式解决问题的有（ ）个。①学校购买了8张一样的椅子花了368元，每张椅子多少元？②一名电信工人一分钟能背368个号码，8分钟可以背多少个号码？③图书馆购买了368本故事书，故事书是科技书的8倍，科技书有多少本？④水果店购进了一批水果，其中苹果有368千克，西瓜是苹果的8倍，西瓜有多少千克？A.4 B.3 C.2 D.1",
        "题干括号内填2；D.1上方另写铅笔C。", "2个，选C（①、③）。",
        ["①每张价格为368÷8；③科技书本数为368÷8。",
         "②、④均求8倍，应使用368×8。", "共2个，选C。"],
        "除法的平均分与已知几倍数求一倍数", "choice", [84, 285, 490, 489],
        mark="red_circle_correction", note="题干右侧红笔写（1）。",
        review="依据p17_sec1_q2.jpg与原图：原空为铅笔2、D.1上方为铅笔C；选项附近有一条红斜线，右侧另有红笔（1）。红笔改值与数学核验不一致，仍按可见行内订正提取，不能把红笔1当正确答案，也不能因斜线而归为正确题。")
    item = {'printed_stem': '三年级做的藏书票，是五年级的4倍，三年级做了几张？（五年级同学制作了264张藏书票。）',
     'pencil_student_answer': {'original_wrong_answer': '264×4＝1056（袋）；答：三年级做了1056袋。',
                               'pencil_correction': '张（原单位右侧）',
                               'transcription_note': '红圈圈出袋，张为铅笔补写，括号为红笔。'},
     'verified_correct_answer': '1056张',
     'solution_steps': ['264×4＝1056（张）。', '藏书票的计数单位应为张。'],
     'bbox': [580, 246, 965, 325]}
    add(17, 2, "1(2)", item["printed_stem"],
        item["pencil_student_answer"]["original_wrong_answer"], item["verified_correct_answer"],
        item["solution_steps"], "倍数关系与计数单位", "word_problem", item["bbox"],
        page=2, mark="red_circle_correction",
        correction=item["pencil_student_answer"]["pencil_correction"],
        transcription=item["pencil_student_answer"]["transcription_note"],
        note="圈出单位袋，旁加红括号。",
        review="独立的一处单位订正：红圈与旁加括号共同计1个red_circle_correction；张为铅笔补写。没有独立×、又、?或△。")

    add(18, 1, "2",
        "一年中有（ ）个大月，分别是（ ）；一年中有（ ）个小月，分别是（ ）；2月有（ ）天或（ ）天。",
        "大月7个，列表写1、3、5、7、8、10、12；小月4个，列表写4、6、9、11（末尾被红笔覆盖）；2月写29天或28天。",
        "7个大月：1月、3月、5月、7月、8月、10月、12月；4个小月：4月、6月、9月、11月；2月28天或29天。",
        ["大月有31天，共7个月。", "小月有30天，共4个月。", "2月平年28天、闰年29天；按月份名称完整书写列表。"],
        "大小月、二月天数及月份的完整书写", "fill_blanks", [81, 172, 498, 269],
        raw=2, correction="右侧补写1月、3月、5月、7月、8月、10月、12月；下方补写4月、6月、9月、11月。",
        transcription="原列表基本可辨数字；末尾受红叉覆盖，不能由补写的11月反推末位原笔形。",
        review="放大paper_18_month_lists.png可见两个原列表末端各有一个红叉（长斜笔是叉的一臂），补写列表外有红括号并各有认可斜线。已辨数字基本正确，不臆造月份概念错误；按显式红叉保留。两个原叉不另算正确斜线或圈改。")
    add(18, 3, "1",
        "4个茶农在采茶，平均每人采16斤，一共可以采多少斤茶叶？将这些茶叶一盒装2斤，8盒装一箱，可以装多少箱？（列综合算式，并用递等式计算）",
        "16×4÷2÷8＝64÷2÷8＝32÷8＝4（斤）；答句写可以装4箱；未单列首问的采茶总斤数答句。",
        "一共64斤茶叶，可以装4箱。",
        ["4×16＝64（斤），先回答采茶总量。", "16×4÷2÷8＝64÷2÷8＝32÷8＝4（箱）。", "两个问句分别作答，并对应使用斤、箱。"],
        "两级包装、完整作答与单位", "word_problem", [549, 273, 966, 440],
        page=2, mark="red_circle_correction", raw=2,
        correction="补写4×16＝64（斤）及答句；算式单位旁补写箱。",
        note="首问下划线并提示补答（红字字形似补：，即题示的少：遗漏订正）；圈出末单位斤，旁加括号。",
        review="无独立×/又/?。补答首问为1处行内订正；斤→箱为另一处圈改，共2个red_circle_correction，合为同一编号题的1个Seed、2个答位。两处下划线不另算符号；四条认可斜线分别落在原计算、原答句及补写算式、补答句。")
    add(18, 3, "2",
        "学校开设乐高课程，商店里有两个套装。王老师带3500元选购5套相同的乐高玩具，他选择的是（ ）套装（写字母）。A套688元/套，B套718元/套。我是这样想的：",
        "选A；688×5＝3400（元），3400＜3500；718×5＝3590（元），3590＞3500。",
        "选A；688×5＝3440＜3500，718×5＝3590＞3500。",
        ["688×5＝3440（元），3440＜3500，买A套够。", "718×5＝3590（元），3590＞3500，买B套不够。", "选择A套装，购买5套后剩60元。"],
        "三位数乘一位数、预算比较", "word_problem", [550, 434, 982, 720],
        page=2, raw=2,
        correction="页底另算688×5＝3040（元），3040＜3500；此订正仍错且又被红叉标出。",
        review="选择A与B套的计算比较有认可斜线；A原计算旁1叉、页底再算旁1叉，共2叉。相邻红圈只强调已打叉错误，不另计圈改。印刷盒图仅提供套餐与价格，相关条件已完整写入题干，无需新增diagram kind。")

    add(19, 2, "1", "432×8÷4", "432×2＝864", "864；按原式运算次序展开递等式。",
        ["432×8＝3456。", "3456÷4＝864。", "依本题递等式书写要求，写432×8÷4＝3456÷4＝864，避免未说明就跳步改式。"],
        "乘除混合运算与递等式过程", "calculation", [12, 238, 208, 353],
        correction="左侧另写432×8÷4＝432÷4×8＝108×8＝864。",
        note="跳步",
        review="原结果864在数学上正确，旁有红圈、红叉及跳步批注，仍按批改提取；左侧补写过程有1条认可斜线。圈与文字不另计圈改。")
    add(19, 3, "3",
        "每年下半年一定都是（ ）天，上半年的天数可能是（ ）天，也可能是（ ）天。",
        "原三空均写18开头的三位数，疑为183、184、183，末位分别被红叉覆盖。",
        "下半年184天；上半年181天或182天。",
        ["下半年：31＋31＋30＋31＋30＋31＝184（天）。", "平年上半年：31＋28＋31＋30＋31＋30＝181（天）。", "闰年二月多1天，上半年182天。"],
        "平闰年与上下半年天数", "fill_blanks", [94, 490, 506, 588],
        raw=3, correction="题旁依次补184、181、182，均有认可勾。",
        transcription="原答末位与红笔相叠，不依据旁边订正数字补全原答。",
        review="同一句三空按1题、3答位；每空原答1个红叉，共3叉，三处铅笔订正各有1个红勾。")
    add(19, 3, "5",
        "‘恐龙展’从6月28号开幕，共展出28天，在（ ）月（ ）日闭幕。",
        "月空写7（笔形似1）；日期空被红叉覆盖，疑为26。", "7月25日",
        ["开幕当天也算展出1天，6月28日至30日共3天。", "28－3＝25（天），余下25天在7月。", "7月25日为第28天，故当日闭幕。"],
        "跨月日期、包含起始日的天数计算", "fill_blanks", [580, 18, 1014, 109],
        page=2, triangles=1, correction="题上方补写7月25日闭幕，旁有△和认可勾。",
        transcription="日期原空被叉覆盖，26仅为疑读；补写日期清楚。",
        review="日期处1个红叉，题上订正前另有1个△；主分类red_cross，计1个错误Seed，triangle_warning_count不增加；raw_error_marks同时保留叉1、△1。订正旁的红勾计原始正确符号。")
    add(19, 5, "1",
        "同学们参加希望工程捐款，一、二、三年级共捐款878元，四、五年级各捐款554元，五个年级共捐款多少元？（列综合算式，并用递等式计算）",
        "554＋878＝1432（元）；答：五个年级共捐款1432元。", "1986元",
        ["四、五年级各捐554元，两年级共554×2＝1108（元）。", "554×2＋878＝1108＋878＝1986（元）。"],
        "各的含义与乘加应用题", "word_problem", [576, 304, 984, 427],
        page=2, review="打印条件各字被红圈强调，答句处1个红叉；圈不另算圈改。")

    add(20, 1, "3(3)", "35－35÷7＝", "0", "30",
        ["先算35÷7＝5。", "35－5＝30。"],
        "先除后减的混合运算顺序", "arithmetic", [300, 224, 397, 262],
        review="直接计算区按行、列定位，第三行第三式；0上1个红叉，不将长斜臂计正确符号。")
    add(20, 2, "2", "6×650＝（竖式计算）",
        "横式写3900；竖式列650×6，积写3900，乘数6与末尾0所在列被红圈强调。",
        "3900；竖式须按数位对齐。",
        ["650×6＝3900。", "常规竖式将6与650的个位0对齐，逐位相乘。", "若简算65×6＝390，则把6对齐65的个位5，最后在积末尾补0；须使计算过程与末尾0的位置一致。"],
        "末尾有0的乘法竖式与数位对齐", "vertical_arithmetic", [214, 329, 327, 421],
        transcription="照片可辨横式、积均为3900；圈内6和0的对齐位置是批改关注处，不能虚构错误乘积。",
        review="竖式旁1个红叉，横式数值正确仍按显式叉保留。圈属于该叉的强调，不另计圈改；叉的长斜臂不计正确斜线。")
    add(20, 3, "3", "804－5×104",
        "804－104×5＝700×5＝3500", "284",
        ["先算5×104＝520。", "804－520＝284。"],
        "乘减混合运算顺序", "calculation", [340, 450, 477, 540],
        review="首步把804－104先算，整行被圈且旁有1叉；圈不另计，叉的长斜臂不是正确斜线。")
    add(20, 3, "5", "432＋219＋168＋681",
        "432＋168＋（219＋681）＝432＋168＋300＝600＋300＝900", "1500",
        ["利用加法交换律、结合律，432＋168＝600。", "219＋681＝900。", "600＋900＝1500。"],
        "加法简便计算与进位加法", "calculation", [181, 546, 309, 646],
        review="把219＋681算成300被圈出，递等式旁1个红叉；仍仅1个Seed。")
    add(20, 4, "1", "3个6的和比3个6的积少多少？（列综合算式计算）",
        "3×6－（3＋6）＝3×6－9＝18－9＝9", "198",
        ["3个6的和为6＋6＋6＝18。", "3个6的积为6×6×6＝216。", "6×6×6－6×3＝216－18＝198。"],
        "几个数的和与积、相差关系", "word_problem", [567, 90, 871, 203],
        page=2, review="结果旁1个红叉，长斜臂不计正确符号。")
    add(20, 4, "2", "最小的三位数与最大一位数的积比2个9的积大多少？（列综合算式计算）",
        "100×9－2×9＝100×9－18＝900－18＝882", "819",
        ["最小三位数100，最大一位数9，积为100×9＝900。", "2个9的积为9×9＝81。", "100×9－9×9＝900－81＝819。"],
        "两个相同因数的积与几倍数的区别", "word_problem", [568, 211, 973, 340],
        page=2, review="2×9被红圈，旁1个红叉；圈是已打叉错误的强调，不另计圈改。")

    # Section/question sorting keeps the completed paper 17 items in printed
    # order without changing their permanent Seed IDs (all question numbers <10).
    seeds[17].sort(key=lambda s: (int(s["section_id"][1:]),
                                 s["question_number"]))
    normalized_papers = {n: Paper.from_dict(p).to_dict() for n, p in papers.items()}
    normalized_seeds = {n: [Seed.from_dict(s).to_dict() for s in group]
                        for n, group in seeds.items()}
    Registry([Paper.from_dict(p) for p in normalized_papers.values()],
             [Seed.from_dict(s) for group in normalized_seeds.values() for s in group])
    return normalized_papers, normalized_seeds


def main():
    papers, seeds = build()
    for n, paper in papers.items():
        for directory, name, value in (
            ("papers", f"paper_{n}.json", paper),
            ("seeds", f"paper_{n}_seeds.json", seeds[n]),
        ):
            (ROOT / "data" / directory / name).write_text(
                json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(paper["paper_id"], json.dumps(Paper.from_dict(paper).counts, ensure_ascii=False))
    review = dict(status="finalized", supersedes="outputs/crops/paper_17_pending_review.json",
        coordinate_space="Original upright 1024 x 768 spreads; crops are enlarged inspection aids.",
        counting_notes=[
            "A slash/check on original or corrected work does not override a primary error mark.",
            "Count one red_circle_correction per distinct feedback intervention; linked circle, brackets and underlines are not additional symbols.",
            "paper_18 s1: seven leaf tasks; slots 2+6+2+1+2+1+1=15. Calendar 5(1) asks for both weekday and date; milk-box choice is one selection slot.",
            "paper_18 s3: question 1 has two requested answers; question 2 has a choice and an explicit explanation field, four slots altogether.",
            "paper_19 s3: leap-year circling is one selection task; three blanks in question 3 remain one task; question 5 has two date blanks. Slots 1+1+3+1+2=8.",
            "paper_19 s3 q5 has a cross and a triangle: one primary error Seed, zero triangle-only tasks, both raw marks retained.",
            "Calendar and milk-box tasks on paper_18 have only acceptance marks, so their text and answers are not retained and no diagram kind is added. Toy-box price conditions are transcribed in the flagged problem's stem.",
        ],
        papers=[dict(paper_id=p["paper_id"], counts=Paper.from_dict(p).counts,
            sections=p["sections"], seed_index=[dict(seed_id=s["seed_id"],
                error_mark_type=s["error_mark_type"], raw_error_marks=s["evidence"]["raw_error_marks"],
                verified_correct_answer=s["verified_correct_answer"],
                review_note=s["evidence"]["review_note"]) for s in seeds[n]])
            for n, p in papers.items()])
    (ROOT / "outputs/crops").mkdir(parents=True, exist_ok=True)
    (ROOT / "outputs/crops/paper_17_20_review.json").write_text(
        json.dumps(review, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
