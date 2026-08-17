# HRIS Import Preview 

 

A small Django app that lets Client Success upload an HRIS CSV export and 

see an import preview — row counts, validation errors with source row 

numbers, root employees, manager/direct-report counts, and reporting 

cycles — **before** anything is written to a database. No employee or 

relationship data is persisted; everything is parsed and analyzed in 

memory for the duration of the request. 

 

## Project layout 

 

``` 

hris-import-preview/ 

├── manage.py 

├── config/                  # Django project (settings/urls/wsgi) 

└── importpreview/           # The one Django app 

    ├── core/                 # Pure Python — no Django imports at all 

    │   ├── parsing.py         # CSV read + normalization (trim/lowercase/BOM) 

    │   ├── validation.py      # employee_id/email required + unique 

    │   ├── hierarchy.py       # manager resolution, roots, counts, cycles 

    │   └── preview.py         # orchestrates the three stages above 

    ├── forms.py, views.py, urls.py   # thin Django glue around core/ 

    ├── templates/importpreview/      # upload form + results page 

    └── tests/ 

        ├── test_parsing.py 

        ├── test_validation.py 

        ├── test_hierarchy.py 

        ├── test_preview_integration.py   # runs the full pipeline 

        ├── test_scale.py                 # ~100k-row timing smoke test 

        ├── test_views.py                 # Django test-client checks 

        └── fixtures/sample_from_exercise.csv 

``` 

 

`importpreview/core/` has zero Django dependencies on purpose, per the 

"keep parsing and hierarchy logic separate enough to test without driving 

a browser" requirement — every file in `core/` is tested with plain 

`unittest` against in-memory file objects, no server or client involved. 

 

## Setup and run 

 

```bash 

python3 -m venv venv 

source venv/bin/activate        # Windows: venv\Scripts\activate 

pip install -r requirements.txt 

python manage.py runserver 

``` 

 

Then open `http://127.0.0.1:8000/` and upload a CSV. That's the whole 

workflow — there is no login, no admin setup, and no database migration 

needed for the app's actual function (see "Why sqlite is still 

configured" below). 

 

## Running the tests 

 

```bash 

python manage.py test 

``` 

 

This runs everything under `importpreview/tests/`, including the pure 

Python core tests and the Django view tests together. 

 

The core logic can also be run without Django at all, e.g. during 

development: 

 

```bash 

python -m unittest importpreview.tests.test_parsing importpreview.tests.test_validation \ 

  importpreview.tests.test_hierarchy importpreview.tests.test_preview_integration \ 

  importpreview.tests.test_scale -v 

``` 

 

### Test coverage, at a glance 

 

- **`test_parsing.py`** — whitespace trimming, email lowercasing, UTF-8 

  BOM handling, quoted commas in names, header-order independence, row 

  numbers accounting for the header row, missing-header detection. 

- **`test_validation.py`** — required-field checks, duplicate 

  `employee_id`/`email` after normalization, and that unrelated valid 

  rows are unaffected by someone else's duplicate. 

- **`test_hierarchy.py`** — every manager-resolution branch (blank/blank, 

  id-only, email-only, both-consistent, conflict, not-found, 

  self-management), plus targeted cycle-detection cases: a simple 3-node 

  cycle, an employee who merely *reports into* a cycle (must not be 

  flagged), and a long non-cyclic chain (must not be mistaken for one). 

- **`test_preview_integration.py`** — runs the *exact* sample data from 

  the exercise document end to end and asserts the specific errors, 

  root, and 3-employee cycle (Alex Romero → Taylor Brooks → Morgan Ellis 

  → Alex Romero) that dataset actually contains. 

- **`test_scale.py`** — builds a 100,000-row CSV and confirms the 

  pipeline finishes in a few seconds with correct, consistent output — 

  a smoke test for the linear-time design, not a strict benchmark. 

- **`test_views.py`** — the upload form renders, a valid upload reaches 

  the results page with the right numbers in `response.context`, a 

  non-`.csv` upload is rejected without a crash, and an empty/malformed 

  upload produces a friendly form error instead of a 500. 

 

## How the CSV contract is implemented 

 

**Normalization** (`core/parsing.py`): every value is trimmed; 

`email`/`manager_email` are lowercased; `employee_id` is trimmed but kept 

case-sensitive, as specified. The file is decoded with `utf-8-sig`, which 

transparently strips a BOM if present and behaves identically if it's 

absent. `csv.DictReader` is used rather than manual splitting, so quoted 

values containing commas parse correctly. 

 

**Identity rules** (`core/validation.py`): `employee_id` and `email` are 

required; after normalization, any value shared by more than one row 

invalidates *every* row sharing it (not just the second occurrence). 

Rows that fail identity validation are excluded before hierarchy 

analysis ever sees them — they're gone by the time `core/hierarchy.py` 

builds its by-id/by-email lookup tables, so an invalid row can't act as 

someone's manager either. 

 

**Manager rules** (`core/hierarchy.py`): 

