# Math Seed Bank & Mistake Worksheet Pipeline Plan

## 1. Project Goal
Build a structured, auditable pipeline (`math-seed-bank`) to ingest 39 graded elementary math worksheets (9 initial + 30 upcoming), extract and index all grading statistics and wrong-question **Seeds**, preserve each paper's exact visual layout format, and prepare downstream **Seed / Variant** generation and **Word (`.docx`)** mistake-worksheet export with full provenance indexing.

## 2. Core Requirements Mapping
- **Requirement 0 (Worksheet & Mark Statistics)**:
  - Track `total_papers`, per-paper `paper_title`, `unit_number` / `unit_label`, `correct_count` (red `/` or `✓`), and `wrong_count` (red `×`, cursive `又`-like cross, `?`, plus separately broken-out `△` correction flags).
  - Track both **question-level counts** and **raw red-stroke counts** so multi-blank or multi-step grading is unambiguous.
- **Requirement 一 (Layout / Format Blueprints for Word Regeneration)**:
  - Record each worksheet's structural format (`layout_format`): page mode (`single_page` vs `two_page_spread`), header (`title`, `completion_time`, `班级/姓名/学号`), footer (`第1页/第2页`), section styles (`一、...` numbering, column grids, vertical arithmetic templates, inline boxes, `思维广场` dashed callout box, thought-cloud tips, geometry diagrams).
- **Requirement 二 (Red-Pen Mark & Handwriting Separation)**:
  - Distinguish **printed stem (打印体)**, **student pencil work (铅笔)**, and **red teacher marks (红笔)** (`/` / `✓` vs `×` / `又` / `?` / `△` + teacher notes).
  - Provide an HSV red-ink extractor (`image_prep.py`) that normalizes image rotation upright and produces red-mask overlays for rapid visual audit on the upcoming 30 papers.
- **Requirement 三 (Unit Indexing)**:
  - Parse and enforce `unit_number` (`1`–`4`, etc.) and `unit_label` (`第一单元`–`第四单元`) as first-class index keys on every paper, seed, variant, and generated Word item.
- **Requirement 五 (Strict Selective Recording)**:
  - **Correct questions**: Count ONLY (by section and paper); **never** store printed stems or pencil solutions.
  - **Wrong / flagged questions**: Store full `printed_stem`, `pencil_student_answer` (distinguishing original wrong answer vs pencil correction), `error_mark_type`, `red_teacher_note`, `verified_correct_answer`, `unit_number`, and `source_paper_id` / `paper_title` as permanent **Seeds**.
- **Downstream Provenance Indexing**:
  - Every generated question (whether exported directly or mutated as a variant) carries `item_type` (`"seed"` | `"variant"`), `source_paper_id`, `source_paper_title`, `unit_number`, and `parent_seed_id`.

## 3. Code Architecture (`.`)
- `src/math_seed_bank/schema.py` — Typed data models & strict validation rules (enforcing Requirement 五: no stems on correct items; full provenance on Seeds & Variants).
- `src/math_seed_bank/image_prep.py` — Upright orientation normalizer + red-ink HSV mask overlay generator for the 9 + 30 batch.
- `src/math_seed_bank/registry.py` — Loads `data/papers/*.json` and `data/seeds/*.json`, aggregates Requirement 0 totals per paper & per unit, exports `outputs/summary_report.json` and `outputs/summary_report.md`.
- `src/math_seed_bank/variant_engine.py` — Seed-to-Variant registry & provenance wrapper (`item_type="seed"` vs `"variant"`, indexing `unit_number`, `source_paper_id`, `parent_seed_id`).
- `src/math_seed_bank/word_exporter.py` — Word (`.docx`) worksheet generator replicating the recognized layout blueprints (`title`, `班级/姓名/学号`, section numbering, multi-column arithmetic tables, `思维广场` dashed box, footer, and optional provenance tags `[来源: ... | 第X单元 | Seed/变式]`).
- `src/math_seed_bank/batch_30_ingest.py` — Ready-to-run CLI & Codex-assisted workflow for the remaining 30 worksheets.
- `data/papers/` & `data/seeds/` — Structured JSON data for the first 9 worksheets.
- `tests/` — Pytest/unittest suite validating schema invariants, exact counts for all 9 sheets, provenance tags, and `.docx` generation.
