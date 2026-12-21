#!/usr/bin/env python3
"""Build the listing preview page for an upload batch.

Reads uploads/<batch>/<batch>.xlsx (Listings sheet), the photos it links to
(from this repo checkout) and each item's listing.json status, and writes a
self-contained preview site: index.html + img/ (photos resized to 700 px).

The site is shown to the seller as a claude.ai artifact, filed in the
artifact folder "eBay listing previews". The resized photos are NOT committed:
the default output folder is outside the repo.

Usage (from the repo root):
  python3 -I tools/build_preview.py --batch <batch-id> [--out DIR]
  python3 -I tools/build_preview.py --batch <batch-id> --record-url <artifact url>
"""
import argparse, glob, html, json, os, sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER_NAME = "eBay listing previews"


def read_rows(batch_dir, batch):
    from python_calamine import CalamineWorkbook
    path = os.path.join(batch_dir, batch + ".xlsx")
    if not os.path.exists(path):
        xs = glob.glob(os.path.join(batch_dir, "*.xlsx"))
        if not xs:
            sys.exit(f"no .xlsx in {batch_dir}")
        path = xs[0]
    rows = CalamineWorkbook.from_path(path).get_sheet_by_name("Listings").to_python()
    hi = next(i for i, r in enumerate(rows) if str(r[0]).startswith("*Action"))
    head = [str(h) for h in rows[hi]]
    out = []
    for r in rows[hi + 1:]:
        a = str(r[0]).strip()
        if a in ("Add", "Draft", "Revise", "Relist", "VerifyAdd"):
            out.append({h: v for h, v in zip(head, r)})
    return out, os.path.relpath(path, ROOT)


def col(row, *names):
    for k, v in row.items():
        kl = k.lower()
        if any(kl.startswith(n.lower()) for n in names) and str(v).strip() != "":
            return v
    return ""


