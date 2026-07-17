---
name: call-flow-analysis
description: "Analyze Genesys call center CSV exports to generate summary metrics, queue flow paths, and bar charts."
version: 5.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [genesys, call-center, data-analysis, excel]
    category: data-science
---

# Call Flow Analysis

Analyze Genesys call center CSV exports to generate summary metrics, queue flow paths, and bar charts. Produces Excel workbooks with Summary (metrics), Call Paths (monthly data), and bar charts per monthly tab.

## Installation / Portability

This skill is self-contained and portable. All reference scripts are stored in the `references/` directory and can be copied to any project. A `scripts/package_skill.sh` bundles the skill into a zip for easy redistribution.

### Installing Scripts to a Project

Copy scripts you need from `references/` to your project's `scripts/` directory:

```bash
cp ~/.hermes/skills/genesys/call-flow-analysis/references/consolidate_all_from_csv.py /path/to/project/scripts/
cp ~/.hermes/skills/genesys/call-flow-analysis/references/analyse_calls.py /path/to/project/scripts/
```

Then run from the project root:
```bash
cd /path/to/project
python3 scripts/consolidate_all_from_csv.py
```

### Packaging the Skill

To create a redistributable zip archive:
```bash
cd ~/.hermes/skills/genesys/call-flow-analysis/
bash scripts/package_skill.sh
```

This produces a timestamped zip (e.g., `skill-call-flow-analysis_20260717_170433.zip`) containing SKILL.md and all reference files.

## When to Use

- User provides a Genesys CSV with outcome columns (`Outcome Success`, `Outcome Failure`, `Abandoned`)
- User wants summary metrics: total calls, success/failure/abandon counts and rates, average duration
- User wants ordered queue paths preserving Queue column sequence
- Output must be in Excel format with Summary tab + monthly tabs with bar charts

**Don't use for**: Raw CSV inspection without metric extraction or non-Genesys data.

### Project Working Directory

Place your Genesys CSV exports in a `CSV Files/` directory at your project root. Scripts in `references/` produce reports in `Output/` (run from the project root).

### Unified Outcome Classification

**All five categories use the same outcome classification** — no LRS Spanish variant:
- **Successful** = `Outcome Success == 1` AND `Abandoned != 'YES'`
- **Failed** = `Outcome Success != 1` AND `Abandoned != 'YES'`
- **Abandoned** = `Abandoned == 'YES'` (regardless of Outcome Success value)

**PITFALL:** Outcome Success can be values 1-5. Only count == 1 as "successful". Abandoned rows that also have Outcome Success = 1 are classified as "abandoned" first.

## Core Workflow

### Canonical Analysis Functions

When running analysis, implement these functions inline:
- `parse_duration(raw)` → seconds (float, or None). Handles ` 00:04:12.710` format, filters >24h (86400s) outliers
- `classify_outcome(success_str, abandoned_str)` → "successful" | "failed" | "abandoned"
- `parse_queue_path(raw)` → "A → B → C" from semicolon-separated Queue column

### Extended Analysis — Chart 1-9 Pipeline

For reports with all analytical dimensions, run the analysis inline. Produces 9 chart datasets per category:
1. Abandonment Rates
2. Duration Statistics (avg, P50, P95, max using "Duration" field)
3. Hourly Distribution (calls by hour 0-23)
4. Unified Call Outcomes
5. Transfer Patterns (blind/consult transfers)
6. Top Call Flow Paths (Queue column)
7. Disconnect Types (from "Flow" column)
8. Outcomes Breakdown (raw OutcomeSuccess_N / OutcomeFailure_N)
9. Queue Column Summary (% of rows with Queue data)

**PITFALL:** Queue column coverage varies wildly by category. Switchboard: 99.6%, Bar Examiners: 5.7%. Always verify coverage.

Consolidated XLSX structure:
- **Summary tab**: Columns = Metric, Apr, May, Jun, Total. Rows = 7 metrics (Total Calls, Successful, Failed, Abandoned, Success %, Abandon %, Average Duration).
  - **Percentages stored as raw decimals** (e.g., `0.8961`) with Excel number format `0.00%` — not formatted strings like `\"89.61%\"`
  - **Average Duration stored as Excel time fraction** (seconds / 86400) with number format `h:mm:ss` and **right alignment**
  - Numeric metrics (Total Calls, Successful, Failed, Abandoned) summed for Total column
  - Percentages averaged for Total column
  - Average Duration averaged for Total column
  - **No Call Path or Month rows in Summary**
