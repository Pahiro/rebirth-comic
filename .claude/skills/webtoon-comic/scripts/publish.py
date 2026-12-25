#!/usr/bin/env python3
"""Build a static webtoon reader site from the lettered parts, and optionally deploy it.

  publish.py COMIC [--parts 1,2] [--site DIR] [--title "..."] [--deploy TARGET]

Reads COMIC/out/part-NN/slice-*.jpg (run letter.py, or "Render part" in the editor, first) and
writes DIR (default COMIC/site/):
  index.html          title page and the list of parts
  part-NN/index.html  the part as one vertical scroll, with a progress line and a next-part card
  read/index.html     the prose section, separate from the comic: its own contents page of the
                      chapters (prose/chapters/ch-NN.md, beside the comic folder) set by the bible's site.prose: `all`, or a list such as
                      [1, 2, 3]; no prose section when it's unset
  read/ch-NN/index.html  one chapter as a reading page
  part-NN/NN.jpg      the slices
The site is plain static files, so any web server can host it. Parts without slices are listed as
"coming soon". Pages carry noindex, so search engines leave a family site alone. The reader
remembers each visitor's place (localStorage) and the title page offers to continue from it. On the
contents pages, the parts (or chapters) a visitor has read to the end are hidden in every arc, finished or
not, behind a "Show N read parts" toggle under the arc's heading; opening one is remembered.
On the prose contents page each chapter also has a "Mark read" / "Mark unread" button, and each arc a "Mark
all as read" one; the marks are kept in the visitor's browser (localStorage `read:ch-NN`).

Optional settings, all with fallbacks:
  bible.yaml   site: {hero: 01-p23, tagline: "...", epigraph: "...", blurb: "..."}   hero = panel behind the title
  bible.yaml   site: {arcs: [{n: 1, title: "...", chapters: [1, 14]}, ...]}   groups the parts and the
               prose chapters by arc (a part belongs to the arc of its first chapter, via `mapping`); an
               arc with nothing ready yet is listed as coming soon. Without arcs, one flat list
  part-NN.yaml cover: p34          the panel used for the part's card (default: first slice)
               cover_focus: 0.1    where the card's 2:1 crop sits in that panel, 0 top .. 1 bottom (default 0.35)
               part_title: "..."   default: the "# Chapter N: Title" heading of its source chapter

--deploy TARGET copies the site with tar over ssh. TARGET is either user@host:/path, or
host:CTID:/path to push into a Proxmox container through the host (pct exec), e.g.
  --deploy root@192.168.1.199:119:/var/www/rebirth
The new site is unpacked beside the old one and swapped in, so a shell that was cd'd into the
folder is left in the deleted old copy and sees it empty: cd into it again.
"""
import argparse
import hashlib
import html
import json
import re
import shutil
import subprocess
import time
from pathlib import Path

import yaml
from PIL import Image

FONTS = ("https://fonts.googleapis.com/css2?family=IM+Fell+English:ital@0;1"
         "&family=Alegreya+Sans:wght@400;500&display=swap")

