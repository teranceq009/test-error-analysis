# Math Seed Bank

三年级数学批改卷的可审计错题库。先人工核对原图中的打印题干、铅笔作答和红笔批改，再保存分卷统计与错题/警示题 Seeds，生成带来源索引的变式和可编辑 Word 练习。

完整语料：**39 张上传照片对应 38 张实物卷**：26 张课堂练习（其中 `paper_24` 使用两张照片）加12张双页导学单，共24份导学单。

当前基线：**38 张卷、623 题、942 个答题空位；正确 477 题、错误 136 题、△ 警示 10 题，共 146 个 Seeds**。原始批改符号为 `/` 776 个、`✓` 42 个、`×` 125 个、又形叉 13 个、`?` 8 个、`△` 15 个、圈改/行内订正 10 处。题数与符号数采用不同口径。

Batch 3C 按照片37、36、27、35、34依次建立 `paper_34`–`paper_38`，单元依次为4、4、4、5、6；Seeds数为3、3、4、4、2。使用 `python scripts/build_batch_3c.py` 重建。保留234÷2＝47旁的红问号、营业时间题同题的×及△9:00、月份列表的原答与订正；正确的月历表和全年天数计算只保存计数。位值分配图与周长图有结构化数据、校验及实际图像输出；阶梯图的4厘米标注在竖边，核验周长44厘米。

Batch 3B 按照片30、29、28、39、38依次建立 `paper_29`–`paper_33`，单元依次为2、3、3、3、4；Seeds数为0、2、1、0、1。使用 `python scripts/build_batch_3b.py` 重建这五卷。全正确的两卷保存空 Seeds 数组，正确题不保存单题内容。导学单(9)作角题保留红问号；导学单(14)漏圈图与整捆数订正归入同一Seed，原始×和圈改分别计数。出租车题的20元在数学上成立，因明确红叉仍保留，并注明批改疑点。

Batch 3A 将照片25作为 `paper_24` 第3页合并，新增1个Seed；照片26、33、32、31分别建立 `paper_25`–`paper_28`，包含2、4、4、1个Seeds。使用 `python scripts/build_batch_3a.py` 重建完整的24–28卷；较早的 `build_batch_21_24.py` 只保留当时的两页基线，不用于恢复完整的paper_24。

纸条题同时保留“四张”的印刷文字、仅两张的印刷图、原答34及批改旁19：按四张依次重叠应为37厘米，图示两张则为19厘米。导学单(2)两道△竖式谜分别记录，右题有7组合法解；导学单(4)同一题的两个×及一个△原始计数分别保留，题数不重复。被红笔覆盖而无法确读的原答明确注明不确定性。

## Standalone checkout and privacy

The public repository includes all 38 paper records, 146 Seeds, source code,
rebuild scripts, tests, and the three reviewed sample outputs. Student worksheet
photos, audit crops, visual previews, and temporary outputs stay local and are
excluded by `.gitignore`. Keep private photos in `raw_images/` and
`upright_images/` when using the full local corpus.

Run these commands from the repository root on Windows or Linux:

```sh
python -m pip install '.[test]'
python -m math_seed_bank.cli validate --data data
python -m pytest
```

With `upright_images/` present, tests open the real photos and check bounding
boxes against their dimensions. Without it, tests validate all 38 primary image
references, the additional continuation photo, and every Seed's page provenance.
Rebuilders resolve photo names from the checked-in paper inventory when private
photos are absent; an incomplete local photo directory still fails validation.
The crop preprocessing test uses the real audit crop when `outputs/crops/`
exists and a synthetic red-mark crop otherwise. Tests write only to temporary
directories. GitHub Actions runs this photo-free mode on Python 3.13 / Ubuntu.
Obsolete scratch-session Codex bridge drivers have been removed; rebuilding and
validation require only this checkout and the dependencies in `pyproject.toml`.

## 快速运行

在项目根目录使用 PowerShell；以下命令使用 PATH 中的 Python。依赖见 `pyproject.toml`：Pillow、NumPy、python-docx，测试使用 pytest。使用 `PYTHONPATH` 可直接运行 `src/` 下的代码，无需安装项目。

