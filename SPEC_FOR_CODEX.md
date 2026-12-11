# Specification for Codex (`gpt-6.1-sol`, reasoning_effort=high)

## Mission
Build the `math-seed-bank` project in the current repository root (`.`) to execute **Step 1** of the user's math mistake & variant worksheet workflow (9 initial worksheets now + 30 upcoming worksheets).

## Strict User Requirements
0. **Statistics & Indexing**:
   - Count total number of worksheets (`total_papers`).
   - Record each worksheet's exact title (`paper_title`).
   - Count correct items per worksheet (red pen `/` or `✓`). Record BOTH question-level count and raw red `/`+`✓` stroke count.
   - Count wrong items per worksheet (red pen `×`, cursive `又`-like cross mark, and red `?`). Separately track `△` correction flags (e.g., `"无需小括号"`, cut-angle fixes) while also storing them as Seeds with `error_mark_type = "triangle_warning"`.
1. **Paper Layout Recognition (`layout_format`)**:
   - Record each worksheet's visual layout structure so later we can regenerate Word (`.docx`) worksheets matching the exact style (page spread vs single page, title style, `完成时间`, `班级/姓名/学号` underline header, `一、二、三...` section headings & instructions, column grid, vertical calculation layout, `思维广场` dashed box + smiley/tip bubble, `第1页`/`第2页` footers).
2. **Red-Mark & Layer Separation**:
   - Distinguish **printed stem (打印体)**, **student pencil work (铅笔)**, and **red teacher marks (红笔)**:
     - Error marks: `red_cross` (`×`), `red_you_like` (`又`-like cursive cross), `red_question` (`?`), plus `red_triangle_warning` (`△`).
     - Correct marks: `red_slash` (`/`), `red_check` (`✓`).
   - Implement `image_prep.py` (orientation upright normalization + red-ink HSV mask overlay debug output) for auditing these 9 and batch-processing the upcoming 30 papers.
3. **Unit Identifier**:
   - Extract and enforce `unit_number` (`1`, `2`, `3`, `4`...) and `unit_label` (`第一单元`..`第四单元`) as primary index keys across papers, seeds, variants, and generated Word items.
5. **Selective Recording Rule (CRITICAL)**:
   - **Correct questions**: Do **NOT** store printed question stems or student pencil answers—store counts only (total & per-section).
   - **Wrong / flagged questions**: Store full index (`unit_number`, `unit_label`, `source_paper_id`, `source_paper_title`, `source_image`, `section_title`, `question_number`), `error_mark_type`, `red_teacher_note`, `printed_stem`, `pencil_student_answer` (including original wrong answer vs pencil correction if present), `verified_correct_answer`, `solution_steps`, `knowledge_point`, `question_format_type`, and `item_type = "seed"`.

## Downstream Variant & Word Provenance Contract
- Every generated question (in JSON or exported `.docx`) must carry provenance metadata:
  - `item_type`: `"seed"` or `"variant"`
  - `source_paper_id` & `source_paper_title`
  - `unit_number` & `unit_label`
  - `parent_seed_id` (equals `seed_id` for seeds, or parent's `seed_id` for variants)
- `word_exporter.py` must be able to generate a Word (`.docx`) mistake/variant worksheet that mirrors the Grade 3 classroom practice layout (`三年级数学第一学期...` header, 班级/姓名/学号, section headings, multi-column blocks, `思维广场` dashed box, footer) AND embeds a clean provenance index tag per question (e.g., `[第1单元 | 课堂练习Ⅰ② | Seed]` or `[第2单元 | 课堂练习Ⅱ① | 变式 #1]`).

## Deliverables to Implement & Verify
1. `pyproject.toml` / `README.md`
2. `src/math_seed_bank/__init__.py`
3. `src/math_seed_bank/schema.py` — Typed dataclasses/models & strict validation (enforcing Requirement 五: forbid stems on correct items; require unit, source paper, stem, pencil answer, and `item_type` on seeds/variants).
4. `src/math_seed_bank/image_prep.py` — Upright normalization + HSV red-ink mask & bounding-box overlay visualizer + batch prep CLI for the remaining 30 images.
5. `src/math_seed_bank/registry.py` — Loads `data/papers/*.json` and `data/seeds/*.json`, validates all invariants, aggregates Requirement 0 stats (total papers, per-paper & per-unit correct/wrong counts), writes `outputs/summary_report.json` and `outputs/summary_report.md`, and provides query/filter by `unit_number`, `paper_id`, `error_mark_type`.
6. `src/math_seed_bank/variant_engine.py` — Seed & Variant provenance builder/index (`make_variant_from_seed(...)`) + simple parameterized variant helpers for arithmetic/unit-conversion/word-problem seeds so downstream stages have working building blocks.
7. `src/math_seed_bank/word_exporter.py` — `python-docx` generator replicating the recognized classroom worksheet layout with provenance tags (`Seed` vs `变式`, `来自哪张卷子`, `第几单元`) and generating a sample `.docx` in `outputs/sample_mistake_sheet.docx` from the 9 recorded papers' seeds.
8. `src/math_seed_bank/cli.py` — Unified CLI (`prep-images`, `validate`, `report`, `export-docx`).
9. `data/papers/paper_01.json` .. `data/papers/paper_09.json` and `data/seeds/seeds_all.json` (or per-paper seed files `data/seeds/paper_01_seeds.json` .. `paper_09_seeds.json`) containing 100% verified records from the 9 upright images in `upright_images/`.
10. `tests/test_pipeline.py` — Comprehensive pytest suite checking:
    - All 9 papers and all wrong seeds pass strict schema validation.
    - No correct-question stems/pencil answers are stored anywhere in paper/seed JSON.
    - Totals match Requirement 0 (`total_papers == 9`, per-unit breakdown for Units 1, 2, 3, strict error mark counts vs `△` counts).
    - Red-mask overlay generation runs on an image without error.
    - Word `.docx` generation succeeds and contains expected unit/paper/Seed-vs-Variant provenance text.
