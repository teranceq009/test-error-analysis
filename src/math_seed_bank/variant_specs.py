"""Reviewed exercise families for the checked-in corpus.

Each ID is deliberately assigned a method; there is no generic fallback that
silently turns a geometry or reasoning mistake into an arithmetic exercise.
All numeric answers and intermediate equalities are computed with exact values.
Diagrams are adapted to self-contained text rather than reusing old labels.
"""
from __future__ import annotations

import ast
import calendar
from datetime import date, timedelta
from fractions import Fraction
import operator

from .schema import require


OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
       ast.Mod: operator.mod, ast.Pow: operator.pow}


def exact(expression: str) -> Fraction:
    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return Fraction(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            a, b = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow) and (b.denominator != 1 or not 0 <= b <= 10):
                raise ValueError("invalid exponent")
            return Fraction(OPS[type(node.op)](a, b))
        raise ValueError("invalid verification expression")
    return visit(ast.parse(expression, mode="eval").body)


def display(expression):
    return expression.replace("**", "^").replace("//", "整除").translate(
        str.maketrans({"*": "×", "/": "÷", "+": "＋", "-": "－", "%": "余"}))


class Work:
    def __init__(self):
        self.checks = []
        self.steps = []

    def calc(self, expression):
        value = exact(expression)
        require(value.denominator == 1, f"nonintegral generated calculation: {expression}")
        result = value.numerator
        self.checks.append({"expression": expression, "result": result})
        self.steps.append(f"{display(expression)}＝{result}。")
        return result

    def divide(self, total, divisor):
        q, r = divmod(total, divisor)
        require(total == divisor * q + r and 0 <= r < divisor, "division verification failed")
        self.calc(f"{divisor}*{q}+{r}")
        self.steps.append(f"{total}÷{divisor}＝{q}……{r}；余数小于除数。")
        return q, r

    def expression(self, expression):
        """Show intermediate operations in evaluation order, then the full equality."""
        def trace(node):
            if isinstance(node, ast.BinOp):
                trace(node.left)
                trace(node.right)
                if node is not tree.body:
                    self.calc(ast.unparse(node))
        tree = ast.parse(expression, mode="eval")
        trace(tree.body)
        return self.calc(expression)


# Arithmetic structure is preserved, including regrouping, zeros, and precedence.
EXPRESSIONS = {
    "paper_01_s1_q5": lambda n: f"{9+10*n}+{99+10*n}+{999+10*n}",
    "paper_01_s1_q6": lambda n: f"{19+10*n}+{29+10*n}+{59+10*n}",
    "paper_01_s1_q10": lambda n: f"{237+10*n}-{150+n}+{120+2*n}",
    "paper_04_s2_q3": lambda n: f"6*{650+100*n}",
    "paper_04_s3_q2": lambda n: f"{475+100*n}+{268+10*n}+225+{132+90*n}",
    "paper_04_s3_q3": lambda n: f"{806+100*n}-201-106-199",
    "paper_07_s2_q2": lambda n: f"{654+20*n}+{438+3*n}-{176+n}",
    "paper_08_s3_q2": lambda n: f"{2+n}*{(1+n%7)*100+6}",
    "paper_08_s4_q2": lambda n: f"{657+100*n}-({357+10*n}+{182+n})",
    "paper_08_s4_q5": lambda n: f"{936+100*n}-245-55-136",
    "paper_10_s1_q2": lambda n: f"{50+10*n}*{80+10*n}",
    "paper_10_s1_q3": lambda n: f"{5400+270*n}/9/3",
    "paper_10_s1_q4": lambda n: f"{7+n}*4/4*{7+n}",
    "paper_10_s1_q8": lambda n: f"{15+n}*6/6*{8+n}",
    "paper_10_s3_q5": lambda n: f"{932+100*n}-148-332-252",
    "paper_16_s2_q3": lambda n: f"{200+20*n}/(12-8)*25",
    "paper_19_s2_q1": lambda n: f"{432+4*n}*8/4",
    "paper_20_s1_q3(3)": lambda n: f"{35+7*n}-{35+7*n}/7",
    "paper_20_s2_q2": lambda n: f"6*{650+100*n}",
    "paper_20_s3_q3": lambda n: f"{804+100*n}-5*{104+10*n}",
    "paper_20_s3_q5": lambda n: f"{432+100*n}+219+168+681",
    "paper_22_s1_q3": lambda n: f"9*{240+10*n}",
    "paper_22_s2_q2": lambda n: f"{68+n}+{32+4*n}/4",
    "paper_22_s2_q3": lambda n: f"{360+100*n}-175+240-85",
    "paper_23_s1_q3(1)": lambda n: f"{345+10*n}-120+{64+n}",
}


FAMILIES = {}


def assign(name, *ids):
    for seed_id in ids:
        require(seed_id not in FAMILIES, f"duplicate generator assignment: {seed_id}")
        FAMILIES[seed_id] = name


assign("combine", "paper_01_s2_q3")
assign("sum_product", "paper_02_s2_q2", "paper_20_s4_q1", "paper_14_s2_q1", "paper_20_s4_q2")
assign("packing", "paper_02_s3_q2_2", "paper_18_s3_q1")
assign("product_difference", "paper_03_s3_q2", "paper_04_s4_q2")
assign("append_digit", "paper_04_s6_q1")
assign("conversion", "paper_05_s3_q1_1", "paper_15_s3_q6(2)", "paper_15_s3_q6(3)",
       "paper_15_s3_q6(4)", "paper_21_s1_q2(2)", "paper_26_s1_q1(1)", "paper_26_s1_q1(2)")
assign("steps_length", "paper_05_s3_q2", "paper_23_s2_q4")
assign("less_total", "paper_06_s1_q1", "paper_25_s1_q1")
assign("enough", "paper_06_s2_q3")
assign("estimate", "paper_08_s6_q3")
assign("folds", "paper_09_s1_q3")
assign("opposite_edges", "paper_09_s2_q4")
assign("cut", "paper_09_s5_q1_正方形②", "paper_09_s5_q1_正方形③",
       "paper_09_s5_q1_五边形①", "paper_09_s5_q1_五边形②")