```powershell
$taskPython = 'python'
$env:PYTHONPATH = (Join-Path (Get-Location).Path 'src')

& $taskPython -m math_seed_bank.cli validate
& $taskPython -m math_seed_bank.cli report --output outputs
& $taskPython -m math_seed_bank.cli export-docx --include-variants --output outputs/sample_mistake_sheet.docx
& $taskPython -m pytest -v
```

新环境可先运行 `& $taskPython -m pip install -e '.[test]'`。Python 最低版本为 3.11，本次验证使用 3.13。CLI 和 pytest 均无需网络、OCR 服务或 Microsoft Word；可视化分页核验另外需要文档渲染器。

`export-docx` 默认只输出 Seeds；`--include-variants` 在选中的 Seeds 中寻找适配的算术、长度换算、包装问题父题，最多增加三个示例变式。当前全量导出包含 **146 个 Seeds + 3 个变式 = 149 题**。示例变式不会改变注册表中的题数或 Seeds 数。

### Seed → Variant → 掌握

`generate_variant_for_seed(seed, variant_number=1)` 覆盖全部 **146 个 Seeds**，按原知识点、题型及原答错误生成新数字，并计算核验答案、解析与可重放的算式检查。变式继承全部来源索引；图形题使用条件完整的文字改编，避免沿用旧图中的数字。

每次 `export_docx` / `export-docx` / `next-sheet` 都保存同名的 `.manifest.json`，也可用 `--manifest-out` 指定路径。manifest 按 Word 最终题序记录来源、父题、变式编号、触发标记及初始 `pending` 结果，携带累计掌握状态。DOCX 包内也保存 manifest 副本与逐题来源 JSON。

```powershell
& $taskPython -m math_seed_bank.cli next-sheet --paper-id paper_01 --output outputs/round1.docx
# grades.json 内容示例：{"1":"correct","2":"wrong"}；也可用精确 seed_id / variant_id 作键
& $taskPython -m math_seed_bank.cli grade-sheet --sheet outputs/round1.docx --results grades.json
& $taskPython -m math_seed_bank.cli next-sheet --paper-id paper_01 --previous-sheet outputs/round1.docx --output outputs/round2.docx
# 原导出命令同样支持进阶：
& $taskPython -m math_seed_bank.cli export-docx --paper-id paper_01 --previous-sheet outputs/round1.manifest.json --output outputs/round2.docx
```

Seed 答对才触发 Variant #1（`variant_option_triggered=True`）；Seed 答错或未评分继续原题。Variant #k 答错生成新数字的 #k+1，未评分则保留 #k，答对将父 Seed 标为 `mastered`，默认不再出题。`--include-mastered` 可纳入已掌握题的下一个变式。未提供历史时从 Seeds 开始。评分可分批提交，未指定题目保留原状态；`grade-sheet --output` 可另存评分副本。

下一轮只需最近一张已评分 manifest；也支持重复 `--previous-sheet`，按从旧到新的顺序重放。继续使用原来的单元、卷号、错误标记筛选参数。进阶模式每个父 Seed 只出一道题；兼容的 `--include-variants` 仍用于无历史的示例导出。所有题都已掌握时会导出空练习说明及保留掌握记录的 manifest。

筛选导出：

```powershell
& $taskPython -m math_seed_bank.cli export-docx --unit-number 3 --output outputs/unit_3.docx
& $taskPython -m math_seed_bank.cli export-docx --paper-id paper_09 --error-mark-type red_triangle_warning --output outputs/paper_09_warnings.docx
```

## 架构与数据流

```text
raw_images/ → image_prep → upright 图、红色 mask、overlay、manifest
                               ↓ 人工分层核验、计数、转录
data/papers/*.json + data/seeds/*.json
                       ↓ schema + Registry 关联校验
              report / query → variant_engine → word_exporter
                       ↓                         ↓
          summary_report.json/.md      .docx + customXml 来源索引
```

