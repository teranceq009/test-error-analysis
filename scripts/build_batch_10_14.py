"""Reviewed transcription of upright papers 10–14; correct tasks are counts only.

Boxes use original 1024 x 768 photograph coordinates. Enlarged audit crops live
in outputs/crops/paper_10_* through paper_14_*. Never infer an original pencil
answer from the independently calculated correct answer.
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from math_seed_bank.corpus_paths import source_image_path
from math_seed_bank.schema import ERROR_MARKS, MARKS, Paper, Seed
from math_seed_bank.registry import Registry

# heading, questions, correct, wrong, warnings, answer slots, slash, check,
# cross, cursive cross, question, triangle. Crosses are symbols, not pen strokes.
SECTIONS = {
10: [
    ("一、直接写出得数。",14,8,6,0,14,8,0,5,1,0,0),
    ("二、竖式计算。（打‘*’的要验算）",3,2,1,0,3,7,0,1,0,0,0),
    ("三、递等式计算。（能简便的要简便计算）",5,4,1,0,5,4,0,1,0,0,0),
    ("四、列综合算式，并用递等式计算。",2,0,2,0,2,0,0,2,0,0,0)],
11: [
    ("一、列竖式计算。（打*的要验算）",3,3,0,0,3,7,0,0,0,0,0),
    ("二、选择。（在括号内填入正确答案前的编号。）",3,3,0,0,3,3,0,0,0,0,0),
    ("三、填空。",5,2,3,0,7,4,3,2,0,1,0),
    ("四、解决问题。",3,3,0,0,3,7,0,0,0,0,0),
    ("五、思维广场。",1,0,1,0,1,0,2,0,0,1,0)],
12: [
    ("一、填一填。",2,0,2,0,14,6,0,0,3,0,0),
    ("二、选择（填正确答案的序号）。",2,2,0,0,2,2,0,0,0,0,0),
    ("三、列综合算式，并用递等式计算。",2,2,0,0,2,2,0,0,0,0,0),
    ("四、应用题。",3,1,2,0,3,3,0,2,0,0,0),
    ("五、思维广场。",1,0,1,0,1,2,0,1,0,0,0)],
13: [
    ("一、直接写出得数。",6,4,2,0,6,4,2,2,0,0,0),
    ("二、列竖式计算（打*的题要验算）。",3,3,0,0,3,7,0,0,0,0,0),
    ("三、递等式计算（能巧算的要巧算）。",4,4,0,0,4,4,0,0,0,0,0),
    ("四、列综合算式，并用递等式计算。",2,0,2,0,2,0,0,2,0,0,0),
    ("五、填空。",4,3,1,0,7,4,0,0,1,0,0),
    ("六、判断（对的打‘√’，错的打‘×’）。",3,2,1,0,3,3,0,0,1,0,0),
    ("七、应用题。",3,3,0,0,3,6,0,0,0,0,0),
    ("八、思维广场。",1,1,0,0,1,2,0,0,0,0,0)],
14: [
    ("一、列竖式计算。（打*的要验算）",3,3,0,0,3,0,7,0,0,0,0),
    ("二、列综合算式，并用递等式计算。",2,0,2,0,2,0,0,2,0,0,0),
    ("三、填空。",7,3,4,0,36,5,11,5,0,0,2),
    ("四、选择。（填入正确答案前的编号）",2,2,0,0,2,2,0,0,0,0,0),
    ("五、思维广场。",1,0,0,1,11,0,3,0,0,0,1)]}

# page, continuation page, columns, presentation, features
LAYOUTS = {
10: [(1,None,4,"arithmetic",[]),(1,None,3,"vertical_arithmetic",["vertical_templates"]),
     (1,None,2,"calculation",[]),(2,None,1,"word_problem",[])],
11: [(1,None,3,"vertical_arithmetic",["vertical_templates"]),(1,None,1,"choice",["route_diagram"]),
     (1,2,1,"fill_blanks",["inline_boxes"]),(2,None,1,"word_problem",[]),
     (2,None,1,"thinking",["geometry_diagrams","smiley"])],
12: [(1,None,2,"fill_blanks",["inline_boxes","vertical_templates","table_callout"]),
     (1,None,1,"choice",["inline_boxes"]),(1,None,2,"word_problem",[]),
     (1,2,1,"word_problem",[]),(2,None,1,"thinking",["route_diagram","dashed_box","smiley"])],
13: [(1,None,3,"arithmetic",[]),(1,None,3,"vertical_arithmetic",["vertical_templates"]),
     (1,None,2,"calculation",[]),(1,None,2,"word_problem",[]),(1,2,1,"fill_blanks",["inline_boxes"]),
     (2,None,1,"true_false",[]),(2,None,1,"word_problem",["geometry_diagrams"]),
     (2,None,1,"thinking",["inline_boxes","dashed_box","smiley"])],
14: [(1,None,3,"vertical_arithmetic",["vertical_templates"]),(1,None,2,"word_problem",[]),
     (1,2,1,"fill_blanks",["inline_boxes","vertical_templates","table_callout"]),
     (2,None,1,"choice",["inline_boxes","vertical_templates"]),
     (2,None,1,"thinking",["inline_boxes","vertical_templates","smiley"])]}
TITLES = {10:"三年级第一学期第四单元课堂练习Ⅱ②",11:"三年级第一学期第四单元课堂练习Ⅰ③",
          12:"三年级第一学期第四单元课堂练习Ⅰ①",13:"三年级第一学期第四单元课堂练习Ⅰ②",
          14:"三年级第一学期第四单元课堂练习Ⅱ①"}


def build():
    papers, seeds = {}, {n: [] for n in SECTIONS}
    for n, rows in SECTIONS.items():
        sections = []
        for j, (heading,q,c,w,t,slots,*marks) in enumerate(rows,1):
            sections.append(dict(section_id=f"s{j}",section_title=heading,question_count=q,
                correct_count=c,wrong_count=w,triangle_warning_count=t,answer_slot_count=slots,
                raw_mark_counts=dict(zip(MARKS,marks))))
        layouts = [dict(section_id=f"s{j}",page=page,continuation_page=cont,columns=cols,
                   presentation=style,features=features)
                   for j,(page,cont,cols,style,features) in enumerate(LAYOUTS[n],1)]
        papers[n] = dict(paper_id=f"paper_{n}",paper_title=TITLES[n],
            source_image=source_image_path(ROOT, n).relative_to(ROOT).as_posix(),
            unit_number=4,unit_label="第四单元",counting_policy="numbered_leaf_tasks_v1",sections=sections,
            layout_format=dict(page_mode="two_page_spread",page_size="A4 portrait",page_count=2,
                header=dict(title=TITLES[n],completion_time_minutes=20 if n in (10,14) else None,
                            identity_fields=["班级","姓名","学号"],title_alignment="center"),
                footer=["第1页","第2页"],sections=layouts))

    def add(n,sec,q,stem,pencil,answer,steps,knowledge,fmt,box,*,mark="red_cross",page=1,
            correction=None,note="",transcription="",review="",raw=1,triangles=0,diagram=None):
        paper=papers[n]; section=paper["sections"][sec-1]
        sid=f"paper_{n}_s{sec}_q{q}"
        marks={m:raw if m==mark else 0 for m in ERROR_MARKS}
        if triangles:
            marks["red_triangle_warning"] = triangles
        seed=dict(seed_id=sid,item_type="seed",parent_seed_id=sid,source_paper_id=paper["paper_id"],
            source_paper_title=paper["paper_title"],source_image=paper["source_image"],unit_number=4,
            unit_label="第四单元",section_id=f"s{sec}",section_title=section["section_title"],
            question_number=q,error_mark_type=mark,red_teacher_note=note,printed_stem=stem,
            pencil_student_answer=dict(original_wrong_answer=pencil,pencil_correction=correction,
                                       transcription_note=transcription),
            verified_correct_answer=answer,solution_steps=steps,knowledge_point=knowledge,
            question_format_type=fmt,evidence=dict(page=page,bbox=box,raw_error_marks=marks,
                                                   review_note=review),diagram=diagram)
        Seed.from_dict(seed)
        seeds[n].append(seed)

    add(10,1,"2","50×80＝","400","4000",["5×8＝40。","50×80＝4000，两个因数末尾共两个0。"],
        "整十数相乘","arithmetic",[202,188,299,227])
    add(10,1,"3","5400÷9÷3＝","疑为200；末尾数字与红叉重叠","200",["5400÷9＝600。","600÷3＝200。"],
        "连续除法","arithmetic",[280,187,372,225],
        review="原答看似200，但本格有独立红叉；依显式标记保留，不臆造错误原因。")
    add(10,1,"4","7×4÷4×7＝","1","49",["乘除同级，从左往右。","7×4÷4×7＝28÷4×7＝7×7＝49。"],
        "乘除混合运算顺序","arithmetic",[353,184,484,221])
    add(10,1,"8","15×6÷6×8＝","末答被红叉覆盖，无法可靠辨清","120",["15×6÷6×8＝90÷6×8。","＝15×8＝120。"],
        "乘除混合运算顺序","arithmetic",[349,208,483,245],mark="red_you_like")
    add(10,1,"12","（ ）÷3＋810＝900","疑为180，后两位有红叉覆盖","270",["900－810＝90。","被除数＝90×3＝270。"],
        "逆运算求被除数","fill_blanks",[105,250,245,292])
    add(10,1,"14","52÷（ ）＝5……7","未见可可靠辨认的原答，空内被红叉覆盖","9",["除数＝（52－7）÷5＝9。","7＜9，符合余数小于除数。"],
        "有余数除法求除数","fill_blanks",[344,248,472,287])
    add(10,2,"3","*2492÷3＝（要验算）","830；竖式及验算也按830计算，余数笔迹较淡","830……2",["2492÷3＝830……2。","验算：830×3＋2＝2492。"],
        "有余数除法及验算","vertical_arithmetic",[350,277,496,405],correction="832……2（写在题上方）",
        transcription="上方订正仍有错误，独立保存；830写在等号后，未把后补余数并入原答。",
        review="教师圈出原末答并打叉；上方订正有认可斜线，但核验商应为830。")
    add(10,3,"5","932－148－332－252","空白，未见列式或得数","200",["932－332－（148＋252）。","＝600－400＝200。"],
        "连续减法的简便计算","calculation",[92,577,242,655])
    add(10,4,"1","甲数是266，是乙数的7倍，甲、乙两数的和是多少？","266×7＋266＝1862＋266＝2128","304",["乙数＝266÷7＝38。","两数和＝266＋38＝304。"],
        "已知几倍量求一倍量与和","word_problem",[567,103,913,204],page=2)
    add(10,4,"2","4除96的商比2个10的积小多少？","96÷4－（10×2）＝24－20＝4","76",["2个10的积＝10×10＝100。","4除96的商＝96÷4＝24。","100－24＝76。"],
        "除与除以、几个数的积及相差","word_problem",[567,205,884,329],page=2,
        review="教师圈出把‘2个10的积’误写为10×2的部分；圈不另计错误符号。")

    add(11,3,"2","865÷7，商的最高位在（ ）位，如果要使商中间有1个零，百位上的8可以改成（ ）。",
        "第一空百；第二空疑为3，原数字与红叉重叠","百；7",["865的百位8≥7，所以商的最高位是百位。","改成7后，765÷7＝109……2，十位商0。"],
        "商的位数与商中间有0","fill_blanks",[96,482,476,544],correction="7（右侧）")
    add(11,3,"3","两数相除，商是25，余数是4，除数最小是（ ），这时被除数是（ ）。",
        "第一空5；第二空原答被红叉覆盖，无法可靠辨认","5；129",["除数＞4，最小是5。","被除数＝25×5＋4＝129。"],
        "余数约束及被除数关系","fill_blanks",[96,536,474,586])
    add(11,3,"5","（被除数＋除数×商）÷被除数＝（ ）（被除数或除数＞0，且余数为0）。",
        "括号内空白，未见明确原答","2",["余数为0时，除数×商＝被除数。","（被除数＋被除数）÷被除数＝2。"],
        "除法各部分关系与代换","fill_blanks",[567,62,988,122],page=2,mark="red_question",correction="2（题右侧）")
    add(11,5,"1","每个羽毛球的规格如图：总高9厘米，实心头部高2厘米。淘淘每周需要准备3个这样的羽毛球。为了更好地保护羽毛球，他准备自制一个包装盒，把3个羽毛球叠在一起装进去，这个包装盒至少要（ ）厘米高。（包装盒的厚度忽略不计）",
        "印刷括号内未见原答","13厘米",["第一个羽毛球高9厘米。","每多叠一个，实心头部增加2厘米。","9＋2×（3－1）＝13（厘米）。"],
        "套叠物体的高度","thinking",[567,478,1013,714],page=2,mark="red_question",
        correction="13；9＋2×2＝13（cm）（题右下）",review="题干空白附近大红问号为题内标记；右下两处红勾认可后补答案和算式。",
        diagram=dict(kind="shuttlecock_stack",vertices=[],description="单个羽毛球总高9厘米，实心头部高2厘米；右图将3个羽毛球套叠，与包装盒等高，盒高为问号。"))

    add(12,1,"1","填一填：□□□×4＝□8□。积的个位对应4×1，十位和百位对应的算式分别填在箭头所指方框中（百位框印有100×）。",
        "上排121，下排484；十位框写2×4，百位100×后原数字被红叉覆盖","121×4＝484；十位20×4；百位100×4",["个位：1×4＝4。","十位上的2表示20，20×4＝80。","百位上的1表示100，100×4＝400。","400＋80＋4＝484。"],
        "乘法竖式中各数位的实际值","vertical_arithmetic",[111,153,338,294],mark="red_you_like",raw=2,
        correction="20×4；100×4（右旁）",review="两个表达式各一红叉；整幅竖式为一个任务，方框和两个算式共7个作答槽。")
    add(12,1,"2","填一填：93÷4的竖式中，商为（ ）3，中间被减数为（ ），最后余数为（ ）；第一步写8，对应（ ）×（ ）；第二步写12，对应（ ）×（ ）。",
        "商十位填2，中间13，余数1；8旁写2×4；12旁写3×4","商23，余数1；中间13；8表示80＝20×4；12＝3×4",["9个十除以4，商2个十，即20。","第一步的8表示8个十，实际减去20×4＝80。","13÷4＝3……1，第二步减去3×4＝12。"],
        "除法竖式中商与乘积的数位意义","vertical_arithmetic",[313,150,484,294],mark="red_you_like",correction="20×4（右下）",
        review="第一步乘积说明处红叉提示漏写数位0；不把正确的商23误判为商写错。")
    add(12,4,"1","爸爸、妈妈和依依准备乘长途汽车去旅游，往返车票票价相同，单程票都是119元。他们买往返的汽车票共花多少钱？",
        "119×2＝238（元）；答：他们买往返的汽车票共238元。","714元",["共3人，每人往返需2张单程票。","119×3×2＝714（元）。"],
        "人数与往返次数的连乘","word_problem",[101,537,480,644],review="教师圈出‘往返’并打叉；只计一个错误符号。")
    add(12,4,"3","在超市买一瓶果汁需25元，买同样的果汁促销装4瓶需92元，那么每瓶促销装果汁比原来便宜了几元？",
        "25×4＝100（元）；100－92＝8（元）；答语末数字较淡","2元",["促销装每瓶92÷4＝23（元）。","25－23＝2（元）。"],
        "总价与单价、平均每瓶优惠","word_problem",[570,203,1004,323],page=2)
    add(12,5,"1","如图，地铁线路有6个车站，地铁每站都会停。当地铁到达两端的终点站时，就会改变方向。如果这次从A站出发，那么第26站是（ ）站。（线路从西向东依次A、B、C、D、E、F。）",
        "原空内字母被红叉覆盖，疑为B","E站",["从A出发后的到站次序是B、C、D、E、F、E、D、C、B、A，每10站一轮。","26÷10＝2……6。","第6个到站是E，因此第26站是E。"],
        "往返路线的周期计数","thinking",[570,332,1008,576],page=2,correction="E；26÷10＝2……6（右侧）",
        diagram=dict(kind="subway_line",vertices=[],description="水平地铁路线，西端A、东端F，中间依次B、C、D、E；图中列车在B上方，双向箭头表示往返。"))

    add(13,1,"1","（ ）×3×20＝600","原空内数字被红叉覆盖，无法可靠辨认","10",["3×20＝60。","600÷60＝10。"],
        "逆运算求因数","fill_blanks",[106,183,261,218],correction="10（空左旁）")
    add(13,1,"5","（ ）÷5＝12……3","疑为2，后续笔迹被红叉覆盖","63",["被除数＝除数×商＋余数。","5×12＋3＝63。"],
        "有余数除法求被除数","fill_blanks",[214,206,350,256],correction="63（下方）")
    add(13,4,"1","一个数除58，商4余2，求这个数。","58÷4＝14……2","14",["‘一个数除58’表示58÷这个数。","除数＝（58－2）÷4＝14。"],
        "除与除以、有余数除法求除数","word_problem",[96,558,283,625],review="原末答14相同，但列式没有先减余数；依红叉保留过程错误。")
    add(13,4,"2","5除125与75的差，求商。","75－125÷5；后续＝75－25＝50","10",["先求125与75的差：125－75＝50。","再用5除：50÷5＝10。","综合式：（125－75）÷5＝10。"],
        "文字列式的运算顺序及差的顺序","word_problem",[280,560,469,644])
    add(13,5,"2","a÷b＝12……5，a最小是（ ）。","原空内数字被红叉覆盖，无法可靠辨认","77",["余数5小于除数b，所以b最小是6。","a＝12×6＋5＝77。"],
        "余数约束下被除数的最小值","fill_blanks",[551,89,905,130],page=2,mark="red_you_like",correction="77（右侧）")
    add(13,6,"2","判断：余数比除数大时，要把商改小一些。","√","×",["余数比除数大，说明商偏小。","应把商改大一些，使余数小于除数。"],
        "试商调整与余数约束","true_false",[552,224,979,260],page=2,mark="red_you_like",
        note="×（右侧红笔给出正确判断）",review="括号上的批改为又形叉；右侧小红×为教师更正答案，不重复计为第二个评分叉。")

    add(14,2,"1","3个6相乘的积被9除，求商。","（3×6）÷9＝18÷9＝2","24",["3个6相乘是6×6×6＝216。","216÷9＝24。"],
        "几个数相乘与乘几的区别","word_problem",[87,307,270,399])
    add(14,2,"2","一个数除65，商是5，余数是5，这个数是多少？","65×5＋5＝325＋5＝330","12",["65＝这个数×5＋5。","这个数＝（65－5）÷5＝12。"],
        "有余数除法求除数","word_problem",[278,307,460,413])
    add(14,3,"1","696只气球平均分给5个班，每班分到（ ）只，还剩（ ）只。696÷5＝？先分百：（ ）÷5＝（ ）；再分十：（ ）÷5＝（ ）；最后分个：（ ）÷5＝（ ）；所以696÷5＝（ ）。并把竖式及各步乘法说明填写完整。",
        "每班139只，余1只；先分百写500÷5＝100，再分十150÷5＝30，最后46÷5＝9……1；竖式第一步说明写1×5，第二步写5×3，末步5×9；竖式最上方被减项方框填1",
        "139只，余1只；先分百500÷5＝100；再分十150÷5＝30；最后46÷5＝9……1；第一步100×5＝500，第二步30×5＝150，第三步9×5＝45；696÷5＝139……1",
        ["按数位分：先分500，商100，余196。","再分150，商30，余46。","46÷5＝9……1，合计139……1。","竖式首个减数位置写5（表示500）；乘法说明须写实际数值100×5、30×5、9×5。"],
        "除法竖式数位意义及分步说明","vertical_arithmetic",[84,403,486,587],raw=2,triangles=2,
        review="同一个编号题含两处红叉及‘先分百/再分十’旁两处△；主类记错误，△仅记原始符号，不把一题重复计为错误题和警示题。两处说明均未补数位0。")
    add(14,3,"5","要使□80÷6的商末尾一定有‘0’，□里可以填（ ）。","1、4","1、4、7",["180÷6＝30。","480÷6＝80；780÷6＝130。","其余百位数字不能使商的个位为0。"],
        "商末尾有0的数字填空","fill_blanks",[552,54,981,112],page=2,correction="1、4、7（上方）")
    add(14,3,"6","一个数被7除，商是22，余数是6，这个数是（ ）。","疑为178，红叉覆盖部分数字","160",["被除数＝除数×商＋余数。","7×22＋6＝154＋6＝160。"],
        "有余数除法求被除数","fill_blanks",[551,106,989,155],page=2,correction="160（右侧）")
    add(14,3,"7","从6、7、8、50、55中选出四个数，组成一道除法算式：（ ）÷（ ）＝（ ）……（ ）。",
        "印刷的四个括号内未见明确原答","55÷8＝6……7",["55＝8×6＋7。","余数7小于除数8，且四个数都来自给定数。"],
        "有余数除法组式与余数约束","fill_blanks",[548,133,1009,198],page=2,
        correction="55÷8＝6……7（右侧）",review="印刷答题行有一个红叉；右侧补写算式另有红勾。")
    add(14,5,"1","把竖式填写完整。小提示：除数＞余数，除数可能是（ ）。竖式：一位数除数□，被除数4□□，两位数商□□；第一次减去□□，接着得到□□，再减去3□，最后余数7。",
        "提示填8或9；左竖式填8作除数，商54，被除数431，第一减数40，中间39，第二减数32，余7；右旁另画了一组竖式，部分铅笔数字过淡",
        "候选除数8或9；三种完整填法：439÷8＝54……7；403÷9＝44……7；493÷9＝54……7。",
        ["余数7小于除数，一位数除数只能是8或9。",
         "除数8时，末次减数3□只能为32，个位商4；32＋7＝39。首轮减40，得到被除数439，商54。",
         "除数9时，末次减数3□只能为36，个位商4；36＋7＝43。首轮余4，首轮可减36或45，对应被除数403或493。",
         "逐项核验：43－40＝3，带下9为39，39－32＝7；40－36＝4，带下3为43，43－36＝7；49－45＝4，带下3为43，43－36＝7。"],
        "数字谜竖式、余数约束与逐位试填","thinking",[547,431,993,663],page=2,mark="red_triangle_warning",
        review="左边题旁有△，提示与两组铅笔尝试分别有红勾，整题仍属警示。不能因右侧订正被认可而删除警示；核验须遵守印刷的第二减数十位3。")
    # Validate the complete join before writing any corpus files.
    Registry([Paper.from_dict(p) for p in papers.values()],
             [Seed.from_dict(s) for group in seeds.values() for s in group])
    return papers, seeds


def main():
    papers,seeds=build()
    for n,paper in papers.items():
        for directory,name,value in (("papers",f"paper_{n}.json",paper),
                                      ("seeds",f"paper_{n}_seeds.json",seeds[n])):
            (ROOT/"data"/directory/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(paper["paper_id"],json.dumps(Paper.from_dict(paper).counts,ensure_ascii=False))


if __name__ == "__main__":
    main()
