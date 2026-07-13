"""
rag.py — Ingestion pipeline for Skillora policies and PPC laws.
Run: python -m backend.rag [all|policies|ppc_laws]
"""

import json, os, sys
from typing import List
from pypdf import PdfReader

BASE_DIR       = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
POLICIES_DIR   = os.path.join(BASE_DIR, "data", "policies")
PPC_LAWS_DIR   = os.path.join(BASE_DIR, "data", "ppc_laws")
OUT_POLICIES   = os.path.join(BASE_DIR, "data", "indexed_policies.json")
OUT_PPC_LAWS   = os.path.join(BASE_DIR, "data", "indexed_ppc_laws.json")


def _write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def _read_pdf(path):
    try:
        r = PdfReader(path)
        return "\n".join(p.extract_text() or "" for p in r.pages)
    except Exception as e:
        print(f"  [WARN] {path}: {e}")
        return ""


def ingest_policies():
    """Ingest Skillora platform policies from PDF files."""
    items = []
    if not os.path.exists(POLICIES_DIR):
        print("[INFO] No policies/ folder."); _write(OUT_POLICIES, []); return
    for fn in sorted(os.listdir(POLICIES_DIR)):
        if fn.lower().endswith(".pdf"):
            print(f"  Indexing policy: {fn}")
            content = _read_pdf(os.path.join(POLICIES_DIR, fn))
            items.append({"file": fn, "content": content})
    _write(OUT_POLICIES, items)
    print(f"[OK] {len(items)} policy document(s) indexed.")


def ingest_ppc_laws():
    """Ingest Pakistan Penal Code sections from PDF files."""
    items = []
    if not os.path.exists(PPC_LAWS_DIR):
        print("[INFO] No ppc_laws/ folder."); _write(OUT_PPC_LAWS, []); return
    for fn in sorted(os.listdir(PPC_LAWS_DIR)):
        if fn.lower().endswith(".pdf"):
            print(f"  Indexing PPC law: {fn}")
            content = _read_pdf(os.path.join(PPC_LAWS_DIR, fn))
            items.append({"file": fn, "content": content})
    _write(OUT_PPC_LAWS, items)
    print(f"[OK] {len(items)} PPC law section(s) indexed.")


if __name__ == "__main__":
    t = sys.argv[1].lower() if len(sys.argv) > 1 else "all"
    if t in ("all","policies"): ingest_policies()
    if t in ("all","ppc_laws"): ingest_ppc_laws()
    print("Done.") 