CSS = r"""
:root{
  --soot:#1c1a18; --char:#262320; --ash:#8f877c; --bone:#ebe4d6; --ember:#e8813a; --coal:#8a2a14;
  --line:rgba(235,228,214,.12);
  --display:'IM Fell English',Georgia,serif; --text:'Alegreya Sans',system-ui,sans-serif;
}
*{box-sizing:border-box}
html{background:var(--soot);color:var(--bone);-webkit-text-size-adjust:100%}
body{margin:0;font:400 18px/1.55 var(--text);background:var(--soot)}
a{color:inherit}
img{display:block;max-width:100%}
:focus-visible{outline:2px solid var(--ember);outline-offset:3px}

/* ---- title page ---- */
.hero{position:relative;min-height:92svh;display:grid;align-items:end;overflow:hidden;isolation:isolate}
.hero>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 12%;
  z-index:-2;filter:grayscale(.55) brightness(.5) contrast(1.1)}
.hero::after{content:"";position:absolute;inset:0;z-index:-1;
  background:linear-gradient(180deg,rgba(28,26,24,.15) 0%,rgba(28,26,24,.35) 45%,var(--soot) 96%)}
.hero-in{width:100%;max-width:760px;margin:0 auto;padding:0 20px 56px}
.hero h1{font:400 clamp(56px,15vw,132px)/.86 var(--display);margin:0;letter-spacing:-.01em}
.hero h1 span{display:block}
.hero h1 span+span{padding-left:.9em}
.epigraph{display:flex;align-items:center;gap:14px;margin:28px 0 0;
  font:italic 400 clamp(20px,4.6vw,26px)/1.3 var(--display);color:var(--bone)}
.ember{flex:none;width:12px;height:12px;border-radius:50%;background:var(--ember);
  box-shadow:0 0 10px 3px rgba(232,129,58,.7),0 0 34px 10px rgba(138,42,20,.6);
  animation:beat 2.6s ease-in-out infinite}
@keyframes beat{0%,100%{transform:scale(.8);opacity:.75}14%{transform:scale(1.15);opacity:1}
  26%{transform:scale(.9);opacity:.85}40%{transform:scale(1.05);opacity:1}64%{transform:scale(.8);opacity:.75}}
.tagline{max-width:30em;margin:24px 0 0;font:500 clamp(17px,4.2vw,21px)/1.4 var(--display);color:var(--bone);letter-spacing:.01em}
.blurb{max-width:34em;margin:18px 0 0;color:#cfc7b8}
.go{display:inline-flex;align-items:center;gap:10px;margin-top:30px;padding:14px 22px;border-radius:999px;
  background:var(--ember);color:#1c1a18;font:500 17px/1 var(--text);text-decoration:none}
.go:hover{background:#f19352}
.go small{font-weight:400;opacity:.75}
.go+.go{margin-left:10px;background:transparent;color:var(--bone);box-shadow:inset 0 0 0 1px var(--line)}

.parts{max-width:760px;margin:0 auto;padding:24px 20px 40px;display:grid;gap:22px}
.parts h2{font:400 28px/1.2 var(--display);margin:8px 0 4px;color:var(--ash)}
.part{position:relative;display:block;text-decoration:none;border-radius:6px;overflow:hidden;
  aspect-ratio:16/8;background:var(--char)}
.part img{width:100%;height:100%;object-fit:cover;transition:transform .6s ease,filter .6s ease;
  filter:brightness(.72) saturate(.85)}
.part:hover img,.part:focus-visible img{transform:scale(1.03);filter:brightness(.85) saturate(1)}
.part .cap{position:absolute;left:0;right:0;bottom:0;padding:48px 20px 18px;
  background:linear-gradient(180deg,transparent,rgba(20,18,16,.92))}
.part .n{display:block;font:400 15px/1 var(--text);color:var(--ember);margin-bottom:6px}
.part b{display:block;font:400 clamp(26px,6vw,38px)/1.05 var(--display)}
.part .meta{display:block;margin-top:6px;font-size:15px;color:#bdb5a7}
.part.soon{aspect-ratio:auto;padding:22px 20px;background:transparent;box-shadow:inset 0 0 0 1px var(--line)}
.part.soon .cap{position:static;padding:0;background:none}
.part.soon b{color:var(--ash)}
.arc-nav{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 6px}
.arc-nav a{padding:7px 14px;border-radius:999px;text-decoration:none;font-size:15px;color:#cfc7b8;
  box-shadow:inset 0 0 0 1px var(--line)}
.arc-nav a:hover,.arc-nav a:focus-visible{background:var(--char);color:var(--bone)}
.arc-nav a b{font-weight:500;color:var(--ember);margin-right:6px}
.arc{display:grid;gap:22px;scroll-margin-top:16px}
.arc+.arc{margin-top:26px;padding-top:30px;border-top:1px solid var(--line)}
.arc-head .n{display:block;font:400 15px/1 var(--text);color:var(--ember);letter-spacing:.06em;
  text-transform:uppercase;margin-bottom:8px}
.arc-head h2{font:400 clamp(30px,7vw,42px)/1.05 var(--display);margin:0;color:var(--bone)}
.arc-head .meta{display:block;margin-top:8px;color:var(--ash);font-size:15px}
.arc-items{display:contents}
.arc.fold .arc-items>.is-read{display:none}
.arc-head .read{color:var(--ember)}
.arc-acts{display:flex;flex-wrap:wrap;gap:0 8px}
.arc-toggle[hidden]{display:none}
.ch-row{display:flex;align-items:stretch;gap:6px}
.ch-row .chapter{flex:1;min-width:0}
.ch-row.is-read .chapter{opacity:.6}
.mark{flex:none;width:104px;padding:0 8px;border:0;border-radius:6px;background:none;color:var(--ash);
  font:400 14px/1.2 var(--text);cursor:pointer}
.mark:hover,.mark:focus-visible{background:var(--char);color:var(--bone)}
@media (max-width:480px){.mark{width:64px}}
.arc-toggle{justify-self:start;margin-top:12px;padding:7px 14px;border:0;border-radius:999px;background:none;
  font:400 15px/1 var(--text);color:#cfc7b8;box-shadow:inset 0 0 0 1px var(--line);cursor:pointer}
.arc-toggle:hover,.arc-toggle:focus-visible{background:var(--char);color:var(--bone)}
.end .arc-done{font:400 15px/1 var(--text);font-style:normal;color:var(--ember);letter-spacing:.06em;
  text-transform:uppercase;margin:0 0 10px}
footer{max-width:760px;margin:0 auto;padding:10px 20px 48px;color:var(--ash);font-size:14px}

/* ---- reader ---- */
.reader{background:var(--soot)}
.bar{position:fixed;top:0;left:0;right:0;z-index:5;display:flex;align-items:center;gap:12px;
  height:52px;padding:0 16px;background:rgba(28,26,24,.94);backdrop-filter:blur(8px);
  border-bottom:1px solid var(--line);transition:transform .25s ease}
.bar.hide{transform:translateY(-100%)}
.bar a{text-decoration:none;font:400 20px/1 var(--display)}
.bar span{margin-left:auto;color:var(--ash);font-size:15px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.thread{position:fixed;top:0;left:0;height:2px;width:100%;z-index:6;transform-origin:0 50%;
  transform:scaleX(0);background:var(--ember);box-shadow:0 0 8px var(--ember)}
.strip{max-width:800px;margin:0 auto;padding-top:52px;background:#fff}
.strip img{width:100%;height:auto}
.end{max-width:800px;margin:0 auto;padding:56px 20px 64px;text-align:center}
.end p{font:italic 400 22px/1.3 var(--display);color:var(--ash);margin:0 0 26px}
.end .part{text-align:left;margin-bottom:18px}
.end .home{color:var(--ash);font-size:16px}

/* ---- prose ---- */
.prose{max-width:36em;margin:0 auto;padding:92px 22px 40px;font:400 20px/1.7 var(--text);color:#e2dbcc}
.prose h1{font:400 clamp(34px,8vw,48px)/1.1 var(--display);margin:0 0 6px;color:var(--bone)}
.prose .kicker{display:block;font:400 15px/1 var(--text);color:var(--ember);letter-spacing:.06em;
  text-transform:uppercase;margin-bottom:14px}
.prose .len{color:var(--ash);font-size:15px;margin:0 0 40px}
.prose p{margin:0 0 1.05em;hyphens:auto}
.prose p.verse{font-style:italic;padding-left:1.2em;border-left:2px solid var(--line)}
.prose hr{border:0;margin:2.2em auto;width:12px;height:12px;border-radius:50%;background:var(--ember);
  box-shadow:0 0 10px 3px rgba(232,129,58,.55)}
.prose-index{max-width:760px;margin:0 auto;padding:92px 20px 48px}
.prose-index h1{font:400 clamp(40px,10vw,64px)/1 var(--display);margin:0 0 8px}
.prose-index .kicker{display:block;font:400 15px/1 var(--text);color:var(--ember);letter-spacing:.06em;
  text-transform:uppercase;margin-bottom:14px}
.prose-index .len{color:var(--ash);font-size:15px;margin:0 0 28px}
.prose-index .back{margin-top:32px;color:var(--ash);font-size:16px}
.chapters{display:grid;gap:12px}
.prose-index .arc{gap:12px}
.prose-index .arc+.arc{margin-top:22px;padding-top:26px}
.prose-index .arc-head{margin-bottom:4px}
.chapter{display:flex;align-items:baseline;gap:14px;padding:16px 18px;border-radius:6px;text-decoration:none;
  box-shadow:inset 0 0 0 1px var(--line)}
.chapter:hover,.chapter:focus-visible{background:var(--char)}
.chapter .n{flex:none;color:var(--ember);font-size:15px}
.chapter b{font:400 24px/1.15 var(--display)}
.chapter .meta{margin-left:auto;flex:none;color:var(--ash);font-size:14px}
.end .chapter{text-align:left;margin-bottom:18px}

@media (prefers-reduced-motion:reduce){.ember{animation:none}.part img,.bar{transition:none}}
@media (min-width:900px){.hero{min-height:88vh}}
"""