| 文件/目录 | 职责 |
|---|---|
| `src/math_seed_bank/schema.py` | `Paper`、`SectionCounts`、`Seed`、`Variant` 数据类及闭合字段验证 |
| `src/math_seed_bank/image_prep.py` | EXIF 方向归一、显式顺时针旋转、HSV 红墨掩膜、八连通候选框和叠加图 |
| `src/math_seed_bank/registry.py` | 加载全部卷与 Seeds，验证关联、统计一致性，按单元/卷/标记查询和生成报告 |
| `src/math_seed_bank/variant_engine.py`、`variant_specs.py` | 全部146个 Seeds 的方法适配、新数字生成、精确计算与来源继承；保留原有助手 |
| `src/math_seed_bank/progression.py` | manifest 持久化、逐题评分、Seed→Variant→mastered 进阶与历史重放 |
| `src/math_seed_bank/word_exporter.py` | 按源卷与章节分组，输出题干、作答空间、空白几何图、逐题来源标签和包内元数据 |
| `src/math_seed_bank/cli.py` | `prep-images`、`validate`、`report`、`export-docx`、`grade-sheet`、`next-sheet` |
| `src/math_seed_bank/batch_30_ingest.py` | 即将到来的 30 张卷的图像预处理入口，转发到 `prep-images` |
| `scripts/build_initial_data.py` | 首批 9 张卷的已核验统计与选择性转录，重新生成对应的 18 个 JSON 文件 |
| `data/papers/` | 每卷一个 JSON 对象，只保存索引、计数、版式 |
| `data/seeds/` | 每卷一个 JSON 数组，只保存错题和警示题；无错题时保存 `[]` |
| `upright_images/`、`outputs/crops/` | 首批来源图与人工复核裁图 |
| `outputs/` | 报告、示例 Word、红墨审计预览 |
| `tests/test_pipeline.py` | 数据回归、拒绝非法输入、图像/来源/Word/CLI 集成验证 |

## Schema 规则：Requirements 0、1、2、3、5

### Requirement 0：计数与题目归属

计数策略为 `numbered_leaf_tasks_v1`：单独作答的最末级小题、独立算式、独立几何图各算一题；同一句中的多个空仍算一题，另外累加 `answer_slot_count`。每节满足：

```text
question_count = correct_count + wrong_count + triangle_warning_count
flagged_count  = wrong_count + triangle_warning_count = Seed 数
```

`wrong_count` 只包含红叉、又形叉、红问号。`triangle_warning_count` 单列；一题同时有认可斜线和 △ 时只归入警示题。订正或中间步骤上的认可符号计入原始符号数，不会把仍有错误/警示的题重复计为正确题。

`raw_mark_counts` 必须完整包含六种标记，值必须是非负整数，不能是布尔值。`raw_correct_mark_count` 是 `/ + ✓`，`raw_wrong_mark_count` 是 `× + 又形叉 + ?`，后者不含 △。一个叉按一个可见批改符号计数，并非按两条线段计数；圈、强调下划线、文字批注、分数、印章和相邻卷上的笔迹排除。

注册表按章节核对错误/警示题数和 Seeds 数，同时逐类核对每个 Seed 的 `evidence.raw_error_marks` 之和与章节原始错误符号数。所有 `paper_id`、`seed_id` 及 `(source_paper_id, section_id, question_number)` 必须唯一。

| 卷 | 单元 | 题数 | 正确 | 错误 | △ | Seeds |
|---|---:|---:|---:|---:|---:|---:|
| paper_01 | 1 | 20 | 16 | 3 | 1 | 4 |
| paper_02 | 1 | 9 | 7 | 2 | 0 | 2 |
| paper_03 | 2 | 15 | 14 | 1 | 0 | 1 |
| paper_04 | 2 | 18 | 13 | 5 | 0 | 5 |
| paper_05 | 3 | 25 | 23 | 2 | 0 | 2 |
| paper_06 | 1 | 9 | 7 | 2 | 0 | 2 |
| paper_07 | 2 | 17 | 16 | 1 | 0 | 1 |
| paper_08 | 2 | 23 | 19 | 4 | 0 | 4 |
| paper_09 | 3 | 21 | 15 | 2 | 4 | 6 |
| 合计 | | 157 | 130 | 22 | 5 | 27 |

| 单元 | 卷数 | 题数 | 正确 | 错误 | △ | Seeds |
|---|---:|---:|---:|---:|---:|---:|
| 第一单元 | 3 | 38 | 30 | 7 | 1 | 8 |
| 第二单元 | 4 | 73 | 62 | 11 | 0 | 11 |
| 第三单元 | 2 | 46 | 38 | 4 | 4 | 8 |