- **Individual month tabs** (April, May, June): Each contains:
  - Call paths data: "Path" and "Count" columns, sorted by count descending
  - **2D horizontal bar chart** titled "Call Count / Call Path" anchored at D2, spanning columns D→R, with height matching the data table's row range
  - Blue header row (`#4472C4` background, white bold text)
  - All cells have thin borders

#### Chart Generation — CRITICAL: Two Approaches Conflict

There is a known conflict between approaches:
- `call-flow-analysis` historically says "DO NOT use openpyxl BarChart" (charts invisible)
- `xlsx-charts` says "openpyxl works fine with `style=1`"

**Test both on your system before deploying.** If openpyxl charts are invisible in Excel, fall back to manual XML.

##### Manual XML Requirements (fallback)

Chart XML (`xl/charts/chart*.xml`):
- `c:strRef` with `c:f` formula + `c:strCache` with `<c:ptCount>` and `<c:pt idx="N"><c:v>path</c:v></c:pt>` per row
- `c:numRef` with `c:f` formula + `c:numCache` with `<c:formatCode>General</c:formatCode>`, `<c:ptCount>`, and `<c:pt idx="N"><c:v>count</c:v></c:pt>` per row
- Namespaces: `xmlns:c`, `xmlns:a`, `xmlns:r`, `xmlns:c16r2`

Drawing XML (`xl/drawings/drawing*.xml`):
- MUST use `xdr:`, `a:`, `c:` prefix namespaces (NOT default namespace)
- MUST include BOTH `xdr:oneCellAnchor` AND `xdr:twoCellAnchor`
- Anchor: D2 (col=3, row=1), width=540000000000 EMU, height=num_paths × 68580000000 EMU

Rebuild: save data-only with openpyxl → re-open as ZIP → remove old chart/drawing/rels → write hand-crafted XML → replace xlsx.

See `references/openpyxl-chart-manual-xml.md` for complete templates.

### Individual File Analysis

1. **Read and validate CSV**
   - Parse the Genesys call export
   - Verify required columns exist: `Outcome Success`, `Outcome Failure`, `Abandoned`
   - If missing, look for alternative indicators (Filters field, Wrap-up codes)

2. **Calculate summary metrics**
   - Total calls = row count
   - Successful = rows where `Outcome Success == 1` (NOT sum of values; values 1-5 indicate different outcomes)
   - Failed = total - successful - abandoned (minimal)
   - Abandoned = rows where `Abandoned` == 'YES' (string check, NOT checking if value equals 'Abandoned')
   - **Percentages stored as raw decimals** (e.g., `0.8961`), Excel applies `0.00%` number format
   - Average duration:
     - Trim leading space from `Duration` values (format: ` 00:04:12.710`)
     - Parse as timedelta (import `timedelta` from `datetime`)
     - Filter out durations > 24 hours (86,400 seconds) as data errors
     - Compute mean of clean values
     - **Store as Excel time fraction** (seconds / 86400) with `h:mm:ss` number format and **right alignment**
     - Never store as formatted string like `\"0:06:26\"` — Excel needs the raw fraction for proper formatting and alignment

   **LRS Spanish variant**: Use conditional logic:
   - Successful = `Outcome Success == 1 AND Abandoned != 'YES'`
   - Failed = `Outcome Success != 1 AND Abandoned != 'YES'`
   - Abandoned = `Abandoned == 'YES'` (any outcome)

3. **Extract queue paths**
   - Parse semicolon-separated `Queue` column values
   - Trim whitespace, join with ` → ` separator
   - Count occurrences of each unique path
   - Sort by count descending

4. **Create Excel output**
   - **Summary tab**: 2-column format (Metric, Value) with 7 rows (no Call Path or Month rows)
   - **Monthly tabs**: Call Paths data with:
     - Blue header row (`#4472C4`, white bold text)
     - All cells bordered (thin)
     - **2D horizontal bar chart** — see Chart Generation Method above for exact XML construction
   - Header font: `Font(bold=True, color="FFFFFF")`
   - Header fill: `PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")`

### Batch Definition

Batch file naming convention:
- Input CSVs: `{cache_id}_{original_name}.csv` from project `CSV Files/`
- Output: `{Batch} - Consolidated.xlsx` to project `Output/`

Batches: Switchboard, Non-ATTY, ATTY, Bar Examiners, LRS Spanish

### File Cache Naming

