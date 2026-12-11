"""Reviewed upright spreads 21–24. Correct tasks are counts/layout only.

Boxes refer to the original 1024 x 768 photographs. Enlargements cannot
recover detail absent from those originals; obscured digits stay uncertain.
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from math_seed_bank.registry import Registry
from math_seed_bank.corpus_paths import source_image_path
from math_seed_bank.schema import ERROR_MARKS, MARKS, Paper, Seed

# heading, questions, correct, wrong, triangle-only, slots, /, check, x, 又,
# question mark, triangle, circle/inline correction (legacy mark order).
SECTIONS = {
    21: [
        ("一、填一填。", 10, 2, 8, 0, 15, 14, 1, 5, 5, 0, 0, 1),
        ("二、判断。（对的打‘√’，错的打‘×’）", 3, 3, 0, 0, 3, 3, 0, 0, 0, 0, 0, 0),
        ("三、选择。（将正确答案的字母编号填入括号内）", 3, 3, 0, 0, 3, 3, 0, 0, 0, 0, 0, 0),
    ],
    22: [
        ("一、竖式计算。", 4, 3, 1, 0, 4, 7, 0, 1, 0, 0, 0, 0),
        ("二、递等式计算（能巧算的要巧算）。", 3, 1, 2, 0, 3, 1, 0, 2, 0, 0, 0, 0),
        ("三、填空。", 9, 9, 0, 0, 9, 9, 0, 0, 0, 0, 0, 0),
        ("四、选择正确答案的序号。", 2, 2, 0, 0, 2, 2, 0, 0, 0, 0, 0, 0),
        ("五、应用题（两步式题须综合算式，并用递等式计算）。", 4, 3, 1, 0, 4, 8, 0, 1, 0, 0, 0, 0),
        ("六、思维广场。", 1, 0, 1, 0, 2, 0, 0, 1, 0, 0, 0, 0),
    ],
    23: [
        ("一、计算。", 15, 14, 1, 0, 15, 17, 0, 1, 0, 0, 0, 0),
        ("二、填空。", 14, 13, 1, 0, 14, 14, 0, 1, 0, 0, 0, 0),
        ("三、选择（填正确答案的序号）。", 4, 4, 0, 0, 4, 4, 0, 0, 0, 0, 0, 0),
        ("四、应用题。", 3, 0, 3, 0, 4, 4, 0, 2, 0, 0, 0, 1),
        ("五、思维广场。", 1, 1, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0),
    ],
    24: [
        ("一、填空。", 15, 14, 1, 0, 20, 16, 0, 1, 0, 0, 0, 0),
        ("二、选择（填正确答案的序号）。", 5, 5, 0, 0, 5, 5, 0, 0, 0, 0, 0, 0),
        ("三、应用题。", 3, 1, 2, 0, 5, 7, 0, 2, 0, 0, 0, 0),
    ],
}
TITLES = {
    21: "三年级第一学期第五单元课堂练习Ⅱ①",
    22: "三年级第一学期第六单元课堂练习Ⅰ①",
    23: "三年级第一学期第七单元课堂练习Ⅰ①",
    24: "三年级第一学期第七单元课堂练习Ⅲ①",
}
# page, continuation, columns, presentation, features
LAYOUTS = {
    21: [(1, 2, 1, "fill_blanks", ["inline_boxes", "table_callout"]),
         (2, None, 1, "true_false", []),
         (2, None, 1, "choice", ["geometry_diagrams", "table_callout"])],
    22: [(1, None, 4, "vertical_arithmetic", ["vertical_templates"]),
         (1, None, 3, "calculation", []), (1, None, 3, "fill_blanks", []),
         (1, None, 1, "choice", []), (1, 2, 1, "word_problem", []),
         (2, None, 1, "thinking", ["dashed_box", "smiley"])],
    23: [(1, None, 4, "calculation", ["vertical_templates"]),
         (1, None, 2, "fill_blanks", []), (2, None, 1, "choice", []),
         (2, None, 1, "word_problem", []), (2, None, 1, "thinking", ["smiley"])],
    24: [(1, None, 2, "fill_blanks", ["inline_boxes"]),
         (1, 2, 1, "choice", ["geometry_diagrams"]),
         (2, None, 1, "word_problem", ["route_diagram"])],
}


def build():
    papers, seeds = {}, {n: [] for n in SECTIONS}
    for n, rows in SECTIONS.items():
        sections = [dict(section_id=f"s{j}", section_title=h, question_count=q,
            correct_count=c, wrong_count=w, triangle_warning_count=t,
            answer_slot_count=slots, raw_mark_counts=dict(zip(MARKS, marks)))
            for j, (h, q, c, w, t, slots, *marks) in enumerate(rows, 1)]
        layouts = [dict(section_id=f"s{j}", page=page, continuation_page=cont,
            columns=cols, presentation=style, features=features)
            for j, (page, cont, cols, style, features) in enumerate(LAYOUTS[n], 1)]
        unit = 5 if n == 21 else 6 if n == 22 else 7
        papers[n] = dict(paper_id=f"paper_{n}", paper_title=TITLES[n],
            source_image=source_image_path(ROOT, n).relative_to(ROOT).as_posix(),
            unit_number=unit, unit_label=f"第{'五六七'[unit-5]}单元",
            counting_policy="numbered_leaf_tasks_v1", sections=sections,
            layout_format=dict(page_mode="two_page_spread", page_size="A4 portrait", page_count=2,
                header=dict(title=TITLES[n], completion_time_minutes={21: 15, 24: 20}.get(n),
                    identity_fields=["班级", "姓名", "学号"], title_alignment="center"),
                footer=["第1页", "第2页"], sections=layouts))

    def add(n, sec, q, stem, pencil, answer, steps, knowledge, fmt, box, *,
            mark="red_cross", page=1, correction=None, note="", transcription="",
            review="", raw=1, extra=None, diagram=None):
        p = papers[n]
        sid = f"paper_{n}_s{sec}_q{q}"
        marks = {m: raw if m == mark else 0 for m in ERROR_MARKS}
        marks.update(extra or {})
        seeds[n].append(dict(seed_id=sid, item_type="seed", parent_seed_id=sid,
            source_paper_id=p["paper_id"], source_paper_title=p["paper_title"],
            source_image=p["source_image"], unit_number=p["unit_number"], unit_label=p["unit_label"],
            section_id=f"s{sec}", section_title=p["sections"][sec-1]["section_title"],
            question_number=q, error_mark_type=mark, red_teacher_note=note, printed_stem=stem,
            pencil_student_answer=dict(original_wrong_answer=pencil, pencil_correction=correction,
                transcription_note=transcription), verified_correct_answer=answer,
            solution_steps=steps, knowledge_point=knowledge, question_format_type=fmt,
            evidence=dict(page=page, bbox=box, raw_error_marks=marks, review_note=review), diagram=diagram))

    add(21, 1, "2(2)", "单位换算：40 mm＋96 cm＝（ ）dm。", "100", "10",
        ["40 mm＝4 cm。", "4＋96＝100 cm＝10 dm。"], "长度单位换算与相加", "unit_conversion",
        [266, 184, 492, 225], correction="10（空右侧）", review="audit_21_0.png；横式括号上的两斜臂为一个×。只提取本错误小题。")
    add(21, 1, "3", "要使245×□的积是三位数，□里最大可填（ ）；要使178×□的积是四位数，□里最小可填（ ）。",
        "第一空4；第二空7。", "4；6",
        ["245×4＝980，245×5＝1225，最大填4。", "178×5＝890，178×6＝1068，最小填6。"],
        "积的位数与乘数取值范围", "fill_blanks", [59, 219, 460, 275], correction="6（第二空右侧）",
        review="同一编号任务保留两空；第二空一个×，订正旁一个√，不把订正归为正确题。")
    add(21, 1, "4", "乐乐计算一道除法题时，把除数8错看成6，计算结果是商34余4。正确的计算结果是（ ）。",
        "原空铅笔字被红叉覆盖，不能可靠辨认。", "商26余0（即26）",
        ["被除数为6×34＋4＝208。", "208÷8＝26。"], "根据商余关系还原被除数", "fill_blanks",
        [58, 274, 464, 333], correction="26（原空右侧）", review="audit_21_0.png；红笔括号强调铅笔订正26，不另计圈改。")
    add(21, 1, "5", "除法算式□23÷4，要使商是三位数且中间有0，□里可以填（ ）；要使商是两位数且末尾有0，□里可以填（ ）。",
        "两处原空均被红色又形叉遮住，原填数不能可靠辨认。", "4、8；1、3",
        ["商为三位数需□≥4；依次试算，423÷4＝105余3，823÷4＝205余3。",
         "商为两位数需□＜4；123÷4＝30余3，223÷4＝55余3，323÷4＝80余3。",
         "两位商末尾为0的是30和80，所以第二空应填1、3。"],
        "有余数除法与商中0的位置", "fill_blanks", [30, 327, 486, 393], mark="red_you_like", raw=2,
        correction="第一空旁4、8；第二空右侧1、3。",
        review="audit_21_details.png；两处都是有交叉尾笔的又形叉，不是△。")
    add(21, 1, "6", "竹子是世界上长得最快的植物之一，我们常用‘雨后春笋’来形容一些事物的快速成长。据欢欢测量，爷爷家后院的竹子2小时长高了7厘米，照这样的生长速度，竹子下午2:00高1米，到晚上6:00高（ ）厘米。在这段时间里，钟表的时针走过的角是（ ）角。",
        "高度原答被又形叉覆盖；角的原答为‘锐’。", "114厘米；钝角",
        ["下午2时到晚上6时经过4小时，是2小时的2倍。", "1米＝100厘米，100＋7×2＝114厘米。",
         "时针每小时转30°，4小时转120°，是钝角。"],
        "经过时间、长度换算与角的分类", "fill_blanks", [52, 382, 483, 534],
        mark="red_you_like", extra={"red_cross": 1}, correction="高度旁补三位数，末位不清；下方补写‘钝角’。",
        transcription="不根据核验结果倒推被遮原答或订正的末位数字。", review="audit_21_details.png；高度一处又形叉、角名一处×。")
    add(21, 1, "7", "请用24时记时法表示该餐厅营业时间表。（晚市一行：12时记时法为下午4:30～晚上9:00；24时记时法为________。）",
        "4:30～21:00", "16:30～21:00",
        ["下午4:30改为24时记时法：4＋12＝16，即16:30。", "晚上9:00为21:00。"],
        "12时与24时记时法转换", "table_fill", [81, 511, 495, 654], mark="red_circle_correction",
        correction="16:30～21:00（表格下方）", note="红圈圈出4:30～，并在该行下方作订正标记。",
        review="audit_21_1.png；圈、该行相连斜笔与订正提示计一次圈改，不拆成附加×。午市行仅计数，不留题干或答案。")
    shared = "下表是文具店三种文具的存货清单：铅笔208支，橡皮27块，直尺36把。为了吸引顾客，店家决定将10支铅笔、2块橡皮和3把直尺配成一个文具套装进行组合销售。"
    add(21, 1, "8(1)", shared + "据存货情况，最多可以配成（ ）组套装。",
        "原空数字被又形叉覆盖，不能可靠辨认。", "12组",
        ["208÷10＝20余8；27÷2＝13余1；36÷3＝12。", "三种文具必须同时够用，最多配12组。"],
        "配套问题与最少可配组数", "word_problem", [560, 52, 1000, 172], page=2,
        mark="red_you_like", correction="12（空右侧）", review="audit_21_2.png；不是△警示。")
    add(21, 1, "8(2)", shared + "配成套装后，还剩（ ）支铅笔。", "原空8；旁补16又被划叉。", "88支",
        ["可配套数为min(20，13，12)＝12组。", "208－10×12＝88支。"],
        "配套数量与剩余数量", "word_problem", [563, 54, 1000, 207], page=2,
        mark="red_you_like", extra={"red_cross": 1}, correction="88（右侧红括号内）",
        review="原空又形叉、补写16旁×各计一次；88为铅笔字，外括号为红笔。")

    add(22, 1, "3", "用竖式计算：9×240＝", "横式2160；竖式中240、×9及积的末尾0未按位对齐。", "2160",
        ["先算24×9＝216。", "240末尾有一个0，在216后补一个0得2160；竖式保持数位对齐。"],
        "整十数乘一位数与竖式对位", "vertical_arithmetic", [268, 149, 386, 242],
        note="圈出竖式右侧的0及其所在列，旁打×。", review="audit_22_0.png；横式正确仍须提取被批改的竖式，同一处红圈不另计圈改。")
    add(22, 2, "2", "用递等式计算：68＋32÷4。", "（68＋32）÷4＝100÷4＝25", "76",
        ["先算除法：32÷4＝8。", "68＋8＝76。"], "混合运算顺序", "calculation", [182, 250, 304, 337],
        review="圈第一步并打一个×，不能把叉的长斜臂当认可符号。")
    add(22, 2, "3", "用递等式计算（能巧算的要巧算）：360－175＋240－85。",
        "360＋240－（175＋85）＝360＋240－260＝600－260＝440", "340",
        ["360＋240＝600。", "175＋85＝260。", "600－260＝340。"], "加减法简便运算与退位减法", "calculation",
        [303, 250, 484, 341], review="结果440被圈，旁一个×；圈是叉的强调。")
    add(22, 5, "2", "超市运来125箱苹果，每箱8千克，卖出168千克后，还剩多少千克？",
        "125－168÷8＝125－21＝104（kg）；答：还剩104千克。", "832千克",
        ["先求总质量：125×8＝1000千克。", "再减去售出质量：1000－168＝832千克。"],
        "箱数与质量的单位对应、两步应用题", "word_problem", [548, 72, 993, 192], page=2,
        review="audit_22_2.png；104是剩余箱数，被当成千克数回答。")
    add(22, 6, "1", "一根长1米的木头，锯成同样长的小段，锯了4次正好锯完。每段长（ ）厘米。可以先画一画，再算一算，把你的想法写下来。",
        "填25；100÷4＝25（cm）；画了木头及锯痕。", "20厘米",
        ["锯4次得到4＋1＝5段。", "1米＝100厘米，100÷5＝20厘米。"],
        "锯木头的次数与段数", "thinking", [553, 376, 994, 538], page=2,
        correction="题末旁20；右下另画四条切线并写100÷（4＋1）＝20。",
        review="作答框内木头为学生铅笔草图，印刷框内原本空白，因此diagram为null，不把学生作图当印刷条件。")

    add(23, 1, "3(1)", "用递等式计算（能简便计算的要简便计算）：345－120＋64。",
        "345＋64－120＝410－120＝290", "289",
        ["345－120＝225。", "225＋64＝289。"], "加减混合计算与进位加法", "calculation",
        [70, 308, 235, 400], review="audit_23_0.png；410被圈并打一个×。")
    add(23, 2, "4", "小明一步长约5分米，走20步大约是（ ）米。", "100", "10",
        ["5×20＝100分米。", "10分米＝1米，100分米＝10米。"], "步长与长度单位转换", "unit_conversion",
        [76, 623, 453, 679], correction="10（右侧）", review="原空×与订正旁斜线分别保留。")
    add(23, 4, "1", "图书室有故事书236本，借出87本，还回45本，现在有多少本？",
        "236－87＋45＝194＋45＝239（本）；答：现在有239本。", "194本",
        ["借出后剩236－87＝149本。", "还回后有149＋45＝194本。"], "借还问题与退位减法", "word_problem",
        [552, 305, 986, 389], page=2, review="audit_23_2.png；错误在第一步236－87，不将中间数194当原最终答案。")
    add(23, 4, "2", "一套《数学故事》128元，买4套，付600元，应找回多少元？",
        "128×4＝512（元）；600－512＝188（元）；答：应找回188元。", "88元",
        ["4套总价128×4＝512元。", "600－512＝88元。"], "购物找零与连续退位减法", "word_problem",
        [553, 386, 995, 476], page=2, review="188被红圈，旁×，不额外计圈改。")
    add(23, 4, "3", "欢欢骑车每分钟行200米，8分钟行了多少米？合多少千米多少米？",
        "200×8＝1600（米）；1600m＝1km600m；只写‘答：合1千米600米’，漏答第一个问句。", "1600米；1千米600米",
        ["200×8＝1600米。", "1600米＝1000米＋600米＝1千米600米。", "分别回答两个问句。"],
        "路程计算、复名数换算与完整作答", "word_problem", [553, 473, 1002, 558],
        page=2, mark="red_circle_correction", correction="右侧补写‘8分钟行了1600米’。",
        note="红笔在第一问下划线，旁写‘答：’，并在补答下划线。",
        review="audit_23_3.png；红色答题提示与两条对应下划线是一次漏答订正。算式及第二问被认可仍保留本Seed。")

    add(24, 1, "4", "把下面长度按从短到长的顺序排列，在下面的横线上填编号。①3 dm 5 cm　②5 mm　③2 m 10 cm　④4 cm。____＜____＜____＜____。",
        "③＜①＜④＜②", "②＜④＜①＜③",
        ["换成厘米：①35厘米，②0.5厘米，③210厘米，④4厘米。", "0.5＜4＜35＜210，故②＜④＜①＜③。"],
        "统一单位后比较长度大小", "ordering", [79, 394, 495, 477], correction="右侧写②＜④＜①＜③。",
        review="audit_24_0.png；比较链整体一个×，不拆四个Seed。")
    add(24, 3, "2", "跑道一圈长400米，欢欢已经跑了3圈，再跑多少米正好是2千米？",
        "400×3＝1200（m）；2km＝2000m；2000－1200＝1800（m）；答：再跑1800米。", "800米",
        ["已跑400×3＝1200米。", "2千米＝2000米。", "2000－1200＝800米。"],
        "长度单位统一与退位减法", "word_problem", [550, 365, 991, 507], page=2,
        review="audit_24_2.png；1800被圈且有×，圈仅强调该错误。")
    add(24, 3, "3", "欢欢家、小明家和学校在一条直线上。欢欢家距离学校3千米，小明家距离学校1000米。画出欢欢家所有可能的位置，并计算欢欢家和小明家之间的距离。（图中小明家在学校左侧，两点相距1000米。）",
        "在直线两侧各标‘欢欢家’；写第一种3＋1＝4（km），第二种3km。", "两种位置；与小明家相距4千米或2千米。",
        ["1000米＝1千米。", "欢欢家在学校右侧时，与小明家相距3＋1＝4千米。",
         "欢欢家在学校左侧时，在小明家左侧，相距3－1＝2千米。", "在学校左右两侧各距学校3千米处标出欢欢家。"],
        "同一直线上同侧与异侧两点间距离", "word_problem", [551, 493, 998, 718], page=2,
        review="两处欢欢家与解答均为铅笔，图中的固定印刷标记只有小明家、学校和1000米。第二种3km被圈打×；第一种认可斜线保留。",
        diagram=dict(kind="number_line", vertices=[[0.4, 0.5], [0.6, 0.5]],
            description="一条水平直线；小明家在左、学校在右，两固定点下用括线标1000米。欢欢家的位置留给学生画。"))

    pp = {n: Paper.from_dict(p).to_dict() for n, p in papers.items()}
    ss = {n: [Seed.from_dict(s).to_dict() for s in group] for n, group in seeds.items()}
    Registry([Paper.from_dict(p) for p in pp.values()], [Seed.from_dict(s) for g in ss.values() for s in g])
    return pp, ss


def main():
    papers, seeds = build()
    for n, p in papers.items():
        for directory, name, value in (("papers", f"paper_{n}.json", p),
                ("seeds", f"paper_{n}_seeds.json", seeds[n])):
            (ROOT / "data" / directory / name).write_text(
                json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(p["paper_id"], json.dumps(Paper.from_dict(p).counts, ensure_ascii=False))
    review = dict(status="finalized", coordinate_space="Original upright 1024 x 768 photographs",
        counting_notes=[
            "Top-corner red 订/grade marks and blue stamps are not question marks and are excluded.",
            "Separate unit-fill sentences and conversion expressions are leaf tasks. Multiple blanks in a single numbered prose task remain one task. Explicit 8①/② on paper_21 are separate tasks.",
            "paper_21 s1: q1=1 task/2 slots, q2=2/2, q3=1/2, q4=1/1, q5=1/2, q6=1/2, q7=1/2, q8=2/2. Table q7 is one numbered task with two answer rows; only the flagged row is transcribed.",
            "paper_21 q5 and q6 have looped cursive crosses with crossing tails, not triangle-only warnings. q8(2) also has a cross on the pencil attempt16.",
            "paper_21 q7: circled4:30～ and associated row feedback count as one correction intervention; the corrected row has an acceptance slash. Do not count linked red pen segments independently.",
            "paper_22 s3: three independent unit sentences plus six conversion expressions=9 tasks. Thinking task has an answer blank and a drawing/explanation field=2 slots. Printed thinking box is blank; pencil sketches are not source diagrams.",
            "paper_23 s1: eight direct calculations, three vertical calculations, four combined calculations=15 tasks. s2: four unit sentences, six conversions, three comparisons, one word blank=14 tasks. s4 q3 has two requested answers and one inline omission correction.",
            "paper_24 s1: four unit sentences, six conversion expressions, three comparisons, one ordering chain, one word blank=15 tasks/20 slots. Ordering has four slots; two conversions each have two blanks. s3 q3 requests a drawing and two possible distances=3 slots.",
            "Raw correct marks include separate acceptance on intermediate/corrected work. Circles emphasizing an already crossed-out result are not additional correction marks.",
            "All four titles omit 数学. Dot patterns and bookshelf are correct-only; retain generic geometry layout features, never their stems or answers. Only the flagged printed straight-line task needs a new diagram kind.",
        ], papers=[dict(paper_id=p["paper_id"], counts=Paper.from_dict(p).counts,
            seed_ids=[s["seed_id"] for s in seeds[n]]) for n, p in papers.items()])
    (ROOT / "outputs/crops").mkdir(parents=True, exist_ok=True)
    (ROOT / "outputs/crops/paper_21_24_review.json").write_text(
        json.dumps(review, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
