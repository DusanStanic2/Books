#!/usr/bin/env python3
"""
Cita Excel (Name, Author, Year, ..., G = link do slike) i pravi knjige.html.
Ne koristi nikakav API, samo cita Excel.

Pokretanje:
    pip install openpyxl
    python knjige.py
"""
import html
import sys
from pathlib import Path

import openpyxl

XLSX_FILE = "BooksGoodVersion.xlsx"  # ime Excel fajla (u istom folderu kao skripta)
OUT_FILE = Path("knjige.html")



def load_books(xlsx_path: str):
    ws = openpyxl.load_workbook(xlsx_path, data_only=True).worksheets[0]
    books = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        name, author, year = row[0], row[1], row[2]
        manual = row[6] if len(row) > 6 else None  # kolona G
        if not name:
            continue
        books.append({
            "name": str(name).strip(),
            "author": str(author).strip() if author else "",
            "year": str(year).strip() if year else "",
            "manual": str(manual).strip() if manual else "",
        })
    return books


def build_html(books) -> str:
    cards = []
    for b in books:
        if b["img"]:
            img = f'<img src="{html.escape(b["img"])}" alt="" loading="lazy">'
        else:
            img = f'<div class="noimg">{html.escape(b["name"])}</div>'
        cards.append(
            f'<div class="card" data-s="{html.escape((b["name"] + " " + b["author"]).lower())}">'
            f'<div class="cover">{img}</div>'
            f'<div class="info"><div class="t">{html.escape(b["name"])}</div>'
            f'<div class="a">{html.escape(b["author"])}</div>'
            f'<div class="y">{html.escape(b["year"])}</div></div></div>'
        )
    return f"""<!DOCTYPE html>
<html lang="sr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Moja biblioteka</title>
<style>
:root{{--bg:#f6f3ee;--card:#fff;--text:#222;--muted:#777}}
@media (prefers-color-scheme:dark){{:root{{--bg:#1b1b1d;--card:#27272a;--text:#eee;--muted:#999}}}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:Georgia,serif;background:var(--bg);color:var(--text)}}
header{{position:sticky;top:0;background:var(--bg);padding:16px 24px;z-index:5;display:flex;gap:16px;align-items:center;flex-wrap:wrap;box-shadow:0 1px 6px rgba(0,0,0,.12)}}
h1{{margin:0;font-size:1.5rem}}
#q{{flex:1;min-width:200px;padding:10px 14px;font-size:1rem;border-radius:8px;border:1px solid #bbb;background:var(--card);color:var(--text)}}
#count{{color:var(--muted);font-size:.9rem}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:22px;padding:24px}}
.card{{background:var(--card);border-radius:10px;overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,.15);transition:transform .15s}}
.card:hover{{transform:translateY(-4px)}}
.cover{{position:relative;aspect-ratio:2/3;background:#ddd}}
.cover img{{width:100%;height:100%;object-fit:cover;display:block}}
.noimg{{height:100%;display:flex;align-items:center;justify-content:center;text-align:center;padding:14px;font-style:italic;color:#555;background:linear-gradient(135deg,#e8dfd0,#cfc2ad)}}
.info{{padding:10px 12px}}
.t{{font-weight:bold;font-size:.92rem;line-height:1.25}}
.a{{color:var(--muted);font-size:.82rem;margin-top:4px}}
.y{{color:var(--muted);font-size:.78rem;margin-top:2px}}
</style></head><body>
<header><h1>Moja biblioteka</h1>
<input id="q" type="search" placeholder="Pretraga po naslovu ili autoru...">
<span id="count"></span></header>
<main class="grid" id="grid">
{chr(10).join(cards)}
</main>
<script>
const q=document.getElementById('q'),cards=[...document.querySelectorAll('.card')],c=document.getElementById('count');
function f(){{const v=q.value.toLowerCase().trim();let n=0;
cards.forEach(x=>{{const s=!v||x.dataset.s.includes(v);x.style.display=s?'':'none';if(s)n++}});
c.textContent=n+' / '+cards.length+' knjiga'}}
q.addEventListener('input',f);f();
</script></body></html>"""


def main():
    xlsx = Path(sys.argv[1] if len(sys.argv) > 1 else XLSX_FILE)
    if not xlsx.exists():
        sys.exit(f"Ne nalazim fajl '{xlsx}'. Stavi ga u isti folder kao skriptu.")
    books = load_books(str(xlsx))
    for b in books:
        b["img"] = b["manual"]
    OUT_FILE.write_text(build_html(books), "utf-8")
    found = sum(1 for b in books if b["img"])
    print(f"Gotovo: {found}/{len(books)} sa slikom -> {OUT_FILE}")
    missing = [b["name"] for b in books if not b["img"]]
    if missing:
        print(f"Bez slike: {len(missing)} (upisi link u kolonu G u Excelu i pokreni ponovo)")


if __name__ == "__main__":
    main()