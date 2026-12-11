"""Manually reviewed final spreads: photos 37, 36, 27, 35, 34, in that order.

Correct tasks retain aggregate counts only. Red marks on corrections do not
erase the original task classification. Run this builder to reproduce 34–38.
"""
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
            unit_number=unit, unit_label={4: "第四单元", 5: "第五单元", 6: "第六单元"}[unit],
            counting_policy="numbered_leaf_tasks_v1", sections=[],
            layout_format=dict(page_mode="two_page_spread", page_size="A4 portrait", page_count=2,
                header=dict(title=title, completion_time_minutes=None,
                    identity_fields=["班级", "姓名", "学号"], title_alignment="center"),
                footer=[], sections=[], document_type="guide_sheet"))
        papers[n], seeds[n] = p, []
        return p

    def section(p, title, q, correct, wrong, slots, slash=0, cross=0,
                question=0, circle=0, triangle=0, warnings=0, *, page=1,
                columns=1, style="fill_blanks", features=()):
        sid = f"s{len(p['sections']) + 1}"
        p["sections"].append(dict(section_id=sid, section_title=title,
            question_count=q, correct_count=correct, wrong_count=wrong,
            triangle_warning_count=warnings, answer_slot_count=slots,
            raw_mark_counts=dict(zip(MARKS, (slash, 0, cross, 0, question, triangle, circle)))))
        p["layout_format"]["sections"].append(dict(section_id=sid, page=page,
            continuation_page=None, columns=columns, presentation=style, features=list(features)))

    def add(n, sec, q, stem, pencil, answer, steps, knowledge, box, *, page=1,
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

    p = paper(34, 37, "三年级第一学期数学导学单 (15)-(16) —— 倍② / 倍③", 4)
    section(p, "导学单(15) ★ 填一填。", 2, 1, 1, 5, slash=3, cross=1)
    section(p, "导学单(15) ★★ 看图列式计算。", 1, 1, 0, 3, slash=2, features=("geometry_diagrams",))
    section(p, "导学单(15) ★★★ 解决问题。", 1, 0, 1, 2, slash=3, cross=1, style="word_problem")
    section(p, "导学单(16) ★ 填一填。", 2, 2, 0, 6, slash=4, page=2)
    section(p, "导学单(16) ★★ 连一连：把线段图和对应的算式连起来。", 2, 2, 0, 2,
            slash=1, page=2, style="matching", features=("geometry_diagrams",))
    section(p, "导学单(16) ★★★ 想一想，填一填。", 2, 1, 1, 4, slash=4, cross=2, page=2)
    add(34, 1, "1", "8的5倍就是（ ）个（ ）的和，是（ ）。",
        "第一组括号处写成4个8（首个数受红叉覆盖）；最后填40。", "5个8的和；40",
        ["8的5倍表示5个8相加。", "8×5＝40。"], "倍的意义：几个几", [86, 310, 389, 368],
        note="第一组括号有红叉，上方补写‘5个8’；40旁有认可斜线。",
        transcription="第一个铅笔数形似4，被红笔覆盖，不能完全确读。",
        review="两个相邻括号共同组成‘几个几’，仍是一道题；红字5个8是同一次红叉订正，不另计圈改。")
    add(34, 3, "1", "果园里有梨树45棵，苹果树的棵数是梨树的6倍。苹果树和梨树一共有多少棵？",
        "只列45×6＝270，未求两种树的总数。", "315棵",
        ["苹果树有45×6＝270（棵）。", "两种树一共有270＋45＝315（棵）。"],
        "倍数应用：先求比较量，再求两量和", [88, 555, 465, 726], fmt="word_problem",
        correction="下方补列45×6＝270（棵），270＋45＝315（棵），并写一共有315棵的答句。",
        note="原乘法结果处红叉，问句有红下划线；后补两步计算及答句有三条认可斜线。")
    add(34, 6, "2", "水果店里苹果的重量是梨的6倍。如果苹果有96千克，那么梨有（ ）千克。算式：________。",
        "梨填56千克，算式96÷6＝56（千克）。", "16千克；96÷6＝16（千克）",
        ["苹果是梨的6倍，求梨要用苹果重量除以6。", "96÷6＝16，梨有16千克。"],
        "已知几倍量求一倍量与除法计算", [550, 629, 977, 735], page=2,
        extra={"red_cross": 2}, correction="下方改填16，并重写96÷6＝16（千克）。",
        note="填数与算式结果各有一个×，算式的6附近另有圈状强调；下方两处订正有认可斜线。",
        review="同一小题两处×合为一个Seed，圈出的错误结果用于定位同一叉题，不另计独立圈改。")

    p = paper(35, 36, "三年级第一学期数学导学单 (17)-(18) —— 用一位数除三位数① / 用一位数除三位数②", 4)
    section(p, "导学单(17) ★ 想一想，画一画。", 1, 1, 0, 2, slash=1, features=("geometry_diagrams",))
    section(p, "导学单(17) 记录总算式。", 1, 0, 1, 3, question=1, style="calculation")
    section(p, "导学单(17) ★★ 横式计算。", 3, 3, 0, 6, slash=3)
    # 15 digit boxes in the vertical + 6 factor blanks in the three products.
    section(p, "导学单(17) ★★★ 竖式计算。", 1, 1, 0, 21, slash=4,
            style="vertical_arithmetic", features=("vertical_templates", "inline_boxes"))
    section(p, "导学单(18) ★ 填一填。", 2, 2, 0, 2, slash=2, page=2)
    section(p, "导学单(18) ★★ 以下计算，正确的打‘✓’，错误的打‘×’，并改正。", 2, 2, 0, 4,
            slash=4, page=2, columns=2, style="vertical_arithmetic", features=("dashed_box",))
    section(p, "导学单(18) ★★★ 根据6□2÷3填空，再写出相应竖式。", 2, 0, 2, 4,
            cross=2, page=2, columns=2, style="vertical_arithmetic")
    add(35, 2, "1", "欢欢和乐乐在分手工纸，平均每人能分到几张？图中有2个百、3个十和4个一。通过上面的分一分，你能将每一步分的过程，对应用算式记录下来吗？总算式：____÷____＝____。",
        "234÷2＝47。", "234÷2＝117，每人117张。",
        ["2个百平均分给2人，每人100张。", "3个十平均分，每人先分10张，余1个十。",
         "余下的1个十与4个一合为14，14÷2＝7。", "100＋10＋7＝117，所以234÷2＝117。"],
        "三位数除以一位数的位值与分步分配", [75, 312, 452, 516], mark="red_question",
        note="总算式47右侧有红色?；下方横式、竖式中的正确分步另有认可斜线。",
        review="红问号虽小仍单独保留；不因邻近的正确竖式117而覆盖原总式47。",
        diagram=dict(kind="place_value_blocks", vertices=[], hundreds=2, tens=3, ones=4, recipients=2,
            description="原图用两个方框表示2个百、三根短线表示3个十、四个点表示4个一；右边有欢欢、乐乐两个分配栏。图中不预填每人的分配结果。"), fmt="calculation")
    add(35, 7, "1", "根据6□2÷3填空，再在下方空白处写出相应竖式。要使商中间有0，□里可以填（ ）。",
        "括号可辨为0、1，末尾受红叉覆盖；未见完整的相应竖式。", "0、1、2；602÷3＝200……2，612÷3＝204，622÷3＝207……1。",
        ["6÷3＝2，百位除尽，十位不够商1时商0。", "十位数字须小于3，所以可以填0、1、2。",
         "相应竖式分别计算602、612、622除以3，保留余数2、0、1。"],
        "商中间有0的条件及有余数除法", [554, 555, 765, 709], page=2,
        correction="下方另补1、2（字迹较淡），未补完整竖式。",
        transcription="原括号末尾不可完全确读，不把可见的0、1认作完整答案。", fmt="vertical_arithmetic")
    add(35, 7, "2", "根据6□2÷3填空，再在下方空白处写出相应竖式。要使商末尾只有一个0，□里可以填（ ）。",
        "括号写0、3、6、9（中间部分受叉覆盖）；未见完整的相应竖式。", "3、6、9；632÷3＝210……2，662÷3＝220……2，692÷3＝230……2。",
        ["商末位为0，需要除到个位时不够商1。", "个位2小于3，且十位必须除尽，所以十位可填0、3、6、9。",
         "填0得到200，末尾有两个0，不符合‘只有一个0’。", "排除0，留下3、6、9，逐一写竖式并保留余数2。"],
        "商末尾只有一个0与余数的位值分析", [766, 563, 981, 723], page=2,
        correction="下方补写3、6、9。", transcription="原填0清晰，后续数字被红叉部分覆盖，结合残笔记录并保留不确定性。", fmt="vertical_arithmetic")

    p = paper(36, 27, "三年级第一学期数学导学单 (19)-(20) —— 单价、数量、总价① / 单价、数量、总价②", 4)
    section(p, "导学单(19) ★ 选一选：把正确字母填入括号中。", 2, 1, 1, 4, slash=4, cross=2, style="choice")
    section(p, "导学单(19) ★★ 连一连。", 4, 4, 0, 4, slash=1, style="matching")
    section(p, "导学单(20) ★ 填一填。", 2, 0, 1, 7, slash=5, cross=1, circle=1,
            triangle=1, warnings=1, page=2)
    section(p, "导学单(20) ★★ 选一选：把正确字母填入括号中。", 1, 1, 0, 1, slash=1, page=2, style="choice")
    section(p, "导学单(20) ★★★ 想一想，写一写。", 1, 0, 1, 3, slash=7, circle=1,
            page=2, style="word_problem", features=("table_callout",))
    add(36, 1, "1", "学校买了5箱同样的矿泉水，每箱36元。根据已知条件，这题的单价是（ ），总价是（ ）。A. 每瓶3元；B. 每箱36元；C. 5箱180元。",
        "单价填3，总价填160（第一空字形也可能为字母，受红叉遮挡）。", "B、C；单价每箱36元，总价5箱180元。",
        ["本题以一箱为一个计量单位，每箱36元是单价，选B。", "总价36×5＝180（元），选C。"],
        "单价与总价的含义及按选项字母作答", [121, 289, 489, 358], extra={"red_cross": 2},
        correction="右侧补写B、C，各有认可斜线。", transcription="第一空似3/B，第二空可辨160；不把右侧订正当作原答。")
    add(36, 3, "1", "买4个保温杯一共92元，每个保温杯多少元？想：要求单价，用（ ）÷（ ）。列式：92÷4＝（ ）（元）。",
        "填总价、数量，列式92÷4＝23（元）。", "总价÷数量；92÷4＝23（元）。",
        ["单价＝总价÷数量。", "92÷4＝23，所以每个保温杯23元。"],
        "单价＝总价÷数量", [588, 323, 952, 382], page=2, mark="red_triangle_warning",
        note="‘用’与公式首空附近有红△，公式及结果另有认可斜线。",
        review="算式与结果数学上正确，按明确△留作警示Seed；不臆测△具体提醒哪一处书写。")
    add(36, 3, "2", "乐乐带48元买酸奶，每盒酸奶6元。48元是（ ），6元是（ ），可以求：（ ）。列式：________。",
        "48元填总价，6元填单价；‘可以求’处填价（受叉遮挡），列48÷6＝8元。",
        "总价、单价、数量；48÷6＝8（盒）。",
        ["48元是总价，每盒6元是单价。", "数量＝总价÷单价，所以48÷6＝8（盒）。"],
        "由总价和单价求数量及结果单位", [551, 382, 963, 440], page=2,
        extra={"red_circle_correction": 1}, note="‘可以求’空红叉，旁补‘数量’；结果单位元被红圈并补‘盒’。",
        review="求的量有一处叉，结果单位另有一处圈改，按两次干预记录原始符号，同一小题只建一个Seed。")
    add(36, 5, "1", "下面4种课外读物，（ ）单价最高、（ ）最低。甲《海洋探秘》2套200元；乙《昆虫记》4套320元；丙《航空之谜》4套288元；丁《恐龙王国》1套200元。写出你的想法。",
        "填丁最高、丙最低，分别求出甲100元、乙80元、丙72元、丁200元，原说明未写比较关系。",
        "丁最高、丙最低；200＞100＞80＞72（元/套）。",
        ["甲200÷2＝100，乙320÷4＝80，丙288÷4＝72，丁200÷1＝200。",
         "比较单价：200＞100＞80＞72，故丁最高、丙最低。"],
        "按统一数量求单价并比较、说明理由", [579, 542, 961, 729], page=2, mark="red_circle_correction",
        correction="下方补写200＞100＞80＞72，并有认可斜线。",
        note="教师在原计算下方用红笔写‘比较’，要求补充比较过程。",
        review="最高/最低选择与四个单价均正确；入库缘由是教师明确要求补写比较关系的行内订正，不将红字‘比较’误记为×。", fmt="word_problem")

    p = paper(37, 35, "三年级第一学期数学导学单 (21)-(22) —— 制作作息时间表 / 制作月历牌①", 5)
    section(p, "导学单(21) ★ 填一填，用24时记时法表示。", 4, 3, 1, 4, slash=3, cross=1, columns=2)
    section(p, "导学单(21) ★★ 用24时记时法表示钟面上的时刻。", 3, 3, 0, 3,
            slash=3, columns=3, features=("geometry_diagrams",))
    section(p, "导学单(21) ★★★ 看图填一填。", 2, 1, 1, 3, slash=2, cross=1, triangle=1,
            features=("table_callout",))
    # The one unnumbered calendar table is one task with 36 response cells.
    section(p, "导学单(22) ★ 查找以下3年的每个月的天数，并完成下列表格。", 1, 1, 0, 36,
            slash=1, page=2, features=("table_callout",))
    section(p, "导学单(22) ★★ 根据上面的表格信息填空。", 3, 1, 2, 7, slash=4, cross=2, page=2)
    section(p, "导学单(22) ★★★ 请你分别计算2024年和2025年的天数。", 2, 2, 0, 4,
            slash=4, page=2, columns=2, style="calculation")
    add(37, 1, "4", "填一填，用24时记时法表示：晚上11时半（ ）。", "22:30", "23:30",
        ["晚上11时的24时记时法为11＋12＝23时。", "保留30分，得23:30。"],
        "普通记时法转换为24时记时法", [302, 375, 452, 422])
    add(37, 3, "1", "图示文具店营业时间为9:00—21:00。文具店的营业时间是上午（ ）到晚上（ ）。",
        "上午填9:00，晚上填21:00。", "上午9时到晚上9时。",
        ["9:00是上午9时。", "21:00转成普通记时法：21－12＝9，即晚上9时。"],
        "营业时间与两种记时法的表达对应", [187, 585, 456, 661],
        extra={"red_triangle_warning": 1}, correction="下方补写9:00，前有△形提醒。",
        note="晚上21:00处红叉；下方△旁写9:00，保留同题警示。",
        transcription="△及9:00颜色较淡；9:00按下方补写保留，不与原空21:00混淆。",
        review="一题有×和△，按一个错误Seed计题，原始符号分别记录；△不另增加triangle_warning_count。时间牌已完整转入题干，无需另造钟面。")
    add(37, 5, "1", "有31天的月份分别是（ ）月，称为（ ）月。",
        "月份列表可辨1、3、5、7、8、9、11（后部受叉覆盖）；名称填大月。",
        "1、3、5、7、8、10、12月；大月。",
        ["1、3、5、7、8、10、12月各有31天。", "这些月份叫大月，注意8月以后为10月、12月。"],
        "大月的月份及天数", [550, 398, 967, 460], page=2,
        correction="上方补写1、3、5、7、8、10、12。",
        note="原月份列表后部有红叉；大月名称有认可斜线，上方另写更正后的月份。",
        transcription="原列表末尾被红笔覆盖，按可辨笔迹记录，不把上方完整列表当作原答。")
    add(37, 5, "2", "有30天的月份分别是（ ）月，称为（ ）月。",
        "月份列表写4、6、9、11，9、11附近被红叉覆盖；名称填小月。",
        "4、6、9、11月；小月。",
        ["4、6、9、11月各有30天。", "这些月份叫小月；逐项写清9、11，避免连写造成误读。"],
        "小月的月份及清楚列举", [550, 446, 965, 491], page=2,
        note="月份后半部有明确红叉，左端补红括号；小月名称有认可斜线。",
        transcription="4、6清晰，后半部受叉覆盖，形似9、11，无法仅凭此照片判定数字本身是否写错。",
        review="按明确红叉保留，即使可辨月份与标准答案相符，也不推断教师因何判错；红括号与同一次列表批改关联，不另算圈改。")

    p = paper(38, 34, "三年级第一学期数学导学单 (23)-(24) —— 长方形、正方形的周长① / 长方形、正方形的周长②", 6)
    section(p, "导学单(23) ★ 判断：黑线表示图形周长的就在括号里打‘✓’。", 5, 5, 0, 5,
            slash=2, style="true_false", features=("geometry_diagrams",))
    section(p, "导学单(23) ★★ 选一选。", 2, 2, 0, 2, slash=2, style="choice")
    section(p, "导学单(23) ★★★ 解决问题。", 1, 0, 1, 1, cross=1,
            style="geometry", features=("geometry_diagrams",))
    section(p, "导学单(24) ★ 选一选。", 2, 2, 0, 3, slash=3, page=2, style="choice", features=("geometry_diagrams",))
    section(p, "导学单(24) ★★ 解决问题。", 1, 0, 1, 2, cross=2,
            page=2, style="geometry", features=("geometry_diagrams",))
    add(38, 3, "1", "一个长方形可以分成两个一样大的正方形。已知正方形的边长是15厘米，原来长方形的周长是（ ）厘米。",
        "30", "90厘米",
        ["两正方形并排组成长方形，长15×2＝30厘米，宽15厘米。", "周长（30＋15）×2＝90厘米。"],
        "两个相同正方形拼成长方形的周长", [77, 603, 445, 680],
        note="30处有红叉，图左侧有红字更正（形似90，受笔迹覆盖）。",
        diagram=dict(kind="perimeter_shape", vertices=[[0, 0], [1, 0], [1, .5], [0, .5]],
            edge_labels=[dict(edge=1, text="15 cm")], internal_segments=[[[.5, 0], [.5, .5]]],
            description="两个边长相同的正方形水平并排，外框为长宽比2:1的长方形，中间竖直虚线为分界；只标正方形边长15厘米，不预标周长答案。"), fmt="geometry")
    add(38, 5, "1", "求右图的周长。（单位：厘米）图形下部是宽12、高6的长方形，中间上凸部分高4，左右台阶的水平长度各为3。",
        "右下列（12＋6）×2＝36（cm）；左下另列12－（3×2）＝6、（4＋6）×2＝20、（12＋6）×2＝36、36＋20－6＝50（部分笔迹较淡）。",
        "44厘米",
        ["图形总高为6＋4＝10厘米。", "横向外边长度合计12×2＝24厘米，纵向外边长度合计10×2＝20厘米。",
         "周长24＋20＝44厘米，也可列（12＋6＋4）×2＝44（厘米）。"],
        "阶梯图形周长的平移与外边求和", [554, 606, 995, 750], page=2,
        extra={"red_cross": 2}, note="右下36与左下分拆算法各有一个红叉，未见认可的最终订正。",
        transcription="左下部分算式受阴影和淡笔影响，按可辨内容记录；核验答案独立按印刷尺寸计算。",
        diagram=dict(kind="perimeter_shape",
            vertices=[[0, 5/6], [1, 5/6], [1, 1/3], [.75, 1/3], [.75, 0], [.25, 0], [.25, 1/3], [0, 1/3]],
            edge_labels=[dict(edge=0, text="12"), dict(edge=1, text="6"), dict(edge=2, text="3"),
                         dict(edge=5, text="4"), dict(edge=6, text="3")], internal_segments=[],
            description="八边阶梯外框：底边12；左右下部竖边高6；左右水平肩部各3；上凸部分竖边高4。4标在上凸左竖边，不能当成顶端横边。尺寸均为厘米。"), fmt="geometry")

    Registry([Paper.from_dict(p) for p in papers.values()],
             [Seed.from_dict(s) for group in seeds.values() for s in group])
    return papers, seeds


if __name__ == "__main__":
    papers, seeds = build()
    for n, p in papers.items():
        (ROOT / "data/papers" / f"paper_{n}.json").write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (ROOT / "data/seeds" / f"paper_{n}_seeds.json").write_text(json.dumps(seeds[n], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Created papers 34–38 (Batch 3C).")
