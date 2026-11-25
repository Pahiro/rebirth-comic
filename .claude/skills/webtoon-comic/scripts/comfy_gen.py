#!/usr/bin/env python3
"""Run sheet or panel jobs through a local ComfyUI with Qwen-Image-Edit-2511.

check_script.py --write produces parts/part-NN.sheet-jobs.json (or panel-jobs.json):
each job has a prompt, the reference images to attach, and the output path. This
script feeds them to ComfyUI's HTTP API and saves the results where the pipeline
expects them, so review can start straight away.

Usage:
  comfy_gen.py COMIC_DIR PART sheets [--only alex:1,prop:hammer:1] [--force]
  comfy_gen.py COMIC_DIR PART panels [--only p04,p05] [--seed 7] [--variants 2]
  comfy_gen.py COMIC_DIR PART panels --model klein --only p05 --out-suffix .klein   # A/B test

Qwen-Image-Edit takes at most 3 reference images. Jobs with more are packed:
the first two stay separate and the rest are tiled into one contact sheet.
With --variants N, extra candidates are saved as <out>.alt1.png ... so the
best one can be picked during review.
"""
import argparse
import json
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from io import BytesIO
from pathlib import Path

from PIL import Image
import yaml

KLEIN = {   # FLUX.2 [klein] 9B, distilled: 4 steps, cfg 1, reference images via ReferenceLatent
    "unet": "flux-2-klein-9b-Q8_0.gguf",
    "clip": "qwen_3_8b_fp8mixed.safetensors",
    "vae": "flux2-vae.safetensors",
}
MAX_REFS = {"qwen": 3, "klein": 4}
MODELS = {
    "unet": "qwen-image-edit-2511-Q4_K_M.gguf",
    "lora": "Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors",
    "clip": "qwen_2.5_vl_7b_fp8_scaled.safetensors",
    "vae": "qwen_image_vae.safetensors",
}
SIZES = {   # width, height; multiples of 16 around 1-1.5 megapixels
    "character_sheet": (1536, 1024), "location_sheet": (1536, 1024), "prop_sheet": (1280, 1024),
    "portrait": (1024, 1280), "tall": (896, 1536), "square": (1024, 1024), "wide": (1344, 768),
}
NEGATIVE = "text, letters, words, watermark, signature, speech bubble, caption, blurry, deformed hands, extra limbs"


def api(server, path, data=None, headers=None, tries=6):
    """One ComfyUI call. Reads are retried: under memory pressure the server can stall for minutes."""
    for attempt in range(tries if data is None else 1):
        req = urllib.request.Request(server + path, data=data, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read()
        except (TimeoutError, urllib.error.URLError) as e:
            if isinstance(e, urllib.error.HTTPError) or attempt == tries - 1 or data is not None:
                raise
            time.sleep(10)


def upload(server, img: Image.Image, name):
    buf = BytesIO()
    img.convert("RGB").save(buf, "PNG")
    boundary = uuid.uuid4().hex
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\n"
            f"Content-Type: image/png\r\n\r\n").encode() + buf.getvalue() + \
           (f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue"
            f"\r\n--{boundary}--\r\n").encode()
    res = json.loads(api(server, "/upload/image", body,
                         {"Content-Type": f"multipart/form-data; boundary={boundary}"}))
    return res["name"]


