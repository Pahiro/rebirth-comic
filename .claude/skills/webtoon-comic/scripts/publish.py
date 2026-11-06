#!/usr/bin/env python3
"""Build a static webtoon reader site from the lettered parts, and optionally deploy it.

  publish.py COMIC [--parts 1,2] [--site DIR] [--title "..."] [--deploy TARGET]

Reads COMIC/out/part-NN/slice-*.jpg (run letter.py, or "Render part" in the editor, first) and
writes DIR (default COMIC/site/):
  index.html          cover list of the parts
  part-NN/index.html  the part as one vertical scroll, phone-width, with prev/next links
  part-NN/NN.jpg      the slices
The site is plain static files, so any web server can host it. Parts without slices are listed as
"coming soon". Pages carry noindex, so search engines leave a family site alone.

--deploy TARGET copies the site with tar over ssh. TARGET is either user@host:/path, or
pve:CTID:/path to push into a Proxmox container through the host (pct exec), e.g.
  --deploy root@192.168.1.199:119:/var/www/rebirth
"""
import argparse
import html
import shutil
import subprocess
import time
from pathlib import Path

import yaml
from PIL import Image

CSS = """
:root{--bg:#0e0d0c;--fg:#ece6dc;--dim:#9a9187;--line:#2a2724;--accent:#c8a04a}
*{box-sizing:border-box}html,body{margin:0;background:var(--bg);color:var(--fg);
font-family:Georgia,'Times New Roman',serif;-webkit-text-size-adjust:100%}
a{color:inherit;text-decoration:none}
.wrap{max-width:800px;margin:0 auto}
header{padding:48px 16px 24px;text-align:center}
h1{font-size:clamp(28px,7vw,44px);letter-spacing:.04em;margin:0 0 8px;font-weight:normal}
.sub{color:var(--dim);font-size:15px}
.parts{display:grid;gap:16px;padding:16px}
.card{display:flex;gap:14px;align-items:center;border:1px solid var(--line);border-radius:10px;
overflow:hidden;background:#151311}
.card img{width:120px;height:120px;object-fit:cover;flex:none}
.card .t{padding:12px 12px 12px 0}.card b{display:block;font-size:19px;font-weight:normal;margin-bottom:4px}
.card span{color:var(--dim);font-size:14px}.card.soon{opacity:.45}
.strip img{display:block;width:100%;height:auto}
nav{display:flex;justify-content:space-between;gap:12px;padding:20px 16px 48px;font-size:16px}
nav a{border:1px solid var(--line);border-radius:8px;padding:12px 16px;color:var(--accent)}
.top{position:sticky;top:0;z-index:2;background:rgba(14,13,12,.92);backdrop-filter:blur(6px);
display:flex;justify-content:space-between;padding:10px 16px;font-size:14px;color:var(--dim);
border-bottom:1px solid var(--line)}
footer{color:var(--dim);font-size:13px;text-align:center;padding:24px 16px 40px}
"""


def page(title, body):
    return (f"<!doctype html><html lang=en><head><meta charset=utf-8>"
            f"<meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<meta name=robots content='noindex,nofollow'><title>{html.escape(title)}</title>"
            "<link rel=stylesheet href='/style.css'></head>"
            f"<body>{body}</body></html>")


