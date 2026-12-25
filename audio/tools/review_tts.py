#!/usr/bin/env python3
"""Render a review document to an MP3 with the local Qwen3-TTS (soundstage / alexandria).

For listening to arc reviews and other review notes before sign-off (Bennet, 2026-12-17).
Chapters themselves still go to Instinct (pipeline.py audio); this is for review documents only.

Input is a *listening script*: plain paragraphs written for the ear (no tables, no file paths).
Lines starting with '#' are headings: read aloud, with a longer pause after them.

    review_tts.py SCRIPT.md [-o OUT.mp3] [--speaker Ryan] [--instruct "..."] [--batch 8]

Must run under the alexandria venv, with the soundstage environment, e.g. from fish:
    source ~/Projects/soundstage/setup/env.fish
    ~/Projects/soundstage/alexandria/app/env/bin/python audio/tools/review_tts.py audio/reviews/x.md
`audio/tools/review_tts.sh` does both.
"""
import argparse, os, re, subprocess, sys, tempfile, time
from pathlib import Path

APP = Path.home() / "Projects/soundstage/alexandria/app"
MAX_CHARS = 450          # one TTS chunk; longer text drifts and slows the batch
PAUSE_SENT, PAUSE_PARA, PAUSE_HEAD = 0.15, 0.6, 1.2
DEFAULT_INSTRUCT = ("Calm, clear, warm reading of story planning notes to the author. "
                    "Conversational, unhurried, like a thoughtful editor talking it through.")


def chunks_from(text):
    """Yield (chunk, pause_after_seconds)."""
    for block in re.split(r"\n\s*\n", text.strip()):
        block = " ".join(block.split())
        if not block:
            continue
        if block.startswith("#"):
            yield block.lstrip("#").strip().rstrip(".") + ".", PAUSE_HEAD
            continue
        sents = re.split(r"(?<=[.!?…])\s+(?=[\"'A-Z0-9*])", block)
        cur = ""
        out = []
        for s in sents:
            if cur and len(cur) + len(s) + 1 > MAX_CHARS:
                out.append(cur)
                cur = s
            else:
                cur = f"{cur} {s}".strip()
        if cur:
            out.append(cur)
        for i, c in enumerate(out):
            yield c.replace("*", ""), (PAUSE_PARA if i == len(out) - 1 else PAUSE_SENT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("-o", "--out")
    ap.add_argument("--speaker", default="Ryan")
    ap.add_argument("--instruct", default=DEFAULT_INSTRUCT)
    ap.add_argument("--batch", type=int, default=8)
    a = ap.parse_args()

    src = Path(a.script)
    out = Path(a.out) if a.out else src.with_suffix(".mp3")
    items = list(chunks_from(src.read_text(encoding="utf-8")))
    print(f"{src.name}: {len(items)} chunks, {sum(len(t) for t, _ in items)} chars")

    sys.path.insert(0, str(APP))
    os.chdir(APP)  # alexandria resolves some paths relative to its app dir
    import numpy as np
    import soundfile as sf
    from tts import TTSEngine
    engine = TTSEngine({"tts": {"mode": "local", "device": "auto", "language": "English",
                                "compile_codec": False}})
    model = engine._init_local_custom()

    sr, pieces, t0 = None, [], time.time()
    for b in range(0, len(items), a.batch):
        batch = items[b:b + a.batch]
        texts = [t for t, _ in batch]
        wavs, sr = model.generate_custom_voice(
            text=texts, language=["English"] * len(texts), speaker=[a.speaker] * len(texts),
            instruct=[a.instruct] * len(texts), non_streaming_mode=True, max_new_tokens=2048)
        for wav, (_, pause) in zip(wavs, batch):
            w = np.concatenate(wav) if isinstance(wav, list) else np.asarray(wav).flatten()
            pieces += [w, np.zeros(int(sr * pause), dtype=w.dtype)]
        print(f"  {src.name}: {min(b + a.batch, len(items))}/{len(items)} chunks, {time.time() - t0:.0f}s", flush=True)

    audio = np.concatenate(pieces)
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "review.wav"
        sf.write(wav, audio, sr)
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-codec:a", "libmp3lame",
                        "-q:a", "4", "-metadata", f"title={src.stem}", str(out)], check=True)
    print(f"wrote {out} ({len(audio) / sr / 60:.1f} min audio in {time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