def tile(images, max_side=1536):
    """Pack several references into one contact sheet, in a row or a 2-column grid."""
    cols = len(images) if len(images) <= 3 else 2
    rows = -(-len(images) // cols)
    cell = max_side // max(cols, rows)
    sheet = Image.new("RGB", (cell * cols, cell * rows), (200, 200, 200))
    for i, im in enumerate(images):
        im = im.convert("RGB")
        im.thumbnail((cell, cell))
        sheet.paste(im, ((i % cols) * cell + (cell - im.width) // 2, (i // cols) * cell + (cell - im.height) // 2))
    return sheet


def pack_refs(comic, attach, limit=3):
    """Up to `limit` images for the model, plus a sentence telling it which picture is which."""
    imgs = [(Path(a).name, Image.open(comic / a)) for a in attach]
    if len(imgs) > limit:
        k = limit - 1
        imgs = imgs[:k] + [(" + ".join(n for n, _ in imgs[k:]) + " (tiled together)",
                            tile([im for _, im in imgs[k:]]))]
    legend = " ".join(f"Picture {i + 1} is {n}." for i, (n, _) in enumerate(imgs))
    return [im for _, im in imgs], legend


def workflow(prompt, ref_names, size, seed, prefix, index_mode):
    w, h = size
    g = {
        "unet": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": MODELS["unet"]}},
        "lora": {"class_type": "LoraLoaderModelOnly",
                 "inputs": {"model": ["unet", 0], "lora_name": MODELS["lora"], "strength_model": 1.0}},
        "shift": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["lora", 0], "shift": 3.1}},
        "norm": {"class_type": "CFGNorm", "inputs": {"model": ["shift", 0], "strength": 1.0}},
        "clip": {"class_type": "CLIPLoader",
                 "inputs": {"clip_name": MODELS["clip"], "type": "qwen_image", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": MODELS["vae"]}},
        "latent": {"class_type": "EmptySD3LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
    }
    pos = {"clip": ["clip", 0], "prompt": prompt, "vae": ["vae", 0]}
    neg = {"clip": ["clip", 0], "prompt": NEGATIVE, "vae": ["vae", 0]}
    for i, name in enumerate(ref_names, 1):
        g[f"load{i}"] = {"class_type": "LoadImage", "inputs": {"image": name}}
        g[f"scale{i}"] = {"class_type": "ImageScaleToTotalPixels",
                          "inputs": {"image": [f"load{i}", 0], "upscale_method": "lanczos", "megapixels": 1.0,
                                     "resolution_steps": 16}}
        pos[f"image{i}"] = neg[f"image{i}"] = [f"scale{i}", 0]
    g["pos"] = {"class_type": "TextEncodeQwenImageEditPlus", "inputs": pos}
    g["neg"] = {"class_type": "TextEncodeQwenImageEditPlus", "inputs": neg}
    pos_out, neg_out = ["pos", 0], ["neg", 0]
    if index_mode:
        g["posm"] = {"class_type": "FluxKontextMultiReferenceLatentMethod",
                     "inputs": {"conditioning": pos_out, "reference_latents_method": index_mode}}
        g["negm"] = {"class_type": "FluxKontextMultiReferenceLatentMethod",
                     "inputs": {"conditioning": neg_out, "reference_latents_method": index_mode}}
        pos_out, neg_out = ["posm", 0], ["negm", 0]
    g["sample"] = {"class_type": "KSampler", "inputs": {
        "model": ["norm", 0], "positive": pos_out, "negative": neg_out, "latent_image": ["latent", 0],
        "seed": seed, "steps": 4, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}}
    g["decode"] = {"class_type": "VAEDecode", "inputs": {"samples": ["sample", 0], "vae": ["vae", 0]}}
    g["save"] = {"class_type": "SaveImage", "inputs": {"images": ["decode", 0], "filename_prefix": prefix}}
    return g


def workflow_klein(prompt, ref_names, size, seed, prefix, loras=()):
    """loras: (file, strength) pairs from ComfyUI's models/loras, chained onto the model."""
    w, h = size
    g = {
        "unet": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": KLEIN["unet"]}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": KLEIN["clip"], "type": "flux2", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": KLEIN["vae"]}},
        "pos0": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["clip", 0]}},
        "latent": {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
    }
    model = ["unet", 0]
    for i, (name, strength) in enumerate(loras, 1):
        g[f"lora{i}"] = {"class_type": "LoraLoaderModelOnly",
                         "inputs": {"model": model, "lora_name": name, "strength_model": strength}}
        model = [f"lora{i}", 0]
    pos = ["pos0", 0]
    for i, name in enumerate(ref_names, 1):
        g[f"load{i}"] = {"class_type": "LoadImage", "inputs": {"image": name}}
        g[f"scale{i}"] = {"class_type": "ImageScaleToTotalPixels",
                          "inputs": {"image": [f"load{i}", 0], "upscale_method": "lanczos", "megapixels": 1.0,
                                     "resolution_steps": 16}}
        g[f"enc{i}"] = {"class_type": "VAEEncode", "inputs": {"pixels": [f"scale{i}", 0], "vae": ["vae", 0]}}
        g[f"ref{i}"] = {"class_type": "ReferenceLatent", "inputs": {"conditioning": pos, "latent": [f"enc{i}", 0]}}
        pos = [f"ref{i}", 0]
    g["neg"] = {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": pos}}
    g["guider"] = {"class_type": "CFGGuider", "inputs": {"model": model, "positive": pos,
                                                          "negative": ["neg", 0], "cfg": 1.0}}
    g["noise"] = {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}}
    g["sampler"] = {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}}
    g["sigmas"] = {"class_type": "Flux2Scheduler", "inputs": {"steps": 4, "width": w, "height": h}}
    g["sample"] = {"class_type": "SamplerCustomAdvanced", "inputs": {
        "noise": ["noise", 0], "guider": ["guider", 0], "sampler": ["sampler", 0], "sigmas": ["sigmas", 0],
        "latent_image": ["latent", 0]}}
    g["decode"] = {"class_type": "VAEDecode", "inputs": {"samples": ["sample", 0], "vae": ["vae", 0]}}
    g["save"] = {"class_type": "SaveImage", "inputs": {"images": ["decode", 0], "filename_prefix": prefix}}
    return g


def reference_mode(server):
    """2511 wants 'index_timestep_zero'; fall back to plain 'index' on older ComfyUI."""
    info = json.loads(api(server, "/object_info/FluxKontextMultiReferenceLatentMethod"))
    spec = info["FluxKontextMultiReferenceLatentMethod"]["input"]["required"]["reference_latents_method"]
    opts = spec[1].get("options", []) if spec[0] == "COMBO" else spec[0]   # newer ComfyUI: ["COMBO", {options}]
    return "index_timestep_zero" if "index_timestep_zero" in opts else ("index" if "index" in opts else None)


def run(server, graph, timeout):
    try:
        pid = json.loads(api(server, "/prompt", json.dumps({"prompt": graph, "client_id": "webtoon-comic"}).encode(),
                             {"Content-Type": "application/json"}))["prompt_id"]
    except urllib.error.HTTPError as e:      # ComfyUI explains a rejected workflow in the body
        raise RuntimeError(f"ComfyUI rejected the workflow: {e.read().decode(errors='replace')[:1500]}") from None
    start = time.time()
    while time.time() - start < timeout:
        hist = json.loads(api(server, f"/history/{pid}"))
        if pid in hist:
            h = hist[pid]
            if h.get("status", {}).get("status_str") == "error":
                msgs = [m for m in h["status"].get("messages", []) if m[0] == "execution_error"]
                raise RuntimeError(msgs[0][1].get("exception_message", "error") if msgs else "ComfyUI error")
            for out in h.get("outputs", {}).values():
                for im in out.get("images", []):
                    q = urllib.parse.urlencode({"filename": im["filename"], "subfolder": im["subfolder"],
                                                "type": im["type"]})
                    return Image.open(BytesIO(api(server, f"/view?{q}"))), time.time() - start
        time.sleep(2)
    raise TimeoutError(f"no result after {timeout}s")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comic_dir", type=Path)
    ap.add_argument("part", type=int)
    ap.add_argument("what", choices=["sheets", "panels"])
    ap.add_argument("--only", help="comma-separated job ids")
    ap.add_argument("--force", action="store_true", help="regenerate even if the output exists")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--variants", type=int, default=1)
    ap.add_argument("--server", default="http://127.0.0.1:8188")
    ap.add_argument("--model", choices=["qwen", "klein"], default="qwen",
                    help="qwen = Qwen-Image-Edit-2511; klein = FLUX.2 [klein] 9B")
    ap.add_argument("--out-suffix", default="",
                    help="save as <out><suffix>.png instead of the pipeline path, e.g. .klein for an A/B test")
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--lora", action="append", default=[], metavar="FILE[:STRENGTH]",
                    help="klein only: a style LoRA from ComfyUI's models/loras (repeatable; strength defaults to 1.0)")
    ap.add_argument("--unet", help=f"klein only: diffusion model file to load instead of {KLEIN['unet']} "
                    "(e.g. flux-2-klein-9b-Q5_K_M.gguf, faster on 16GB with little quality loss)")
    ap.add_argument("--style-text", help="replace the bible's style sentence in every prompt with this text "
                    "(local models follow 'ink linework / cel shading' literally; Instinct paints semi-realistically)")
    ap.add_argument("--style-ref", help="an image (relative to the comic dir), e.g. an approved panel, attached "
                    "as the last reference with an instruction to copy its rendering style but not its content")
    ap.add_argument("--trigger", default="", help="text put at the very start of every prompt (a LoRA's trigger word)")
    a = ap.parse_args()

    if a.unet:
        KLEIN["unet"] = a.unet
    loras = [(x.rsplit(":", 1)[0], float(x.rsplit(":", 1)[1])) if ":" in x else (x, 1.0) for x in a.lora]
    if loras and a.model != "klein":
        sys.exit("--lora is only wired up for --model klein")
    jobs_file = a.comic_dir / "parts" / f"part-{a.part:02d}.{a.what[:-1]}-jobs.json"
    if not jobs_file.exists():
        sys.exit(f"{jobs_file} not found; run check_script.py --write first")
    jobs = json.loads(jobs_file.read_text(encoding="utf-8"))
    only = set(a.only.split(",")) if a.only else None
    try:
        mode = reference_mode(a.server)
    except OSError as e:
        sys.exit(f"ComfyUI not reachable at {a.server} ({e}); start it first")

    for job in jobs:
        if only and job["id"] not in only:
            continue
        out = a.comic_dir / job["out"]
        if a.out_suffix:
            out = out.with_name(out.stem + a.out_suffix + out.suffix)
        if out.exists() and not a.force:
            print(f"skip   {job['id']}: {job['out']} exists (use --force)")
            continue
        attach = list(job["attach"])
        limit = MAX_REFS[a.model] - (1 if a.style_ref else 0)
        refs, legend = pack_refs(a.comic_dir, attach, limit)
        if a.style_ref:
            refs.append(Image.open(a.comic_dir / a.style_ref))
            legend += (f" Picture {len(refs)} is a finished panel from this same comic: copy its rendering style, "
                       "brushwork, line weight, shading, colour palette and texture exactly, but none of its "
                       "characters, objects or composition.")
        names = [upload(a.server, im, f"wc-{job['id'].replace(':', '-')}-{i}.png") for i, im in enumerate(refs)]
        body = job["prompt"]
        if a.style_text:
            style = " ".join(yaml.safe_load((a.comic_dir / "bible.yaml").read_text(encoding="utf-8"))["style"].split())
            if style not in body:
                sys.exit(f"{job['id']}: bible style text not found in the prompt; rerun check_script.py --write")
            body = body.replace(style, a.style_text.strip().rstrip("."))
        prompt = (legend + " " + body) if legend else body
        if a.trigger:
            prompt = f"{a.trigger.strip()}. {prompt}"
        size = SIZES[job["kind"]] if job["kind"] in SIZES else SIZES.get(job.get("aspect", "portrait"), SIZES["portrait"])
        out.parent.mkdir(parents=True, exist_ok=True)
        for v in range(a.variants):
            seed = a.seed + v if a.seed is not None else random.randrange(2**31)
            graph = (workflow_klein(prompt, names, size, seed, f"webtoon/{out.stem}", loras) if a.model == "klein"
                     else workflow(prompt, names, size, seed, f"webtoon/{out.stem}", mode))
            img, secs = run(a.server, graph, a.timeout)
            dest = out if v == 0 else out.with_name(f"{out.stem}.alt{v}{out.suffix}")
            img.save(dest)
            print(f"done   {job['id']} -> {dest.relative_to(a.comic_dir)}  seed {seed}  {secs:.0f}s", flush=True)


if __name__ == "__main__":
    main()
