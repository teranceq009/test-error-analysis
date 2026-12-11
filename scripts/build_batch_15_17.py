"""Manually reviewed upright papers 15–17. Correct tasks are counts only.

Coordinates refer to the original 1024 x 768 spread. Audit crops are enlarged
for inspection, not additional image detail. Rebuilding never writes reports or
changes the initial 01–09 corpus. Circle-only unit feedback remains a separate
audit decision, since the closed schema has no circle error category.
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from math_seed_bank.corpus_paths import source_image_path
from math_seed_bank.schema import ERROR_MARKS, MARKS, Paper, Seed
from math_seed_bank.registry import Registry

# heading, questions, correct, wrong, warnings, slots, /, check, x, 又, ?, triangle
SECTIONS = {
15: [
    ("一、列竖式计算。（打*的要验算）",3,2,1,0,3,5,0,1,0,0,0),
    ("二、列式计算。",2,0,2,0,2,0,0,2,0,0,0),
    ("三、填空。",11,7,4,0,14,10,4,4,0,0,0),
    ("四、解决问题。（两步计算列综合算式，并用递等式书写过程）",4,1,3,0,4,3,0,3,0,0,0),
    ("五、思维广场。",1,1,0,0,3,3,0,0,0,0,0)],
16: [
    ("一、列竖式计算。（打*的要验算）",4,3,0,1,4,10,0,0,0,0,1),
    ("二、递等式计算，能巧算的要巧算。",3,2,1,0,3,2,0,1,0,0,0),
    ("三、列式计算。",2,2,0,0,2,2,0,0,0,0,0),
    ("四、填空。",10,8,2,0,36,17,1,1,0,1,0),
    ("五、解决问题。（两步计算列综合算式，并用递等式书写过程）",2,1,1,0,2,2,0,1,0,0,0),
    ("六、思维广场。",1,0,1,0,3,4,0,0,0,1,0)],
}
TITLES = {15:"三年级第一学期第四单元课堂练习Ⅰ④",
          16:"三年级第一学期第四单元课堂练习Ⅰ⑤",
          17:"三年级第一学期第四单元课堂练习Ⅳ①"}
LAYOUTS = {
15:[(1,None,3,"vertical_arithmetic",["vertical_templates"]),
    (1,None,2,"word_problem",[]),(1,None,1,"fill_blanks",["inline_boxes"]),
    (2,None,1,"word_problem",[]),(2,None,1,"thinking",["smiley"])],
16:[(1,None,4,"vertical_arithmetic",["vertical_templates"]),
    (1,None,3,"calculation",[]),(1,None,2,"word_problem",[]),
    (1,2,1,"fill_blanks",["inline_boxes","vertical_templates"]),
    (2,None,1,"word_problem",[]),(2,None,1,"thinking",["dashed_box","smiley"])],
17:[(1,None,1,"choice",["table_callout"]),
    (1,2,1,"word_problem",["geometry_diagrams","thought_cloud"])]}


def build(*, include_pending_17=False):
    # The next batch completes this historical draft's circle-only marks.
    sections_by_paper = dict(SECTIONS)
    if include_pending_17:
        sections_by_paper[17] = [
            ("一、根据题目的信息，选出合适的条件编号填入括号内。", 3, 3, 0, 0, 3, 3, 0, 0, 0, 0, 0),
            ("二、解决问题。", 4, 1, 3, 0, 6, 5, 0, 3, 0, 0, 0),
        ]
    papers, seeds = {}, {n: [] for n in sections_by_paper}
    for n, rows in sections_by_paper.items():
        sections = [dict(section_id=f"s{j}",section_title=h,question_count=q,
                         correct_count=c,wrong_count=w,triangle_warning_count=t,
                         answer_slot_count=slots,raw_mark_counts=dict(zip(MARKS,marks)))
                    for j,(h,q,c,w,t,slots,*marks) in enumerate(rows,1)]
        layouts = [dict(section_id=f"s{j}",page=page,continuation_page=cont,columns=cols,
                        presentation=style,features=features)
                   for j,(page,cont,cols,style,features) in enumerate(LAYOUTS[n],1)]
        papers[n] = dict(paper_id=f"paper_{n}",paper_title=TITLES[n],
            source_image=source_image_path(ROOT, n).relative_to(ROOT).as_posix(),
            unit_number=4,unit_label="第四单元",counting_policy="numbered_leaf_tasks_v1",sections=sections,
            layout_format=dict(page_mode="two_page_spread",page_size="A4 portrait",page_count=2,
                header=dict(title=TITLES[n],completion_time_minutes=20 if n==17 else None,
                            identity_fields=["班级","姓名","学号"],title_alignment="center"),
                footer=["第1页","第2页"],sections=layouts))

    def add(n,sec,q,stem,pencil,answer,steps,knowledge,fmt,box,*,mark="red_cross",page=1,
            correction=None,note="",transcription="",review=""):
        p=papers[n]; section=p["sections"][sec-1]; sid=f"paper_{n}_s{sec}_q{q}"
        seed=dict(seed_id=sid,item_type="seed",parent_seed_id=sid,source_paper_id=p["paper_id"],
            source_paper_title=p["paper_title"],source_image=p["source_image"],unit_number=4,
            unit_label="第四单元",section_id=f"s{sec}",section_title=section["section_title"],
            question_number=q,error_mark_type=mark,red_teacher_note=note,printed_stem=stem,
            pencil_student_answer=dict(original_wrong_answer=pencil,pencil_correction=correction,
                                       transcription_note=transcription),
            verified_correct_answer=answer,solution_steps=steps,knowledge_point=knowledge,
            question_format_type=fmt,evidence=dict(page=page,bbox=box,
                raw_error_marks={m:int(m==mark) for m in ERROR_MARKS},review_note=review),diagram=None)
        Seed.from_dict(seed)
        seeds[n].append(seed)

    add(15,1,"2","960÷6＝","横式写160；竖式商160，带下后把36写作末轮被除数，再减36得0。",
        "160；竖式先用9÷6商1余3，带下6得36，商6余0；被除数末尾0处商0。",
        ["9÷6＝1……3，商的百位写1。","带下十位6得到36，36÷6＝6。",
         "个位0÷6＝0，商160；末轮不能再次写36。"],"除法竖式的数位与带下数字","vertical_arithmetic",
        [227,137,311,240],review="横式数值正确，竖式末轮36及0被圈并打叉；不把核验结果当作铅笔订正。")
    add(15,2,"1","58除以一个数，商是8，余数2，这个数是多少？",
        "58÷8＝7……2","7",["被除数＝除数×商＋余数。","（58－2）÷8＝56÷8＝7。"],
        "有余数除法中求除数","word_problem",[78,259,275,349],
        review="末尾写7余2，但未用减余数再除商的求除数算式，旁有红叉。")
    add(15,2,"2","甲数是120，是乙数的5倍，求两数的差是几？",
        "120×5＝600；600－120＝480","96",["乙数120÷5＝24。","120－24＝96。"],
        "已知几倍数求一倍数及相差","word_problem",[288,257,468,353])
    add(15,3,"5(1)","在括号里填上合适的单位：数学课本长约26（ ）。","mm","cm",
        ["数学课本长度约二十多厘米。","填cm，26 mm仅2.6 cm，过短。"],
        "长度单位与生活估测","unit_selection",[76,511,321,565],correction="26 cm（原空上方）",
        review="原mm旁红叉，后补26 cm有红勾；本题仍为原错题。")
    add(15,3,"6(2)","算一算，在括号里填上合适的数。15m＝（ ）cm","150","1500",
        ["1 m＝100 cm。","15×100＝1500。"],"米换算厘米","unit_conversion",[269,582,493,623],
        correction="1500 cm（原空右侧）")
    add(15,3,"6(3)","算一算，在括号里填上合适的数。62m＋180dm＝（ ）m","70","80",
        ["180 dm＝18 m。","62＋18＝80（m）。"],"混合长度单位加法","unit_conversion",[85,610,270,652],
        correction="80 m（原空右侧）")
    add(15,3,"6(4)","算一算，在括号里填上合适的数。460dm＋（ ）m＝780dm","32（个位附近被红叉覆盖）","32",
        ["780－460＝320（dm）。","320 dm＝32 m。"],"长度单位方程与换算","unit_conversion",[274,612,493,696],
        correction="32 m（题下方）",transcription="原空可读作32，红叉覆盖处不确定；后补32 m有红勾。",
        review="按显式红叉保留；若原填32则数值本身正确，不推断未写出的数学错误。")
    add(15,4,"2","文具店有钢笔24支，圆珠笔的支数是钢笔的3倍，水彩笔比圆珠笔多18支，水彩笔有多少支？",
        "24×3＝628（末位较模糊）；628＋18＝8??；答句数字涂叠。","90支",
        ["24×3＝72（支）。","72＋18＝90（支）；综合式24×3＋18＝90（支）。"],
        "倍数关系与乘法计算","word_problem",[552,143,984,254],page=2,
        transcription="原乘积清晰部分为62，末笔疑8；加法末答被笔迹重叠，不能可靠辨清。",
        review="乘积被红圈，旁有一个红叉；题号附近圈线不另计错误符号。")
    add(15,4,"3","同学们参加植树活动，已经种了128棵，是没有种的棵数的4倍。他们一共要种多少棵？",
        "128÷4＋128＝22＋128＝150（棵）；答：他们一共要种150棵。","160棵",
        ["未种128÷4＝32（棵）。","总数32＋128＝160（棵）。"],
        "倍数关系、求总数与除法计算","word_problem",[560,261,980,380],page=2,
        review="中间数22被红圈并打叉；圈不另计。")
    add(15,4,"4","某影院有两层，楼上有90个座位，是楼下座位的一半。某场电影的票价是每张30元，如果这场的票都卖完了，票房收入是多少元？",
        "90×3＋90＝270＋90＝360；360×30＝108?；答句票房收入末数亦写108?元。","8100元",
        ["楼下90×2＝180（个）。","总座位90＋180＝270（个）。",
         "（90×2＋90）×30＝270×30＝8100（元）。"],
        "一半关系、总量与票房收入","word_problem",[563,373,982,538],page=2,
        transcription="乘法末答及答句的末尾零不清，原图似108或1080，不能据核验值补写。")

    add(16,1,"4","*965÷8＝（列竖式计算并验算）","横式写120……7；竖式与验算写120及余5。",
        "120……5",["965÷8＝120……5。","验算120×8＋5＝965。","横式、竖式与验算的余数须一致。"],
        "有余数除法及结果抄写","vertical_arithmetic",[365,98,510,250],mark="red_triangle_warning",
        correction="120……5（横式上方）",review="横式余数前为带尾△警示，7被圈；未另计红圈。上方铅笔订正有认可斜线。")
    add(16,2,"3","200÷(12－8)×25","200÷4×25＝200÷(4×25)＝200÷100＝2","1250",
        ["先算括号12－8＝4。","200÷4×25＝50×25＝1250，乘除按从左到右计算。"],
        "乘除混合运算的顺序","calculation",[326,267,472,338])
    add(16,4,"1","568盒零件平分给3个工人，每人分到（ ）盒，还剩（ ）盒。568÷3＝？先分百：（ ）÷3＝（ ）；再分十：（ ）÷3＝（ ）；最后分个：（ ）÷3＝（ ）；所以568÷3＝（ ）。填写竖式中的方框，以及各步减数旁的乘法说明。",
        "每人189盒，还剩1盒；先分300÷3＝100，再分240÷3＝80，最后28÷3＝9；所以189……1。竖式商189，首减数3，中间写26及24、28及27，余1；旁注100×3、30×8、7×9。",
        "每人189盒，还剩1盒；先分300÷3＝100，再分240÷3＝80，最后28÷3＝9……1；商189余1。竖式第二轮应为26减24，再得28减27；说明100×3、80×3、9×3。",
        ["568－300＝268，300÷3＝100。","268－240＝28，240÷3＝80。",
         "28÷3＝9……1；合计100＋80＋9＝189，余1。",
         "竖式若按常规逐位相除，百位减3后应有26；十位商8，再减24。每一步乘法都应是该位商的实际数值乘除数3。"],
        "分步除法、余数及竖式数位意义","vertical_arithmetic",[60,474,488,664],mark="red_question",
        transcription="乘法旁注可辨100×3、30×8、7×9；不因下方大勾而覆盖原记录。",
        review="上方余数1旁有明确红问号，虽数值正确仍保留；题内多处认可斜线和大勾不是额外错误符号。")
    add(16,4,"6","2□□÷7的商是一个两位数，那么商的十位可能是（ ）。","原空疑填7，被红叉覆盖。","2、3、4",
        ["被除数从200到299。","200÷7＝28……4，299÷7＝42……5。",
         "商为28至42，十位可为2、3、4。"],"除法商的范围与数位","fill_blanks",[563,245,1023,285],page=2,
        correction="2、3、4（题右）",transcription="原空只保留可辨笔形，不根据右侧订正反推原答。")
    add(16,5,"1","动物园里有8只老虎，兔子的数量是老虎的16倍。如果每6只兔子关一个笼子，至少需要多少个笼子？",
        "8×16＝128（只）；128÷6＝21（个）；答至少需要21个笼子。","22个笼子",
        ["8×16＝128（只）。","128÷6＝21……2，还余2只需另用一个笼子。","21＋1＝22（个）。"],
        "有余数除法进一法","word_problem",[558,301,983,401],page=2)
    add(16,6,"1","年级组145人去划船，一条小船坐4人，（ ）？如果答案是37条小船，那么选择合适的问题是（ ）。A.最多坐满几条小船 B.至少需要几条小船。写出算式，简单写出这样选的理由。",
        "选B；145÷4＝36（条）……1（人），36＋1＝37（条）；理由：余的人也要坐船。","选B；145÷4＝36……1，至少37条，因为余下1人也需一条船。",
        ["145÷4＝36……1。","36条只能坐144人，剩余1人仍需一条船。","至少需要36＋1＝37条，选B。"],
        "有余数除法进一法及解释理由","thinking",[557,526,990,714],page=2,mark="red_question",
        review="虚线框右下为红问号，题内选择、两行算式和理由均有认可斜线；按问号保留，不臆造答案错误。")

    if 17 in papers:
        add(17,2,"2","小海买来108粒巧克力，每5粒装一袋，最多能装满几袋？如果每4袋装一盒，要装完这些巧克力，至少需要几个盒子？",
            "108÷5＝201（袋）……3（粒）；答最多能装满201袋。201÷4＝50（个）……3（袋），50＋1＝51（个）；答至少需要51个盒子。",
            "最多装满21袋；至少需要6个盒子。",
            ["108÷5＝21……3，最多装满21袋。","剩余3粒另装1袋，共需22袋。",
             "22÷4＝5……2，因此至少需要6盒；也可108÷（5×4）＝5……8，向上取整得6盒。"],
            "有余数除法去尾法、进一法与两级包装","word_problem",[559,331,986,462],page=2,
            transcription="商处可辨201，后续用201÷4得到50……3，保留两处一致的原写法。",
            review="同一编号题的两个问句合记一题、两个答位；首行计算有勾号，但商201被圈且有一个红叉。")
        add(17,2,"3(1)","某班要举行一次朗诵比赛，每位学生的朗读时间规定为3分钟。小巧准备了一篇840个字的演讲稿。小巧说：‘赛前试读，我用了5分钟，怎么办？’小巧试读时每分钟讲了几个字？",
            "840÷5＝90（字）……3（字）；答句也写每分钟讲了90个字（末部较淡）。","168字",
            ["每分钟字数＝总字数÷试读分钟数。","840÷5＝168（字）。"],
            "平均速度与整除计算","word_problem",[560,461,979,583],page=2,
            review="除式有认可勾，末答和余数被圈，答句旁一个红叉；打印思考云中的5分钟是条件。")
        add(17,2,"3(2)","某班朗诵比赛规定每位学生朗读3分钟。小巧有840个字的演讲稿，赛前试读用了5分钟。按试读的速度，这篇朗诵稿大约要删除多少个字？",
            "90×3＝270（字）；840－270＝570（字）；答：这篇朗诵稿大约要删除570个字。","336个字",
            ["试读速度840÷5＝168（字/分钟）。","3分钟可读168×3＝504（字）。",
             "840－504＝336（字），也可168×（5－3）＝336（字）。"],
            "平均速度、规定时间与删减字数","word_problem",[566,581,971,666],page=2,
            review="错误沿用上一小题90字/分钟，末答旁一个红叉。")

    Registry([Paper.from_dict(p) for p in papers.values()],
             [Seed.from_dict(s) for group in seeds.values() for s in group])
    return papers,seeds


def main():
    papers,seeds=build()
    for n,paper in papers.items():
        for directory,name,value in (("papers",f"paper_{n}.json",paper),
                                      ("seeds",f"paper_{n}_seeds.json",seeds[n])):
            (ROOT/"data"/directory/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(paper["paper_id"],json.dumps(Paper.from_dict(paper).counts,ensure_ascii=False))


if __name__ == "__main__":
    main()
