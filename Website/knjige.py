#!/usr/bin/env python3
"""
Cita Excel (Name, Author, Year, ..., G = link do slike) i pravi knjige.html.
Ne koristi nikakav API, samo cita Excel.

Pokretanje:
    pip install openpyxl
    python knjige.py
"""
import html
import json
import re
import sys
from collections import Counter
from urllib.parse import quote
from pathlib import Path

import openpyxl

XLSX_FILE = "BooksGoodVersion.xlsx"  # ime Excel fajla (u istom folderu kao skripta)
OUT_FILE = Path("knjige.html")
PICTURES_DIR = "Pictures"  # podfolder sa lokalnim slikama (pored skripte)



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


def split_authors(author: str):
    """'A, B & C' -> ['A', 'B', 'C'] (zarez razdvaja koautore, & je pre poslednjeg)."""
    return [a.strip() for a in re.split(r"[,&]", author or "") if a.strip()]


BC_RE = re.compile(
    r"^\s*[-\u2212\u2013]\s*\d"                      # -380
    r"|\bb\.?\s*c\.?(?:\s*e\.?)?(?!\w)|\ba\.?\s*c\.?(?!\w)"      # BC, B.C., BCE
    r"|\b[pP]r?e?\.?\s*n\.?\s*e\b"                 # p.n.e., pr.n.e., pne
    r"|\bpre\s+(nove|hrista|n\.)|\bpr\.?\s*hr",     # pre nove ere, pre Hrista
    re.I,
)


def year_of(year: str):
    """Godina kao ceo broj; knjige p.n.e. (BC) dobijaju negativan broj da se sortiraju prve."""
    year = (year or "").strip()
    if BC_RE.search(year):
        m = re.search(r"\d{1,4}", year)
        return -int(m.group()) if m else None
    m = re.search(r"\d{4}", year)
    if m:
        return int(m.group())
    return int(year) if re.fullmatch(r"\d{1,3}(\.0)?", year) else None


