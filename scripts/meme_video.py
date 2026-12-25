#!/usr/bin/env python3
"""Meme / sticker big-head video renderer for otto-yinmad ("海绵宝宝小风儿 / 动物世界" style).

Features
  - auto head cutouts (OpenCV face detect + oval mask + white/black sticker outline)
  - random background cuts, green-screen break cutout with a cartoon body
  - big head stickers bounced/rotated/zoomed on 8th/16th grid, random text badges
  - TV-style overlays: red/white "动物篇 自然大观走廊" banner, CCTV box, vertical caption, watermark
  - lyrics with per-syllable highlight, glitches, flashes, invert frames, scanlines, equalizer
  - streams raw RGB frames straight into ffmpeg (no PNG frame dump)
"""
from __future__ import annotations

import json
import math
import os
import random
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
import cv2

SR = 44100
CJK = __import__("re").compile(r"[\u4e00-\u9fff]")


# ------------------------------------------------------------------ font / asset helpers
def _font(size, bold=True):
    cands = ["C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
             "C:/Windows/Fonts/simhei.ttf", "C:/Windows/Fonts/arialbd.ttf",
             "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
             "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"]
    for p in cands:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, max(8, int(size)))
            except Exception:
                pass
    return ImageFont.load_default()


def _load_audio(path, sr=SR):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr),
                        "-f", "f32le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.float32).copy()


def make_head_sticker(img_path, out_path, margin=20):
    """Face-detect, crop an oval big head with a sticker outline -> RGBA PNG."""
    bgr = cv2.imread(str(img_path))
    if bgr is None:
        raise RuntimeError("cannot read " + str(img_path))
    h, w = bgr.shape[:2]
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    faces = casc.detectMultiScale(gray, 1.08, 4, minSize=(26, 26))
    if len(faces):
        x, y, fw, fh = max(faces, key=lambda b: b[2] * b[3])
        cx, cy = x + fw / 2.0, y + fh / 2.0
        side = max(fw, fh) * 1.75
    else:
        cx, cy, side = w / 2.0, h / 2.0, min(w, h) * 0.85
    half = side / 2.0
    x0, y0 = int(max(0, cx - half)), int(max(0, cy - half))
    x1, y1 = int(min(w, cx + half)), int(min(h, cy + half))
    crop = Image.fromarray(cv2.cvtColor(bgr[y0:y1, x0:x1], cv2.COLOR_BGR2RGB)).convert("RGB")
    crop = crop.resize((300, 300), Image.LANCZOS)
    # oval alpha mask
    mask = Image.new("L", (300, 300), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([8, 6, 292, 296], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.2)) if False else mask
    head = crop.convert("RGBA")
    head.putalpha(mask)
    canvas = Image.new("RGBA", (300 + 2 * margin, 300 + 2 * margin), (0, 0, 0, 0))
    cd = ImageDraw.Draw(canvas)
    # outer black ring then white sticker border
    cd.ellipse([margin - 12, margin - 12, margin + 312, margin + 312], fill=(15, 15, 15, 255))
    cd.ellipse([margin - 8, margin - 8, margin + 308, margin + 308], fill=(250, 250, 250, 255))
    canvas.alpha_composite(head, (margin, margin))
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)
    return out_path