READER_JS = r"""
(()=>{const key='pos:'+document.body.dataset.part,bar=document.querySelector('.bar'),
 th=document.querySelector('.thread');let last=scrollY,t=0;
 try{const s=JSON.parse(localStorage.getItem(key)||'null');
  if(s&&s.f>0.01&&s.f<0.98&&!location.hash)addEventListener('load',()=>scrollTo(0,s.f*(document.body.scrollHeight-innerHeight)),{once:true})}catch(e){}
 function tick(){const max=document.body.scrollHeight-innerHeight,f=max>0?scrollY/max:0;
  th.style.transform='scaleX('+f.toFixed(4)+')';
  if(scrollY>last+6&&scrollY>120)bar.classList.add('hide');else if(scrollY<last-6)bar.classList.remove('hide');
  last=scrollY;clearTimeout(t);t=setTimeout(()=>{try{localStorage.setItem(key,JSON.stringify({f}));
  if(f>0.97)localStorage.setItem('read:'+document.body.dataset.part,'1');
  if(!document.body.dataset.part.startsWith('ch-'))localStorage.setItem('last',JSON.stringify({part:document.body.dataset.part,f,at:Date.now()}))}catch(e){}},300)}
 addEventListener('scroll',tick,{passive:true});tick();})();
"""