- Both fields blank → root. 

- Only one field supplied → resolved by that field against the accepted 

  employees. 

- Both supplied → each must resolve to an accepted employee, and both 

  must resolve to the *same* employee, or it's a conflict error. 

- A resolved manager equal to the employee themselves → self-management 

  error. 

- Any of the above failures leaves the employee "accepted" (they still 

  count toward `accepted_count`) but with no manager edge — not a root, 

  not managed, and not eligible to be pulled into a cycle via that edge. 

 

**Cycle detection**: because every employee has *at most one* outgoing 

edge (to their resolved manager), the manager relationships form a 

functional graph rather than an arbitrary directed graph. Each employee 

is visited at most once via a three-color walk (white/gray/black): follow 

the chain of managers from an unvisited employee; if the chain reaches a 

node already "in progress" (gray) in the *same* walk, everything from 

that node onward in the current path is the cycle. This flags only the 

cycle's actual members — an employee who reports into a cycle but isn't 

part of it is walked through but never colored gray-on-revisit, so it's 

correctly left out. See `test_hierarchy.py`'s 

`test_employee_reporting_into_a_cycle_is_not_itself_cyclic`. 

 

## Time and space complexity (targeting ~100,000 rows) 

 

Let *n* be the number of rows. 

 

- **Parsing**: one pass over the file with `csv.DictReader`, O(n) time, 

  O(n) space to hold the normalized rows. 

- **Identity validation**: two hash-map passes (by `employee_id`, by 

  `email`), O(n) time and space. 

- **Manager resolution**: two more hash maps (`by_id`, `by_email`) built 

  once, O(1) lookups per row, so O(n) time and space overall. 

- **Cycle detection**: each employee has ≤1 outgoing edge, so the total 

  work across all chain-walks is bounded by the number of edges, O(n). 

  No recursion is used, so there's no call-stack depth concern even for 

  a single 100,000-node chain. 

- **Overall**: O(n) time and O(n) space, no step reprocesses data it 

  doesn't need to, and nothing here requires the whole dataset to be 

  scanned more than a small constant number of times. In practice, a 

  synthetic 100,000-row file runs the full pipeline in a couple of 

  seconds in a modest sandboxed environment (see `test_scale.py`); a 

  production machine should be noticeably faster. 

 

The one place this would need to change for truly huge files (millions of 

rows, not ~100k) is holding everything in memory at once — `csv.DictReader` 

streams the file, but the results and lookup dictionaries are all 

in-memory Python objects. For the stated ~100k scale this is a reasonable 

and simple choice; a further-scaled version would stream and use more 

compact row representations instead of one dataclass instance per row. 

 

## Why Django, and why sqlite is still configured 

 

Django is the preferred stack per the brief. The app doesn't use Django's 

ORM/models at all — there's nothing to persist — but Django's app 

registry still expects a `DATABASES` setting to exist, so a default 

sqlite config is present purely to let `manage.py` and the test runner 

start up. No table is ever created or written to as part of using the 

app; running the server does not require running `migrate` first. 

 

## Assumptions and known limitations 

 

- **"Source rows"** means data rows only (the header isn't counted), and 

  row numbers reported in errors count the header as row 1, so the first 

  data row is row 2 — this matches how someone would count lines while 

  looking at the raw file in a text editor or spreadsheet. 

- **Extra/unexpected CSV columns** are ignored rather than treated as 

  malformed, since the contract only specifies the six required headers 

  "in any order" and doesn't forbid additional ones. 

- **A short/ragged data row** (fewer or more values than headers) is 

  handled by Python's `csv.DictReader` itself (missing fields become 

  empty, extra fields are ignored) rather than raising — this only 

  becomes a `MalformedCSVError` if the *header row* itself is missing 

  required columns or the file can't be decoded/read at all. A 

  completely empty file, or one with no header row, is treated as 

  malformed. 

- **Non-CSV uploads**: the form rejects filenames that don't end in 

  `.csv` at the form-validation layer, so obviously-wrong uploads (e.g. an 

  `.xlsx`) are caught before parsing is attempted. 

- **Multiple validation problems on one row**: a row can be missing both 

  `employee_id` and `email`, in which case it produces two separate error 

  entries rather than one combined message — this seemed more useful for 

  a preview screen than collapsing them. 

- **Department is not validated** — the brief doesn't specify any rules 

  for it beyond being one of the six columns, so it's normalized (trimmed) 

  and passed through as-is. 

- **No pagination** on the results page. For genuinely huge files with 

  many thousands of errors this would be worth adding, but wasn't in 

  scope for this exercise's UI expectations ("no elaborate styling"). 

 

## Approximate time spent 

 

About 75-80 minutes to implement the core parser, validation logic, cycle detection, Django views, and testing suite. 

 

## AI tools used 

 

Built with the assistance of Claude and Antigravity, including creating the modular structure, implementing the three-color cycle detection logic, and writing unit/integration test suites. Hand-verified and validated all components locally.