def build_stickers(face_images, sticker_dir, outdir):
    out = []
    if face_images:
        d = Path(outdir) / "stickers"
        d.mkdir(parents=True, exist_ok=True)
        for i, p in enumerate(face_images):
            if not p or not os.path.exists(p):
                continue
            q = d / f"head_{i:02d}.png"
            try:
                make_head_sticker(p, q)
                out.append(Image.open(q).convert("RGBA"))
            except Exception as e:
                print("sticker fail", p, e, file=sys.stderr)
    if sticker_dir and os.path.isdir(sticker_dir):
        for fn in sorted(os.listdir(sticker_dir)):
            if fn.lower().endswith((".png", ".webp")):
                try:
                    out.append(Image.open(os.path.join(sticker_dir, fn)).convert("RGBA"))
                except Exception:
                    pass
    if not out:
        # procedural fallback sticker
        im = Image.new("RGBA", (320, 320), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        dr.ellipse([18, 18, 302, 302], fill=(250, 240, 60, 255), outline=(20, 20, 20, 255), width=10)
        dr.text((160, 160), "OTTO", font=_font(78), anchor="mm", fill=(20, 20, 20, 255))
        out.append(im)
    return out


def build_backgrounds(bg_dir, W, H):
    bgs = []
    if bg_dir and os.path.isdir(bg_dir):
        for fn in sorted(os.listdir(bg_dir)):
            if not fn.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                continue
            try:
                im = Image.open(os.path.join(bg_dir, fn)).convert("RGB")
                im = ImageOps.fit(im, (W, H), Image.LANCZOS)
                bgs.append(im)
            except Exception:
                pass
    if not bgs:
        # procedural jungle-ish / underwater cards
        rng = random.Random(7)
        for k in range(8):
            im = Image.new("RGB", (W, H), (rng.randint(10, 60), rng.randint(80, 150), rng.randint(30, 120)))
            dr = ImageDraw.Draw(im)
            for _ in range(60):
                x, y, r = rng.randint(0, W), rng.randint(0, H), rng.randint(20, 150)
                col = (rng.randint(0, 80), rng.randint(90, 220), rng.randint(20, 160))
                dr.ellipse([x - r, y - r // 2, x + r, y + r // 2], fill=col)
            im = im.filter(ImageFilter.GaussianBlur(1.5)) if False else im
            bgs.append(im)
    return bgs


# ------------------------------------------------------------------ rendering
TV_TITLES = ["自然大观走廊", "吉吉国大乱斗", "otto 音MAD 现场", "动物世界", "抽象观察"]
VERTICALS = ["黑猩猩王位争夺战", "白银癌症晚期", "队友呢救一下", "干就完了", "稳健棍",
             "吉吉国王", "海绵宝宝小风儿", "动物篇", "说的道理"]
BADGES = ["说的道理", "？", "！", "猪逼吧", "有手就行", "吉吉国", "OTTO", "干就完了",
          "?", "!!", "鬼叫", "绷不住了", "孝", "？", "???"]
PALETTE_BADGE = [((255, 230, 60), (20, 20, 20)), ((240, 50, 50), (255, 255, 255)),
                 ((40, 190, 255), (10, 20, 40)), ((30, 30, 30), (255, 240, 80)),
                 ((250, 250, 250), (220, 30, 30)), ((60, 220, 120), (10, 40, 20))]


def render_meme(a):
    from PIL import ImageFilter  # noqa
    W, H, FPS = int(a.width), int(a.height), int(a.fps)
    timeline = json.load(open(a.timeline, encoding="utf-8"))
    bpm = float(timeline.get("bpm", 128))
    beat = 60.0 / bpm
    offset = float(timeline.get("offset", 0.0))
    y = _load_audio(a.audio, SR)
    dur = len(y) / SR
    rng = random.Random(int(getattr(a, "seed", 20261221)))
    outdir = Path(a.out).with_suffix("")
    outdir.mkdir(parents=True, exist_ok=True)

    # audio analysis per video frame
    sr_a = 22050
    import librosa
    y22 = librosa.resample(y, orig_sr=SR, target_sr=sr_a)
    hop = max(1, int(sr_a / FPS))
    S = np.abs(librosa.stft(y22, n_fft=1024, hop_length=hop, window="hann"))
    freqs = librosa.fft_frequencies(sr=sr_a, n_fft=1024)
    band_edges = np.linspace(1, len(freqs) - 1, 33).astype(int)
    bars = []
    for i in range(S.shape[1]):
        sp = S[:, i]
        b = np.array([sp[band_edges[k]:band_edges[k + 1] + 1].mean() for k in range(32)])
        bars.append(b)
    bars = np.array(bars) if bars else np.zeros((1, 32))
    bars = bars / (np.percentile(bars, 95) + 1e-6)
    rms_env = np.sqrt(np.mean(y[:len(y) // 441 * 441].reshape(-1, 441).astype(np.float64) ** 2, axis=1))
    rms_env = np.interp(np.arange(int(dur * FPS)) / FPS, np.arange(len(rms_env)) * 0.01, rms_env)

    # timeline lines
    notes = timeline.get("timeline", [])
    lines = []
    for n in notes:
        prev = lines[-1]["notes"][-1] if lines else None
        same = (prev is not None and n["line"] and lines[-1]["text"] == n["line"]
                and int(n.get("k", 0)) == int(prev.get("k", 0)) + 1)
        if same:
            lines[-1]["end"] = max(lines[-1]["end"], n["end"])
            lines[-1]["notes"].append(n)
        else:
            lines.append({"text": n["line"] or n["char"], "start": n["start"], "end": n["end"], "notes": [n]})

    faces = getattr(a, "face_image", None) or []
    stickers = build_stickers(faces, getattr(a, "sticker_dir", None), outdir)
    bgs = build_backgrounds(getattr(a, "bg_dir", None), W, H)
    nb, ns = len(bgs), len(stickers)

    # ---------- event schedule ----------
    def qt(t, unit=0.25 * beat):
        return round(t / unit) * unit

    # random background cuts
    cuts = []
    t = 0.0
    last_bg = -1
    while t < dur:
        step = rng.choice([1, 1, 2, 2, 4]) * beat
        if rng.random() < 0.12:
            step = 0.5 * beat
        if rng.random() < 0.05:
            step = 0.25 * beat  # strobe
        pick = rng.randrange(nb)
        if pick == last_bg and nb > 1:
            pick = (pick + 1) % nb
        last_bg = pick
        cuts.append((t, t + step, pick))
        t += step
    def bg_at(t):
        for a0, b0, idx in cuts:
            if a0 <= t < b0:
                return bgs[idx]
        return bgs[-1]

    # big-head sticker events
    heads = []
    t = 0.0
    while t < dur:
        t += rng.expovariate(2.0) + 0.12
        st = qt(t, 0.25 * beat)
        if st >= dur - 0.15:
            break
        d = rng.uniform(0.28, 1.15)
        giant = rng.random() < 0.10
        scale = rng.uniform(0.75, 1.08) if giant else rng.uniform(0.22, 0.62)
        cx = rng.uniform(0.10, 0.90) * W
        cy = rng.uniform(0.12, 0.50) * H if not giant else rng.uniform(0.30, 0.60) * H
        heads.append({"start": st, "end": st + d, "st": rng.randrange(ns), "scale": scale,
                      "x": cx, "y": cy, "rot": rng.uniform(-28, 28) + (180 if rng.random() < 0.06 else 0),
                      "spin": rng.uniform(-90, 90), "bounce": rng.uniform(8, 42),
                      "hz": rng.uniform(2.2, 5.5), "phase": rng.uniform(0, 6.28),
                      "flip": rng.random() < 0.25})
        if rng.random() < 0.25:
            heads.append({"start": st + 0.06, "end": st + min(d, 0.45), "st": rng.randrange(ns),
                          "scale": rng.uniform(0.15, 0.35), "x": rng.uniform(0.1, 0.9) * W,
                          "y": rng.uniform(0.1, 0.55) * H, "rot": rng.uniform(-50, 50),
                          "spin": rng.uniform(-200, 200), "bounce": rng.uniform(5, 25),
                          "hz": rng.uniform(3, 7), "phase": rng.uniform(0, 6.28), "flip": rng.random() < 0.3})

    # random text badges
    badges = []
    t = 0.0
    while t < dur:
        t += rng.expovariate(1.9) + 0.2
        st = qt(t, 0.25 * beat)
        if st >= dur - 0.12:
            break
        d = rng.uniform(0.22, 0.65)
        fg, bgc = rng.choice(PALETTE_BADGE)
        badges.append({"start": st, "end": st + d, "text": rng.choice(BADGES),
                       "size": rng.uniform(0.065, 0.17) * H, "x": rng.uniform(0.08, 0.92) * W,
                       "y": rng.uniform(0.10, 0.80) * H, "rot": rng.uniform(-25, 25),
                       "fg": fg, "bg": bgc})

    # random glitch / invert / flash frames
    glitch_frames = set(rng.sample(range(int(dur * FPS)), k=max(1, int(dur * 0.9))) if dur > 1 else [])
    invert_frames = set(rng.sample(range(int(dur * FPS)), k=max(1, int(dur * 0.45))) if dur > 1 else [])
    # flashes on downbeats (every 4 beats)
    flash_t = []
    b = 0.0
    while offset + b * 4 * beat < dur:
        flash_t.append(offset + b * 4 * beat)
        b += 1

    fonts = {}
    def F(size, bold=True):
        k = (int(size), bold)
        if k not in fonts:
            fonts[k] = _font(size, bold)
        return fonts[k]

    # pre-render green-screen "cutout body" template helpers
    title = getattr(a, "title", None) or timeline.get("plan", {}).get("title", "OTTO 音MAD")
    scan = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scan)
    for yy in range(0, H, 4):
        sd.line([(0, yy), (W, yy)], fill=(0, 0, 0, 34), width=1)
    frame_n = int(math.ceil(dur * FPS))
    # ffmpeg raw pipe
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-framerate", str(FPS), "-i", "-", "-i", str(a.audio), "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
           "-movflags", "+faststart", str(a.out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    # helper: draw outlined bold text
    def outlined(dr, xy, text, size, fill=(255, 255, 255), stroke_fill=(15, 15, 20), anchor="mm",
                 stroke_w=None, font=None):
        f = font or F(size)
        sw = max(2, int(size * 0.10)) if stroke_w is None else stroke_w
        dr.text(xy, text, font=f, fill=fill, anchor=anchor, stroke_width=sw, stroke_fill=stroke_fill)
        return f

    for fi in range(frame_n):
        t = fi / FPS
        # ---------------- background ----------------
        in_bar2 = (t >= offset + 8 * beat) and (t < offset + 12 * beat)
        if in_bar2:
            img = Image.new("RGB", (W, H), (50, 205, 90))
            dr = ImageDraw.Draw(img)
            # green screen grid + fake horizon
            for gx in range(0, W, 80):
                dr.line([(gx, 0), (gx, H)], fill=(35, 180, 75), width=2)
            for gy in range(0, H, 80):
                dr.line([(0, gy), (W, gy)], fill=(35, 180, 75), width=2)
            dr.rectangle([0, int(H * 0.78), W, H], fill=(40, 190, 80))
        else:
            bg = bg_at(t)
            # shake
            kick = max(0.0, 1.0 - (t % beat) / (beat * 0.35)) if (t % (2 * beat)) < beat * 0.35 else 0.0
            amp = 2.0 + 9.0 * kick
            dx = int(rng.uniform(-amp, amp))
            dy = int(rng.uniform(-amp, amp))
            if kick > 0.05:
                img = bg.transform((W, H), Image.AFFINE, (1, 0, -dx, 0, 1, -dy), resample=Image.BILINEAR)
            else:
                img = bg.copy()
            dr = ImageDraw.Draw(img)

        # occasional color flash frame
        is_flash = any(abs(t - ft) < 0.5 / FPS for ft in flash_t) and (fi % 7 == 0)
        if is_flash:
            img = Image.new("RGB", (W, H), (255, 250, 230) if (fi // 7) % 2 == 0 else (255, 60, 60))
            dr = ImageDraw.Draw(img)

        # ---------------- big heads ----------------
        # green-screen break: pasted head on a cartoon body
        if in_bar2:
            bob = math.sin((t - offset) * 2 * math.pi * 2.0) * H * 0.025
            bx, by = W * 0.5, H * 0.60 + bob
            body_w, body_h = W * 0.20, H * 0.34
            dr.ellipse([bx - body_w / 2, by - body_h * 0.25, bx + body_w / 2, by + body_h * 0.75],
                       fill=(22, 22, 26))
            # arms
            for sgn in (-1, 1):
                ang = 0.55 + 0.35 * math.sin((t - offset) * 9 + sgn)
                ax = bx + sgn * body_w * 0.45
                dr.line([(ax, by + 4), (ax + sgn * math.cos(ang) * W * 0.10, by + math.sin(ang) * H * 0.14)],
                        fill=(22, 22, 26), width=int(H * 0.045))
            # legs
            for sgn in (-1, 1):
                dr.line([(bx + sgn * body_w * 0.18, by + body_h * 0.62),
                         (bx + sgn * body_w * 0.28, by + body_h * 0.86)], fill=(22, 22, 26),
                        width=int(H * 0.055))
            hst = stickers[rng.randrange(ns)]
            hs = int(H * 0.42)
            him = hst.resize((hs, hs), Image.LANCZOS)
            him = him.rotate(math.sin(t * 4.0) * 8, expand=True, resample=Image.BICUBIC)
            img.paste(him, (int(bx - him.width / 2), int(by - body_h * 0.42 - him.height / 2)), him)
            dr = ImageDraw.Draw(img)
            outlined(dr, (W // 2, int(H * 0.90)), "绿幕抠像 · 海绵宝宝小风儿", int(H * 0.036),
                     fill=(255, 255, 255), stroke_fill=(10, 50, 20))

        for ev in heads:
            if not (ev["start"] <= t <= ev["end"]):
                continue
            p = (t - ev["start"]) / max(1e-3, ev["end"] - ev["start"])
            pop = min(1.0, p / 0.10) * min(1.0, (1 - p) / 0.15)
            if pop <= 0.02:
                continue
            st = stickers[ev["st"]]
            sz = max(24, int(H * ev["scale"] * pop))
            him = st.resize((sz, sz), Image.LANCZOS)
            if ev["flip"]:
                him = ImageOps.mirror(him)
            ang = ev["rot"] + ev["spin"] * (t - ev["start"])
            him = him.rotate(ang, expand=True, resample=Image.BICUBIC)
            ox = ev["x"] + math.sin(t * ev["hz"] * 2 * math.pi + ev["phase"]) * ev["bounce"]
            oy = ev["y"] + math.cos(t * ev["hz"] * 2 * math.pi + ev["phase"]) * ev["bounce"]
            img.paste(him, (int(ox - him.width / 2), int(oy - him.height / 2)), him)
        dr = ImageDraw.Draw(img)

        # ---------------- text badges ----------------
        for bv in badges:
            if not (bv["start"] <= t <= bv["end"]):
                continue
            p = (t - bv["start"]) / max(1e-3, bv["end"] - bv["start"])
            sc = min(1.0, p / 0.12) * min(1.0, (1 - p) / 0.12)
            if sc <= 0.05:
                continue
            sz = max(12, int(bv["size"] * sc))
            f = F(sz, True)
            txt = bv["text"]
            tw = f.getlength(txt) if hasattr(f, "getlength") else len(txt) * sz * 0.8
            pad = int(sz * 0.35)
            bw, bh = int(tw + pad * 2), int(sz * 1.35 + pad)
            badge = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
            bd = ImageDraw.Draw(badge)
            bd.rounded_rectangle([2, 2, bw - 3, bh - 3], radius=int(sz * 0.28), fill=bv["bg"] + (235,),
                                 outline=(15, 15, 15, 255), width=max(2, sz // 16))
            bd.text((bw // 2, bh // 2 - sz * 0.04), txt, font=f, fill=bv["fg"], anchor="mm")
            badge = badge.rotate(bv["rot"] + math.sin(t * 5 + bv["x"]) * 4, expand=True, resample=Image.BICUBIC)
            img.paste(badge, (int(bv["x"] - badge.width / 2), int(bv["y"] - badge.height / 2)), badge)
        dr = ImageDraw.Draw(img)

        # ---------------- TV-style overlays ----------------
        # top-right banner: white pill + red pill (动物篇 / 自然大观走廊)
        banner_title = TV_TITLES[(int((t + 0.3) / (4 * beat))) % len(TV_TITLES)]
        f_b = F(int(H * 0.046), True)
        w1 = f_b.getlength("动物篇")
        w2 = f_b.getlength(banner_title)
        bx1 = int(W - 30 - (w1 + w2 + 58))
        by1 = 22
        dr.rounded_rectangle([bx1, by1, bx1 + int(w1 + 30), by1 + 44], radius=10, fill=(250, 250, 250),
                             outline=(150, 20, 20), width=2)
        dr.text((bx1 + 15, by1 + 22), "动物篇", font=f_b, fill=(20, 20, 20), anchor="lm")
        rx0 = bx1 + int(w1 + 34)
        dr.rounded_rectangle([rx0, by1, int(W - 26), by1 + 44], radius=10, fill=(205, 30, 35))
        dr.text((rx0 + 14, by1 + 22), banner_title, font=f_b, fill=(255, 255, 255), anchor="lm")
        # top-left CCTV box
        dr.rounded_rectangle([26, 22, 196, 64], radius=6, fill=(120, 20, 20))
        dr.text((111, 43), "CCTV 综合", font=F(int(H * 0.038), True), fill=(255, 245, 230), anchor="mm")
        # right vertical caption
        vtext = VERTICALS[(int((t + 1.0) / (2 * beat))) % len(VERTICALS)]
        fv = F(int(H * 0.052), True)
        vy = int(H * 0.18)
        for k, ch in enumerate(vtext):
            cy = vy + k * int(H * 0.068)
            col = (210, 30, 30) if k == 0 else (255, 255, 255)
            dr.rectangle([W - 84, cy - 22, W - 34, cy + 22], fill=(25, 25, 28) if k else (205, 30, 35))
            dr.text((W - 59, cy), ch, font=fv, fill=col, anchor="mm", stroke_width=1, stroke_fill=(10, 10, 10))
        # bottom-right + watermark
        outlined(dr, (W - 34, H - 30), "动物世界", int(H * 0.044), fill=(245, 245, 245),
                 stroke_fill=(15, 15, 20), anchor="rm")
        dr.text((28, H - 30), "otto-yinmad demo · 参考海绵宝宝小风儿", font=F(int(H * 0.028), False),
                fill=(235, 235, 235), anchor="lm", stroke_width=2, stroke_fill=(0, 0, 0))
        # title tag top-center small
        dr.text((W // 2, 32), title, font=F(int(H * 0.040), True), anchor="mm", fill=(255, 235, 80),
                stroke_width=3, stroke_fill=(30, 0, 20))

        # ---------------- lyric line ----------------
        cur = None
        for ln in lines:
            if ln["start"] - 0.06 <= t <= ln["end"] + 0.25:
                cur = ln
                break
        if cur:
            text = cur["text"]
            active_k = -1
            for n in cur["notes"]:
                if n["start"] <= t <= n["end"] + 0.04:
                    active_k = int(n.get("k", 0))
                    break
            fsize = int(H * 0.105)
            fl = F(fsize, True)
            widths = [fl.getlength(ch) for ch in text]
            total = sum(widths)
            if total > W * 0.88:
                fsize = max(18, int(fsize * W * 0.88 / total))
                fl = F(fsize, True)
                widths = [fl.getlength(ch) for ch in text]
                total = sum(widths)
            # glitch jitter occasionally
            jx = int(rng.uniform(-10, 10)) if (fi in glitch_frames and fi % 2 == 0) else 0
            x = (W - total) / 2 + jx
            yl = int(H * 0.635 if not in_bar2 else H * 0.70)
            ti = 0
            for ch in text:
                is_tok = bool(CJK.match(ch) or ch.isalnum())
                col = (255, 255, 255)
                if active_k >= 0 and is_tok:
                    if ti == active_k:
                        col = (255, 232, 40)
                    elif ti < active_k:
                        col = (180, 170, 220)
                    ti += 1
                dr.text((x, yl), ch, font=fl, fill=col, anchor="lm",
                        stroke_width=max(2, fsize // 9), stroke_fill=(10, 6, 18))
                x += fl.getlength(ch)
            # footer hint / line count
        # ---------------- equalizer + progress ----------------
        bf = int(t * FPS) % len(bars)
        row = np.clip(bars[bf], 0, 1.4)
        bw = W / 32.0
        for k in range(32):
            bh = int(min(1.0, row[k]) * H * 0.10)
            if bh <= 0:
                continue
            col = (255 - int(120 * min(1, row[k])), 60 + int(60 * (k % 2)), 120 + int(100 * min(1, row[k])))
            dr.rectangle([k * bw + 1, H - bh, (k + 1) * bw - 1, H], fill=col)
        dr.rectangle([0, H - 5, int(W * min(1.0, t / max(dur, 1e-6))), H], fill=(255, 220, 50))

        # scanlines
        img = Image.alpha_composite(img.convert("RGBA"), scan).convert("RGB")
        # glitch horizontal slices
        if fi in glitch_frames:
            arr = np.array(img)
            for _ in range(5):
                y0 = rng.randrange(0, H - 20)
                hh = rng.randrange(6, 30)
                sh = rng.randrange(-60, 61)
                arr[y0:y0 + hh] = np.roll(arr[y0:y0 + hh], sh, axis=1)
            img = Image.fromarray(arr)
        if fi in invert_frames and fi % 30 < 2:
            img = ImageOps.invert(img)
        proc.stdin.write(img.tobytes())
        if fi % 60 == 0:
            print(f"  meme video frame {fi}/{frame_n}", flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError("ffmpeg failed with code %s" % rc)
    print("meme video ->", a.out, f"{W}x{H} {FPS}fps {dur:.2f}s")
    return 0