### Requirement 1：版式蓝图

每个 `Paper` 必须有 `layout_format`，字段为 `page_mode`、`page_size`、`page_count`、`header`、`footer`、`sections`，可选 `document_type`。

- `page_mode` 为 `single_page`、`two_page_spread` 或 `multi_page`，分别对应1页、2页、至少3页；当前页面尺寸为 `A4 portrait`。
- 页眉保存原卷精确标题、完成时间（未印则为 `null`）、`班级/姓名/学号` 和居中对齐；普通页脚必须按顺序逐页列出数字或“第n页”。两页导学单设置 `document_type="guide_sheet"` 后也可用 `footer=[]` 或 `["导学单双页"]`，导出相应省略页码和未印的完成时间。
- 每节蓝图与计数节一一对应，保存 `section_id`、`page`、`continuation_page`、`columns`、`presentation`、`features`。跨页节的 Seed 允许位于起始页或指定的续页。
- 支持竖式、混合运算、填空、选择、应用题、判断、匹配、几何、思维广场等展示形式；特征包括内嵌方框、竖式模板、虚线框、笑脸、思考提示、几何图、路线图和表格提示。

Word 使用 A4、中文字体、卷标题、身份栏、章节标题、分栏表格、思维广场虚线框、空白几何图和 PAGE 页码字段。练习只含选中的错题/变式，重新分页；当前导出器是课堂风格重排，尚不逐像素复刻原卷的所有路线图、气泡和位置。来源蓝图保留完整可支持的结构，供后续渲染扩展。

`Paper.page_images` 可选，使用页码字符串映射到源图；未映射的页仍使用 `source_image`。注册表和导出器均按 Seed 的证据页码校验照片，第三页不会借用首页图作为证据。旧卷不增加此字段，序列化保持兼容。

`paper_strip_overlap` 重画原有两张纸条及1厘米重叠。`route_graph`、`angle_figure`、`perimeter_shape`、`clock_faces`、`segment_diagram`、`dot_grid` 当前以已核验的 `description` 安全输出图形说明；不会将空顶点当作多边形，也不会编造边、时刻或网格间距。精确图形重绘仍需要相应的结构化绘图条件。

### Requirement 2：打印、铅笔、红笔分层

| 图上标记 | JSON 枚举 | 题目归类 |
|---|---|---|
| 红 `/` | `red_slash` | 正确 |
| 红 `✓` | `red_check` | 正确 |
| 红 `×` | `red_cross` | 错误 Seed |
| 红色连笔又形叉 | `red_you_like` | 错误 Seed |
| 红 `?` | `red_question` | 错误 Seed，保留教师疑问 |
| 红 `△` | `red_triangle_warning` | 警示 Seed |
| 红圈/行内订正 | `red_circle_correction` | 错误/订正 Seed；每处独立订正计一次 |

统一使用 `red_triangle_warning`，不使用无 `red_` 前缀的别名。判断以核实的显式批改符号为依据；教师问号题即使算术结果正确也保留，并在 `review_note` 解释，不能臆造错误。

`printed_stem` 只转录打印题干；`pencil_student_answer` 固定含 `original_wrong_answer`、`pencil_correction`、`transcription_note`，订正未见时用 `null`。`red_teacher_note` 单独记录教师文字，未见时为空字符串。笔迹被覆盖时说明不确定性，不用订正替代原答。

`evidence` 固定含 `page`、`bbox`、`raw_error_marks`、`review_note`。`bbox = [left, top, right, bottom]` 使用完整 `source_image` 上的像素坐标，右/下边界为排他边界；不是裁图坐标。`diagram` 为 `null` 或包含 `kind`、归一化 `vertices`、`description` 的几何描述。

HSV 掩膜只生成候选红墨区域。它会检测印章、文字和跨题长笔画；连通框数量不能当作题数或叉数。方向先读取 EXIF，再按清单显式旋转，不自动猜测文字方向。

### Requirement 3：单元与来源主索引

`unit_number` 为正整数，`unit_label` 必须匹配，例如 `1/第一单元`、`3/第三单元`。当前标签验证支持第一至第十单元；扩展范围须同步修改 `schema.py`。