INDEX_JS = r"""
(()=>{try{const s=JSON.parse(localStorage.getItem('last')||'null'),parts=JSON.parse(document.body.dataset.parts);
 if(!s||!parts[s.part])return;const a=document.querySelector('.go');
 if(s.f>0.97){const i=Object.keys(parts).indexOf(s.part),nx=Object.keys(parts)[i+1];
  if(!nx)return;a.href='/part-'+nx+'/';a.innerHTML='Start '+parts[nx];return}
 a.href='/part-'+s.part+'/';a.innerHTML='Continue '+parts[s.part]+' <small>'+Math.round(s.f*100)+'% read</small>';
 const b=document.createElement('a');b.className='go';b.href='#parts';b.textContent='All parts';a.after(b)}catch(e){}})();
"""


ARCS_JS = r"""
(()=>{const get=k=>{try{return localStorage.getItem(k)}catch(e){return null}};
 const put=(k,v)=>{try{v===null?localStorage.removeItem(k):localStorage.setItem(k,v)}catch(e){}};
 // read = marked (by hand, or by reader.js at the end of the page), or a saved place at the very end
 const atEnd=k=>{try{const s=JSON.parse(get('pos:'+k)||'null');return!!s&&s.f>0.97}catch(e){return false}};
 const done=k=>get('read:'+k)==='1'||atEnd(k);
 const mark=(k,on)=>{put('read:'+k,on?'1':null);if(!on&&atEnd(k))put('pos:'+k,null)};
 const keyOf=a=>{const h=a.getAttribute('href')||'',m=h.match(/\/part-(\d+)\/|\/read\/(ch-\d+)\//);return m?(m[1]||m[2]):null};
 const mem=id=>'arc-open:'+location.pathname+id;
 const button=(cls,fn)=>{const b=document.createElement('button');b.type='button';b.className=cls;b.onclick=fn;return b};
 document.querySelectorAll('.arc').forEach(sec=>{
  const links=[...sec.querySelectorAll('.arc-items>a[href]')].filter(keyOf);
  const prose=!!links.length&&links[0].classList.contains('chapter');
  if(!links.length||(!prose&&!sec.dataset.keys))return;
  const unit=prose?'chapters':sec.dataset.unit||'parts';
  let head=sec.querySelector('.arc-head');   // chapters outside every configured arc have no heading
  if(!head){head=document.createElement('header');head.className='arc-head';sec.prepend(head)}
  const meta=head.querySelector('.meta'),count=document.createElement('span');if(meta)meta.appendChild(count);
  const items=links.map(a=>{const it={k:keyOf(a),box:a};
   if(prose){it.box=document.createElement('div');it.box.className='ch-row';a.replaceWith(it.box);
    it.b=button('mark',()=>{const next=items[items.indexOf(it)+1];mark(it.k,!done(it.k));draw();
     if(!it.b.offsetParent)(next&&next.b.offsetParent?next.b:toggle).focus()});
    it.name=a.querySelector('.n').textContent;it.box.append(a,it.b)}
   return it});
  const acts=document.createElement('div');acts.className='arc-acts';head.appendChild(acts);
  let open=get(mem(sec.id))==='1'||location.hash==='#'+sec.id;
  const toggle=button('arc-toggle',()=>{open=!open;put(mem(sec.id),open?'1':null);draw()});
  toggle.setAttribute('aria-controls',sec.id+'-items');acts.appendChild(toggle);
  const allB=prose&&sec.dataset.keys?button('arc-toggle',()=>{items.forEach(i=>mark(i.k,true));draw();toggle.focus()}):null;
  if(allB){allB.textContent='Mark all as read';acts.appendChild(allB)}
  function draw(){let n=0;
   items.forEach(i=>{const r=done(i.k);n+=r;i.box.classList.toggle('is-read',r);
    if(i.b){i.b.textContent=r?'Mark unread':'Mark read';i.b.setAttribute('aria-label',i.name+': mark as '+(r?'unread':'read'))}});
   const all=!sec.querySelector('.arc-items>:not(.is-read)');
   count.innerHTML=n?' · <span class=read>'+(all&&sec.dataset.full?'read':n+' read')+'</span>':'';
   sec.classList.toggle('fold',!open);toggle.hidden=!n;toggle.setAttribute('aria-expanded',open);
   toggle.textContent=open?'Hide the '+unit+' you\u2019ve read':'Show '+(all?'all '+n:n+' read')+' '+(n===1?unit.replace(/s$/,''):unit);
   if(allB)allB.hidden=all}
  draw();
  addEventListener('pageshow',e=>{if(e.persisted)draw()});
  addEventListener('hashchange',()=>{if(location.hash==='#'+sec.id){open=true;draw()}});});})();
"""


def page(title, body, cls="", data="", meta=""):
    CSS_V = hashlib.md5(CSS.encode()).hexdigest()[:8]   # a CDN caches /style.css for hours: bust it when it changes
    return ("<!doctype html><html lang=en><head><meta charset=utf-8>"
            "<meta name=viewport content='width=device-width,initial-scale=1,viewport-fit=cover'>"
            "<meta name=robots content='noindex,nofollow'><meta name=theme-color content='#1c1a18'>"
            f"<title>{html.escape(title)}</title>{meta}"
            "<link rel=preconnect href='https://fonts.gstatic.com' crossorigin>"
            f"<link rel=stylesheet href='{FONTS}'><link rel=stylesheet href='/style.css?v={CSS_V}'></head>"
            f"<body class='{cls}' {data}>{body}</body></html>")