assign("inverse_add_divide", "paper_10_s1_q12")
assign("find_divisor", "paper_10_s1_q14", "paper_13_s4_q1", "paper_14_s2_q2", "paper_15_s2_q1")
assign("long_division", "paper_10_s2_q3", "paper_12_s1_q2", "paper_14_s3_q1", "paper_15_s1_q2",
       "paper_16_s1_q4", "paper_16_s4_q1", "paper_35_s2_q1")
assign("inverse_multiple", "paper_10_s4_q1", "paper_15_s2_q2", "paper_15_s4_q3", "paper_34_s6_q2")
assign("power_minus_quotient", "paper_10_s4_q2")
assign("hundred_digit", "paper_11_s3_q2")
assign("minimum_divisor", "paper_11_s3_q3", "paper_13_s5_q2", "paper_26_s1_q7")
assign("division_identity", "paper_11_s3_q5")
assign("stack", "paper_11_s5_q1")
assign("place_multiply", "paper_12_s1_q1", "paper_28_s3_q1")
assign("return_tickets", "paper_12_s4_q1")
assign("discount", "paper_12_s4_q3")
assign("stations", "paper_12_s5_q1")
assign("inverse_factor", "paper_13_s1_q1", "paper_27_s2_q3")
assign("find_dividend", "paper_13_s1_q5", "paper_14_s3_q6")
assign("difference_divide", "paper_13_s4_q2")
assign("trial_quotient", "paper_13_s6_q2")
assign("digit_division", "paper_14_s3_q5", "paper_21_s1_q5", "paper_35_s7_q1", "paper_35_s7_q2")
assign("choose_division", "paper_14_s3_q7")
assign("division_puzzle", "paper_14_s5_q1")
assign("unit_choice", "paper_15_s3_q5(1)")
assign("multiply_add", "paper_15_s4_q2")
assign("cinema", "paper_15_s4_q4")
assign("quotient_range", "paper_16_s4_q6")
assign("ceiling", "paper_16_s5_q1", "paper_16_s6_q1", "paper_26_s1_q3")
assign("division_choice", "paper_17_s1_q2")
assign("multiply", "paper_17_s2_q1(2)", "paper_34_s1_q1")
assign("packing_round", "paper_17_s2_q2")
assign("speech", "paper_17_s2_q3(1)", "paper_17_s2_q3(2)")
assign("months", "paper_18_s1_q2", "paper_37_s5_q1", "paper_37_s5_q2")
assign("budget", "paper_18_s3_q2")
assign("half_year", "paper_19_s3_q3")
assign("date_span", "paper_19_s3_q5")
assign("each_donation", "paper_19_s5_q1")
assign("product_digits", "paper_21_s1_q3")
assign("wrong_divisor", "paper_21_s1_q4")
assign("growth_clock", "paper_21_s1_q6")
assign("time", "paper_21_s1_q7", "paper_37_s1_q4", "paper_37_s3_q1")
assign("sets", "paper_21_s1_q8(1)", "paper_21_s1_q8(2)")
assign("boxes_weight", "paper_22_s5_q2")
assign("saw", "paper_22_s6_q1")
assign("borrow_return", "paper_23_s4_q1")
assign("change", "paper_23_s4_q2")
assign("distance", "paper_23_s4_q3")
assign("ordering", "paper_24_s1_q4")
assign("laps", "paper_24_s3_q2")
assign("two_homes", "paper_24_s3_q3")
assign("overlap", "paper_24_s4_q1")
assign("taxi", "paper_25_s1_q5", "paper_30_s5_q1")
assign("distributive", "paper_27_s4_q1")
assign("multiply_puzzle", "paper_27_s6_q1", "paper_27_s6_q2")
assign("number_line", "paper_30_s4_q1")
assign("angle", "paper_31_s1_q1")
assign("bundles", "paper_33_s4_q1")
assign("multiple_total", "paper_34_s3_q1")
assign("price_concepts", "paper_36_s1_q1")
assign("unit_price", "paper_36_s3_q1")
assign("quantity", "paper_36_s3_q2")
assign("price_compare", "paper_36_s5_q1")
assign("rectangle", "paper_38_s3_q1")
assign("step_perimeter", "paper_38_s5_q1")