When files are uploaded via Hermes, they get cache document names: `doc_<uuid>_<original_name>.csv`. The scripts handle this prefix automatically by parsing the UUID (32 hex chars) and extracting the original filename after it.

## Common Pitfalls

- **Duration field**: Use the "Duration" column (full call time including queue+talk+hold), NOT "Total Hold" (which is just hold time). The HTML "Queue Wait" metric may use a different field.
- **Duration format**: CSVs use ` 00:04:12.710` (leading space) — trim before parsing
- **Duration outlier filtering**: Filter out durations > 24 hours (86,400 seconds) as they're data errors
- **Outcome Success logic**: `Successful = rows where Outcome Success == 1`, NOT sum of all values
- **Abandoned value**: Check for `'YES'` string, not 'Abandoned'
- **Outcome column variations**: Some exports may use different column names or embed outcomes in text fields
- **Queue column coverage**: Varies significantly by category (Switchboard 99.6%, Bar Examiners 5.7%). Always check `total_rows - queue_rows`.
- **Empty queue values**: Handle NaN/empty string gracefully
- **Excel engine**: Use `openpyxl` for writing `.xlsx` data cells. For charts, TEST both openpyxl BarChart and manual XML — one may be invisible in your Excel version.
- **Total mismatch**: Verify successful + abandoned ≈ total (failed is minimal)
- **AllFlow_1**: Default "call completed" disconnect type — appears as top result in most categories
- **Missing timedelta import**: Always `from datetime import timedelta` before using it
- **Percentages**: Store as raw decimals (`0.8961`), apply `0.00%` number format, not formatted strings
- **Consolidated Summary tab**: Never include Call Path or Month rows
- **Chart title**: Use exact string "Call Count / Call Path" (with slash)
- **All cells bordered**: Apply thin borders to every cell, not just headers
- **openpyxl charts are invisible in Excel**: Do NOT use `openpyxl.chart.BarChart` — it produces `<numRef>` for text categories, missing namespaces, and no Office 2016+ compat elements. Excel silently hides the charts. Always hand-craft the chart and drawing XML — see `references/openpyxl-chart-manual-xml.md` for the complete approach
- **Chart data offset**: Chart series must start at row 2 (header row 1 excluded)
- **XML namespace prefixes**: Drawing XML MUST use `xdr:`, `a:`, `c:` prefixes with explicit `xmlns:` declarations. Default namespace XML from openpyxl fails silently in Excel
- **HTML report f-string format specifiers**: Python f-strings cannot use format specifiers like `:.1f` after function calls — `f"{float(...):.1f}"` is a `SyntaxError`. Pre-compute values outside the f-string and use `"{0:.1f}".format(val)` instead. The `summary_rows` variable in the HTML template must be pre-built outside the f-string.
- **openpyxl charts are invisible in Excel**: Do NOT use `openpyxl.chart.BarChart` — it produces `<numRef>` for text categories, missing namespaces, and no Office 2016+ compat elements. Excel silently hides the charts. Always hand-craft the chart and drawing XML — see `references/openpyxl-chart-manual-xml.md` for the complete approach. **NOTE:** If your system supports openpyxl BarChart with `style=1` (2D), that is preferable to manual XML — test on your deployment system.
- **openpyxl image embedding**: `openpyxl.drawing.image.Image` has NO `.save()` method. Use PIL to write PNG to disk first (`PilImage.open(buf); img.save(filepath, 'PNG')`), then load with `XlImage(filepath)` in openpyxl.
- **openpyxl color format**: CSS `#333` fails — must use full 6-digit hex without `#`: `Font(color='333333')` not `Font(color='#333')`.

## When NOT to Use This Skill

This skill includes executable scripts (in `references/`) for data processing and report generation. If you need a ready-to-run pipeline with HTML dashboard output, use the **call-flow-deep-dive** skill instead.

## Verification Checklist

- [ ] Total calls in summary matches row count
- [ ] Success + failed + abandoned ≈ total (small variance expected)
- [ ] Call Paths sheet has at least one entry
- [ ] Excel file opens without corruption
- [ ] Consolidated Summary tab has only 7 metric rows (no Call Path or Month)
- [ ] Total column: numeric sums added, percentages/durations averaged
- [ ] Monthly tabs each have a visible bar chart titled "Call Count / Call Path"
- [ ] Percentages stored as decimals with `0.00%` format (not string-formatted)
- [ ] All cells have borders, headers have blue fill + white bold text
- [ ] Chart data categories are text labels (not numeric references)