def og_meta(cfg, title, desc, image, path):
    """Open Graph tags, which link previews (WhatsApp, Signal, Discord) read instead of <title>.
    Needs site: {url: https://...} in bible.yaml, since previews require absolute URLs."""
    base = str(cfg.get("url") or "").rstrip("/")
    tags = [("og:type", "website"), ("og:title", title), ("og:site_name", cfg.get("_title", title))]
    if desc:
        tags.append(("og:description", " ".join(str(desc).split())))
    if base:
        tags.append(("og:url", base + path))
        if image:
            tags.append(("og:image", base + image))
    out = "".join(f"<meta property='{k}' content='{html.escape(str(v), quote=True)}'>" for k, v in tags)
    if desc:
        out += f"<meta name=description content='{html.escape(' '.join(str(desc).split()), quote=True)}'>"
    return out + "<meta name=twitter:card content=summary_large_image>"


def chapter_title(comic, bible, n):
    for ch in (bible.get("mapping") or {}).get(n, [n]):
        f = comic.parent / "prose" / "chapters" / f"ch-{int(ch):02d}.md"
        if f.exists():
            m = re.match(r"#\s*(?:Chapter\s+\d+\s*[:.]\s*)?(.+)", f.read_text(encoding="utf-8").splitlines()[0])
            if m:
                return m.group(1).strip()
    return None


def web_image(src, dst, width, crop=None, focus=0.35):
    im = Image.open(src).convert("RGB")
    if crop:   # crop to an aspect ratio (w/h); focus = where the window sits, 0 top .. 1 bottom (or left .. right)
        w, h = im.size
        if w / h > crop:
            nw = int(h * crop); x = int((w - nw) * (focus if focus != 0.35 else 0.5)); im = im.crop((x, 0, x + nw, h))
        else:
            nh = int(w / crop); y = int((h - nh) * focus); im = im.crop((0, y, w, y + nh))
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(dst, quality=84, optimize=True, progressive=True)