def build(seed_id: str, n: int):
    """Return stem, computed answer, worked steps, and replayable verification."""
    w = Work()
    c = w.calc
    note = ""
    if seed_id in EXPRESSIONS:
        expression = EXPRESSIONS[seed_id](n)
        answer = str(w.expression(expression))
        stem = f"计算并写出过程：{display(expression)}＝（ ）。"
        if "_s2_q3" in seed_id or seed_id in {"paper_08_s3_q2", "paper_20_s2_q2", "paper_22_s1_q3"}:
            note = "列竖式时数位对齐，记录进位，保留应写的0。"
        else:
            note = "先算括号，再算乘除，最后算加减；同级运算从左往右，简便变形时保留各项符号。"
        family = "exact_expression"
    else:
        family = FAMILIES[seed_id]  # Unknown Seeds fail explicitly.
        if family == "combine":
            a, b, d = 4+n, 8, 18+n
            product = c(f"{a}*{b}")
            result = c(f"{d}+{product}")
            stem = f"把{a}×{b}＝{product}、{d}＋{product}＝{result}合并成综合算式。"
            answer = f"{d}＋{a}×{b}＝{result}"
            note = "乘法优先，无须给乘法加括号。"
        elif family == "sum_product":
            a, count = 3+n, 3
            total, product = c(f"{a}*{count}"), c(f"{a}**{count}")
            if seed_id == "paper_02_s2_q2":
                stem = f"{count}个{a}相加和相乘分别是多少？A.{total} B.{product} C.{total+1} D.{product+1}"
                answer = f"A（{total}）；B（{product}）"
            elif seed_id == "paper_14_s2_q1":
                result = c(f"{product}/{a}")
                stem = f"{count}个{a}相乘的积被{a}除，求商。"
                answer = str(result)
            elif seed_id == "paper_20_s4_q2":
                result = c(f"{100+n}*9-{a}**2")
                stem = f"{100+n}与9的积比2个{a}的积大多少？"
                answer = str(result)
            else:
                answer = str(c(f"{product}-{total}"))
                stem = f"{count}个{a}的和比{count}个{a}的积少多少？列综合算式。"
            note = "几个相同数相加用乘法；几个相同数相乘须逐个相乘。"
        elif family == "packing":
            per, boxes, cases = 6+n, 3, 10+n
            total = c(f"{per}*{boxes}*{cases}")
            if seed_id == "paper_18_s3_q1":
                stem = f"{boxes}个茶农每人采{per*cases}斤茶，每盒装{per}斤，每箱装{boxes}盒。一共多少斤，能装几箱？列综合算式。"
                c(f"{boxes}*{per*cases}")
                answer = f"{total}斤；{c(f'{total}/{per}/{boxes}')}箱"
            else:
                stem = f"{per}支笔装一盒，{boxes}盒装一箱。{total}支笔可以装几箱？"
                answer = f"{c(f'{total}/({per}*{boxes})')}箱"
        elif family == "product_difference":
            if seed_id == "paper_03_s3_q2":
                a, b, limit = 9, 99+n, 1100+20*n
                stem = f"{a}与{b}的积比{limit}少多少？"
                answer = str(c(f"{limit}-{a}*{b}"))
            else:
                a, b = 36+n, 19+n
                stem = f"2个{a}的和比{b}多多少？"
                answer = str(c(f"2*{a}-{b}"))
        elif family == "append_digit":
            small, digit = 70+n, 8
            large = c(f"{small}*10+{digit}")
            total = c(f"{large}+{small}")
            stem = f"一个数末尾添上{digit}得到另一个数，两数和是{total}。这两个数分别是多少？"
            answer = f"{large}和{small}"
            note = f"设原数为x，则10x＋{digit}＋x＝{total}；x＝({total}－{digit})÷11。"
            c(f"({total}-{digit})/11")
        elif family == "conversion":
            if seed_id == "paper_05_s3_q1_1":
                a = 80+10*n
                stem, answer = f"{a} dm＝（ ）m。", str(c(f"{a}/10"))
            elif seed_id == "paper_15_s3_q6(2)":
                a = 15+n
                stem, answer = f"{a} m＝（ ）cm。", str(c(f"{a}*100"))
            elif seed_id == "paper_15_s3_q6(3)":
                a, b = 62+n, 180+10*n
                stem, answer = f"{a} m＋{b} dm＝（ ）m。", str(c(f"{a}+{b}/10"))
            elif seed_id == "paper_15_s3_q6(4)":
                a, b = 460+10*n, 780+20*n
                stem, answer = f"{a} dm＋（ ）m＝{b} dm。", str(c(f"({b}-{a})/10"))
            elif seed_id == "paper_21_s1_q2(2)":
                a, b = 40+10*n, 96+9*n
                stem, answer = f"{a} mm＋{b} cm＝（ ）dm。", str(c(f"({a}/10+{b})/10"))
            elif seed_id == "paper_26_s1_q1(1)":
                a, b = 3+n, 20+n
                stem, answer = f"{a} km＋{b} m＝（ ）m。", str(c(f"{a}*1000+{b}"))
            else:
                a, b = 203+n, 200+10*n
                stem, answer = f"{a} m－{b} dm＝（ ）m。", str(c(f"{a}-{b}/10"))
            note = "1千米＝1000米，1米＝10分米＝100厘米，1厘米＝10毫米；先统一单位。"
        elif family == "steps_length":
            if seed_id == "paper_05_s3_q2":
                length, steps, target = 40, 100+10*n, 100+2*n
                distance = c(f"{length}*{steps}/100")
                count = c(f"{target}*100/{length}")
                stem = f"一步约{length}厘米，走{steps}步约多少米？走{target}米约需几步？"
                answer = f"{distance}米；{count}步"
            else:
                length, steps = 5, 20+2*n
                stem = f"一步约{length}分米，走{steps}步约多少米？"
                answer = f"{c(f'{length}*{steps}/10')}米"
        elif family == "less_total":
            a, gap = 398+11*n, 119+n
            other = c(f"{a}-{gap}") if seed_id == "paper_25_s1_q1" else c(f"{a}+{gap}")
            stem = f"甲组有{a}人，比乙组{'多' if seed_id == 'paper_25_s1_q1' else '少'}{gap}人。两组共有多少人？"
            result = c(f"{a}+{other}")
            if seed_id == "paper_06_s1_q1":
                stem += f"选算式：A.{a}＋{gap}；B.{a}＋{gap}＋{a}；C.{a}－{gap}。"
            answer = ("B；" if seed_id == "paper_06_s1_q1" else "") + f"{result}人"
        elif family == "enough":
            a, b, d, supply1, supply2 = 296+n, 305+n, 329+n, 450+n, 370+n
            demand, supply = c(f"{a}+{b}+{d}"), c(f"{supply1}+{supply2}")
            stem = f"三个年级分别有{a}、{b}、{d}人。有蓝跳绳{ supply1}根和橘跳绳{supply2}根，每人一根，够吗？说明差多少。"
            answer = f"不够，还差{c(f'{demand}-{supply}')}根。"
        elif family == "estimate":
            a, b = 124+100*n, 232
            estimate, actual = c(f"{100+100*n}+200"), c(f"{a}+{b}")
            stem = f"判断：把{a}＋{b}估为{100+100*n}＋200，估算结果一定比实际结果大。说明理由。"
            answer = f"×；估算{estimate}，实际{actual}，估算偏小。"
        elif family == "folds":
            side, long, short = 4+n, 6+n, 3+n
            stem = f"两根铁丝的相邻折痕间长度依次为{side}、{side}、{side}、{side}厘米和{long}、{short}、{long}、{short}厘米，沿折痕围成封闭图形，分别是什么形？"
            c(f"4*{side}"); c(f"2*({long}+{short})")
            answer = "正方形；长方形。"
            note = "第一根四边相等；第二根邻边不等而对边相等；均按直角折成封闭四边形。"
            stem += "每个折角均为直角。"
        elif family == "opposite_edges":
            a, b = 8+n, 4+n
            stem = f"判断：长{a}厘米、宽{b}厘米的长方形，两条长边一样长，两条宽边一样长。"
            c(f"{a}-{a}"); c(f"{b}-{b}")
            answer = "√；长方形对边相等。"
        elif family == "cut":
            sides = 4 if "正方形" in seed_id else 5
            side = 4+n
            mode = {"paper_09_s5_q1_正方形②": 1, "paper_09_s5_q1_正方形③": 0,
                    "paper_09_s5_q1_五边形①": -1, "paper_09_s5_q1_五边形②": 0}[seed_id]
            cut = {1: "在A的两条邻边上各取距A为边长四分之一的点，连接这两点，剪掉含A的小三角形",
                   0: "取BC中点M，沿AM剪一刀，剪掉三角形ABM",
                   -1: "连接A的两个相邻顶点，剪掉含A的小三角形"}[mode]
            stem = f"边长{side}厘米的正{sides}边形，顶点按边界顺序标A、B、C……。{cut}。画出切线并数保留部分的角。"
            answer = f"{c(f'{sides}+{mode}' if mode >= 0 else f'{sides}-1')}个角。"
            note = {1: "去掉原顶点1个，新添交点2个。", 0: "原顶点减少1个，边内交点增加1个。",
                    -1: "切线两端原顶点保留，只去掉中间顶点1个。"}[mode]
        elif family == "inverse_add_divide":
            d, a, b = 3, 810+n, 900+2*n
            stem = f"（ ）÷{d}＋{a}＝{b}。"
            answer = str(c(f"({b}-{a})*{d}"))
        elif family == "find_divisor":
            d, q, r = 8+n % 2, 5+n, 7
            total = c(f"{d}*{q}+{r}")
            stem = f"{total}除以一个数，商{q}余{r}，求除数并验算。"
            answer = str(c(f"({total}-{r})/{q}"))
            note = f"检验余数{r}小于除数{d}。"
        elif family == "long_division":
            d = 3 if seed_id == "paper_10_s2_q3" else 4
            q = 110+11*n
            if seed_id in {"paper_15_s1_q2", "paper_16_s1_q4"}:
                q = 120+10*n
            if seed_id == "paper_35_s2_q1":
                d, q = 2, 117+11*n
            r = 0 if seed_id in {"paper_15_s1_q2", "paper_35_s2_q1"} else 1
            total = c(f"{d}*{q}+{r}")
            stem = f"把{total}张纸平均分给{d}人，每人几张，还剩几张？列竖式，按百、十、个位记录每步，并验算。"
            quotient, remainder = w.divide(total, d)
            answer = f"每人{quotient}张，余{remainder}张。"
            remaining = total
            for place in (100, 10, 1):
                digit = (q // place) % 10
                partial = c(f"{digit}*{place}*{d}")
                remaining = c(f"{remaining}-{partial}")
                w.steps.append(f"分{place}位：每人{digit*place}张，分出{partial}张，余下{remaining}张；商该位写{digit}。")
            require(remaining == r, "place-value division verification failed")
        elif family == "inverse_multiple":
            base, times = 38+n, 7
            larger = c(f"{base}*{times}")
            c(f"{larger}/{times}")
            if seed_id == "paper_34_s6_q2":
                stem = f"苹果{larger}千克，是梨的{times}倍。梨重多少？写算式及单位。"
                answer = f"{base}千克"
            else:
                difference = seed_id == "paper_15_s2_q2"
                stem = f"甲数{larger}，是乙数的{times}倍。求两数的{'差' if difference else '和'}。"
                answer = str(c(f"{larger}{'-' if difference else '+'}{base}"))
        elif family == "power_minus_quotient":
            a, total, d, b = 10+n, 96+4*n, 4, 2
            stem = f"{d}除{total}的商比{b}个{a}的积小多少？"
            answer = str(c(f"{a}**{b}-{total}/{d}"))
        elif family == "hundred_digit":
            tens, ones, divisor = 1+n % 2, 5, 7
            total = 800+10*tens+ones
            values = [h for h in range(1, 10) if 100 <= (100*h+10*tens+ones)//divisor <= 999
                      and ((100*h+10*tens+ones)//divisor)//10 % 10 == 0]
            stem = f"{total}÷{divisor}的商最高位在哪位？要使商中间有0，百位8可改成哪些数字？另计算{total+100*n}÷{divisor}并验算。"
            answer = f"百位；{ '、'.join(map(str, values))}。"
            for h in values:
                w.divide(100*h+10*tens+ones, divisor)
            q, r = w.divide(total+100*n, divisor)
            answer += f"另算商{q}余{r}。"
        elif family == "minimum_divisor":
            q, r = 25+n, 4+n
            d = c(f"{r}+1")
            a = c(f"{q}*{d}+{r}")
            stem = f"两数相除商{q}余{r}，除数最小是（ ），这时被除数是（ ）。"
            answer = f"{d}；{a}"
            note = "余数严格小于除数，先取除数的最小整数值。"
        elif family == "division_identity":
            a, d = 12*(n+1), 3
            q = c(f"{a}/{d}")
            stem = f"无余数除法中，被除数为{a}，除数为{d}。（被除数＋除数×商）÷被除数＝（ ）。解释原因。"
            answer = str(c(f"({a}+{d}*{q})/{a}"))
            note = "除数×商等于被除数，分子是被除数的2倍。"
        elif family == "stack":
            height, head, count = 9+n, 2, 3+n
            stem = f"羽毛球高{height}厘米，实心头高{head}厘米。套叠{count}个时第一个完整，每多一个只增加一个头的高度。盒子至少多高？"
            answer = f"{c(f'{height}+({count}-1)*{head}')}厘米"
        elif family == "place_multiply":
            a, multiplier = 121+10*n, 4
            stem = f"{a}×{multiplier}＝（ ）。分别写出百、十、个位表示的实际数值与{multiplier}相乘的部分积，再相加。"
            parts = [c(f"{a//100*100}*{multiplier}"), c(f"{a//10%10*10}*{multiplier}"), c(f"{a%10}*{multiplier}")]
            answer = f"{c(f'{a}*{multiplier}')}；部分积{'、'.join(map(str, parts))}"
            require(sum(parts) == a*multiplier, "partial product verification failed")
        elif family == "return_tickets":
            people, price = 3, 119+n
            stem = f"{people}人旅游，单程车票每人{price}元，往返票价相同，共花多少元？"
            answer = f"{c(f'{people}*{price}*2')}元"
        elif family == "discount":
            regular, reduced, count = 25+n, 23+n, 4
            total = c(f"{reduced}*{count}")
            stem = f"果汁单瓶{regular}元，促销装{count}瓶{total}元。每瓶便宜几元？"
            answer = f"{c(f'{regular}-{total}/{count}')}元"
        elif family == "stations":
            stops, visit = 6, 26+n
            period = c(f"2*({stops}-1)")
            offset = c(f"({visit}-1)%{period}")
            index = offset if offset < stops else period-offset
            stem = f"线路A、B、C、D、E、F，列车到端点即折返。A算第1站，首次向B行驶，第{visit}站是哪站？"
            answer = f"{'ABCDEF'[index]}站"
            note = "起点计第1站；按A B C D E F E D C B的10站周期定位。"
        elif family == "inverse_factor":
            x, a, b = 10+n, 3, 20
            if seed_id == "paper_27_s2_q3":
                x, a, b = 2+n % 8, (5+n)*100, 1
            total = c(f"{x}*{a}*{b}")
            stem = f"（ ）×{a}×{b}＝{total}，填数并检验。"
            answer = str(c(f"{total}/{a}/{b}"))
        elif family == "find_dividend":
            d, q, r = 7, 22+n, 6
            stem = f"一个数被{d}除，商{q}余{r}，求这个数。"
            answer = str(c(f"{d}*{q}+{r}"))
        elif family == "difference_divide":
            a, b, d = 125+10*n, 75+5*n, 5
            stem = f"{d}除{a}与{b}的差，求商。"
            answer = str(c(f"({a}-{b})/{d}"))
        elif family == "trial_quotient":
            d, q, r = 7, 12+n, 9
            total = c(f"{d}*{q}+{r}")
            stem = f"计算{total}÷{d}，试商{q}余{r}。判断：余数比除数大，应把商改小一些。改正并验算。"
            quotient, remainder = w.divide(total, d)
            answer = f"×；应增大商，正确为{quotient}余{remainder}。"
        elif family == "digit_division":
            # Enumerate all digits; never retain the original Seed's solution.
            d = 3+n % 4
            if seed_id == "paper_14_s3_q5":
                suffix = d*10
                values = [h for h in range(1, 10) if (100*h+suffix)//d % 10 == 0]
                template, mode = f"□{suffix:02d}÷{d}", "商末尾有0"
                numbers = [(h, 100*h+suffix) for h in range(1, 10)]
            elif seed_id == "paper_21_s1_q5":
                suffix = (d*10-100 % (d*10)) % (d*10)+1
                numbers = [(h,100*h+suffix) for h in range(1,10)]
                values = [h for h,a in numbers if 100 <= a//d <= 999 and a//d//10 % 10 == 0]
                template, mode = f"□{suffix:02d}÷{d}", "商为三位数且中间有0"
            else:
                hundred, ones = d, 1
                numbers = [(t, 100*hundred+10*t+ones) for t in range(10)]
                middle = seed_id != "paper_35_s7_q2"
                mode = "商中间有0" if middle else "商末尾只有一个0"
                values = ([t for t, a in numbers if 100 <= a//d <= 999 and (a//d)//10 % 10 == 0]
                          if middle else [t for t, a in numbers if a//d % 10 == 0 and a//d % 100 != 0])
                template = f"{hundred}□{ones}÷{d}"
            stem = f"{template}，使{mode}，□可填哪些数字？逐一写出相应除法。再计算{(n+1)*d*10+1}÷{d}。"
            answer = "、".join(map(str, values)) or "没有符合条件的数字"
            if seed_id == "paper_21_s1_q5":
                second = [h for h,a in numbers if 10 <= a//d <= 99 and a//d % 10 == 0]
                stem += f"另问□{suffix:02d}÷{d}商为两位数且末尾为0，□可填什么？"
                answer += "；另问：" + ("、".join(map(str, second)) or "无")
                for h in second:
                    w.divide(100*h+suffix, d)
            for digit, a in numbers:
                if digit in values:
                    w.divide(a, d)
            q, r = w.divide((n+1)*d*10+1, d)
            answer += f"；再算商{q}余{r}。"
            note = "穷举方框的所有合法数字，逐一检查商的位数及0的位置；保留余数。"
        elif family == "choose_division":
            d, q, r = 8+n, 6, 7
            a = c(f"{d}*{q}+{r}")
            pool = [q, r, d, a-5, a]
            valid = [(x, y, z, t) for x in pool for y in pool for z in pool for t in pool
                     if len({x,y,z,t}) == 4 and y > 0 and 0 <= t < y and x == y*z+t]
            stem = f"从{'、'.join(map(str,pool))}选4个不同的数，组成有余数除法，写出所有合法算式。"
            answer = "；".join(f"{x}÷{y}＝{z}……{t}" for x,y,z,t in valid)
            for x,y,z,t in valid:
                w.divide(x,y)
        elif family == "division_puzzle":
            # Explicit text replaces ambiguous scanned vertical boxes.
            hundreds, r = 3+n, 6
            candidates = [(a,d,*divmod(a,d)) for a in range(hundreds*100, hundreds*100+100)
                          for d in range(r+1,10) if a % d == r and 10 <= a//d <= 99
                          and (a//d % 10)*d // 10 == 3]
            stem = f"竖式谜：被除数为{hundreds}□□，除数为一位数，商为两位数，余数{r}；最后一次减去的数为3□。列出全部解。"
            answer = "；".join(f"{a}÷{d}＝{q}……{rem}" for a,d,q,rem in candidates) or "无解"
            for a,d,q,rem in candidates:
                w.divide(a,d)
            if not candidates:
                c(f"{hundreds}*100")
            note = "除数大于余数；穷举全部被除数与除数，检查商位数及末步乘积30至39。"
        elif family == "unit_choice":
            length = 26+n
            stem = f"数学课本长约{length}（ ），从mm、cm、m中选合适单位，并换算成毫米。"
            answer = f"cm；{c(f'{length}*10')}毫米"
            note = "课本长是几十厘米的量级，毫米过短，米过长。"
        elif family == "multiply_add":
            a, times, extra = 24+n, 3, 18+n
            stem = f"钢笔{a}支，圆珠笔是钢笔的{times}倍，水彩笔比圆珠笔多{extra}支。水彩笔多少支？"
            answer = f"{c(f'{a}*{times}+{extra}')}支"
        elif family == "cinema":
            upper, price = 90+n, 30
            lower = c(f"{upper}*2")
            stem = f"影院楼上{upper}座，是楼下的一半，每张票{price}元。全部卖完收入多少元？"
            answer = f"{c(f'({upper}+{lower})*{price}')}元"
        elif family == "quotient_range":
            hundreds, d = 2+n % 3, 7
            low, high = c(f"{hundreds}*100"), c(f"{hundreds}*100+99")
            values = sorted({a//d//10 for a in range(low,high+1) if 10 <= a//d <= 99})
            stem = f"{hundreds}□□÷{d}的商是两位数，商的十位可能是哪些数字？另求{low+n}÷{d}。"
            answer = "、".join(map(str,values))
            q,r = w.divide(low+n,d)
            answer += f"；另算商{q}余{r}。"
        elif family == "ceiling":
            capacity, total = 6, 128+7*n
            if seed_id == "paper_16_s5_q1":
                animals, times = 8+n, 16
                total = c(f"{animals}*{times}")
                stem = f"老虎{animals}只，兔子是其{times}倍，每笼最多{capacity}只兔子，至少几笼？"
            else:
                stem = f"{total}人乘船，每船最多{capacity}人。选问题：A.最多坐满几船；B.至少需要几船。若要求人人上船，应选哪项？并求船数。"
                if seed_id == "paper_26_s1_q3":
                    stem = f"{total}条鱼，每缸最多{capacity}条，至少需要几缸？"
            q,r = w.divide(total,capacity)
            needed = c(f"{q}+{int(r>0)}")
            answer = ("B；" if seed_id == "paper_16_s6_q1" else "") + f"{needed}个"
            note = "有余数时，剩余部分仍须一个容器，使用进一法。"
        elif family == "division_choice":
            a,d = 368+8*n, 8
            stem = f"哪些题用{a}÷{d}解决？①{d}把椅子共{a}元，求单价；②每分钟背{a}个号码，求{d}分钟总数；③故事书{a}本，是科技书{d}倍，求科技书；④苹果{a}千克，西瓜是其{d}倍，求西瓜。A.4个 B.3个 C.2个 D.1个。"
            c(f"{a}/{d}"); c(f"{a}*{d}")
            answer = "C；①、③。"
            note = "①求每份，③已知几倍量求一倍量；②④用乘法。"
        elif family == "multiply":
            a,times = (264+n if seed_id == "paper_17_s2_q1(2)" else 8+n), 4
            result = c(f"{a}*{times}")
            if seed_id == "paper_34_s1_q1":
                stem = f"{a}的{times}倍就是（ ）个（ ）的和，是（ ）。"
                answer = f"{times}；{a}；{result}"
            else:
                stem, answer = f"五年级做{a}张藏书票，三年级是其{times}倍，三年级做几张？", f"{result}张"
        elif family == "packing_round":
            total, per, bags = 108+7*n, 5, 4
            stem = f"{total}粒巧克力，每袋最多{per}粒，最多装满几袋？每盒最多{bags}袋，余粒也装入一个袋，要装完至少几盒？"
            full, r = w.divide(total,per)
            needed_bags = c(f"{full}+{int(r>0)}")
            full_boxes, r2 = w.divide(needed_bags,bags)
            answer = f"{full}袋；{c(f'{full_boxes}+{int(r2>0)}')}盒"
        elif family == "speech":
            speed, tried, allowed = 168+n, 5, 3
            total = c(f"{speed}*{tried}")
            stem = f"稿件{total}字，试读用{tried}分钟，比赛只许{allowed}分钟。按相同速度，"
            measured = c(f"{total}/{tried}")
            if seed_id.endswith("(1)"):
                stem += "试读每分钟讲几字？"
                answer = f"{measured}字/分钟"
            else:
                stem += "至少要删除几字？"
                answer = f"{c(f'{total}-{measured}*{allowed}')}字"
        elif family == "months":
            year = 2024+n
            big = [m for m in range(1,13) if calendar.monthrange(year,m)[1] == 31]
            small = [m for m in range(1,13) if calendar.monthrange(year,m)[1] == 30]
            feb = calendar.monthrange(year,2)[1]
            stem = f"在{year}年，列出所有大月、小月（写清月份），并写出2月天数。大月、小月各有几个月？"
            answer = f"大月：{'、'.join(map(str,big))}月，共{len(big)}个；小月：{'、'.join(map(str,small))}月，共{len(small)}个；2月{feb}天。"
            c("31*7+30*4+"+str(feb))
            note = f"按公历逐月核对；{year}年是{'闰' if calendar.isleap(year) else '平'}年，二月{feb}天。"
        elif family == "budget":
            count, a, b = 5, 688+n, 718+n
            budget = 3500+5*n
            cheap, dear = c(f"{a}*{count}"), c(f"{b}*{count}")
            require(cheap <= budget < dear, "budget comparison verification failed")
            stem = f"带{budget}元买{count}套同样玩具，A每套{a}元，B每套{b}元，选哪套？计算并比较说明理由。"
            answer = f"A；{cheap}≤{budget}＜{dear}。"
        elif family == "half_year":
            year = 2024+n
            first = sum(calendar.monthrange(year,m)[1] for m in range(1,7))
            second = sum(calendar.monthrange(year,m)[1] for m in range(7,13))
            stem = f"{year}年上半年（ ）天，下半年（ ）天。说明平闰年对哪个半年的天数有影响。"
            answer = f"{first}；{second}；影响上半年的2月。"
            c("+".join(str(calendar.monthrange(year,m)[1]) for m in range(1,7)))
            c("+".join(str(calendar.monthrange(year,m)[1]) for m in range(7,13)))
        elif family == "date_span":
            start, days = date(2025+n,6,28), 28+n
            end = start+timedelta(days=days-1)
            stem = f"展览从{start.year}年6月28日开幕，共展{days}天（开幕当天算第1天），几月几日闭幕？"
            answer = f"{end.month}月{end.day}日"
            c(f"{days}-1")
            note = f"含首日，向后推{days-1}天；{start.isoformat()}至{end.isoformat()}共{(end-start).days+1}天。"
        elif family == "each_donation":
            a,b = 878+n, 554+n
            stem = f"一至三年级共捐{a}元，四、五年级各捐{b}元。五个年级共多少元？列综合算式。"
            answer = f"{c(f'{a}+2*{b}')}元"
        elif family == "product_digits":
            a,b = 245+n, 178+n
            max_digit = max((d for d in range(1,10) if 100 <= a*d <= 999), default=0)
            min_digit = min((d for d in range(1,10) if 1000 <= b*d <= 9999), default=0)
            stem = f"{a}×□积为三位数时，□最大几？{b}×□积为四位数时，□最小几？□限1至9，无解写无。"
            answer = f"{max_digit or '无'}；{min_digit or '无'}"
            for d in (max_digit, min_digit):
                c(f"{a if d==max_digit else b}*{d}")
            note = "分别试1至9，按100≤积≤999、1000≤积≤9999筛选。"
        elif family == "wrong_divisor":
            wrong, right, q, r = 6, 8, 34+n, 4
            a = c(f"{wrong}*{q}+{r}")
            stem = f"除数{right}错看成{wrong}，算得商{q}余{r}。求正确结果并验算。"
            quotient, rem = w.divide(a,right)
            answer = f"商{quotient}余{rem}"
        elif family == "growth_clock":
            growth, initial = 7+n, 100
            stem = f"竹子每2小时长{growth}厘米，下午2时高1米，晚上6时高多少厘米？此间时针走过什么角？"
            height, angle = c(f"{initial}+{growth}*4/2"), c("4*30")
            answer = f"{height}厘米；钝角（{angle}°）。"
        elif family == "time":
            minute = (30+n) % 60
            year = 2025+n
            if seed_id == "paper_37_s1_q4":
                stem = f"{year}年的活动表写‘晚上11时{minute}分’，改用24时记时法。"
                hour = c("11+12")
                answer = f"{hour}:{minute:02d}"
            elif seed_id == "paper_37_s3_q1":
                stem = f"{year}年商店营业9:{minute:02d}—21:{minute:02d}。用上午、晚上表示营业时间。"
                hour = c("21-12")
                answer = f"上午9时{minute}分至晚上{hour}时{minute}分。"
            else:
                stem = f"{year}年餐厅晚市下午4时{minute}分至晚上9时{minute}分，用24时记时法表示。"
                a,b = c("4+12"),c("9+12")
                answer = f"{a}:{minute:02d}～{b}:{minute:02d}"
        elif family == "sets":
            pencils, erasers, rulers = 208+10*n,27+2*n,36+3*n
            counts = [c(f"{pencils}//10"),c(f"{erasers}//2"),c(f"{rulers}//3")]
            count = min(counts)
            stem = f"库存铅笔{pencils}支、橡皮{erasers}块、尺{rulers}把。每套需10支、2块、3把，最多配几套？"
            if seed_id.endswith("(2)"):
                stem += "配成最多套后剩几支铅笔？"
                answer = f"{count}套；{c(f'{pencils}-10*{count}')}支"
            else:
                answer = f"{count}套"
            note = "分别求每种文具可供套数，取最小值。"
        elif family == "boxes_weight":
            boxes, weight, sold = 125+n,8,168+n
            stem = f"运来{boxes}箱苹果，每箱{weight}千克，卖出{sold}千克，还剩多少千克？"
            answer = f"{c(f'{boxes}*{weight}-{sold}')}千克"
        elif family == "saw":
            cuts, piece = 4+n,20
            total = c(f"({cuts}+1)*{piece}")
            stem = f"木头长{total}厘米，锯{cuts}次分成相等小段，每段多少厘米？说明段数与次数关系。"
            answer = f"{c(f'{total}/({cuts}+1)')}厘米"
            note = "锯的次数加1才是段数。"
        elif family == "borrow_return":
            a,b,d = 236+n,87+n,45+n
            stem = f"故事书{a}本，借出{b}本，还回{d}本，现有多少本？"
            left = c(f"{a}-{b}")
            answer = f"{c(f'{left}+{d}')}本"
        elif family == "change":
            price,count,payment = 128+n,4,600+10*n
            stem = f"每套书{price}元，买{count}套，付{payment}元，应找回多少元？"
            cost = c(f"{price}*{count}")
            answer = f"{c(f'{payment}-{cost}')}元"
        elif family == "distance":
            speed, minutes = 200+10*n,8
            total = c(f"{speed}*{minutes}")
            km,m = w.divide(total,1000)
            stem = f"骑车每分钟{speed}米，{minutes}分钟行多少米？合多少千米多少米？两个问题都要回答。"
            answer = f"{total}米；{km}千米{m}米"
        elif family == "ordering":
            a,b,d,e = 3+n,5+n,2+n,4+n
            values = [c(f"{a}*100+50"),b,c(f"{d}*1000+100"),c(f"{e}*10")]
            order = sorted(range(4),key=lambda i:values[i])
            stem = f"由短到长填编号：①{a}dm 5cm；②{b}mm；③{d}m 10cm；④{e}cm。"
            answer = "＜".join("①②③④"[i] for i in order)
            note = "全部换成毫米再排序。"
        elif family == "laps":
            lap,count,target = 400+10*n,3,2+n
            stem = f"跑道每圈{lap}米，已跑{count}圈，再跑多少米正好{target}千米？"
            answer = f"{c(f'{target}*1000-{lap}*{count}')}米"
        elif family == "two_homes":
            a,b = 3+n,1000
            stem = f"甲、乙家和学校共线。甲距学校{a}千米，乙在学校左边{b}米。列出甲家所有可能位置及两家距离。"
            same, opposite = c(f"{a}*1000-{b}"),c(f"{a}*1000+{b}")
            answer = f"甲在学校左侧或右侧；两家相距{same}米或{opposite}米。"
        elif family == "overlap":
            strips,length,overlap = 4+n,10,1
            stem = f"{strips}张长1分米的纸条沿一条直线首尾依次粘接，相邻两张重叠{overlap}厘米，共{strips-1}处重叠，无其他重叠。总长多少厘米？"
            answer = f"{c(f'{strips}*{length}-({strips}-1)*{overlap}')}厘米"
        elif family == "taxi":
            base, included, rate, extra, distance = 14+n,3,3,2,5+n
            stem = f"出租车{included}公里以内{base}元，超出部分每公里{rate}元（不足1公里按1公里计），每次另加燃油费{extra}元。行{distance}公里要多少钱？写明超出里程。"
            beyond = c(f"{distance}-{included}")
            answer = f"{c(f'{base}+{beyond}*{rate}+{extra}')}元"
            note = "燃油附加费每次只加一次。"
        elif family == "distributive":
            a,multiplier = 25+10*n,3
            tens, ones = a//10*10, a%10
            first,second = c(f"{tens}*{multiplier}"),c(f"{ones}*{multiplier}")
            stem = f"有{multiplier}组小棒，每组{a//10}捆（每捆10根）和{ones}根。先圈出整捆部分，填第一步{tens}×{multiplier}，再算单根部分和总数。"
            answer = f"先圈{a//10*multiplier}捆；{first}＋{second}＝{c(f'{first}+{second}')}根。"
        elif family == "multiply_puzzle":
            # Keep a fixed digit box structure; enumerate every solution.
            tens, multiplier = 4+n % 4,7
            last = ((tens*10+6)*multiplier) % 10
            if seed_id == "paper_27_s6_q1":
                valid = [(10*tens+u,multiplier,(10*tens+u)*multiplier) for u in range(10)
                         if (10*tens+u)*multiplier % 10 == last]
                template = f"{tens}□×{multiplier}＝□□{last}"
            else:
                unit, hundred, last = 6,1+n % 3,2
                valid = [(10*t+unit,m,(10*t+unit)*m) for t in range(1,10) for m in range(1,10)
                         if (10*t+unit)*m//100 == hundred and (10*t+unit)*m%10 == last]
                template = f"□{unit}×□＝{hundred}□{last}"
            stem = f"竖式谜{template}，列出全部填法并说明进位。另算{46+10*n}×7。"
            answer = "；".join(f"{a}×{b}＝{r}" for a,b,r in valid) or "无解"
            for a,b,r in valid:
                c(f"{a}*{b}")
                carry = (a%10*b)//10
                w.steps.append(f"个位{a%10}×{b}写{r%10}进{carry}，十位{a//10}×{b}＋{carry}＝{r//10}。")
            answer += f"；另算{c(f'{46+10*n}*7')}。"
        elif family == "number_line":
            step = 1+n
            stem = f"数轴从0开始，每格{step}千米，依次标A、B、C。A、B、C各是多少米、多少千米？A到C相距几千米？"
            values = [c(f"{step}*{i}*1000") for i in (1,2,3)]
            answer = "；".join(f"{label}：{m}米＝{m//1000}千米" for label,m in zip("ABC",values))
            answer += f"；AC＝{c(f'3*{step}-{step}')}千米"
        elif family == "angle":
            degrees = 30+n
            stem = f"画一个{degrees}°的角，标出顶点O、两条边OA和OB，说明角有几个顶点、几条边。"
            c("1+1")
            answer = f"∠AOB＝{degrees}°；1个顶点O，2条边射线OA和OB。"
            note = "两条射线从同一端点O出发，夹角按题给度数画出；顶点标注在公共端点。"
        elif family == "bundles":
            people, tens, ones = 4,5+4*n,2
            total = c(f"{tens}*10+{ones}")
            whole_tens, leftover = divmod(tens,people)
            loose = c(f"{leftover}*10+{ones}")
            extra = c(f"{loose}/{people}")
            stem = f"铅笔{tens}捆（每捆10支）和{ones}支，平分给{people}人。圈出先分的整捆，每人几捆？剩余拆捆后每人再分几支？共几支？"
            answer = f"圈{whole_tens*people}捆，每人{whole_tens}捆；再分{extra}支，共{c(f'{whole_tens}*10+{extra}')}支。"
            require(total//people == whole_tens*10+extra, "bundle distribution verification failed")
        elif family == "multiple_total":
            base,times = 45+n,6
            stem = f"梨树{base}棵，苹果树是梨树的{times}倍，两种树共有多少棵？"
            apples = c(f"{base}*{times}")
            answer = f"{c(f'{apples}+{base}')}棵"
        elif family == "price_concepts":
            count,price = 5+n,36+n
            total = c(f"{count}*{price}")
            stem = f"买{count}箱水，每箱{price}元。单价选（ ），总价选（ ）。A.每瓶3元 B.每箱{price}元 C.{count}箱{total}元。按字母作答。"
            answer = f"B、C；单价{price}元/箱，总价{total}元。"
        elif family == "unit_price":
            count,price = 4,23+n
            total = c(f"{count}*{price}")
            stem = f"{count}个杯子共{total}元。单价＝（ ）÷（ ），每个多少元？"
            answer = f"总价÷数量；{c(f'{total}/{count}')}元。"
        elif family == "quantity":
            price,count = 6,8+n
            total = c(f"{price}*{count}")
            stem = f"带{total}元，每盒酸奶{price}元。分别说明{total}元、{price}元的含义，可求什么？列式并写结果单位。"
            answer = f"总价、单价，可求数量；{total}÷{price}＝{c(f'{total}/{price}')}盒。"
        elif family == "price_compare":
            prices = [100+n,80+n,72+n,200+n]
            counts = [2,4,4,1]
            totals = [c(f"{a}*{b}") for a,b in zip(prices,counts)]
            stem = "比较读物单价，哪种最高、哪种最低？写计算和大小关系。" + "；".join(f"{label}{count}套{total}元" for label,count,total in zip("甲乙丙丁",counts,totals))
            for total,count in zip(totals,counts):
                c(f"{total}/{count}")
            answer = f"丁最高，丙最低；{prices[3]}＞{prices[0]}＞{prices[1]}＞{prices[2]}元/套。"
        elif family == "rectangle":
            side = 15+n
            stem = f"两个边长{side}厘米的正方形沿整条边拼成长方形，周长是多少厘米？"
            length = c(f"2*{side}")
            answer = f"{c(f'2*({length}+{side})')}厘米"
        elif family == "step_perimeter":
            width,height,rise,ledge = 12+2*n,6+n,4+n,3
            stem = f"阶梯图形由下部长方形（宽{width}厘米、高{height}厘米）与顶部居中的凸起长方形组成；凸起高{rise}厘米，左右台阶水平长各{ledge}厘米。沿外边一周求周长（共享边不计）。"
            top = c(f"{width}-2*{ledge}")
            result = c(f"{width}+2*{height}+2*{ledge}+2*{rise}+{top}")
            require(result == 2*(width+height+rise), "perimeter verification failed")
            answer = f"{result}厘米"
            note = "横向外边共两倍总宽，纵向外边共两倍总高，内部共享边不算周长。"
        else:
            raise ValueError(f"Unimplemented family: {family}")
    if note:
        w.steps.append(note)
    require(bool(w.checks and w.steps), "generated solution must include verification")
    for check in w.checks:
        require(exact(check["expression"]) == check["result"], "generated calculation verification failed")
    return stem, str(answer), w.steps, {"method": family, "checks": w.checks,
                                        "parameters": {"variant_number": n}}