TEMPLATE = """<!DOCTYPE html>
<html lang="sr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Moja biblioteka</title>
<script>
(function(){let t=null;try{t=localStorage.getItem('theme')}catch(e){}
if(!t)t=matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light';
document.documentElement.dataset.theme=t})();
</script>
<style>
:root{--bg:#f6f3ee;--card:#fff;--text:#222;--muted:#777;--accent:#8a5a2b}
:root[data-theme="dark"]{--bg:#1b1b1d;--card:#27272a;--text:#eee;--muted:#999;--accent:#d9a066;color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;font-family:Georgia,serif;background:var(--bg);color:var(--text)}
header{position:sticky;top:0;background:var(--bg);padding:14px 24px;z-index:5;display:flex;gap:14px;align-items:center;flex-wrap:wrap;box-shadow:0 1px 6px rgba(0,0,0,.12)}
h1{margin:0;font-size:1.5rem}
input,select{padding:9px 12px;font-size:.95rem;border-radius:8px;border:1px solid #bbb;background:var(--card);color:var(--text);font-family:inherit}
#q{flex:1;min-width:180px}
.btn{padding:9px 12px;font-size:.95rem;border-radius:8px;border:1px solid #bbb;background:var(--card);color:var(--text);font-family:inherit;cursor:pointer;white-space:nowrap}
.btn:hover{border-color:var(--accent)}
.layout.noaside aside{display:none}
#count{color:var(--muted);font-size:.9rem}
.layout{display:flex;gap:20px;padding:20px 24px;align-items:flex-start}
aside{width:270px;flex-shrink:0;position:sticky;top:80px;max-height:calc(100vh - 100px);display:flex;flex-direction:column;gap:8px;background:var(--card);border-radius:10px;padding:12px;box-shadow:0 2px 8px rgba(0,0,0,.15)}
aside h2{margin:0;font-size:1rem}
#aq{width:100%}
#authors{overflow-y:auto;margin:0;padding:0;list-style:none}
#authors li{display:flex;justify-content:space-between;gap:8px;padding:5px 8px;border-radius:6px;cursor:pointer;font-size:.88rem}
#authors li:hover{background:rgba(128,128,128,.15)}
#authors li.on{background:var(--accent);color:#fff}
#authors .n{opacity:.7;flex-shrink:0}
#clear{display:none;cursor:pointer;border:0;background:var(--accent);color:#fff;border-radius:8px;padding:7px;font-family:inherit}
.grid{flex:1;display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:22px}
.card{background:var(--card);border-radius:10px;overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,.15);transition:transform .15s}
.card:hover{transform:translateY(-4px)}
.cover{position:relative;aspect-ratio:2/3;background:#ddd}
.cover img{width:100%;height:100%;object-fit:cover;display:block}
.noimg{height:100%;display:flex;align-items:center;justify-content:center;text-align:center;padding:14px;font-style:italic;color:#555;background:linear-gradient(135deg,#e8dfd0,#cfc2ad)}
.info{padding:10px 12px}
.t{font-weight:bold;font-size:.92rem;line-height:1.25}
.a{color:var(--muted);font-size:.82rem;margin-top:4px}
.y{color:var(--muted);font-size:.78rem;margin-top:2px}
.card:has(img){cursor:zoom-in}
#lb{position:fixed;inset:0;background:rgba(0,0,0,.85);z-index:20;display:none;flex-direction:column;align-items:center;justify-content:center;gap:12px;padding:20px;cursor:zoom-out}
#lb.on{display:flex}
#lb img{max-width:92vw;max-height:80vh;object-fit:contain;border-radius:6px;box-shadow:0 4px 30px rgba(0,0,0,.6)}
#lb .cap{color:#fff;text-align:center;font-size:1.6rem;line-height:1.3;max-width:90vw}
#lb .cap small{display:block;opacity:.75;margin-top:6px;font-size:1.15rem}
@media (max-width:760px){.layout{flex-direction:column}aside{width:100%;position:static;max-height:260px}}
</style></head><body>
<header><button class="btn" id="togA" title="Prikazi/sakrij panel sa autorima">☰ Autori</button><h1>Moja biblioteka</h1>
<input id="q" type="search" placeholder="Pretraga po naslovu ili autoru...">
<select id="sort">
<option value="orig">Redosled iz Excela</option>
<option value="t-asc">Naslov A-Z</option>
<option value="t-desc">Naslov Z-A</option>
<option value="y-asc">Godina: najstarije prvo</option>
<option value="y-desc">Godina: najnovije prvo</option>
</select>
<span id="count"></span>
<button class="btn" id="theme"></button></header>
<div class="layout" id="layout">
<aside><h2>Autori</h2>
<input id="aq" type="search" placeholder="Nadji autora...">
<button id="clear"></button>
<ul id="authors">
__AUTHORS__
</ul></aside>
<main class="grid" id="grid">
__CARDS__
</main></div>
<div id="lb"><img alt=""><div class="cap"></div></div>
<script>
const grid=document.getElementById('grid'),q=document.getElementById('q'),
sortSel=document.getElementById('sort'),cnt=document.getElementById('count'),
cards=[...document.querySelectorAll('.card')],
aItems=[...document.querySelectorAll('#authors li')],
aq=document.getElementById('aq'),clearBtn=document.getElementById('clear');
cards.forEach((c,i)=>{c.dataset.i=i;c._a=JSON.parse(c.dataset.a)});
let author=null;
const col=new Intl.Collator('sr',{sensitivity:'base',numeric:true});
function apply(){
  const v=q.value.toLowerCase().trim();let n=0;
  cards.forEach(c=>{
    const ok=(!v||c.dataset.s.includes(v))&&(!author||c._a.includes(author));
    c.style.display=ok?'':'none';if(ok)n++;
  });
  cnt.textContent=n+' / '+cards.length+' knjiga';
  const [k,d]=sortSel.value.split('-'),dir=d==='desc'?-1:1;
  const sorted=[...cards].sort((a,b)=>{
    if(k==='orig')return a.dataset.i-b.dataset.i;
    if(k==='t')return dir*col.compare(a.dataset.t,b.dataset.t);
    const ya=a.dataset.y===''?null:+a.dataset.y,yb=b.dataset.y===''?null:+b.dataset.y;
    if(ya===null&&yb===null)return 0;if(ya===null)return 1;if(yb===null)return -1;
    return dir*(ya-yb)||col.compare(a.dataset.t,b.dataset.t);
  });
  sorted.forEach(c=>grid.appendChild(c));
}
aItems.forEach(li=>li.addEventListener('click',()=>{
  author=(author===li.dataset.n)?null:li.dataset.n;
  aItems.forEach(x=>x.classList.toggle('on',x.dataset.n===author));
  clearBtn.style.display=author?'block':'none';
  clearBtn.textContent=author?'Ukloni filter: '+author:'';
  apply();
}));
clearBtn.addEventListener('click',()=>{author=null;aItems.forEach(x=>x.classList.remove('on'));clearBtn.style.display='none';apply()});
aq.addEventListener('input',()=>{const v=aq.value.toLowerCase().trim();
  aItems.forEach(li=>li.style.display=li.dataset.n.toLowerCase().includes(v)?'':'none')});
const lb=document.getElementById('lb'),lbImg=lb.querySelector('img'),lbCap=lb.querySelector('.cap');
cards.forEach(c=>c.addEventListener('click',()=>{
  const im=c.querySelector('img');if(!im)return;
  lbImg.src=im.src;
  lbCap.innerHTML='';
  const t=document.createElement('div');t.textContent=c.dataset.t;
  const sm=document.createElement('small');
  sm.textContent=[c.querySelector('.a').textContent,c.querySelector('.y').textContent].filter(Boolean).join(' \u00b7 ');
  lbCap.append(t,sm);lb.classList.add('on');
}));
lb.addEventListener('click',()=>lb.classList.remove('on'));
document.addEventListener('keydown',e=>{if(e.key==='Escape')lb.classList.remove('on')});
const layout=document.getElementById('layout'),togA=document.getElementById('togA'),themeBtn=document.getElementById('theme');
function store(k,v){try{localStorage.setItem(k,v)}catch(e){}}
function read(k){try{return localStorage.getItem(k)}catch(e){return null}}
if(read('hideAuthors')==='1')layout.classList.add('noaside');
togA.addEventListener('click',()=>{store('hideAuthors',layout.classList.toggle('noaside')?'1':'0')});
function themeLabel(){themeBtn.textContent=document.documentElement.dataset.theme==='dark'?'☀️ Dan':'🌙 Noć'}
themeBtn.addEventListener('click',()=>{const t=document.documentElement.dataset.theme==='dark'?'light':'dark';
  document.documentElement.dataset.theme=t;store('theme',t);themeLabel()});
themeLabel();
q.addEventListener('input',apply);sortSel.addEventListener('change',apply);apply();
</script></body></html>"""