def num(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def statuses(folders):
    c = Counter()
    for f in folders:
        p = os.path.join(ROOT, f, "listing.json")
        try:
            c[json.load(open(p)).get("status", "unknown")] += 1
        except Exception:
            c["unknown"] += 1
    return c


def status_text(c, n):
    if c.get("uploaded", 0) + c.get("sold", 0) == n:
        return "On eBay", "Uploaded"
    if c.get("uploaded", 0):
        return f"{c['uploaded']} of {n} on eBay", "Partly uploaded"
    return "Not uploaded", "Not uploaded"


def condition(row):
    cid = str(col(row, "Condition ID"))
    grader = str(col(row, "CD:Professional Grader")).split(" - (")[0]
    grade = str(col(row, "CD:Grade")).split(" - (")[0]
    cert = str(col(row, "CDA:Certification Number"))
    if cid.startswith("2750") and grader:
        short = grader[grader.rfind("(") + 1:grader.rfind(")")] if "(" in grader else grader
        return f"Graded · {short} {grade}" + (f" · cert {cert}" if cert else "")
    card = str(col(row, "CD:Card Condition")).split(" - (")[0]
    if cid.startswith("4000"):
        return "Ungraded" + (f" · {card}" if card else "")
    return cid.split("-", 1)[-1] if "-" in cid else cid


def build(batch, out_dir):
    from PIL import Image
    bdir = os.path.join(ROOT, "uploads", batch)
    if not os.path.isdir(bdir):
        sys.exit(f"no batch folder uploads/{batch}")
    rows, src = read_rows(bdir, batch)
    man = {}
    try:
        man = json.load(open(os.path.join(bdir, "manifest.json")))
    except Exception:
        pass
    folders = {it["sku"]: it.get("folder", "") for it in man.get("items", [])}
    os.makedirs(os.path.join(out_dir, "img"), exist_ok=True)
    data, missing = [], []
    for i, r in enumerate(rows, 1):
        sku = str(col(r, "Custom label"))
        imgs = []
        for u in [u for u in str(col(r, "Item photo URL")).split("|") if u]:
            rel = u.split("/main/", 1)[-1]
            name = os.path.basename(rel)
            p = os.path.join(ROOT, rel)
            if not os.path.exists(p):
                missing.append(rel)
                continue
            im = Image.open(p).convert("RGB")
            im.thumbnail((700, 700))
            im.save(os.path.join(out_dir, "img", name), quality=80)
            imgs.append("img/" + name)
        spec = {k[2:]: str(v) for k, v in r.items() if k.startswith("C:") and str(v).strip() != ""}
        bo = num(col(r, "Best Offer Enabled"))
        data.append(dict(
            n=i, sku=sku, title=str(col(r, "Title")), price=num(col(r, "Start price")),
            qty=int(num(col(r, "Quantity"), 1)) or 1, cond=condition(r), imgs=imgs, spec=spec,
            desc=str(col(r, "Description")), ship=num(col(r, "Shipping service 1 cost"), -1),
            ship_policy=str(col(r, "Shipping profile name")),
            fmt=("Buy It Now, good until cancelled" if str(col(r, "Format")) == "FixedPrice" else str(col(r, "Format")))
                + (", Best Offer on" if bo else ", no Best Offer"),
            loc=str(col(r, "Location")), returns=str(col(r, "Returns accepted option")),
            group=spec.get("Set") or spec.get("Series Title") or spec.get("Publisher") or ""))
    if not data:
        sys.exit("no listing rows found")

    n = len(data)
    cards = sum(x["qty"] for x in data)
    total = sum(x["qty"] * x["price"] for x in data)
    st = statuses(folders.values()) if folders else Counter()
    st_big, st_word = status_text(st, n) if folders else ("Unknown", "")
    who = Counter(x["spec"].get("Player/Athlete") or x["spec"].get("Character") or "" for x in data)
    who.pop("", None)
    lead = who.most_common(1)[0][0] if len(who) == 1 else (f"{len(who)} players" if who else "Listings")
    kinds = {("raw" if x["cond"].startswith("Ungraded") else "graded") for x in data}
    kind = kinds.pop() if len(kinds) == 1 else "mixed"
    title = f"{lead} {kind} batch: {n} listing{'s' if n != 1 else ''}"
    verdict = man.get("verdict", "")
    locs = {x["loc"] for x in data if x["loc"]}
    ships = {x["ship"] for x in data if x["ship"] >= 0}
    bits = []
    if verdict:
        bits.append(f"Validation: {verdict}.")
    if ships and len(ships) == 1:
        bits.append(f"Shipping ${ships.pop():.2f}" + (f" from {', '.join(sorted(locs))}" if locs else "") + ".")
    if all(x["returns"] == "ReturnsNotAccepted" for x in data):
        bits.append("No returns.")
    groups = [g for g, _ in Counter(x["group"] for x in data if x["group"]).most_common()]
    filters = groups if 1 < len(groups) <= 6 else []

    page = TEMPLATE
    rep = {
        "%%TITLE%%": html.escape(title), "%%BATCH%%": html.escape(batch),
        "%%INTRO%%": html.escape(f"Batch {batch}. " + " ".join(bits)),
        "%%N%%": str(n), "%%CARDS%%": str(cards), "%%TOTAL%%": f"${total:,.2f}",
        "%%STATUS%%": html.escape(st_big),
        "%%FILTERS%%": "".join(f'<button data-f="{html.escape(g)}">{html.escape(g)}</button>' for g in filters),
        "%%SOURCE%%": html.escape(src),
        "%%DATA%%": json.dumps(data).replace("</", "<\\/"),
    }
    for k, v in rep.items():
        page = page.replace(k, v)
    open(os.path.join(out_dir, "index.html"), "w").write(page)
    files = [{"as": "index.html", "path": os.path.abspath(os.path.join(out_dir, "index.html"))}] + [
        {"as": "img/" + f, "path": os.path.abspath(os.path.join(out_dir, "img", f))}
        for f in sorted(os.listdir(os.path.join(out_dir, "img")))]
    json.dump({"title": f"{batch} preview", "files": files}, open(os.path.join(out_dir, "publish.json"), "w"), indent=1)
    print(f"preview: {out_dir}/index.html  ({n} listings, {cards} items, ${total:,.2f}, {st_word or 'status unknown'})")
    print(f"publish list: {out_dir}/publish.json  ({len(files)} files)  artifact folder: {FOLDER_NAME}")
    if man.get("preview_url"):
        print(f"existing preview artifact: {man['preview_url']}  (republish to it)")
    if missing:
        print(f"WARNING: {len(missing)} photo(s) not in this checkout: " + ", ".join(missing[:5]))


def record(batch, url):
    p = os.path.join(ROOT, "uploads", batch, "manifest.json")
    m = json.load(open(p))
    m["preview_url"] = url
    json.dump(m, open(p, "w"), indent=1)
    print(f"recorded preview_url in uploads/{batch}/manifest.json")


TEMPLATE = r'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>%%TITLE%%</title>
<meta name="claude:search" content="A preview of a batch of fixed-price collectible listings before or after upload. Each listing shows its photos, title, price, quantity, condition, item specifics and description. Works like a listing proof sheet or catalog with a search box and filters.">
<link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;600;800&display=swap" rel="stylesheet">
<style>
:root{color-scheme:light dark;--bg:light-dark(#fff,#04140d);--ink:light-dark(#0b0b0b,#eef5f1);--mut:light-dark(#4b5a53,#a7bcb2);--em:#00a86b;--pk:light-dark(#ffd6e0,#5a2b38);--line:light-dark(#dfe7e3,#1d3a2d);--card:light-dark(#fff,#08201a)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 "Schibsted Grotesk",system-ui,sans-serif;overflow-x:clip}
.wrap{max-width:1240px;margin:0 auto;padding:0 20px}
h1,h2{font-weight:800;line-height:1.05;margin:0}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
</style></head><body>
<style>
.top{background:var(--em);color:#fff;padding:28px 0 26px}
.top h1{font-size:clamp(30px,5vw,48px);max-width:22ch}
.top p{margin:10px 0 0;max-width:66ch;font-size:17px}
.figs{display:flex;flex-wrap:wrap;gap:12px;margin-top:22px}
.fig{background:#fff;color:#04140d;padding:10px 16px;min-width:130px}
.fig b{display:block;font-size:28px;line-height:1.1}.fig span{font-size:13px}.fig.pk{background:#ffd6e0}
</style>
<header class="top"><div class="wrap">
<h1>%%TITLE%%</h1>
<p>%%INTRO%%</p>
<div class="figs"><div class="fig"><b>%%N%%</b><span>listings</span></div><div class="fig"><b>%%CARDS%%</b><span>items in total</span></div><div class="fig"><b>%%TOTAL%%</b><span>if every item sells</span></div><div class="fig pk"><b>%%STATUS%%</b><span>status</span></div></div>
</div></header>
<style>
.bar{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);padding:12px 0}
.bar .wrap{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.bar input{font:inherit;font-size:16px;padding:10px 14px;border:2px solid var(--line);background:var(--card);color:var(--ink);flex:1 1 220px;min-height:44px}
.bar input:focus{outline:3px solid var(--em);outline-offset:1px}
.bar button{font:inherit;font-weight:600;min-height:44px;padding:0 14px;border:2px solid var(--ink);background:transparent;color:var(--ink);cursor:pointer}
.bar button[aria-pressed=true]{background:var(--ink);color:var(--bg)}
.bar button:focus-visible{outline:3px solid var(--em);outline-offset:2px}
#count{color:var(--mut);font-size:14px}
</style>
<div class="bar"><div class="wrap">
<input id="q" type="search" placeholder="Search title, SKU or parallel" aria-label="Search listings">
<button data-f="all" aria-pressed="true">All</button>%%FILTERS%%
<span id="count"></span>
</div></div>
<style>
main{padding:22px 0 60px}
.li{display:grid;grid-template-columns:minmax(0,340px) minmax(0,1fr);gap:24px;padding:22px 0;border-bottom:1px solid var(--line)}
@media(max-width:720px){.li{grid-template-columns:minmax(0,1fr)}}
.ph{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:8px;background:light-dark(#f3f6f4,#0b2a21)}
.ph img{flex:0 0 100%;width:100%;aspect-ratio:3/4;object-fit:contain;scroll-snap-align:start;display:block}
.dots{display:flex;gap:6px;margin-top:8px;flex-wrap:wrap}
.dots button{width:56px;height:56px;padding:0;border:2px solid var(--line);background:none;cursor:pointer}
.dots button img{width:100%;height:100%;object-fit:contain;display:block}
.dots button:focus-visible{outline:3px solid var(--em)}
.num{font-size:13px;color:var(--mut)}
.li h2{font-size:clamp(20px,2.4vw,26px);margin:4px 0 12px;font-weight:600;line-height:1.2}
.pr{display:flex;align-items:baseline;gap:14px;flex-wrap:wrap}.pr b{font-size:34px;font-weight:800}
.tag{background:var(--pk);padding:2px 10px;font-size:14px;font-weight:600}
.meta{margin:12px 0 0;display:grid;grid-template-columns:max-content minmax(0,1fr);gap:4px 16px;font-size:15px}
.meta dt{color:var(--mut)}.meta dd{margin:0}
details{margin-top:14px;border-top:2px solid var(--ink)}
summary{cursor:pointer;font-weight:600;padding:10px 0;min-height:44px}
summary:focus-visible{outline:3px solid var(--em)}
.desc h2{font-size:20px;margin:6px 0 8px}.desc p,.desc ul{margin:0 0 10px}
.specs{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:6px 20px;font-size:15px;margin:0 0 12px}
.specs div{border-bottom:1px solid var(--line);padding:4px 0}.specs span{color:var(--mut);display:block;font-size:13px}
.note{font-size:13px;color:var(--mut);margin-top:24px}
</style>
<main><div class="wrap"><div id="list"></div><p class="note">Photos are smaller copies of the ones in the upload file. Prices, quantities and text come straight from %%SOURCE%%.</p></div></main>
<script id="data" type="application/json">%%DATA%%</script>
<script>
{
const D=JSON.parse(document.getElementById('data').textContent);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
const ok=new Set(['H2','H3','P','B','UL','LI','BR','STRONG','EM','I']);
function clean(h){const d=new DOMParser().parseFromString(h,'text/html');const walk=n=>[...n.childNodes].map(c=>c.nodeType===3?esc(c.textContent):c.nodeType===1&&ok.has(c.tagName)?`<${c.tagName.toLowerCase()}>${walk(c)}</${c.tagName.toLowerCase()}>`:c.nodeType===1?walk(c):'').join('');return walk(d.body)}
const money=v=>'$'+v.toFixed(2);
const list=document.getElementById('list');
list.innerHTML=D.map(x=>`<article class="li" data-g="${esc(x.group)}" data-t="${esc((x.title+' '+x.sku+' '+(x.spec['Parallel/Variety']||'')).toLowerCase())}">
<div><div class="ph" id="ph${x.n}">${x.imgs.map((s,i)=>`<img src="${esc(s)}" alt="Photo ${i+1} of ${esc(x.title)}" loading="lazy">`).join('')}</div>
${x.imgs.length>1?`<div class="dots">${x.imgs.map((s,i)=>`<button data-p="ph${x.n}" data-i="${i}" aria-label="Show photo ${i+1}"><img src="${esc(s)}" alt=""></button>`).join('')}</div>`:''}</div>
<div><div class="num">Listing ${x.n} of ${D.length} · SKU ${esc(x.sku)}</div>
<h2>${esc(x.title)}</h2>
<div class="pr"><b>${money(x.price)}</b><span class="tag">${x.qty} available</span><span>${x.ship>=0?'+ '+money(x.ship)+' shipping':esc(x.ship_policy)}</span></div>
<dl class="meta"><dt>Condition</dt><dd>${esc(x.cond)}</dd><dt>Format</dt><dd>${esc(x.fmt)}</dd>${x.spec['Parallel/Variety']?`<dt>Parallel</dt><dd>${esc(x.spec['Parallel/Variety'])}</dd>`:''}${x.qty>1?`<dt>If all sell</dt><dd>${money(x.qty*x.price)}</dd>`:''}</dl>
<details><summary>Description and item specifics</summary><div class="desc">${clean(x.desc)}</div>
<div class="specs">${Object.entries(x.spec).map(([k,v])=>`<div><span>${esc(k)}</span>${esc(String(v).split('|').join(', '))}</div>`).join('')}</div></details>
</div></article>`).join('');
const q=document.getElementById('q'),cnt=document.getElementById('count');let f='all';
const run=()=>{const t=q.value.trim().toLowerCase();let n=0;for(const a of list.children){const s=(f==='all'||a.dataset.g===f)&&(!t||a.dataset.t.includes(t));a.hidden=!s;n+=s}cnt.textContent=n+' of '+D.length+' shown'};
q.addEventListener('input',run);
for(const b of document.querySelectorAll('.bar button'))b.addEventListener('click',()=>{f=b.dataset.f;for(const o of document.querySelectorAll('.bar button'))o.setAttribute('aria-pressed',o===b);run()});
list.addEventListener('click',e=>{const b=e.target.closest('.dots button');if(!b)return;document.getElementById(b.dataset.p).children[+b.dataset.i].scrollIntoView({block:'nearest',inline:'start',behavior:'smooth'})});
run();
addEventListener('claude:export',e=>e.detail.setRows('#list',D.map(x=>({'#':x.n,SKU:x.sku,Title:x.title,Price:money(x.price),Quantity:x.qty,Condition:x.cond}))));
}
</script>
<script type="module">const h=self.claude?.hot,$=i=>document.getElementById(i),v=e=>/checkbox|radio/.test(e.type)?e.checked:e.value,was={},t={},L=new Promise(r=>addEventListener('DOMContentLoaded',r)).then(()=>document.querySelectorAll('#q').forEach(e=>{was[e.id]=v(e)}));let n=0;for(const x of['keydown','pointerdown'])addEventListener(x,e=>e.isTrusted&&(n=0),true);addEventListener('input',e=>{t[e.target.id]=1;h?.snapshot(()=>({_:Object.keys(t).filter(i=>i in was&&$(i)).map(i=>[i,was[i],v($(i))]),n:n+1}))},true);h?.ready(async d=>{await L;if((n=d.n|0)<9)d._?.forEach(([i,a,b])=>{const e=$(i),c=e&&v(e);if(e&&was[i]===a&&c!==b)if(b===!!b)e.click();else if(e.value=b,e.value!==b)e.value=c;else for(const x of['input','change'])e.dispatchEvent(new Event(x,{bubbles:true}))})})</script>
</body></html>'''


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--batch", required=True)
    ap.add_argument("--out", help="output folder (default /home/claude/previews/<batch>)")
    ap.add_argument("--record-url", help="save the preview artifact URL in the batch manifest and stop")
    a = ap.parse_args()
    if a.record_url:
        record(a.batch, a.record_url)
    else:
        build(a.batch, a.out or os.path.join("/home/claude/previews", a.batch))