`Paper` 保存 `paper_id`、原卷精确 `paper_title`、`source_image`。Seed 与变式保存 `source_paper_id`、`source_paper_title`、`source_image`、`unit_number`、`unit_label`、`section_id`、`section_title`、`question_number`；所有来源字段必须与原卷/父题一致。章节 ID 是稳定的 `s1`、`s2` 等，标题保留原样，因此原卷重复出现“三、”也不重命名。

### Requirement 5：选择性记录

**正确题只保存计数，不保存题干或学生答案。** `Paper`、章节计数、版式、页眉及章节蓝图均使用闭合字段集，额外加入 `printed_stem`、`pencil_student_answer`、`correct_items` 等会报 `ValidationError`。正确题不创建单题记录，订正为正确题后同时删除 Seed 并调整章节统计。

错题/警示题的 `Seed` 必须保存完整来源、`error_mark_type`、红笔批注、打印题干、原铅笔答与订正、核验答案、非空 `solution_steps`、`knowledge_point`、`question_format_type`、证据与图形描述。`item_type` 必须为 `seed`，`parent_seed_id` 必须等于自身 `seed_id`；`red_slash` 和 `red_check` 不能成为 Seed 的主标记。

两张放大图复核已落实在数据、重建脚本和测试中：Paper 05 `s3/1(2)` 的跨入笔画来自上题红叉，应计正确并删除对应 Seed；Paper 09 五边形③无 △，应计正确，只保留正方形②③和五边形①②四个作图警示。正确题内容未继续转录。

## Seed 与变式的 provenance

Seed 是核验后的永久来源记录。`make_variant_from_seed()` 复制父 Seed 的来源字段，设置 `item_type="variant"`、`parent_seed_id=<原 seed_id>`、`variant_id=<seed_id>_v<number>`，并保存新的题干、答案、步骤、变式编号和 `generation` 参数。自动生成器在 `generation.target` 中保留父题知识点、题型与原答错误作为适配依据，练习题干不展示原答。`Registry.validate_variant()` 检查模型及父 Seed 存在，并核对来源/章节/题号逐项相等。

```python
from math_seed_bank.registry import Registry
from math_seed_bank.variant_engine import unit_conversion_variant

registry = Registry.load("data")
parent = registry.seeds["paper_05_s3_q1_1"]
variant = registry.validate_variant(unit_conversion_variant(parent, 90, "dm", "m"))
assert variant.parent_seed_id == parent.seed_id
assert variant.item_type == "variant"
```

算术助手采用受限 AST 和精确分数计算，仅允许整数与加减乘除/括号，结果必须为适龄的非负整数。长度助手支持 `mm/cm/dm/m/km` 并要求整数量值结果；包装助手要求正整数参数与整箱结果。直接调用这些底层助手时仍由调用者选择适配父题；自动生成器使用显式方法映射，遇到尚未配置的新 Seed 会拒绝生成。

每道 Word 题都有可见标签，例如 `[第1单元 | 课堂练习Ⅰ② | Seed]` 或 `[第3单元 | 课堂练习Ⅰ② | 变式 #1]`。包内 `customXml/math-seed-bank.json` 保存完整导出题目对象，并增加从 1 起的 `export_question_number`；记录顺序严格跟随最终显示顺序。DOCX 关系文件与内容类型声明关联该 JSON。可见标签便于查阅，JSON 内的 ID 和父子关系用于精确追溯；其中也保留核验答案、Seed 原答与步骤，不能把隐藏元数据当作答案隔离机制。

`export_docx` 校验源卷、章节与重复 ID。直接调用时先对变式运行 `registry.validate_variant()`；CLI 生成的变式已执行此关联校验。Word 导出不会把原卷拍照贴回练习题，几何图由空白图形描述重新绘制。

## 即将到来的 30 张卷如何入库

