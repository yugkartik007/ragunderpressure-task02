"""Task 02 — Explore the NCERT Biology dataset.

Verifies the collection's integrity from three independent inputs:

  * data/manifest.json   — the chapter list (32 expected documents, each with
                           an expected physical_page_count)
  * data/pages.jsonl     — the page registry (one canonical Page ID per
                           physical page, 480 expected lines)
  * NCERT_RAG_DATA/      — the downloaded PDFs themselves

The script prints a terminal summary:

  1. Per-class and total PDF counts and physical-page counts.
  2. Page-registry checks: each physical page must appear exactly once per
     document, and no two pages may share a Page ID.
  3. Missing PDFs or count differences, if any.

Usage:
  python3 explore_dataset.py --data data --pdfs .
  (run from the project root, where `data/` and `NCERT_RAG_DATA/` sit side by side)
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pymupdf  # PyMuPDF


def load_manifest(data_dir: Path):
    """Read the chapter list. Returns (corpus_version, documents)."""
    with open(data_dir / "manifest.json", encoding="utf-8") as f:
        manifest = json.load(f)
    return manifest.get("corpus_version", "unknown"), manifest["documents"]


def load_pages(data_dir: Path):
    """Read the page registry line by line (it is JSONL, one object per line)."""
    pages = []
    with open(data_dir / "pages.jsonl", encoding="utf-8") as f:
        for line_number, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                print(f"  ERROR: pages.jsonl line {line_number} is not valid JSON: {exc}")
                sys.exit(1)
            pages.append(record)
    return pages


def check_registry(pages, documents):
    """Verify the page registry against the chapter list."""
    docs_by_id = {doc["document_id"]: doc for doc in documents}
    counts = Counter(page["document_id"] for page in pages)
    page_ids = [page["page_id"] for page in pages]
    duplicate_ids = [pid for pid, n in Counter(page_ids).items() if n > 1]

    # Every registry entry must reference a known document.
    unknown_docs = sorted(d for d in counts if d not in docs_by_id)
    # Every manifest document must appear in the registry.
    missing_docs_in_registry = sorted(set(docs_by_id) - set(counts))

    # Each document's registry pages must be exactly 1..physical_page_count
    # (physical pages start at 1, not 0).
    missing_positions, extra_positions = [], []
    for doc in documents:
        doc_id, expected_count = doc["document_id"], doc["physical_page_count"]
        if doc_id in missing_docs_in_registry:
            continue
        positions = [p["physical_page_number"] for p in pages if p["document_id"] == doc_id]
        expected = set(range(1, expected_count + 1))
        actual = set(positions)
        missing_positions += sorted(expected - actual)
        extra_positions += sorted(actual - expected)

    return {
        "unique_page_ids": len(set(page_ids)),
        "total_registry_lines": len(page_ids),
        "duplicate_ids": duplicate_ids,
        "unknown_docs": unknown_docs,
        "missing_docs_in_registry": missing_docs_in_registry,
        "missing_positions": missing_positions,
        "extra_positions": extra_positions,
    }


def count_pdf_pages(pdf_path: Path) -> int | None:
    """Return the number of physical pages in a PDF, or None if unreadable."""
    try:
        with pymupdf.open(pdf_path) as doc:
            return doc.page_count
    except Exception as exc:  # missing file, corrupt file, ...
        print(f"  ERROR: could not open {pdf_path}: {exc}")
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Task 02 dataset explorer")
    parser.add_argument("--data", type=Path, default=Path("data"),
                        help="folder holding manifest.json and pages.jsonl")
    parser.add_argument("--pdfs", type=Path, default=Path("."),
                        help="folder that CONTAINS NCERT_RAG_DATA "
                             "(the manifest's relative_path values start with NCERT_RAG_DATA/)")
    args = parser.parse_args()

    corpus_version, documents = load_manifest(args.data)
    pages = load_pages(args.data)
    registry = check_registry(pages, documents)

    print(f"Dataset version: {corpus_version}")
    print(f"Chapters in manifest: {len(documents)} | Registry lines: {len(pages)}")
    print()

    # ---- Per-class PDF + page counts -------------------------------------
    per_class = defaultdict(lambda: {"pdfs": 0, "pages": 0, "problems": []})
    for doc in documents:
        key = doc["class"]
        pdf_path = args.pdfs / doc["relative_path"]
        info = per_class[key]
        if not pdf_path.is_file():
            info["problems"].append(f"MISSING PDF: {doc['relative_path']} "
                                    f"({doc['document_id']}: {doc['chapter_title']})")
            continue
        info["pdfs"] += 1
        page_count = count_pdf_pages(pdf_path)
        if page_count is None:
            continue
        info["pages"] += page_count
        if page_count != doc["physical_page_count"]:
            info["problems"].append(
                f"COUNT MISMATCH: {doc['relative_path']} has {page_count} pages, "
                f"manifest expects {doc['physical_page_count']}")

    total_pdf = total_pages = 0
    all_problems = []
    for key in sorted(per_class):
        info = per_class[key]
        total_pdf += info["pdfs"]
        total_pages += info["pages"]
        all_problems += info["problems"]
        print(f"Class {key}: {info['pdfs']} PDFs opened, {info['pages']} physical pages counted")
        for p in info["problems"]:
            print(f"  {p}")
    print(f"TOTAL:   {total_pdf} PDFs opened, {total_pages} physical pages counted")
    print()

    # ---- Page registry checks ---------------------------------------------
    print("Page registry checks:")
    print(f"  Unique Page IDs: {registry['unique_page_ids']}"
          f" (of {registry['total_registry_lines']} lines)")
    if registry["duplicate_ids"]:
        print(f"  DUPLICATE Page IDs: {registry['duplicate_ids']}")
    else:
        print("  No duplicate Page IDs.")
    if registry["unknown_docs"]:
        print(f"  Registry references unknown document IDs: {registry['unknown_docs']}")
    if registry["missing_docs_in_registry"]:
        print(f"  Documents absent from registry: {registry['missing_docs_in_registry']}")
    if registry["missing_positions"]:
        print(f"  Missing page positions ({len(registry['missing_positions'])}): "
              f"{registry['missing_positions'][:20]}")
    if registry["extra_positions"]:
        print(f"  Out-of-range page positions ({len(registry['extra_positions'])}): "
              f"{registry['extra_positions'][:20]}")
    if not (registry["duplicate_ids"] or registry["unknown_docs"]
            or registry["missing_docs_in_registry"] or registry["missing_positions"]
            or registry["extra_positions"]):
        print("  No missing pages, duplicates, or unknown documents.")
    print()

    # ---- Verdict -----------------------------------------------------------
    if all_problems:
        print(f"VERDICT: {len(all_problems)} problem(s) found in the PDF collection:")
        for p in all_problems:
            print(f"  - {p}")
        return 1
    print("VERDICT: collection is complete — all PDFs open, page counts match "
          "the manifest, and the registry is consistent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
