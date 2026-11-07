#!/usr/bin/env python3
"""Build a static webtoon reader site from the lettered parts, and optionally deploy it.

  publish.py COMIC [--parts 1,2] [--site DIR] [--title "..."] [--deploy TARGET]

Reads COMIC/out/part-NN/slice-*.jpg (run letter.py, or "Render part" in the editor, first) and
writes DIR (default COMIC/site/):
  index.html          title page and the list of parts
  part-NN/index.html  the part as one vertical scroll, with a progress line and a next-part card
  part-NN/NN.jpg      the slices
The site is plain static files, so any web server can host it. Parts without slices are listed as
"coming soon". Pages carry noindex, so search engines leave a family site alone. The reader
remembers each visitor's place (localStorage) and the title page offers to continue from it.

Optional settings, all with fallbacks:
  bible.yaml   site: {hero: 01-p23, tagline: "...", epigraph: "...", blurb: "..."}   hero = panel behind the title
  part-NN.yaml cover: p34          the panel used for the part's card (default: first slice)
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
  localStorage.setItem('last',JSON.stringify({part:document.body.dataset.part,f,at:Date.now()}))}catch(e){}},300)}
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
        f = comic / "source" / f"ch-{int(ch):02d}.md"
        if f.exists():
            m = re.match(r"#\s*(?:Chapter\s+\d+\s*[:.]\s*)?(.+)", f.read_text(encoding="utf-8").splitlines()[0])
            if m:
                return m.group(1).strip()
    return None


def web_image(src, dst, width, crop=None):
    im = Image.open(src).convert("RGB")
    if crop:   # crop to an aspect ratio (w/h), keeping the upper-middle of the picture
        w, h = im.size
        if w / h > crop:
            nw = int(h * crop); x = (w - nw) // 2; im = im.crop((x, 0, x + nw, h))
        else:
            nh = int(w / crop); y = int((h - nh) * 0.35); im = im.crop((0, y, w, y + nh))
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(dst, quality=84, optimize=True, progressive=True)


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
    stamp = int(time.time())
    wanted = {int(x) for x in a.parts.split(",")} if a.parts else None

    parts = []
    for f in sorted((comic / "parts").glob("part-[0-9][0-9].yaml")):
        n = int(f.stem.split("-")[1])
        if wanted and n not in wanted:
            continue
        script = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        slices = sorted((comic / "out" / f"part-{n:02d}").glob("slice-*.jpg"))
        name = script.get("part_title") or chapter_title(comic, bible, n) or f"Part {n}"
        parts.append({"n": n, "name": name, "slices": slices, "script": script})
    ready = [p for p in parts if p["slices"]]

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
        stale = dst.exists() and dst.with_suffix(".src").exists() and dst.with_suffix(".src").read_text() != str(src)
        if not dst.exists() or stale:
            dst.with_suffix(".src").write_text(str(src))
            web_image(src, dst, 1200, crop=2.0)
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
        if i + 1 < len(ready):
            nxt = f"<p>End of Part {p['n']}.</p>{card(ready[i + 1])}"
        elif later:
            nxt = (f"<p>End of Part {p['n']}. Part {later[0]['n']}, {html.escape(later[0]['name'])}, "
                   f"is still being drawn.</p>")
        else:
            nxt = f"<p>End of Part {p['n']}.</p>"
        body = (f"<div class=thread></div><header class=bar><a href='/'>{html.escape(title)}</a>"
                f"<span>Part {p['n']}: {html.escape(p['name'])}</span></header>"
                f"<main class=strip>{''.join(imgs)}</main>"
                f"<section class=end>{nxt}<a class=home href='/'>Back to all parts</a></section>"
                f"<script src='/reader.js?v={stamp}'></script>")
        (d / "index.html").write_text(
            page(f"Part {p['n']}: {p['name']} · {title}", body, "reader", f"data-part='{nn}'",
                 og_meta(cfg, f"{title}, Part {p['n']}: {p['name']}", cfg.get("blurb"), f"/img/cover-{nn}.jpg", f"/part-{nn}/")),
            encoding="utf-8")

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
    cards = []
    for p in parts:
        if p["slices"]:
            cards.append(card(p))
        else:
            cards.append(f"<div class='part soon'><span class=cap><span class=n>Part {p['n']}</span>"
                         f"<b>{html.escape(p['name'])}</b><span class=meta>Coming soon</span></span></div>")
    names = json.dumps({f"{p['n']:02d}": f"Part {p['n']}" for p in ready})
    body = (f"<section class=hero>{hero_img}<div class=hero-in><h1>{h1}</h1>{tag}{epi}{blurb}{start}</div></section>"
            f"<section class=parts id=parts><h2>Parts</h2>{''.join(cards)}</section>"
            f"<footer>Updated {time.strftime('%-d %B %Y')}</footer><script src='/index.js?v={stamp}'></script>")
    (site / "index.html").write_text(page(title, body, "", f"data-parts='{html.escape(names)}'",
                                          og_meta(cfg, title, cfg.get("blurb"), "/img/hero.jpg", "/")), encoding="utf-8")
    print(f"built {site}: {len(ready)} part(s) ready of {len(parts)}")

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