def build_html(books) -> str:
    counts = Counter(a for b in books for a in set(split_authors(b["author"])))
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0].lower()))
    authors_html = "\n".join(
        f'<li data-n="{html.escape(a)}"><span>{html.escape(a)}</span><span class="n">{n}</span></li>'
        for a, n in ranked
    )
    cards = []
    for b in books:
        if b["img"]:
            img = f'<img src="{html.escape(b["img"])}" alt="" loading="lazy">'
        else:
            img = f'<div class="noimg">{html.escape(b["name"])}</div>'
        y = year_of(b["year"])
        cards.append(
            f'<div class="card" data-s="{html.escape((b["name"] + " " + b["author"]).lower())}" '
            f'data-t="{html.escape(b["name"])}" data-y="{"" if y is None else y}" '
            f'data-a="{html.escape(json.dumps(split_authors(b["author"]), ensure_ascii=False))}">'
            f'<div class="cover">{img}</div>'
            f'<div class="info"><div class="t">{html.escape(b["name"])}</div>'
            f'<div class="a">{html.escape(b["author"])}</div>'
            f'<div class="y">{html.escape(b["year"])}</div></div></div>'
        )
    return TEMPLATE.replace("__AUTHORS__", authors_html).replace("__CARDS__", "\n".join(cards))


def resolve_image(value: str, folder: Path, name: str) -> str:
    """Link (http...) ostaje isti; ostalo je ime slike u podfolderu PICTURES_DIR."""
    if not value or value.lower().startswith(("http://", "https://", "data:")):
        return value
    value = value.replace("\\", "/")
    if not (folder / PICTURES_DIR / value).exists():
        print(f"UPOZORENJE: slika '{value}' (knjiga: {name}) nije u folderu {folder / PICTURES_DIR}")
    return quote(f"{PICTURES_DIR}/{value}")  # relativna putanja do slike


def main():
    xlsx = Path(sys.argv[1] if len(sys.argv) > 1 else XLSX_FILE)
    if not xlsx.exists():
        sys.exit(f"Ne nalazim fajl '{xlsx}'. Stavi ga u isti folder kao skriptu.")
    books = load_books(str(xlsx))
    folder = xlsx.resolve().parent
    for b in books:
        b["img"] = resolve_image(b["manual"], folder, b["name"])
    OUT_FILE.write_text(build_html(books), "utf-8")
    found = sum(1 for b in books if b["img"])
    print(f"Gotovo: {found}/{len(books)} sa slikom -> {OUT_FILE}")
    missing = [b["name"] for b in books if not b["img"]]
    if missing:
        print(f"Bez slike: {len(missing)} (upisi link u kolonu G u Excelu i pokreni ponovo)")


if __name__ == "__main__":
    main()