def prose_html(md):
    """The chapter files' Markdown: a '# ' title, paragraphs, '---' scene breaks, *italic*, **bold**.
    A paragraph whose every line is in italics (a hymn, a remembered line) keeps its line breaks."""
    lines = md.strip().splitlines()
    title = lines[0].lstrip("# ").strip() if lines and lines[0].startswith("# ") else ""
    body = "\n".join(lines[1:] if title else lines)

    def inline(t):
        t = html.escape(t, quote=False)
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
        return re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)

    out, words = [], 0
    for block in re.split(r"\n\s*\n", body):
        rows = [r.strip() for r in block.strip().splitlines() if r.strip()]
        if not rows:
            continue
        if all(re.fullmatch(r"-{3,}|\*{3,}", r) for r in rows):
            out.append("<hr>")
            continue
        words += sum(len(r.split()) for r in rows)
        if len(rows) > 1 and all(r.startswith("*") and r.endswith("*") for r in rows):
            out.append("<p class=verse>" + "<br>".join(inline(r.strip("*")) for r in rows) + "</p>")
        else:
            out.append("<p>" + inline(" ".join(rows)) + "</p>")
    return title, "".join(out), words


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comic", type=Path)
    ap.add_argument("--parts", help="comma list; default every part with a script")
    ap.add_argument("--site", type=Path)
    ap.add_argument("--title")
    ap.add_argument("--deploy")
    a = ap.parse_args()

    comic = a.comic
    bible = yaml.safe_load((comic / "bible.yaml").read_text(encoding="utf-8")) or {}
    cfg = bible.get("site") or {}
    cfg["_title"] = a.title or bible.get("title") or "Comic"
    title = a.title or bible.get("title") or "Comic"
    site = a.site or comic / "site"
    if site.exists():
        shutil.rmtree(site)
    (site / "img").mkdir(parents=True)
    (site / "style.css").write_text(CSS, encoding="utf-8")
    (site / "reader.js").write_text(READER_JS, encoding="utf-8")
    (site / "index.js").write_text(INDEX_JS, encoding="utf-8")
    (site / "arcs.js").write_text(ARCS_JS, encoding="utf-8")
    stamp = int(time.time())
    wanted = {int(x) for x in a.parts.split(",")} if a.parts else None

    parts = []
    fonts = None
    for f in sorted((comic / "parts").glob("part-[0-9][0-9].yaml")):
        n = int(f.stem.split("-")[1])
        if wanted and n not in wanted:
            continue
        script = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        out = comic / "out" / f"part-{n:02d}"
        slices = sorted(out.glob("slice-*.jpg"))
        # A part edited (script or art) since its last render would go out stale: render it again first.
        if slices:
            done = min(s.stat().st_mtime for s in slices)
            newer = [f] + list((comic / "panels").glob(f"{n:02d}-p*.png"))
            if any(x.stat().st_mtime > done for x in newer):
                import letter   # noqa: E402  (same scripts dir)
                fonts = fonts or letter.make_fonts()
                print(f"part {n}: changed since its last render, rendering again", flush=True)
                strip, placed, items, height, _ = letter.render(comic, n, script, fonts)
                letter.write_outputs(strip, placed, items, height, out, 1280)
                slices = sorted(out.glob("slice-*.jpg"))
        name = script.get("part_title") or chapter_title(comic, bible, n) or f"Part {n}"
        parts.append({"n": n, "name": name, "slices": slices, "script": script})
    ready = [p for p in parts if p["slices"]]

    arcs = [dict(x, n=int(x["n"]), chapters=[int(c) for c in x["chapters"]]) for x in cfg.get("arcs") or []]

    def arc_of_ch(ch):
        return next((x for x in arcs if x["chapters"][0] <= ch <= x["chapters"][1]), None)

    def arc_of_part(n):
        return arc_of_ch(int(((bible.get("mapping") or {}).get(n) or [n])[0]))

    def arc_label(x):
        return f"Arc {x['n']}: {x['title']}"

    def arc_size(x):
        return x["chapters"][1] - x["chapters"][0] + 1

    def grouped(items, arc_of):
        """[(arc or None, items)] in arc order; every configured arc is listed, even with nothing in it yet."""
        if not arcs:
            return [(None, items)]
        out = [(x, [i for i in items if arc_of(i) is x]) for x in arcs]
        loose = [i for i in items if arc_of(i) is None]
        return out + ([(None, loose)] if loose else [])

    def arc_head(x, count, unit, done_word):
        if x is None:
            return ""
        size = arc_size(x)
        meta = (f"{count} {unit}s" if count >= size else
                f"{count} of {size} {unit}s {done_word}" if count else f"Coming soon")
        return (f"<header class=arc-head><span class=n>Arc {x['n']}</span><h2>{html.escape(x['title'])}</h2>"
                f"<span class=meta>{meta}</span></header>")

    def arc_section(x, head, inner, keys, unit, cls="arc"):
        """An arc's block. arcs.js hides the parts (or chapters) the visitor has read, behind a toggle."""
        sid = f"arc-{x['n'] if x else 'more'}"
        data = ""
        if x:
            full = " data-full=1" if len(keys) >= arc_size(x) else ""
            data = f" data-keys='{html.escape(json.dumps(keys))}' data-unit={unit}{full}"
        return f"<section class='{cls}' id={sid}{data}>{head}<div class=arc-items id={sid}-items>{inner}</div></section>"

    def arc_end(cur_arc, nxt_arc, unit, n):
        """The 'End of ...' line, naming the arc when this is its last item."""
        if cur_arc and nxt_arc is not cur_arc and n == cur_arc["chapters"][1]:
            return (f"<p class=arc-done>End of {html.escape(arc_label(cur_arc))}</p>"
                    f"<p>End of {unit} {n}.</p>")
        return f"<p>End of {unit} {n}.</p>"

    def card(p, tag="a"):
        nn = f"{p['n']:02d}"
        cover = p["script"].get("cover")
        if not cover:   # no cover: set, so use the first big panel's bare art (a slice has gutters and balloons)
            cover = next((x["id"] for x in p["script"].get("panels") or []
                          if x.get("frame", "full") in ("full", "bleed", "tall")
                          and (comic / "panels" / f"{nn}-{x['id']}.png").exists()), None)
        src = comic / "panels" / f"{nn}-{cover}.png" if cover else p["slices"][0]
        if not src.exists():
            src = p["slices"][0]
        dst = site / "img" / f"cover-{nn}.jpg"
        focus = float(p["script"].get("cover_focus", 0.35))
        key = f"{src}@{focus}"
        stale = dst.exists() and dst.with_suffix(".src").exists() and dst.with_suffix(".src").read_text() not in (key, str(src) if focus == 0.35 else None)
        if not dst.exists() or stale:
            dst.with_suffix(".src").write_text(key)
            web_image(src, dst, 1200, crop=2.0, focus=focus)
        panels = len(p["script"].get("panels") or [])
        return (f"<a class=part href='/part-{nn}/'><img src='/img/cover-{nn}.jpg?v={stamp}' alt='' loading=lazy>"
                f"<span class=cap><span class=n>Part {p['n']}</span><b>{html.escape(p['name'])}</b>"
                f"<span class=meta>{panels} panels</span></span></a>")

    for i, p in enumerate(ready):
        nn = f"{p['n']:02d}"
        d = site / f"part-{nn}"
        d.mkdir()
        imgs = []
        for j, f in enumerate(p["slices"], 1):
            shutil.copy2(f, d / f"{j:02d}.jpg")
            w, h = Image.open(f).size
            imgs.append(f"<img src='{j:02d}.jpg?v={stamp}' width={w} height={h} alt='' "
                        f"{'loading=lazy ' if j > 2 else ''}decoding=async>")
        later = [q for q in parts if q["n"] > p["n"]]
        here = arc_of_part(p["n"])
        if i + 1 < len(ready):
            nxt = arc_end(here, arc_of_part(ready[i + 1]["n"]), "Part", p["n"]) + card(ready[i + 1])
        elif later:
            nxt = (arc_end(here, arc_of_part(later[0]["n"]), "Part", p["n"]) +
                   f"<p>Part {later[0]['n']}, {html.escape(later[0]['name'])}, is still being drawn.</p>")
        else:
            coming = next((x for x in arcs if here and x["n"] == here["n"] + 1), None)
            nxt = arc_end(here, coming, "Part", p["n"]) + (
                f"<p>Arc {coming['n']}, {html.escape(coming['title'])}, is still being drawn.</p>" if coming and here
                and p["n"] == here["chapters"][1] else "")
        body = (f"<div class=thread></div><header class=bar><a href='/'>{html.escape(title)}</a>"
                f"<span>Part {p['n']}: {html.escape(p['name'])}</span></header>"
                f"<main class=strip>{''.join(imgs)}</main>"
                f"<section class=end>{nxt}<a class=home href='/'>Back to all parts</a></section>"
                f"<script src='/reader.js?v={stamp}'></script>")
        (d / "index.html").write_text(
            page(f"Part {p['n']}: {p['name']} · {title}", body, "reader", f"data-part='{nn}'",
                 og_meta(cfg, f"{title}, Part {p['n']}: {p['name']}", cfg.get("blurb"), f"/img/cover-{nn}.jpg", f"/part-{nn}/")),
            encoding="utf-8")

    chapters = []
    want = cfg.get("prose")
    if want == "all":
        want = [int(f.stem.split("-")[1]) for f in (comic.parent / "prose" / "chapters").glob("ch-[0-9][0-9].md")]
    for n in sorted(int(x) for x in (want or [])):
        src = comic.parent / "prose" / "chapters" / f"ch-{n:02d}.md"
        if not src.exists():
            print(f"prose: no {src}, skipped")
            continue
        ctitle, chtml, words = prose_html(src.read_text(encoding="utf-8"))
        name = re.sub(r"^Chapter\s+\d+\s*[:.]\s*", "", ctitle) or f"Chapter {n}"
        chapters.append({"n": n, "name": name, "html": chtml, "words": words, "mins": max(1, round(words / 230))})

    def chapter_link(c):
        return (f"<a class=chapter href='/read/ch-{c['n']:02d}/'><span class=n>Chapter {c['n']}</span>"
                f"<b>{html.escape(c['name'])}</b><span class=meta>{c['mins']} min</span></a>")

    for i, c in enumerate(chapters):
        nn = f"{c['n']:02d}"
        d = site / "read" / f"ch-{nn}"
        d.mkdir(parents=True)
        here = arc_of_ch(c["n"])
        if i + 1 < len(chapters):
            nxt = arc_end(here, arc_of_ch(chapters[i + 1]["n"]), "Chapter", c["n"]) + chapter_link(chapters[i + 1])
        else:
            coming = next((x for x in arcs if here and x["n"] == here["n"] + 1), None)
            nxt = arc_end(here, coming, "Chapter", c["n"]) + (
                f"<p>Arc {coming['n']}, {html.escape(coming['title'])}, is still being written.</p>" if coming and here
                and c["n"] == here["chapters"][1] else "")
        kicker = f"Arc {here['n']} · Chapter {c['n']}" if here else f"Chapter {c['n']}"
        body = (f"<div class=thread></div><header class=bar><a href='/read/'>{html.escape(title)}</a>"
                f"<span>Chapter {c['n']}: {html.escape(c['name'])}</span></header>"
                f"<article class=prose><span class=kicker>{kicker}</span><h1>{html.escape(c['name'])}</h1>"
                f"<p class=len>{c['words']:,} words, about {c['mins']} minutes</p>{c['html']}</article>"
                f"<section class=end>{nxt}<a class=home href='/read/'>All chapters</a></section>"
                f"<script src='/reader.js?v={stamp}'></script>")
        (d / "index.html").write_text(
            page(f"Chapter {c['n']}: {c['name']} · {title}", body, "reader", f"data-part='ch-{nn}'",
                 og_meta(cfg, f"{title}, Chapter {c['n']}: {c['name']}", cfg.get("blurb"), "/img/hero.jpg",
                         f"/read/ch-{nn}/")),
            encoding="utf-8")
    if chapters:     # the prose section's own contents page
        words = sum(c["words"] for c in chapters)
        body = (f"<header class=bar><a href='/'>{html.escape(title)}</a><span>The story in prose</span></header>"
                f"<section class=prose-index><span class=kicker>The story in prose</span>"
                f"<h1>{html.escape(title)}</h1><p class=len>{len(chapters)} chapters, {words:,} words</p>"
                + "".join(arc_section(x, arc_head(x, len(cs), "chapter", "written"),
                                      "".join(chapter_link(c) for c in cs), [f"ch-{c['n']:02d}" for c in cs],
                                      "chapters", "arc chapters")
                          for x, cs in grouped(chapters, lambda c: arc_of_ch(c["n"]))) +
                f"<p class=back><a href='/'>Back to the comic</a></p></section>"
                f"<script src='/arcs.js?v={stamp}'></script>")
        (site / "read" / "index.html").write_text(
            page(f"The story in prose · {title}", body, "reader", "",
                 og_meta(cfg, f"{title}: the story in prose", cfg.get("blurb"), "/img/hero.jpg", "/read/")),
            encoding="utf-8")
    prose_link = "<a class=go href='/read/'>Read the prose</a>" if chapters else ""

    hero = cfg.get("hero")
    hero_img = ""
    if hero and (comic / "panels" / f"{hero}.png").exists():
        web_image(comic / "panels" / f"{hero}.png", site / "img" / "hero.jpg", 1400)
        hero_img = f"<img src='/img/hero.jpg?v={stamp}' alt='' fetchpriority=high>"
    words = title.split()
    if len(words) >= 2:   # two lines: "Seven Held / the World"
        half = (len(words) + 1) // 2
        h1 = "".join(f"<span>{html.escape(' '.join(ws))}</span>" for ws in (words[:half], words[half:]))
    else:
        h1 = html.escape(title)
    tag = f"<p class=tagline>{html.escape(' '.join(str(cfg['tagline']).split()))}</p>" if cfg.get("tagline") else ""
    epi = (f"<p class=epigraph><span class=ember aria-hidden=true></span>{html.escape(cfg['epigraph'])}</p>"
           if cfg.get("epigraph") else "")
    blurb = f"<p class=blurb>{html.escape(' '.join(str(cfg['blurb']).split()))}</p>" if cfg.get("blurb") else ""
    start = (f"<a class=go href='/part-{ready[0]['n']:02d}/'>Start reading</a>" if ready else "")
    def soon(p):
        return (f"<div class='part soon'><span class=cap><span class=n>Part {p['n']}</span>"
                f"<b>{html.escape(p['name'])}</b><span class=meta>Coming soon</span></span></div>")
    cards = []
    groups = grouped(parts, lambda p: arc_of_part(p["n"]))
    if len([x for x, _ in groups if x]) > 1:
        cards.append("<nav class=arc-nav aria-label=Arcs>" + "".join(
            f"<a href='#arc-{x['n']}'><b>Arc {x['n']}</b>{html.escape(x['title'])}</a>" for x, _ in groups if x)
            + "</nav>")
    for x, ps in groups:
        inner = "".join(card(p) if p["slices"] else soon(p) for p in ps)
        if x is None and not arcs:
            cards.append(inner)
        else:
            drawn = [f"{p['n']:02d}" for p in ps if p["slices"]]
            cards.append(arc_section(x, arc_head(x, len(drawn), "part", "drawn"), inner, drawn, "parts"))
    names = json.dumps({f"{p['n']:02d}": f"Part {p['n']}" for p in ready})
    body = (f"<section class=hero>{hero_img}<div class=hero-in><h1>{h1}</h1>{tag}{epi}{blurb}{start}{prose_link}</div></section>"
            f"<section class=parts id=parts>{'' if arcs else '<h2>Parts</h2>'}{''.join(cards)}</section>" +
            f"<footer>Updated {time.strftime('%-d %B %Y')}</footer><script src='/index.js?v={stamp}'></script><script src='/arcs.js?v={stamp}'></script>")
    (site / "index.html").write_text(page(title, body, "", f"data-parts='{html.escape(names)}'",
                                          og_meta(cfg, title, cfg.get("blurb"), "/img/hero.jpg", "/")), encoding="utf-8")
    print(f"built {site}: {len(ready)} part(s) ready of {len(parts)}, {len(chapters)} prose chapter(s)")

    if a.deploy:
        bits = a.deploy.split(":")
        tar = subprocess.Popen(["tar", "-C", str(site), "-cf", "-", "."], stdout=subprocess.PIPE)
        if len(bits) == 3:      # host:CTID:/path through Proxmox
            host, ct, path = bits
            remote = (f"pct exec {ct} -- sh -c 'mkdir -p {path}.new && tar --no-same-owner -C {path}.new -xf - && "
                      f"rm -rf {path}.old && (mv {path} {path}.old 2>/dev/null || true) && mv {path}.new {path} && "
                      f"rm -rf {path}.old && chmod -R a+rX {path}'")
        else:
            host, path = bits
            remote = f"mkdir -p {path} && tar --no-same-owner -C {path} -xf - && chmod -R a+rX {path}"
        subprocess.run(["ssh", "-o", "BatchMode=yes", host, remote], stdin=tar.stdout, check=True)
        tar.wait()
        print(f"deployed to {a.deploy}")


if __name__ == "__main__":
    main()
