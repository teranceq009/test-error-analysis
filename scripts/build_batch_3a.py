"""Reviewed photos 25, 26, 33, 32, 31; correct tasks retain counts only.

Photo 25 supplements paper_24. Build from the preceding reviewed builder,
not the current JSON, so re-running never duplicates its third page.
"""
import json
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from math_seed_bank.corpus_paths import source_image_path
from math_seed_bank.schema import ERROR_MARKS, MARKS, Paper, Seed
from math_seed_bank.registry import Registry


def build():
    old_papers, old_seeds = runpy.run_path(str(ROOT / "scripts/build_batch_21_24.py"))["build"]()
    papers, seeds = {24: old_papers[24]}, {24: old_seeds[24]}

    def source(number):
        return source_image_path(ROOT, number).relative_to(ROOT).as_posix()

    def section(p, title, q, correct, wrong, warnings, slots, slash=0, check=0,
                cross=0, triangle=0, circle=0, *, page=1, cont=None, columns=1,
                style="fill_blanks", features=()):
        sid = f"s{len(p['sections']) + 1}"
        p["sections"].append(dict(section_id=sid, section_title=title,
            question_count=q, correct_count=correct, wrong_count=wrong,
            triangle_warning_count=warnings, answer_slot_count=slots,
            raw_mark_counts=dict(zip(MARKS, (slash, check, cross, 0, 0, triangle, circle)))))
        p["layout_format"]["sections"].append(dict(section_id=sid, page=page,
            continuation_page=cont, columns=columns, presentation=style, features=list(features)))

    def paper(n, photo, title, unit, guide=False):
        papers[n] = dict(paper_id=f"paper_{n}", paper_title=title, source_image=source(photo),
            unit_number=unit, unit_label="第二单元" if unit == 2 else "第七单元",
            counting_policy="numbered_leaf_tasks_v1", sections=[],
            layout_format=dict(page_mode="two_page_spread", page_size="A4 portrait", page_count=2,
                header=dict(title=title, completion_time_minutes=None if guide else 20,
                    identity_fields=["班级", "姓名", "学号"], title_alignment="center"),
                footer=[] if guide else ["第1页", "第2页"], sections=[]))
        if guide:
            papers[n]["layout_format"]["document_type"] = "guide_sheet"
        seeds[n] = []
        return papers[n]

    def add(n, sec, q, stem, pencil, answer, steps, knowledge, box, *, page=1,
            mark="red_cross", raw=1, extra=None, correction=None, note="",
            transcription="", review="", diagram=None, fmt="fill_blanks"):
        p = papers[n]
        sid = f"paper_{n}_s{sec}_q{q}"
        marks = {m: raw if m == mark else 0 for m in ERROR_MARKS}
        marks.update(extra or {})
        seeds[n].append(dict(seed_id=sid, item_type="seed", parent_seed_id=sid,
            source_paper_id=p["paper_id"], source_paper_title=p["paper_title"],
            source_image=p.get("page_images", {}).get(str(page), p["source_image"]),
            unit_number=p["unit_number"], unit_label=p["unit_label"], section_id=f"s{sec}",
            section_title=p["sections"][sec-1]["section_title"], question_number=q,
            error_mark_type=mark, red_teacher_note=note, printed_stem=stem,
            pencil_student_answer=dict(original_wrong_answer=pencil, pencil_correction=correction,
                transcription_note=transcription), verified_correct_answer=answer,
            solution_steps=steps, knowledge_point=knowledge, question_format_type=fmt,
            evidence=dict(page=page, bbox=box, raw_error_marks=marks, review_note=review), diagram=diagram))

    p = papers[24]
    p["page_images"] = {"1": p["source_image"], "2": p["source_image"], "3": source(25)}
    p["layout_format"].update(page_mode="multi_page", page_count=3, footer=["第1页", "第2页", "第3页"])
    section(p, "四、思维广场。", 1, 0, 1, 0, 2, cross=2, page=3,
            style="thinking", features=("dashed_box", "smiley", "geometry_diagrams"))
    add(24, 4, "1", "为使学生的校园生活更有趣，学校开设了手工课程。欢欢要把四张1分米长的纸条粘在一起，黏合的部分长1厘米（如下图）。粘好后纸条长（ ）厘米。先看看图想一想，再算一算，把你的想法写下来。（印刷图仅画两张纸条，每张标1分米，重叠处标1厘米。）",
        "空内填34；框内写1dm＝10cm、10×4－3＝34（cm）。",
        "依文字：四张顺次黏合且每处重叠1厘米，长37厘米；依两张图示：长19厘米。原题文字与图示不一致，不能给出无条件唯一答案。",
        ["1分米＝10厘米。", "四张纸条总长40厘米，顺次连接有3处重叠，40－3＝37厘米；原算式10×4－3的值不是34。",
         "按印刷图的两张纸条，20－1＝19厘米，与批改旁19一致。"],
        "黏合纸条问题：重叠次数与长度单位换算", [85, 78, 494, 381], page=3, raw=2,
        correction="下方另写1dm＝10cm、10×2－1＝19（cm）。",
        note="空格附近及框内计算处各一个×；批改旁写19。",
        transcription="按用户复核记录批改旁19；照片中19颜色偏灰，执笔者仅凭本图不能完全确定。原答34及等式照录，不将37写成学生订正。",
        review="第3页归入paper_24；两个×属于同一道题。保留四张文字、两张印刷图与教师口径的冲突。",
        diagram=dict(kind="paper_strip_overlap", vertices=[], description="印刷图只有两张横放纸条，分别标1分米；中间重叠1厘米。不要补画成四张。"), fmt="word_problem")

    p = paper(25, 26, "三年级第一学期第七单元课堂练习Ⅳ①", 7)
    section(p, "一、解决问题。", 6, 4, 2, 0, 6, slash=14, cross=2,
            cont=2, style="word_problem", features=("route_diagram",))
    add(25, 1, "1", "学校进行课外实践活动，三年级去了398人，比二年级多去了119人。二年级和三年级一共去了多少人？",
        "398－119＋398＝279＋398＝675（人）；答：二年级和三年级一共去了675人。", "677人",
        ["二年级去了398－119＝279人。", "两年级共279＋398＝677人。"], "两步加减应用题及进位加法",
        [84, 193, 469, 324], correction="279＋398旁另有竖排数字，字迹不清，未据此判为已订正。",
        review="最终675被圈并打×；已认可的中间步骤有一条斜线，圈与×不重复计错误。", fmt="word_problem")
    add(25, 1, "5", "某市出租车起步费是14元（包含3公里），超出3公里后按每公里3元计费，每次还需要加收附加2元燃油费。小海一家去郊游，乘出租车行驶了30公里，他们要付多少元？",
        "30－3＝27（公里）；27×（3＋2）＝135；17＋135＝152（元）；答：他们要付152元。", "97元",
        ["超出起步里程30－3＝27公里。", "超出部分收费27×3＝81元。", "起步费和每次只收一次的燃油附加费合计14＋81＋2＝97元。"],
        "分段计费与一次性附加费", [565, 252, 963, 401], page=2,
        transcription="第三行首数看作17，末数152；不是将不清晰笔迹替换为印刷起步费14。", fmt="word_problem")

    p = paper(26, 33, "三年级第一学期第七单元课堂练习Ⅲ②", 7)
    section(p, "一、填空。", 13, 9, 4, 0, 17, slash=17, cross=4, cont=2,
            features=("inline_boxes", "route_diagram"))
    section(p, "二、选择（填正确答案的字母）。", 3, 3, 0, 0, 3, slash=5, page=2, style="choice")
    add(26, 1, "1(1)", "单位换算：3 km＋20 m＝（ ）m。", "320", "3020米",
        ["3千米＝3000米。", "3000＋20＝3020米。"], "千米与米的换算", [92, 198, 299, 253], correction="上方另写3020。")
    add(26, 1, "1(2)", "单位换算：203 m－200 dm＝（ ）m。", "187", "183米",
        ["200分米＝20米。", "203－20＝183米。"], "分米与米的换算", [285, 207, 473, 252], correction="右侧另写183。")
    add(26, 1, "3", "每个鱼缸最多养5条金鱼，32条金鱼至少要（ ）个鱼缸。", "5", "7个",
        ["32÷5＝6……2。", "6个鱼缸装不下剩余2条，至少要6＋1＝7个。"], "有余数除法中的进一法", [95, 285, 466, 321],
        correction="空格旁有重写笔迹，似7；与原5及红×重叠。", transcription="原5可辨；订正数字受覆盖，不作为完全清晰的读数。")
    add(26, 1, "7", "□÷△＝88……6，△最小是（ ），此时□是（ ）。", "△填7；□原答受红×遮挡，不能完整辨认。", "△＝7，□＝622",
        ["除数必须大于余数6，最小除数为7。", "被除数＝88×7＋6＝616＋6＝622。"], "余数小于除数及被除数的求法", [96, 435, 463, 477],
        correction="右侧另写622。", review="第一空7被斜线认可；第二空被×并订正。整句两空按一题计，不虚构被遮挡的原答。")

    p = paper(27, 32, "三年级第一学期数学导学单 (1)-(2) —— 一位数乘整十数、整百数 / 一位数乘两位数", 2, True)
    section(p, "导学单(1) ★ 算一算。", 2, 2, 0, 0, 6, slash=7, style="calculation")
    section(p, "导学单(1) ★★ 填一填。", 8, 7, 1, 0, 10, slash=8, cross=1, columns=3, features=("inline_boxes",))
    section(p, "导学单(1) ★★★ 综合应用。", 1, 1, 0, 0, 1, slash=3, style="word_problem")
    section(p, "导学单(2) ★ 圈一圈，算一算。", 1, 0, 1, 0, 5, slash=3, circle=1, page=2, style="calculation")
    section(p, "导学单(2) ★★ 选一选：把正确的序号填入括号中。", 1, 1, 0, 0, 1, slash=1, page=2, style="choice")
    section(p, "导学单(2) ★★★ 填一填。", 2, 0, 0, 2, 6, triangle=2, page=2, columns=2, style="vertical_arithmetic", features=("inline_boxes", "vertical_templates"))
    add(27, 2, "3", "在方框里填上合适的数：600×□＝4200。", "700", "7",
        ["方框内应填4200÷600＝7。", "检验600×7＝4200。"], "整百数乘一位数的逆运算", [359, 453, 498, 490])
    add(27, 4, "1", "圈一圈，算一算：25×3＝□。在左图中圈出计算的第一步。第一步：20×3＝60；第二步：____＝□；____＝□。（左图为3组，每组2捆十根与5根单根小棒。）",
        "把左图全部成捆小棒圈成一组，全部单根小棒另圈成一组；算式填写25×3＝75、5×3＝15、60＋15＝75。", "第一步只圈3组各2捆（共6捆十根）；第二步5×3＝15，60＋15＝75。",
        ["25分成20和5。", "计算第一步20×3时应圈出6捆十根，单根小棒留给第二步。", "5×3＝15，60＋15＝75。"],
        "两位数乘一位数的分配计算及图式对应", [579, 232, 953, 360], page=2, mark="red_circle_correction",
        note="红笔圈出说明中的‘第一步’并划线强调该指令；计算部分有认可斜线。",
        review="两处铅笔大圈与教师重申‘第一步’分层记录。红圈、关联下划线算一次纠正，不把纯计算正确部分单列成错题。", fmt="calculation")
    add(27, 6, "1", "竖式填一填：4□×7＝□□2。", "填成46×7＝162。", "46×7＝322；三个方框依次填6、3、2。",
        ["个位乘7的积末位是2，个位只能是6。", "6×7＝42，写2进4；4×7＋4＝32。", "所以46×7＝322。"],
        "乘法竖式进位与数字谜", [578, 523, 728, 609], page=2, mark="red_triangle_warning", fmt="vertical_arithmetic")
    add(27, 6, "2", "竖式填一填：□6×□＝1□2。", "填成46×7＝162。",
        "共有7组：56×2＝112，66×2＝132，76×2＝152，86×2＝172，96×2＝192，16×7＝112，26×7＝182。",
        ["个位6乘一位数末位为2，乘数只能是2或7。", "乘2且积在100至199之间：被乘数可为56、66、76、86、96。",
         "乘7且积在100至199之间：被乘数可为16、26。", "每组都满足□6×□＝1□2；46×7＝322不符合百位1。"],
        "有约束的乘法竖式数字谜与多解", [745, 510, 850, 607], page=2, mark="red_triangle_warning", fmt="vertical_arithmetic",
        review="原印刷是□6×□＝1□2，不强制与左题填相同数字；保留全部合法解。")

    p = paper(28, 31, "三年级第一学期数学导学单 (3)-(4) —— 一位数乘两位数 / 一位数乘三位数①", 2, True)
    section(p, "导学单(3) ★ 想一想。", 1, 1, 0, 0, 2, slash=1, style="thinking", features=("dashed_box",))
    section(p, "导学单(3) ★★ 解决问题。", 1, 1, 0, 0, 1, slash=4, style="word_problem", features=("table_callout",))
    section(p, "导学单(4) ★ 根据乘法竖式的算理算法，填一填。", 1, 0, 1, 0, 8, slash=3, cross=2, triangle=1,
            page=2, style="vertical_arithmetic", features=("inline_boxes", "vertical_templates"))
    section(p, "导学单(4) ★★ 判断：对的打‘✓’，错的打‘×’。", 4, 4, 0, 0, 4, slash=4, page=2, style="true_false")
    section(p, "导学单(4) ★★★ 竖式谜。", 2, 2, 0, 0, 7, slash=2, page=2, columns=2, style="vertical_arithmetic", features=("inline_boxes", "vertical_templates"))
    add(28, 3, "1", "根据乘法竖式的算理算法填一填：□□□×3＝9□□。积的个位箭头对应2×3；十位箭头对应10×（ ）；百位箭头对应（ ）×（ ）。",
        "上方填312；积写9□6（十位字形模糊）；右侧10×括号内及百位乘法两空有铅笔填写，被红×覆盖，不能逐字确读。", "312×3＝936；右侧填10×3、300×3（括号依次为3、300、3）。",
        ["个位2×3＝6。", "十位上的1表示10，10×3＝30，积的十位为3。", "百位上的3表示300，300×3＝900。", "900＋30＋6＝936。"],
        "一位数乘三位数的位值与部分积", [580, 297, 966, 453], page=2, raw=2, extra={"red_triangle_warning": 1},
        note="题首一个△，右侧10×（ ）与百位乘法处各一个×；右侧重写10×（3）、（300）×（3）并有认可斜线。",
        transcription="红笔覆写遮住原数字，保留可辨312及个位6，不将教师补写当成学生原答。",
        review="一道题含△和两个×，归wrong_count一次，triangle_warning_count不再增加；保留原始△计数。", fmt="vertical_arithmetic")

    models = [Paper.from_dict(p) for p in papers.values()]
    seed_models = [Seed.from_dict(s) for group in seeds.values() for s in group]
    Registry(models, seed_models)
    return papers, seeds


if __name__ == "__main__":
    papers, seeds = build()
    for n, p in papers.items():
        (ROOT / "data/papers" / f"paper_{n}.json").write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (ROOT / "data/seeds" / f"paper_{n}_seeds.json").write_text(json.dumps(seeds[n], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Updated paper_24 and created papers 25–28.")