1. 将原图按稳定卷号命名并存入独立目录，例如 `raw_images/batch_30/`，分配 `paper_10` 至 `paper_39`。同一批图像的文件名 stem 必须唯一（`sheet.jpg` 与 `sheet.png` 会产生输出冲突并被拒绝）。一张源图若包含两页，仍对应一张卷，蓝图记为两页。
2. 建立 `raw_images/batch_30/rotations.json`，内容是文件名到顺时针 `0/90/180/270` 的映射，例如 `{"paper_10.jpg": 90, "paper_11.jpg": 0}`。EXIF 校正后才应用该角度；已转正的图片无需再次旋转。
3. 运行预处理，查看每张原图、掩膜、overlay 和候选框；若红笔较淡可调整饱和度阈值后重审。

   ```powershell
   & $taskPython -m math_seed_bank.cli prep-images --input raw_images/batch_30 --output outputs/batch_30_prep --rotations raw_images/batch_30/rotations.json --min-saturation 45
   # 等价的专用批次入口：
   & $taskPython -m math_seed_bank.batch_30_ingest --input raw_images/batch_30 --output outputs/batch_30_prep --rotations raw_images/batch_30/rotations.json
   ```

   输出为每图 `*_upright.png`、`*_mask.png`、`*_overlay.png` 和全批 `manifest.json`。manifest 的 `requires_manual_review` 固定为 `true`，不会自动生成已审核的 Paper/Seed JSON。

4. 在完整转正图上逐节数题、数空、识别红笔，建立 `data/papers/paper_10.json` 等文件。可参考 `paper_09.json` 的结构，替换全部来源、章节、计数和版式。`source_image` 指向固定保留的转正图路径，不要在入库后重命名或再次旋转。
5. 只为错误/△ 题建立 `data/seeds/paper_10_seeds.json` 等数组；为每题创建唯一 ID（例如 `paper_10_s2_q3`）。框选原题范围，分层转录，独立核算答案/步骤，再复核题号、单元、页码和红笔归属。一个多空题的多个错误符号归入同一 Seed 的 `raw_error_marks`。
6. 每完成一卷运行 `validate`；修复全部缺字段、来源、题数及原始符号数不一致问题。空 Seeds 数组合法，但其卷的错误/警示数必须为零。不在同一目录再存一份 `seeds_all.json`，加载器会读取所有 JSON，重复记录会失败。
7. 更新 `tests/test_pipeline.py` 的已核验卷数、逐卷/单元/总数基线，并保留首批裁图回归用例；不要用程序当前输出替代独立人工基线。重跑 `report`、所需的 `export-docx` 和完整 pytest；满批入库后应有 39 张卷。
8. 渲染最终 Word 并逐页检查题号、来源、中文、图形、断页和裁切。当前工作区的 `scripts/render_word.ps1` 可使用本机 Word 只读打开文档并输出分页 PNG/PDF 到 `outputs/word_preview/`，不修改源 DOCX；这些是内部核验文件。

首批重建命令为 `& $taskPython scripts/build_initial_data.py`。该脚本只维护 `paper_01`–`paper_09`，会覆盖它们的对应 JSON；首批后续修正需同时更新脚本及数据。新卷通过新的 JSON 入库，不把所有卷内容塞回首批脚本。

## 验证范围与输出

`tests/test_pipeline.py` 覆盖全部33张卷与七个单元的精确统计、原始符号数、Seed/章节关联、裁图修正与重建一致性、正确题内容拒绝、必填/类型/版式校验、跨页来源、查询、EXIF/旋转、HSV 边界与墨色分离、真实裁图预处理、候选框/manifest、变式答案与来源继承、非法算式、DOCX 图形/页码/来源及 `customXml` 关系和题号顺序，以及 CLI/批次入口。`tests/test_batch_3a.py` 补查第三页照片、导学单页脚、纸条题歧义、两道△竖式谜、多标记同题及新增图形安全输出。`tests/test_batch_3b.py` 核对本批照片/单元、空Seeds、红问号、数学上成立但被叉的题及圈图与捆数订正的合并归属。

Batch 3B 的 CLI 校验通过33张卷、130个Seeds。全量Word在测试临时目录中导出并验证包内图形、来源及133道题（含3个变式）。`outputs/summary_report.*` 与 `outputs/sample_mistake_sheet.docx` 仍为上一批24卷的快照，最终全批处理时再刷新；本批未进行Word逐页视觉核验。

最终报告写入 `outputs/summary_report.json` 与 `outputs/summary_report.md`；完整示例为 `outputs/sample_mistake_sheet.docx`。JSON 报告包含全部 Seeds 的详情，Markdown 包含统计与解析。测试使用临时目录写入，不修改已入库的数据或交付文件。