def parts_in(comic):
    out = []
    for f in sorted((comic / "parts").glob("part-[0-9][0-9].yaml")):
        n = int(f.stem.split("-")[1])
        script = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        out.append((n, script))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comic", type=Path)
    ap.add_argument("--parts", help="comma list; default every part with a script")
    ap.add_argument("--site", type=Path)
    ap.add_argument("--title")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--deploy")
    a = ap.parse_args()

    comic = a.comic
    bible = yaml.safe_load((comic / "bible.yaml").read_text(encoding="utf-8")) or {}
    title = a.title or bible.get("title") or "Comic"
    site = a.site or comic / "site"
    if site.exists():
        shutil.rmtree(site)
    site.mkdir(parents=True)
    (site / "style.css").write_text(CSS, encoding="utf-8")
    wanted = {int(x) for x in a.parts.split(",")} if a.parts else None
    allparts = [(n, s) for n, s in parts_in(comic) if wanted is None or n in wanted]
    ready = [n for n, _ in allparts if sorted((comic / "out" / f"part-{n:02d}").glob("slice-*.jpg"))]
    stamp = int(time.time())

    cards = []
    for n, script in allparts:
        name = script.get("part_title") or script.get("chapter_title") or f"Part {n}"
        label = f"Part {n}" + (f" · {name}" if name != f"Part {n}" else "")
        if n not in ready:
            cards.append(f"<div class='card soon'><div class=t><b>{html.escape(label)}</b><span>Coming soon</span></div></div>")
            continue
        slices = sorted((comic / "out" / f"part-{n:02d}").glob("slice-*.jpg"))
        d = site / f"part-{n:02d}"
        d.mkdir()
        imgs = []
        for i, f in enumerate(slices, 1):
            shutil.copy2(f, d / f"{i:02d}.jpg")
            w, h = Image.open(f).size
            imgs.append(f"<img src='{i:02d}.jpg?v={stamp}' width={w} height={h} alt='' "
                        f"{'loading=lazy ' if i > 2 else ''}decoding=async>")
        thumb = Image.open(slices[0]).convert("RGB")
        side = min(thumb.size)
        thumb = thumb.crop((0, 0, side, side)).resize((240, 240))
        thumb.save(d / "thumb.jpg", quality=85)
        i = ready.index(n)
        prev = f"<a href='/part-{ready[i-1]:02d}/'>&larr; Part {ready[i-1]}</a>" if i > 0 else "<a href='/'>&larr; Contents</a>"
        nxt = f"<a href='/part-{ready[i+1]:02d}/'>Part {ready[i+1]} &rarr;</a>" if i + 1 < len(ready) else "<a href='/'>Contents</a>"
        body = (f"<div class=top><a href='/'>{html.escape(title)}</a><span>{html.escape(label)}</span></div>"
                f"<main class='wrap strip'>{''.join(imgs)}</main><nav class=wrap>{prev}{nxt}</nav>")
        (d / "index.html").write_text(page(f"{label} · {title}", body), encoding="utf-8")
        cards.append(f"<a class=card href='/part-{n:02d}/'><img src='/part-{n:02d}/thumb.jpg?v={stamp}' alt=''>"
                     f"<div class=t><b>{html.escape(label)}</b><span>{len(slices)} pages to scroll</span></div></a>")
    sub = f"<div class=sub>{html.escape(a.subtitle)}</div>" if a.subtitle else ""
    body = (f"<header class=wrap><h1>{html.escape(title)}</h1>{sub}</header>"
            f"<section class='wrap parts'>{''.join(cards)}</section>"
            f"<footer>Updated {time.strftime('%d %B %Y')}</footer>")
    (site / "index.html").write_text(page(title, body), encoding="utf-8")
    print(f"built {site}: {len(ready)} part(s) ready of {len(allparts)}")

    if a.deploy:
        bits = a.deploy.split(":")
        tar = subprocess.Popen(["tar", "-C", str(site), "-cf", "-", "."], stdout=subprocess.PIPE)
        if len(bits) == 3:      # host:CTID:/path through Proxmox
            host, ct, path = bits
            remote = (f"pct exec {ct} -- sh -c 'mkdir -p {path}.new && tar -C {path}.new -xf - && "
                      f"rm -rf {path}.old && (mv {path} {path}.old 2>/dev/null || true) && mv {path}.new {path} && "
                      f"rm -rf {path}.old && chown -R www-data:www-data {path} 2>/dev/null || true'")
        else:
            host, path = bits
            remote = f"mkdir -p {path} && tar -C {path} -xf -"
        subprocess.run(["ssh", "-o", "BatchMode=yes", host, remote], stdin=tar.stdout, check=True)
        tar.wait()
        print(f"deployed to {a.deploy}")


if __name__ == "__main__":
    main()
