"""Human transcription of wrong/flagged tasks ONLY, reviewed against upright 01–09.

Correct-task contents must never be added to this script or the paper registry.
Coordinates refer to the entire upright photograph, not a cropped page.
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from math_seed_bank.corpus_paths import source_image_path
from math_seed_bank.schema import MARKS, ERROR_MARKS, Paper, Seed

SECTIONS = {
1: [("一、算得快。",10,7,3,0,10,7,0,3,0,0,0),
    ("二、把下列每组算式合并成综合算式。",3,2,0,1,3,3,0,0,0,0,1),
    ("三、用递等式计算。（能巧算的就巧算）",6,6,0,0,6,6,0,0,0,0,0),
    ("四、思维广场。",1,1,0,0,1,2,0,0,0,0,0)],
2: [("一、把下列每组算式合并成综合算式。",3,3,0,0,3,3,0,0,0,0,0),
    ("二、选择（填入正确答案前的字母）。",2,1,1,0,3,2,0,2,0,0,0),
    ("三、解决问题（列综合算式，并用递等式计算）。",3,2,1,0,3,5,1,0,0,1,0),
    ("四、思维广场。",1,1,0,0,1,1,0,0,0,0,0)],
3: [("一、把下面每组中的两个算式合并成一个综合算式。",3,3,0,0,3,3,0,0,0,0,0),
    ("二、竖式计算。",3,3,0,0,3,6,0,0,0,0,0),
    ("三、列综合式计算。",2,1,1,0,2,1,0,1,0,0,0),
    ("四、选择题。（填写正确答案前的序号）",3,3,0,0,3,3,0,0,0,0,0),
    ("五、解决问题（两步计算列综合算式，并用递等式计算）。",3,3,0,0,3,10,0,0,0,0,0),
    ("六、思维广场。",1,1,0,0,1,1,0,0,0,0,0)],
4: [("一、把下面每组中的两个算式合并成一个综合算式。",3,3,0,0,3,3,0,0,0,0,0),
    ("二、竖式计算。",4,3,1,0,4,6,0,1,0,0,0),
    ("三、递等式计算（能巧算的要巧算）。",4,2,2,0,4,3,0,2,0,0,0),
    ("四、列综合算式，并用递等式计算。",2,1,1,0,2,2,0,1,0,0,0),
    ("五、填空。",4,4,0,0,7,7,0,0,0,0,0),
    ("六、思维广场。",1,0,1,0,2,2,0,2,0,0,0)],
5: [("一、用竖式计算。",3,3,0,0,3,6,0,0,0,0,0),
    ("二、用递等式计算（能简便计算的要简便计算）。",4,4,0,0,4,4,0,0,0,0,0),
    ("三、填空。",11,9,2,0,15,15,0,2,0,0,0),
    ("三、选择（填正确答案的序号）。",4,4,0,0,4,4,0,0,0,0,0),
    ("四、应用题。",3,3,0,0,3,5,0,0,0,0,0)],
6: [("一、选择（在括号里填序号）。",2,1,1,0,4,4,0,1,0,0,0),
    ("二、解决问题（列综合算式，并用递等式计算）。",5,4,1,0,5,10,0,1,0,0,0),
    ("三、思维广场。",2,2,0,0,2,4,0,0,0,0,0)],
7: [("一、在圆圈里填“>”、“<”或“=”符号。",6,6,0,0,6,6,0,0,0,0,0),
    ("二、递等式计算（能巧算的要巧算）。",4,3,1,0,4,3,0,0,1,0,0),
    ("三、填空。",3,3,0,0,7,4,0,0,0,0,0),
    ("四、解决问题（两步计算列综合算式，并用递等式写出过程）。",3,3,0,0,3,6,0,0,0,0,0),
    ("五、思维广场。",1,1,0,0,1,3,0,0,0,0,0)],
8: [("一、添上小括号，使下面的算式成立。",3,3,0,0,3,3,0,0,0,0,0),
    ("二、连一连：下列这些算式的积是几。",5,5,0,0,5,1,0,0,0,0,0),
    ("三、竖式计算。",3,2,1,0,3,7,0,0,0,1,0),
    ("四、递等式计算。（能巧算的要巧算）",6,4,2,0,6,4,0,2,0,0,0),
    ("五、列式计算。",2,2,0,0,2,2,0,0,0,0,0),
    ("六、判断。（对的在括号内打“√”，错的打“×”）",3,2,1,0,3,3,0,0,1,0,0),
    ("七、思维广场。",1,1,0,0,1,1,0,0,0,0,0)],
9: [("一、填空。",3,2,1,0,5,5,0,2,0,0,0),
    ("二、判断（对的打“√”，错的打“×”）。",4,3,1,0,4,4,0,1,0,0,0),
    ("三、选择（填正确答案的序号）。",3,3,0,0,3,3,0,0,0,0,0),
    ("四、用三角尺上的直角比一比，下面的图形中各有几个直角，并给直角打上直角符号。",3,3,0,0,3,6,0,0,0,0,0),
    ("五、思维广场。",8,4,0,4,8,16,0,0,0,0,4)],
}

# (page, columns, presentation, features); no correct-question wording.
LAYOUTS = {
1:[(1,4,"arithmetic",[]),(1,3,"combined_expression",[]),(1,3,"calculation",[]),(1,1,"thinking",["dashed_box","smiley"])],
2:[(1,3,"combined_expression",[]),(1,1,"choice",[]),(1,2,"word_problem",[]),(2,1,"thinking",["dashed_box","smiley"])],
3:[(1,3,"combined_expression",[]),(1,3,"vertical_arithmetic",["vertical_templates"]),(1,2,"word_problem",[]),(1,1,"choice",["inline_boxes","vertical_templates"]),(2,1,"word_problem",["table_callout"]),(2,1,"thinking",["vertical_templates","smiley"])],
4:[(1,3,"combined_expression",[]),(1,4,"vertical_arithmetic",["vertical_templates"]),(1,2,"calculation",[]),(1,2,"word_problem",[]),(2,1,"fill_blanks",["inline_boxes"]),(2,1,"thinking",["vertical_templates","inline_boxes","thought_cloud","smiley"])],
5:[(1,3,"vertical_arithmetic",["vertical_templates"]),(1,4,"calculation",[]),(1,2,"fill_blanks",[]),(2,1,"choice",[]),(2,1,"word_problem",["route_diagram"])],
6:[(1,1,"choice",[]),(1,1,"word_problem",[]),(2,1,"thinking",["table_callout","smiley"])],
7:[(1,3,"fill_blanks",[]),(1,2,"calculation",[]),(1,2,"fill_blanks",["vertical_templates","inline_boxes"]),(1,1,"word_problem",[]),(2,1,"thinking",["table_callout","dashed_box","smiley"])],
8:[(1,3,"fill_blanks",[]),(1,5,"matching",[]),(1,3,"vertical_arithmetic",["vertical_templates"]),(1,3,"calculation",[]),(1,2,"word_problem",[]),(2,1,"true_false",[]),(2,1,"thinking",["geometry_diagrams","thought_cloud","smiley"])],
9:[(1,2,"fill_blanks",["geometry_diagrams"]),(1,1,"true_false",[]),(1,1,"choice",["geometry_diagrams"]),(2,3,"geometry",["geometry_diagrams"]),(2,3,"thinking",["geometry_diagrams","smiley"])],
}

TITLES={1:"三年级数学第一学期第一单元课堂练习Ⅰ②",2:"三年级数学第一学期第一单元课堂练习Ⅰ③",
3:"三年级数学第一学期第二单元课堂练习Ⅰ②",4:"三年级数学第一学期第二单元课堂练习Ⅱ①",
5:"三年级第一学期第三单元课堂练习Ⅰ②",6:"三年级数学第一学期第一单元课堂练习Ⅰ①",
7:"三年级数学第一学期第二单元课堂练习Ⅰ①",8:"三年级数学第一学期第二单元课堂练习Ⅰ③",
9:"三年级第一学期第三单元课堂练习Ⅲ①"}


def papers():
    records = {}
    for n, rows in SECTIONS.items():
        un = 1 if n in (1,2,6) else 3 if n in (5,9) else 2
        title = TITLES[n]
        source = source_image_path(ROOT, n)
        sections=[]
        for j,row in enumerate(rows,1):
            heading,q,c,w,t,slots,*marks=row
            sections.append(dict(section_id=f"s{j}",section_title=heading,question_count=q,correct_count=c,
                                 wrong_count=w,triangle_warning_count=t,answer_slot_count=slots,
                                 raw_mark_counts=dict(zip(MARKS,marks))))
        layout=[]
        for j,(page,cols,presentation,features) in enumerate(LAYOUTS[n],1):
            # Section 2 on paper 06 and section 4 on paper 07 continue onto page 2.
            layout.append(dict(section_id=f"s{j}",page=page,continuation_page=2 if (n,j) in ((6,2),(7,4)) else None,columns=cols,presentation=presentation,features=features))
        records[n]=dict(paper_id=f"paper_{n:02}",paper_title=title,source_image=source.relative_to(ROOT).as_posix(),
            unit_number=un,unit_label=f"第{'一二三'[un-1]}单元",counting_policy="numbered_leaf_tasks_v1",sections=sections,
            layout_format=dict(page_mode="single_page" if n==1 else "two_page_spread",page_size="A4 portrait",page_count=1 if n==1 else 2,
                header=dict(title=title,completion_time_minutes={4:20,9:15}.get(n),identity_fields=["班级","姓名","学号"],title_alignment="center"),
                footer=["1"] if n==1 else ["第1页","第2页"] if n in (5,9) else ["1","2"],sections=layout))
    return records


def main():
    ps=papers()
    seeds={n:[] for n in ps}

    def add(n,sec,q,mark,stem,pencil,answer,steps,knowledge,fmt,bbox,*,correction=None,note="",transcription="",raw=1,diagram=None,review=""):
        p=ps[n]; section=p["sections"][sec-1]
        sid=f"paper_{n:02}_s{sec}_q{q.replace('(','_').replace(')','').replace('.','_')}"
        seed=dict(seed_id=sid,item_type="seed",parent_seed_id=sid,source_paper_id=p["paper_id"],source_paper_title=p["paper_title"],
            source_image=p["source_image"],unit_number=p["unit_number"],unit_label=p["unit_label"],section_id=f"s{sec}",
            section_title=section["section_title"],question_number=q,error_mark_type=mark,red_teacher_note=note,
            printed_stem=stem,pencil_student_answer=dict(original_wrong_answer=pencil,pencil_correction=correction,transcription_note=transcription),
            verified_correct_answer=answer,solution_steps=steps,knowledge_point=knowledge,question_format_type=fmt,
            evidence=dict(page=p["layout_format"]["sections"][sec-1]["page"],bbox=bbox,raw_error_marks={m:raw if m==mark else 0 for m in ERROR_MARKS},review_note=review),diagram=diagram)
        Seed.from_dict(seed)
        seeds[n].append(seed)

    add(1,1,"5","red_cross","9＋99＋999＝","1067", "1107",["9＋99＝108","108＋999＝1107"],"连续加法与进位","arithmetic",[70,210,240,250],transcription="原答中间数字有叠笔，按可见笔迹读作1067；未将红叉当成数字。")
    add(1,1,"6","red_cross","19＋29＋59＝","87","107",["19＋29＝48","48＋59＝107"],"连续加法与进位","arithmetic",[245,208,410,251])
    add(1,1,"10","red_cross","237－150＋120＝","87","207",["237－150＝87","87＋120＝207"],"加减混合运算，避免漏算","arithmetic",[413,243,633,291])
    add(1,2,"3","red_triangle_warning","把4×8＝32、18＋32＝50合并成综合算式。","（18＋4×8）＝50","18＋4×8＝50",["把第二式中的32换成4×8。","乘法先算，无需在整个算式外加小括号。"],"合并算式与运算顺序","combined_expression",[440,311,705,411],note="无需小括号",review="同题有斜线认可数值，并有△警示格式；仅归入警示，不重复归为正确题。")
    add(2,2,"2","red_cross","3个3相加的结果是（ ），3个3相乘的结果是（ ）。A.6  B.9  C.12  D.27","第一空A；第二空B","第一空B（9）；第二空D（27）",["3＋3＋3＝9，选B。","3×3×3＝27，选D。"],"相加与相乘的区别","multiple_choice",[70,302,491,372],correction="第一空B；第二空D",raw=2)
    add(2,3,"2(2)","red_question","文具工厂生产一款新笔，6支笔装一盒，3盒装一箱。180支可以装几箱？","180÷6÷3＝30÷3＝10（箱）；答：180支可以装10箱。","10箱",["每箱6×3＝18支。","180÷（6×3）＝10（箱）。","或180÷6÷3＝10（箱）。"],"连续除法与包装问题","word_problem",[285,555,491,719],review="结果与过程均正确，但教师标有红色问号，按显式标记保留；不臆造数学错误。")
    add(3,3,"2","red_cross","9与99的积比1000少多少？","1000－（9＋99）＝1000－108（后续结果未清晰写出）","109",["9×99＝891","1000－891＝109"],"积与和的区别、求少多少","word_problem",[273,339,476,424])
    add(4,2,"3","red_cross","6×650＝","竖式结果3400","3900",["6×65＝390","6×650＝3900"],"整十数乘一位数与进位","vertical_arithmetic",[253,264,372,387])
    add(4,3,"2","red_cross","475＋268＋225＋132","475＋225＋（268＋132）＝700＋420＝1120","1100",["475＋225＝700","268＋132＝400","700＋400＝1100"],"加法交换结合律与凑整","calculation",[265,389,471,479])
    add(4,3,"3","red_cross","806－201－106－199","806－（201－199）－106；后续写494－199＝300（中间行有重叠）","300",["806－106－（201＋199）","＝700－400","＝300"],"连续减法的括号与等式每步正确","calculation",[105,459,263,549],transcription="最终300正确，但中间变形不成立；按红叉保存整个过程。")
    add(4,4,"2","red_cross","2个36的和比19多多少？","2×36－19＝72－19＝（末答圈内数字不清）","53",["2×36＝72","72－19＝53"],"倍数关系与减法退位","word_problem",[271,563,468,648],transcription="原末答有红圈覆盖，不能可靠确认具体数字。")
    add(4,6,"1","red_cross","一个三位数加一个两位数，和是1065。若在两位数的末尾添上个9，则它与这个三位数相同。这两个加数分别是（ ）和（ ）。","第一空疑为86；第二空数字被红叉覆盖","969和96（按三位数、两位数的顺序）",["设两位数是a，则三位数为10a＋9。","11a＋9＝1065，a＝96。","三位数为969；969＋96＝1065。"],"数位关系与和差推理","thinking",[582,248,986,395],correction="96、969（写在原空下方，未按题目先三位数的顺序排列）",raw=2,transcription="两处原答均有红叉；铅笔订正独立记录，不替换原答。")
    add(5,3,"1(1)","red_cross","80 dm＝（ ）m","800","8",["10 dm＝1 m","80÷10＝8（m）"],"分米换算米","unit_conversion",[75,395,303,440],correction="8")
    # Crop audit: q1(2) is correct. The crossing stroke belongs to q1(1)'s
    # large cross above it; q1(2) has its own clean grading slash. Counts only.
    add(5,3,"2","red_cross","走一步长约50厘米，走100步大约走（ ）米，走100米大约需要（ ）步。","第一空50；第二空原答疑为50","50米；200步",["50厘米＝0.5米，100步走50米。","100米＝10000厘米，10000÷50＝200（步）。"],"步长、步数与长度换算","fill_blanks",[76,475,476,546],correction="第二空200",transcription="错标位于第二空，原数被红叉叠盖。")
    add(6,1,"1","red_cross","在某次丝绸展览会上，宋锦织品有110件，比蜀锦织品少20件。宋锦织品和蜀锦织品一共有多少件？列式正确的是（ ）。①110＋20 ②110－20＋110 ③110＋20＋110 ④110－20","②","③；240件",["蜀锦有110＋20＝130（件）。","总数110＋130＝240（件），选③。"],"比少关系与求总数","multiple_choice",[30,106,501,177],correction="③")
    add(6,2,"3","red_cross","学校一年级有296名学生，二年级有305名学生，三年级有329名学生，学校买来450根蓝色跳绳和370根橘色跳绳，每个学生分一根跳绳，够吗？","296＋305＋329＝930（人）；450＋370＝820（根）；930－820＝110；答：能每生分一根跳绳，够。","不够，还差110根。",["296＋305＋329＝930（人）。","450＋370＝820（根）。","930＞820，所以不够；930－820＝110（根）。"],"比较数量并准确作答","word_problem",[51,514,498,688],correction="在上方补写930＞820；未见把答句改为不够。",review="计算处有两条认可斜线，答句仍被圈出并打叉。")
    add(7,2,"2","red_you_like","654＋438－176","654＋438－176＝1992－176＝1636","916",["654＋438＝1092","1092－176＝916"],"加减混合与进退位","calculation",[297,186,483,282],review="末答旁为连笔又形叉，不是认可斜线。")
    add(8,3,"2","red_question","3×806＝","2448（横式）；竖式个位附近笔迹模糊","2418",["806×3＝（800＋6）×3","＝2400＋18","＝2418"],"中间有零的三位数乘法","vertical_arithmetic",[258,277,378,385],review="题面上方小红问号；仍有斜线认可部分工作，保留为问号题。")
    add(8,4,"2","red_cross","657－（357＋182）","657－357－182＝300－182＝128","118",["657－357－182","＝300－182","＝118"],"连续减法与退位减法","calculation",[263,407,472,517])
    add(8,4,"5","red_cross","936－245－55－136","136－936－245－55；800－（245－55）＝800－190＝610","500",["936－136－（245＋55）","＝800－300","＝500"],"减法变形中保留减号","calculation",[265,520,490,600],transcription="第一行把136和936互换，下一行又写800；保留图上过程的不一致。")
    add(8,6,"3","red_you_like","判断：估算结果要比实际结果大一些。","√","×",["估算结果可以大于实际结果，也可以小于实际结果。","例如把一个数往小估，估算值就可能偏小，故此说法不成立。"],"估算与实际值的大小关系","true_false",[572,126,997,164],correction="×（原括号右侧淡铅笔）",review="教师标记是又形叉；右边长斜线认可订正。")
    add(9,1,"3","red_cross","下图中两根铁丝曾经围过正方形和长方形，上面还留有折痕。根据折痕，左边围成的是（ ）形，右边围成的是（ ）形。","两空均有铅笔字，但关键字被红叉覆盖，无法可靠辨认","左：正方形；右：长方形",["左铁丝的四段等长，对应四条等长边，是正方形。","右铁丝相邻段长短交替，对应长方形。"],"根据折痕认识正方形和长方形","geometry",[95,237,523,329],correction="正方、长方（写在空旁）",raw=2,diagram=dict(kind="wire_folds",vertices=[],description="左铁丝四段等长；右铁丝四段长短交替；各有三处折痕。"),transcription="题面只印空格后的‘形’，不能误当作学生原答的一部分。")
    add(9,2,"4","red_cross","判断：长方形相对的两条边一样长。","×","√",["长方形的两组对边分别相等。","题中说的是相对的边，因此判断为√。"],"长方形对边相等","true_false",[94,399,524,466],correction="√（原括号右侧）")
    shapes={"square":[[.15,.15],[.85,.15],[.85,.85],[.15,.85]],"pentagon":[[.5,.08],[.93,.40],[.77,.90],[.23,.90],[.07,.40]]}
    for q,kind,value,bbox,method in [
        ("1(正方形②)","square",5,[734,518,838,588],"切去一个顶角附近的三角形，让切线两端分别落在这个角的两条边上。"),
        ("1(正方形③)","square",4,[735,588,840,676],"切线经过一个原顶点并与一条不相邻边相交，舍去带有另一个角的一块。"),
        ("1(五边形①)","pentagon",4,[871,437,965,524],"用切线连接一个顶点与隔一个顶点，使剪去的一块为三角形，保留四边形。"),
        ("1(五边形②)","pentagon",5,[875,516,972,592],"切线经过一个原顶点和一条不相邻边内部，剪去含一个原顶角的三角形。")]:
        shape="正方形" if kind=="square" else "五边形"
        add(9,5,q,"red_triangle_warning",f"在图形上剪去一个角（剪一刀），可能剩下几个角呢？画出你的想法。（{shape}，本格要求展示剩{value}个角的情形。）",
            f"写剩{value}个角，并在图形内画了一条铅笔线；所画切线与要保留的角数未明确对应。",
            f"可剩{value}个角；需按切线位置确定保留的多边形。",[method,f"标明保留部分，沿其边界数角，应为{value}个。"],
            "一刀剪角后的多边形边界与角数","geometry_cut",bbox,diagram=dict(kind=kind,vertices=shapes[kind],description=f"空白{shape}；学生需画切线并标明保留部分。"),
            review="△在该图外侧；数字旁有认可斜线，但作图被警示。本格目标角数取自学生的枚举，不是额外的印刷条件。")
        # The repeated blank diagrams have no printed target number; keep printed wording exact.
        seeds[9][-1]["printed_stem"]=f"在图形上剪去一个角（剪一刀），可能剩下几个角呢？画出你的想法。（{shape}空白图，本节中第{q[-2]}格。）"

    # Crop audit: pentagon panel 3 has grading slashes and NO triangle warning.
    # Its contents are excluded under the correct-item selective recording rule.

    for n,p in ps.items():
        Paper.from_dict(p)
        for directory,name,data in [("papers",f"paper_{n:02}.json",p),("seeds",f"paper_{n:02}_seeds.json",seeds[n])]:
            path=ROOT/"data"/directory/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    from math_seed_bank.registry import Registry
    registry=Registry.load(ROOT/"data")
    print(json.dumps(registry.report()["totals"],ensure_ascii=False))


if __name__ == "__main__":
    main()
