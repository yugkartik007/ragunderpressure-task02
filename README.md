# RAG Under Pressure — Task 02: Explore the NCERT Biology Dataset

Implementation repository for [Task 02](https://github.com/opencodeiiita/RAGUnderPressure/issues/40)
of the **RAG Under Pressure** project (GeekHaven OpenCode, IIIT Allahabad).

`scripts/explore_dataset.py` verifies that the downloaded NCERT Biology
collection is complete and consistent:

- counts the PDFs and physical pages per class and in total;
- compares each PDF's actual page count with `physical_page_count` in
  `data/manifest.json`;
- checks the page registry (`data/pages.jsonl`) for missing or duplicate
  page positions and duplicate Page IDs;
- reports any missing PDFs, count mismatches, or registry problems.

Expected results with the original dataset: **32 PDFs opened, 480 physical
pages (252 for Class 11 + 228 for Class 12), 480 unique Page IDs, no missing
pages, no duplicates, no count differences.**

## Layout

```text
project/
├── scripts/
│   └── explore_dataset.py      # the script
├── data/
│   ├── manifest.json           # chapter list   (from the project repository)
│   └── pages.jsonl             # page registry  (from the project repository)
└── NCERT_RAG_DATA/             # your downloaded PDFs (NOT in Git)
    ├── Class_11/Biology/...
    └── Class_12/Biology/...
```

The two metadata files come from
[opencodeiiita/RAGUnderPressure `data/`](https://github.com/opencodeiiita/RAGUnderPressure/tree/main/data).
The PDFs come from the [project dataset on Google Drive](https://drive.google.com/drive/folders/1sBtIGsp5S-QEmpFrGldIeYEYgLQHDP06?usp=sharing)
— download and unpack the folder so that `NCERT_RAG_DATA/` sits next to
`scripts/` and `data/` (keep the folder's own `manifest.json` in place).
Textbook PDFs are intentionally kept out of Git.

## Setup

Python 3.12+ (developed on 3.12.10; works on any modern Python with a venv).

```sh
# 1. Create and activate a virtual environment (example on macOS/Linux)
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate

# 2. Install the only dependency (PyMuPDF, used to count pages)
pip install pymupdf
```

## Run

From the project root (the folder that contains `scripts/`, `data/` and
`NCERT_RAG_DATA/`):

```sh
python scripts/explore_dataset.py --data data --pdfs .
```

- `--data` points at the folder with `manifest.json` and `pages.jsonl`
  (default: `data`).
- `--pdfs` points at the folder that **contains** `NCERT_RAG_DATA/`
  (default: `.`, i.e. the project root), because every manifest entry's
  `relative_path` already begins with `NCERT_RAG_DATA/`.

### Empty-folder test

To confirm the script detects missing files, create an empty `NCERT_RAG_DATA`
folder and run the same command:

```sh
mkdir -p NCERT_RAG_DATA
python scripts/explore_dataset.py --data data --pdfs .
```

The script then lists all 32 chapters as `MISSING PDF: ...` and exits with
status 1, without touching `data/`.

## What the script does not do

Text extraction, chunking, retrieval and evaluation (Page Recall@K) are
intentionally left to the later tasks of the project.
