#!/usr/bin/env python3
"""otto-yinmad toolkit: build a 电棍/otto 音MAD from a phrase corpus + melody plan.

Subcommands
  prep-corpus  split ASR-indexed 语录 lines into syllable clips with source F0
  analyze      BPM / key / melody notes of a song (or vocal/instrumental stem)
  bgm          synthesize an original chiptune-style backing loop (demo / 原曲不使用)
  tune         rubberband (formant=preserved) each syllable clip onto the melody
  mix          mix lead vocal + backing + 鬼叫 ad-libs, loudness/clip master
  video        render a 720p lyric / waveform MV synced to the words
  qa           measure the result against the measured otto-音MAD reference ranges

Everything is CPU-only; ffmpeg must include librubberband (the `rubberband` audio filter).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
import numpy as np

SR = 44100
CJK = re.compile(r"[\u4e00-\u9fff]")
TOKEN = re.compile(r"[\u4e00-\u9fff]|[A-Za-z0-9]+")


# ---------------------------------------------------------------- basic audio I/O
def run(cmd: list[str], **kw):
    r = subprocess.run(cmd, capture_output=True, **kw)
    if r.returncode != 0:
        raise RuntimeError(" ".join(map(str, cmd))[:300] + "\n" + (r.stderr or b"").decode("utf-8", "ignore")[-600:])
    return r


def load_audio(path, sr=SR, mono=True):
    """Decode any media file through ffmpeg to float32 [-1,1]."""
    ch = 1 if mono else 2
    r = run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", str(ch), "-ar", str(sr), "-f", "f32le", "-"])
    y = np.frombuffer(r.stdout, np.float32).astype(np.float32)
    if not mono:
        y = y.reshape(-1, 2).T
    return y


def save_wav(path, y, sr=SR):
    import soundfile as sf
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    if y.ndim == 2 and y.shape[0] == 2 and y.shape[1] != 2:
        y = y.T
    sf.write(str(path), np.clip(y, -1.0, 1.0), sr, subtype="PCM_16")


def rms_db(x):
    return float(20 * np.log10(np.sqrt(np.mean(np.asarray(x, np.float64) ** 2)) + 1e-9))


def ebur128(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-hide_banner", "-i", str(path), "-filter_complex",
                        "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    tail = r.stderr[r.stderr.rfind("Summary:"):] if "Summary:" in r.stderr else r.stderr[-2000:]

    def grab(pat):
        m = re.search(pat, tail)
        return float(m.group(1)) if m else None
    return {"lufs": grab(r"I:\s+(-?[\d.]+) LUFS"), "lra": grab(r"LRA:\s+(-?[\d.]+) LU"),
            "true_peak": grab(r"Peak:\s+(-?[\d.]+) dBFS")}


def resample_array(y, sr_from, sr_to):
    if sr_from == sr_to:
        return y
    import librosa
    return librosa.resample(y.astype(np.float32), orig_sr=sr_from, target_sr=sr_to)


def pyin_f0(y, sr=22050, fmin=70, fmax=1100):
    """mono float32 @ sr -> (f0 array, times, midi median)."""
    import librosa
    y22 = resample_array(y, sr, 22050)
    f0, _, _ = librosa.pyin(y22, fmin=fmin, fmax=fmax, sr=22050, frame_length=2048, hop_length=256)
    good = f0[~np.isnan(f0)]
    if len(good) == 0:
        return None, None
    midi = float(np.median(69 + 12 * np.log2(good / 440.0)))
    return f0, midi


# ---------------------------------------------------------------- vocal melody alignment
def cmd_align_lyrics(a):
    """Extract per-syllable melody (absolute time, duration, MIDI, cents) from a clean vocal stem.
    Lyrics: one line per phrase (--lyrics-file) or a JSON list of strings / {text,start,end}.
    Phrases are detected by RMS activity + gap merging; if --lines-json carries start/end, those windows win.
    """
    import soundfile as sf
    if hasattr(a, "lyrics_file") and a.lyrics_file:
        texts = [ln.strip() for ln in open(a.lyrics_file, encoding="utf-8") if ln.strip()]
        lines = [{"text": t} for t in texts]
    elif hasattr(a, "lines_json") and a.lines_json:
        raw = json.load(open(a.lines_json, encoding="utf-8"))
        lines = [x if isinstance(x, dict) else {"text": str(x)} for x in raw]
    else:
        raise SystemExit("need --lyrics-file or --lines-json")
    y = load_audio(a.vocals, SR, True)
    dur = len(y) / SR
    # detect phrases if no explicit windows
    hop = int(0.02 * SR); win = int(0.04 * SR)
    nf = max(1, (len(y) - win) // hop)
    rms = np.array([np.sqrt(np.mean(y[i * hop:i * hop + win].astype(np.float64) ** 2) + 1e-12) for i in range(nf)])
    thr = max(float(np.percentile(rms, 50)) * 0.45, 1e-4)
    act = rms > thr
    segs = []; i = 0
    while i < nf:
        if act[i]:
            j = i
            while j < nf and act[j]:
                j += 1
            segs.append([i * 0.02, j * 0.02]); i = j
        else:
            i += 1
    merged = []
    for x0, x1 in segs:
        if merged and x0 - merged[-1][1] < float(a.gap):
            merged[-1][1] = x1
        else:
            merged.append([x0, x1])
    phrases = [[x0, x1] for x0, x1 in merged if x1 - x0 >= float(a.min_phrase)]
    use_explicit = all(("start" in x and "end" in x) for x in lines)
    if use_explicit:
        phrases = [[float(x["start"]), float(x["end"])] for x in lines]
    elif len(phrases) != len(lines):
        print(f"WARN detected {len(phrases)} phrases but got {len(lines)} lyric lines; pairing first {min(len(phrases), len(lines))}", file=sys.stderr)
        if len(phrases) > len(lines):
            # merge adjacent detected phrases to fit lyric line count
            while len(phrases) > len(lines) and len(phrases) > 1:
                k = int(np.argmin([phrases[t + 1][0] - phrases[t][1] for t in range(len(phrases) - 1)]))
                phrases[k] = [phrases[k][0], phrases[k + 1][1]]
                phrases.pop(k + 1)
        else:
            lines = lines[:len(phrases)]
    out = {"vocal": a.vocals, "duration": round(dur, 2), "phrases": []}
    all_notes = []
    for li, (line, (pa, pb)) in enumerate(zip(lines, phrases)):
        a0 = int(max(0, pa) * SR); b0 = int(min(dur, pb) * SR)
        seg = y[a0:b0]
        if len(seg) < int(0.08 * SR):
            continue
        _, src_midi = pyin_f0(seg, SR, fmin=65, fmax=500)
        if src_midi is None:
            _, src_midi = pyin_f0(seg, SR, fmin=65, fmax=700)
        if src_midi is None:
            src_midi = 51.8
        split = split_syllables(seg, SR, line["text"])
        toks = tokens_of(line["text"])
        if len(split) != len(toks):
            print("WARN token/split mismatch", line["text"], len(toks), len(split), file=sys.stderr)
        notes = []
        for k, (s0, e0, ch) in enumerate(split):
            clip = seg[int(s0 * SR):int(e0 * SR)]
            if len(clip) < 600:
                continue
            # per-syllable median f0 using librosa on the clipped segment
            import librosa as _lr
            y22 = _lr.resample(clip, orig_sr=SR, target_sr=22050)
            f0a, _, _ = _lr.pyin(y22, fmin=65, fmax=900, sr=22050, frame_length=2048, hop_length=256)
            g = f0a[~np.isnan(f0a)]
            if len(g) >= 2:
                med = float(np.median(g))
                midi = float(69 + 12 * np.log2(med / 440.0))
            else:
                midi = float(src_midi)
                med = float(440 * 2 ** ((src_midi - 69) / 12))
            nt = {"k": k, "char": ch, "t": round(pa + s0, 3), "dur": round(e0 - s0, 3),
                  "f0": round(med, 1), "midi": round(midi, 2), "src_midi": round(float(src_midi), 2)}
            notes.append(nt); all_notes.append(nt)
        out["phrases"].append({"i": li, "text": line["text"], "a": round(pa, 3), "b": round(pb, 3), "notes": notes})
    if all_notes:
        ms = [n["midi"] for n in all_notes]
        out["summary"] = {"n_notes": len(ms), "midi_median": round(float(np.median(ms)), 2),
                          "midi_p10": round(float(np.percentile(ms, 10)), 2),
                          "midi_p90": round(float(np.percentile(ms, 90)), 2),
                          "note_rate_per_s": round(len(ms) / max(dur, 1e-6), 2)}
    if a.out:
        json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"duration": out["duration"], "phrases": len(out["phrases"]),
                      "summary": out.get("summary", {})}, ensure_ascii=False))
    return out


# ---------------------------------------------------------------- corpus prep
def tokens_of(text: str) -> list[str]:
    return TOKEN.findall(text)


def split_syllables(y, sr, text):
    """Return list of (start_s, end_s, token). Energy-valley split, one token per syllable."""
    toks = tokens_of(text)
    if not toks:
        return []
    n = len(y)
    if len(toks) == 1:
        return [(0.0, n / sr, toks[0])]
    hop = int(0.01 * sr)
    nf = max(1, (n - int(0.025 * sr)) // hop)
    win = np.hanning(int(0.025 * sr)).astype(np.float32)
    rms = np.array([np.sqrt(np.mean(y[i * hop:i * hop + len(win)] ** 2) + 1e-12) for i in range(nf)])
    log_e = np.log(rms + 1e-5)
    # smooth a little
    log_e = np.convolve(log_e, np.ones(3) / 3, mode="same")
    K = len(toks)
    bounds = [0]
    for k in range(1, K):
        target = int(k * nf / K)
        winf = max(1, int(0.28 * nf / K))
        lo, hi = max(bounds[-1] + 2, target - winf), min(nf - 1, target + winf)
        if hi <= lo:
            b = min(nf - 1, max(bounds[-1] + 1, target))
        else:
            b = lo + int(np.argmin(log_e[lo:hi]))
        bounds.append(b)
    bounds.append(nf)
    out = []
    for k, tok in enumerate(toks):
        a = bounds[k] * hop
        b = min(n, bounds[k + 1] * hop) if k < K - 1 else n
        if b - a < int(0.03 * sr) and k < K - 1:
            b = min(n, a + int(0.04 * sr))
        out.append((a / sr, b / sr, tok))
    return out


def cmd_prep_corpus(a):
    """Split selected ASR-indexed lines into syllable clips.

    index.json format: [{"part":1,"bvid":"BV...","title":"...","dur":...,"lines":[{"start":..,"end":..,"text":".."}]}]
    audio-dir: files named <bvid>.m4a / .wav / .mp3 (or <bvid>_pN.* if the bvid already ends with _pN)
    select: comma list "1:0,1:1,4:1" = part:line_index (line index is 0-based inside that part) or
            "all:<part>" to take every line of a part.  Omit --select to take all lines.
    """
    index = json.load(open(a.index, encoding="utf-8"))
    by_part = {int(x["part"]): x for x in index}
    sel = []
    if not a.select:
        for p, x in by_part.items():
            for li in range(len(x.get("lines", []))):
                sel.append((p, li))
    else:
        for item in a.select.split(","):
            item = item.strip()
            if not item:
                continue
            if item.startswith("all:"):
                p = int(item.split(":")[1])
                for li in range(len(by_part[p].get("lines", []))):
                    sel.append((p, li))
            else:
                p, li = item.split(":")
                sel.append((int(p), int(li)))
    outroot = Path(a.out)
    (outroot / "clips").mkdir(parents=True, exist_ok=True)
    rows = []
    audio_cache = {}
    for part, li in sel:
        rec = by_part.get(part)
        if not rec:
            print("missing part", part, file=sys.stderr)
            continue
        line = rec["lines"][li]
        bvid = rec.get("bvid") or f"BV1DV411q72V_p{part}"
        src = None
        for ext in (".m4a", ".wav", ".mp3", ".flac", ".ogg"):
            p = Path(a.audio_dir) / f"{bvid}{ext}"
            if p.exists():
                src = p
                break
        if src is None:
            p2 = Path(a.audio_dir) / f"{rec.get('bvid', '')}{a.audio_suffix}"
            if p2.exists():
                src = p2
        if src is None:
            print("no audio for", bvid, file=sys.stderr)
            continue
        if bvid not in audio_cache:
            audio_cache[bvid] = load_audio(src, sr=SR, mono=True)
        y = audio_cache[bvid]
        s, e = max(0.0, float(line["start"]) - 0.04), min(len(y) / SR, float(line["end"]) + 0.04)
        seg = y[int(s * SR):int(e * SR)]
        if len(seg) < int(0.08 * SR):
            continue
        # trim leading/trailing silence so one token never eats a pause
        hop_t = int(0.01 * SR)
        nf_t = max(1, len(seg) // hop_t)
        env_t = np.sqrt(np.mean(seg[:nf_t * hop_t].reshape(nf_t, hop_t) ** 2, axis=1) + 1e-12)
        if env_t.max() > 1e-5:
            act = np.where(env_t > env_t.max() * 10 ** (-38 / 20))[0]
            if len(act):
                a_t = max(0, int(act[0]) * hop_t - int(0.012 * SR))
                b_t = min(len(seg), (int(act[-1]) + 1) * hop_t + int(0.02 * SR))
                seg = seg[a_t:b_t]
        # phrase-level source pitch (more stable than per-syllable); fmax 500 avoids octave-up screams
        _, src_midi = pyin_f0(seg, SR, fmin=65, fmax=500)
        if src_midi is None:
            _, src_midi = pyin_f0(seg, SR, fmin=65, fmax=700)
        if src_midi is None:
            src_midi = 51.8
        split = split_syllables(seg, SR, line["text"])
        toks = tokens_of(line["text"])
        for k, (a0, b0, tok) in enumerate(split):
            c = seg[int(a0 * SR):int(b0 * SR)].copy()
            if len(c) < 600:
                continue
            fade = max(12, int(0.003 * SR))
            c[:fade] *= np.linspace(0, 1, fade)
            c[-fade:] *= np.linspace(1, 0, fade)
            # RMS-match to 0.10, then cap peak at 0.95: quiet vowels/consonants stay audible after tuning
            crms = float(np.sqrt(np.mean(c.astype(np.float64) ** 2)) + 1e-9)
            if crms > 1e-4:
                c = c * (0.10 / crms)
            pk = float(np.max(np.abs(c))) + 1e-6
            if pk > 0.95:
                c = c * (0.95 / pk)
            cid = f"p{part}_l{li}_s{k}"
            cp = outroot / "clips" / f"{cid}.wav"
            save_wav(cp, c, SR)
            rows.append({"id": cid, "part": part, "line_idx": li, "bvid": bvid,
                         "line_text": line["text"], "char": tok, "k": k, "n": len(toks),
                         "path": str(cp), "dur": round(len(c) / SR, 3),
                         "rms": round(float(np.sqrt(np.mean(c.astype(np.float64) ** 2))), 4),
                         "src_midi": round(float(src_midi), 2),
                         "src_f0_hz": round(float(440 * 2 ** ((src_midi - 69) / 12)), 1)})
    json.dump({"rows": rows}, open(outroot / "syllables.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"wrote {len(rows)} syllable clips -> {outroot/'syllables.json'}")


# ---------------------------------------------------------------- analysis
KS_MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
KS_MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 4.33, 2.71])
NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def analyze_audio(path, melody=True):
    import librosa
    y = resample_array(load_audio(path, SR, True), SR, 22050)
    dur = len(y) / 22050
    oenv = librosa.onset.onset_strength(y=y, sr=22050, hop_length=512)
    tempo, beats = librosa.beat.beat_track(onset_envelope=oenv, sr=22050, hop_length=512, units="time")
    bpm = float(np.atleast_1d(tempo)[0])
    chroma = librosa.feature.chroma_cqt(y=y, sr=22050, hop_length=2048, bins_per_octave=36).mean(axis=1)
    chroma = chroma / (chroma.sum() + 1e-9)
    best = []
    for root in range(12):
        for mode, prof in (("major", KS_MAJOR), ("minor", KS_MINOR)):
            r = float(np.corrcoef(chroma, np.roll(prof, root))[0, 1])
            best.append((r, f"{NOTES[root]} {mode}"))
    best.sort(reverse=True)
    out = {"duration": round(dur, 2), "bpm": round(bpm, 1), "key": best[0][1],
           "key_margin": round(best[0][0] - best[1][0], 3), "beats": [round(float(b), 3) for b in beats]}
    if melody:
        f0, _, _ = librosa.pyin(y, fmin=110, fmax=1000, sr=22050, frame_length=2048, hop_length=256)
        t = librosa.times_like(f0, sr=22050, hop_length=256)
        notes = []
        i = 0
        while i < len(f0):
            if np.isnan(f0[i]):
                i += 1
                continue
            m = int(round(69 + 12 * np.log2(f0[i] / 440.0)))
            j = i + 1
            while j < len(f0) and not np.isnan(f0[j]) and int(round(69 + 12 * np.log2(f0[j] / 440.0))) == m:
                j += 1
            d = (t[j - 1] - t[i]) if j - 1 < len(t) else 0.0
            if d >= 0.06:
                notes.append({"t": round(float(t[i]), 3), "dur": round(float(d), 3), "midi": m})
            i = j
        out["notes"] = notes
    return out


def cmd_analyze(a):
    res = analyze_audio(a.audio, melody=not a.no_melody)
    if a.out:
        json.dump(res, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "beats"}, ensure_ascii=False)[:1200])


# ---------------------------------------------------------------- BGM synth
def m2f(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


CHORDS = {
    "Am": (45, [57, 60, 64]), "F": (41, [53, 57, 60]), "C": (48, [60, 64, 67]),
    "G": (43, [55, 59, 62]), "Em": (40, [52, 55, 59]), "Dm": (38, [50, 53, 57]),
    "A": (45, [57, 61, 64]), "E": (40, [52, 56, 59]), "Bb": (46, [58, 62, 65]),
    "Bdim": (47, [59, 62, 65]), "F#m": (42, [54, 57, 61]), "Ab": (44, [56, 60, 63]),
}

# every major/minor triad (needed when per-line register-adaptive tuning moves through keys;
# use `bgm --fit-plan plan.json` to pick one triad per bar that fits the melody notes)
_NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
for _pc, _nm in enumerate(_NOTE_NAMES):
    _bass = 36 + _pc + (12 if _pc < 5 else 0)
    for _suf, _third in (("", 4), ("m", 3)):
        CHORDS.setdefault(_nm + _suf, (_bass, [_bass + 12, _bass + 12 + _third, _bass + 19]))
for _flat, _sharp in {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#"}.items():
    CHORDS.setdefault(_flat, CHORDS[_sharp])
    CHORDS.setdefault(_flat + "m", CHORDS[_sharp + "m"])


def synth_bgm(bpm=128.0, bars=8, progression="Am,F,C,G", sr=SR, intro_beats=2.0, tail_s=1.2, break_bars=""):
    """Original chiptune-ish backing: kick/snare/hats + square bass + saw pad + 16th arp."""
    beat = 60.0 / bpm
    bar = 4 * beat
    total = intro_beats * beat + bars * bar + tail_s
    n = int(total * sr)
    L = np.zeros(n, np.float32)
    R = np.zeros(n, np.float32)

    def add(sig, t, gain=1.0, pan=0.0):
        i = int(t * sr)
        if i >= n:
            return
        sig = sig[:n - i] * gain
        if pan == 0.0:
            L[i:i + len(sig)] += sig
            R[i:i + len(sig)] += sig
        else:
            gl = math.cos((pan + 1) * math.pi / 4)
            gr = math.sin((pan + 1) * math.pi / 4)
            L[i:i + len(sig)] += sig * gl
            R[i:i + len(sig)] += sig * gr

    def tarr(d):
        return np.arange(int(d * sr), dtype=np.float32) / sr

    # drum one-shots
    t = tarr(0.22)
    fk = 50 + 120 * np.exp(-t * 28)
    kick = np.sin(2 * np.pi * np.cumsum(fk) / sr) * np.exp(-t * 16) * (1 - np.exp(-t * 400))
    rng = np.random.default_rng(7)
    t = tarr(0.14)
    sn = rng.standard_normal(len(t)).astype(np.float32)
    sn = np.diff(sn, prepend=0) * np.exp(-t * 26) * 0.65
    t = tarr(0.05)
    hat = np.diff(rng.standard_normal(len(t)).astype(np.float32), prepend=0) * np.exp(-t * 80)
    t = tarr(0.12)
    clap = np.zeros(len(t), np.float32)
    for dt in (0.0, 0.012, 0.025):
        k = int(dt * sr)
        clap[k:] += rng.standard_normal(len(t) - k).astype(np.float32) * np.exp(-(t[:len(t) - k]) * 55)
    clap *= 0.5

    prog = [p.strip() for p in progression.split(",") if p.strip()]
    breaks = {int(x) for x in str(break_bars or "").replace(" ", "").split(",") if x.strip().lstrip("-").isdigit()}
    for bi in range(bars):
        ch = prog[bi % len(prog)]
        root, triad = CHORDS.get(ch, CHORDS["Am"])
        t0 = intro_beats * beat + bi * bar
        soft = bi in breaks
        # drums
        for q in range(0 if soft else 4):
            bt = t0 + q * beat
            if q in (0, 2):
                add(kick, bt, 0.95)
            if q in (1, 3):
                add(sn, bt, 0.50, 0.05)
                add(clap, bt, 0.35, -0.05)
        for e in range(0 if soft else 8):
            add(hat, t0 + e * beat / 2, 0.22 if e % 2 else 0.12, 0.25 if e % 2 else -0.25)
            if e % 2 == 1:
                add(hat, t0 + e * beat / 2 - beat / 4, 0.06, 0.1)
        # bass: 8th-note pulse with octave jump
        for e in range(0 if soft else 8):
            m = root + (12 if e in (3, 7) else 0)
            d = beat * 0.48
            tt = tarr(d)
            sq = np.sign(np.sin(2 * np.pi * m2f(m) * tt)) * 0.6 + np.sin(2 * np.pi * m2f(m) * tt) * 0.4
            env = np.exp(-tt * 7) * (1 - np.exp(-tt * 250))
            add((sq * env).astype(np.float32), t0 + e * beat / 2, 0.26)
        # pad chord (saw, two detuned voices)
        tt = tarr(bar * 0.96)
        env = np.minimum(1, tt / 0.06) * np.minimum(1, (bar * 0.96 - tt) / 0.15)
        for m in triad:
            for det, pan in ((-0.006, -0.5), (0.006, 0.5)):
                f = m2f(m) * (1 + det)
                saw = (2 * ((np.arange(len(tt)) * f / sr) % 1.0) - 1)
                sig = (0.55 * saw * env + 0.25 * np.sin(2 * np.pi * f * tt) * env).astype(np.float32)
                add(sig, t0, 0.085 if soft else 0.065, pan)
        # 16th arp
        arp = triad + [triad[0] + 12, triad[1] + 12]
        for s in range(0 if soft else 16):
            m = arp[(s * 2) % len(arp)] + 12
            d = beat * 0.22
            tt = tarr(d)
            sq = np.sign(np.sin(2 * np.pi * m2f(m) * tt))
            env = np.exp(-tt * 22) * (1 - np.exp(-tt * 500))
            add((sq * env).astype(np.float32), t0 + s * beat / 4, 0.052, 0.35 * math.sin(s * 1.7))

    # gentle master for the backing
    peak = max(float(np.max(np.abs(L))), float(np.max(np.abs(R))), 1e-6)
    L *= 0.72 / peak
    R *= 0.72 / peak
    return np.stack([L, R], axis=1)


def fit_progression_to_plan(plan_path):
    """Pick, for each bar of a plan, the major/minor triad covering the most note-time (chord names for bgm)."""
    pl = json.load(open(plan_path, encoding="utf-8"))
    notes = pl.get("notes", [])
    if not notes:
        return "", 0
    bars = max(int(float(n["t"]) // 4) for n in notes) + 1
    triads = {}
    for nm, (bass, triad) in CHORDS.items():
        if nm.endswith("dim"):
            continue
        triads[nm] = {m % 12 for m in triad}
    out = []
    for b in range(bars):
        ns = [n for n in notes if int(float(n["t"]) // 4) == b]
        if not ns:
            out.append("Am")
            continue
        tot = sum(max(0.01, float(n.get("dur", 0.5))) for n in ns)
        best = max(CHORDS.keys(), key=lambda k: sum(
            max(0.01, float(n.get("dur", 0.5))) for n in ns if int(n["midi"]) % 12 in
            {m % 12 for m in CHORDS[k][1]}) if not k.endswith("dim") else -1)
        out.append(best)
    return ",".join(out), bars


def cmd_bgm(a):
    fit = getattr(a, "fit_plan", "")
    prog, bars = a.progression, a.bars
    if fit:
        prog2, bars2 = fit_progression_to_plan(fit)
        if prog2:
            prog, bars = prog2, bars2
            print("fit-plan progression:", prog)
    y = synth_bgm(a.bpm, bars, prog, SR, a.intro_beats, a.tail, getattr(a, "break_bars", ""))
    save_wav(a.out, y, SR)
    print("wrote", a.out, "dur", round(len(y) / SR, 2), "s")


# ---------------------------------------------------------------- tuning
def rubberband_clip(src, dst, pitch_ratio=1.0, tempo_ratio=1.0, formant="preserved", two_pass=None):
    """Pitch/tempo change. Large shifts are split into two half-steps: one big rubberband pass smears
    short 0.1-0.3 s syllables into mush (ASR word error rate doubles); two half passes stay intelligible."""
    import math as _m
    semis = abs(12.0 * _m.log2(max(pitch_ratio, 1e-6)))
    if two_pass is None:
        two_pass = semis > 4.0 or tempo_ratio > 1.4 or tempo_ratio < 0.7
    if two_pass:
        mid = str(dst) + ".half.wav"
        hp, ht = _m.sqrt(max(pitch_ratio, 1e-9)), _m.sqrt(max(tempo_ratio, 1e-9))
        af = f"rubberband=pitch={hp:.6f}:tempo={ht:.6f}:formant={formant}"
        run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", af, "-ar", str(SR), "-ac", "1",
             "-c:a", "pcm_s16le", mid])
        af2 = f"rubberband=pitch={hp:.6f}:tempo={ht:.6f}:formant={formant}"
        run(["ffmpeg", "-v", "error", "-y", "-i", mid, "-af", af2, "-ar", str(SR), "-ac", "1",
             "-c:a", "pcm_s16le", str(dst)])
        try:
            os.remove(mid)
        except OSError:
            pass
    else:
        af = f"rubberband=pitch={pitch_ratio:.6f}:tempo={tempo_ratio:.6f}:formant={formant}"
        run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", af, "-ar", str(SR), "-ac", "1",
             "-c:a", "pcm_s16le", str(dst)])


def resample_clip(src, dst, pitch_ratio=1.0, tempo_ratio=1.0):
    """Classic 人力VOCALOID repitch: resample (pitch+formants move together) then atempo to fit.
    Often clearer than phase-vocoder rubberband on short syllables at large upward shifts (and gives
    the classic 'tuned / chipmunk-ish' 音MAD timbre)."""
    af = f"asetrate={SR}*{pitch_ratio:.6f},aresample={SR}"
    need = tempo_ratio / max(pitch_ratio, 1e-9)  # atempo factors to reach duration = src/tempo_ratio
    parts = []
    while need < 0.5:
        parts.append(0.5); need /= 0.5
    while need > 2.0:
        parts.append(2.0); need /= 2.0
    parts.append(need)
    for q in parts:
        af += f",atempo={q:.6f}"
    run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", af, "-ar", str(SR), "-ac", "1",
         "-c:a", "pcm_s16le", str(dst)])


def load_plan_clips(plan, corpus_index_path):
    index = json.load(open(corpus_index_path, encoding="utf-8"))["rows"]
    by_id = {r["id"]: r for r in index}
    by_char = {}
    for r in index:
        by_char.setdefault(r["char"], []).append(r)
    return by_id, by_char


def _pitch_curve_warp(y, curve_semitone):
    """Read y with a time-varying rate 2^(curve/12); keeps length, shifts pitch (and formants) slightly.
    Used for 跑调 scoops/falls and 拉长音 vibrato after the formant-preserved rubberband pass."""
    n = len(y)
    if n < 32:
        return y
    rate = 2.0 ** (np.asarray(curve_semitone, dtype=np.float64) / 12.0)
    phase = np.cumsum(rate)
    phase = (phase - phase[0]) / (phase[-1] + 1e-9) * (n - 1)
    return np.interp(phase, np.arange(n), y).astype(np.float32)


def cmd_tune(a):
    from concurrent.futures import ThreadPoolExecutor
    import soundfile as sf
    plan = json.load(open(a.plan, encoding="utf-8"))
    by_id, _ = load_plan_clips(plan, a.corpus)
    bpm = float(plan.get("bpm", 128))
    beat = 60.0 / bpm
    offset = float(plan.get("intro_beats", 2.0)) * beat
    outdir = Path(a.out)
    outdir.mkdir(parents=True, exist_ok=True)
    end_t = max(offset + (float(n["t"]) + float(n["dur"])) * beat for n in plan["notes"])
    total = end_t + float(plan.get("tail_s", 1.5))
    tmpd = outdir / "tmp"
    tmpd.mkdir(exist_ok=True)
    porta_ms = float(getattr(a, "porta_ms", 45.0))
    legato = bool(getattr(a, "legato", False))
    xf_default = max(0.0, float(getattr(a, "crossfade_ms", 10.0)) / 1000.0)
    legato_gap = float(getattr(a, "legato_gap_ms", 180.0)) / 1000.0
    auto_vib = float(getattr(a, "auto_vibrato", 0.0))
    jobs = []
    for idx, n in enumerate(plan["notes"]):
        clip_id = n.get("clip")
        rec = by_id.get(clip_id)
        if rec is None:
            cands = [r for r in by_id.values() if r["char"] == n.get("char") and
                     (not n.get("line_contains") or n["line_contains"] in r["line_text"])]
            if not cands:
                print("WARN no clip for", n.get("char"), clip_id, file=sys.stderr)
                continue
            rec = cands[0]
        target_midi = float(n["midi"])
        cents = float(n.get("cents", 0.0))
        src_midi = float(n.get("src_midi", rec.get("src_midi", 51.8)))
        pr = min(max(2 ** ((target_midi + cents / 100.0 - src_midi) / 12.0), 0.25), 6.0)
        info = sf.info(rec["path"])
        src_path = rec["path"]
        src_dur = info.frames / info.samplerate
        if n.get("src_trim") and float(n["src_trim"]) < 0.999:
            ty = load_audio(src_path, SR, True)
            ty = ty[:max(600, int(len(ty) * float(n["src_trim"])))]
            src_path = str(tmpd / f"src{idx:03d}.wav")
            save_wav(src_path, ty, SR)
            src_dur = len(ty) / SR
        target_dur = max(0.04, float(n["dur"]) * beat * float(n.get("gate", 0.98)))
        tr = max(float(getattr(a, "min_tempo", 0.25)), min(float(a.max_tempo), src_dur / target_dur))
        jobs.append({"idx": idx, "n": n, "rec": rec, "pr": pr, "tr": tr, "src": src_path,
                     "tmp": tmpd / f"n{idx:03d}.wav", "target_dur": target_dur,
                     "target_midi": target_midi, "src_midi": src_midi,
                     "start_s": offset + float(n["t"]) * beat, "shift": 0.0,
                     "xf_in": 0.0, "xf_out": 0.0, "auto_scoop": 0.0})
    jobs.sort(key=lambda j: (j["start_s"], j["idx"]))

    # ---- legato: portamento scoops from previous note + equal-power crossfades between close syllables
    if legato:
        for k, j in enumerate(jobs):
            prev = jobs[k - 1] if k > 0 else None
            if prev is not None and j["n"].get("legato", True):
                gap = j["start_s"] - (prev["start_s"] + prev["target_dur"])
                if -0.05 <= gap <= legato_gap:
                    if xf_default > 0:
                        xf = min(xf_default, j["target_dur"] * 0.30, prev["target_dur"] * 0.30)
                        shift = min(gap + xf, j["target_dur"] * 0.30)
                        j["shift"] = max(0.0, shift)
                        j["xf_in"] = max(j["xf_in"], xf)
                        prev["xf_out"] = max(prev["xf_out"], xf)
                    if not j["n"].get("_scoop_explicit") and not ("scoop_st" in j["n"]):
                        d = float(prev["target_midi"]) - float(j["target_midi"])
                        j["auto_scoop"] = max(-4.0, min(4.0, d))

    def render(j):
        if getattr(a, "method", "rubberband") == "resample":
            resample_clip(j["src"], j["tmp"], j["pr"], j["tr"])
        else:
            rubberband_clip(j["src"], j["tmp"], j["pr"], j["tr"], formant=a.formant)
        return j["idx"]

    with ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
        list(ex.map(render, jobs))

    y = np.zeros(int(total * SR) + SR, np.float32)
    timeline = []
    for j in jobs:
        idx, n, rec = j["idx"], j["n"], j["rec"]
        c = load_audio(j["tmp"], SR, True)
        tn = int(j["target_dur"] * SR)
        if len(c) > tn:
            c = c[:tn]
        else:
            c = np.pad(c, (0, tn - len(c)))
        # ---- expressive pitch curve (portamento/scoop + fall + vibrato) ----
        explicit_scoop = "scoop_st" in n
        scoop = float(n.get("scoop_st", j.get("auto_scoop", 0.0)))
        fall = float(n.get("fall_st", 0.0))
        vib = float(n.get("vibrato_st", 0.0))
        if not vib and auto_vib > 0 and j["target_dur"] >= 0.30:
            vib = auto_vib
        vib_hz = float(n.get("vibrato_hz", 5.2))
        scoop_frac = min(0.5, max(0.05, (porta_ms / 1000.0) / max(j["target_dur"], 1e-3))) if (scoop and not explicit_scoop) else 0.30
        if (scoop or fall or vib) and len(c) > 64:
            m = len(c)
            p = np.linspace(0.0, 1.0, m)
            tsec = p * j["target_dur"]
            curve = np.zeros(m, dtype=np.float64)
            if scoop:
                curve += scoop * (1.0 - np.clip(p / scoop_frac, 0.0, 1.0)) ** 1.3
            if fall:
                curve += fall * np.clip((p - 0.50) / 0.50, 0.0, 1.0) ** 1.6
            if vib and j["target_dur"] >= 0.22:
                env = np.clip(p / 0.18, 0.0, 1.0) * np.clip((1.0 - p) / 0.12, 0.0, 1.0)
                curve += vib * env * np.sin(2 * np.pi * vib_hz * tsec)
            c = _pitch_curve_warp(c, curve)
        # ---- fades: crossfade overlap when legato, tiny edges otherwise ----
        f_in = max(12, int(max(0.003, j["xf_in"]) * SR)) if j["xf_in"] > 0 else max(12, int(0.003 * SR))
        f_out = max(12, int(max(0.003, j["xf_out"]) * SR)) if j["xf_out"] > 0 else max(12, int(0.003 * SR))
        f_in = min(f_in, len(c) // 2)
        f_out = min(f_out, len(c) // 2)
        c[:f_in] *= np.linspace(0, 1, f_in, dtype=np.float32)
        c[-f_out:] *= np.linspace(1, 0, f_out, dtype=np.float32)
        if a.match_rms:
            cr = float(np.sqrt(np.mean(c.astype(np.float64) ** 2)) + 1e-9)
            if cr > 1e-4:
                c *= 0.115 / cr
            pk = float(np.max(np.abs(c))) + 1e-6
            if pk > 0.96:
                c *= 0.96 / pk
        c *= float(n.get("gain", 1.0))
        start_s = j["start_s"] - j["shift"]
        start_sample = max(0, int(start_s * SR))
        seg = y[start_sample:start_sample + len(c)]
        seg += c[:len(seg)]
        timeline.append({"i": idx, "char": rec["char"], "line": n.get("line") or rec.get("line_text") or "",
                         "k": int(n.get("k", rec.get("k", 0))), "n": int(n.get("n", rec.get("n", 1))),
                         "start": round(start_sample / SR, 3),
                         "end": round(start_sample / SR + j["target_dur"], 3),
                         "midi": j["target_midi"], "cents": float(n.get("cents", 0.0)),
                         "scoop_st": scoop, "fall_st": fall, "vibrato_st": vib,
                         "legato_scoop": bool(j["auto_scoop"] and not explicit_scoop),
                         "crossfade_in_ms": round(j["xf_in"] * 1000, 1),
                         "clip": rec["id"], "src_midi": j["src_midi"],
                         "pitch_ratio": round(j["pr"], 3), "tempo_ratio": round(j["tr"], 3)})
    pk = float(np.max(np.abs(y))) + 1e-6
    y *= 0.95 / pk
    save_wav(outdir / "vocal.wav", y, SR)
    json.dump({"bpm": bpm, "offset": offset, "timeline": timeline, "duration": round(len(y) / SR, 2),
               "legato": legato, "porta_ms": porta_ms, "auto_vibrato": auto_vib,
               "plan": plan}, open(outdir / "timeline.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"tuned {len(timeline)} syllables -> {outdir/'vocal.wav'} ({len(y)/SR:.2f}s)")


# ---------------------------------------------------------------- mix / master
def loudnorm_two_pass(src, dst, I=-7.0, TP=0.0, LRA=3.0):
    base = f"loudnorm=I={I}:TP={TP}:LRA={LRA}"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-af", base + ":print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    txt = r.stderr
    try:
        j = json.loads(txt[txt.rfind("{"):txt.rfind("}") + 1])
        af = (f"loudnorm=I={I}:TP={TP}:LRA={LRA}:measured_I={j['input_i']}:measured_TP={j['input_tp']}"
              f":measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
        run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", af, "-ar", str(SR), "-c:a", "pcm_s16le", str(dst)])
        return True
    except Exception:
        run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", base, "-ar", str(SR), "-c:a", "pcm_s16le", str(dst)])
        return False


def cmd_mix(a):
    voc_raw = load_audio(a.vocal, SR, True)
    # vocal clarity chain: HPF + presence + gentle compression (clarity for tuned consonant-heavy chops)
    if getattr(a, "vocal_fx", True):
        tmpv = str(Path(a.out).with_suffix(".vocal_fx.wav"))
        af = ("highpass=f=85,equalizer=f=130:t=q:w=1:g=1.5,equalizer=f=2900:t=q:w=1.1:g=3.0,"
              "acompressor=threshold=0.12:ratio=2.8:attack=4:release=70")
        run(["ffmpeg", "-v", "error", "-y", "-i", str(a.vocal), "-af", af, "-ar", str(SR), "-ac", "1",
             "-c:a", "pcm_s16le", tmpv])
        voc = load_audio(tmpv, SR, True)
        try:
            os.remove(tmpv)
        except OSError:
            pass
        if len(voc) < len(voc_raw):
            voc = np.pad(voc, (0, len(voc_raw) - len(voc)))
        voc = voc[:len(voc_raw)]
    else:
        voc = voc_raw
    rev = float(getattr(a, "vocal_reverb", 0.0))
    if rev > 0:
        from scipy.signal import fftconvolve
        ir_len = max(0.15, float(getattr(a, "reverb_ms", 700.0)) / 1000.0)
        rng = np.random.default_rng(1234)
        n_ir = int(ir_len * SR)
        t_ir = np.arange(n_ir) / SR
        ir = rng.standard_normal(n_ir).astype(np.float32) * np.exp(-t_ir * (6.9 / ir_len)).astype(np.float32)
        ir = np.diff(ir, prepend=0)  # high-pass-ish, room-like
        ir[:int(0.015 * SR)] *= np.linspace(0, 1, int(0.015 * SR), dtype=np.float32)
        ir /= (np.sqrt(np.mean(ir.astype(np.float64) ** 2)) + 1e-9)
        wet = fftconvolve(voc, ir, mode="full")[:len(voc)].astype(np.float32)
        wet /= (np.sqrt(np.mean(wet.astype(np.float64) ** 2)) + 1e-9)
        vr = np.sqrt(np.mean(voc.astype(np.float64) ** 2)) + 1e-9
        voc = voc + wet * (vr * rev)
    dur = len(voc) / SR
    bgm = load_audio(a.bgm, SR, False) if a.bgm else np.zeros((2, len(voc)), np.float32)
    if bgm.shape[1] < len(voc):
        bgm = np.pad(bgm, ((0, 0), (0, len(voc) - bgm.shape[1])))
    bgm = bgm[:, :len(voc)]
    # additional beds (original ambience / SFX track from rea-video stems); summed before gain staging
    for bp in (getattr(a, "bed", None) or []):
        if not bp or not os.path.exists(bp):
            continue
        bx = load_audio(bp, SR, False)
        if bx.shape[1] < len(voc):
            bx = np.pad(bx, ((0, 0), (0, len(voc) - bx.shape[1])))
        bgm = bgm + bx[:, :len(voc)]
    carve = float(getattr(a, "bgm_carve_db", 0.0))
    if carve > 0 and a.bgm:
        from scipy.signal import sosfilt
        # gentle 1.5-4 kHz dip on the backing so consonants of the tuned voice cut through
        import librosa
        try:
            b22 = librosa.resample(bgm, orig_sr=SR, target_sr=22050, axis=1)
            S = librosa.stft(b22, n_fft=2048, hop_length=512)
            fr = librosa.fft_frequencies(sr=22050, n_fft=2048)
            w = np.exp(-0.5 * ((np.log2(np.maximum(fr, 1) / 2500.0)) / 0.55) ** 2)
            gain = 1.0 - (1.0 - 10 ** (-carve / 20.0)) * w
            y22 = librosa.istft(S * gain[:, None], hop_length=512, length=b22.shape[1])
            b2 = librosa.resample(y22, orig_sr=22050, target_sr=SR, axis=1)
            if b2.shape[1] < bgm.shape[1]:
                b2 = np.pad(b2, ((0, 0), (0, bgm.shape[1] - b2.shape[1])))
            bgm = b2[:, :bgm.shape[1]].astype(np.float32)
        except Exception:
            pass
    target_diff = float(a.vocal_vs_music_db)
    rv = np.sqrt(np.mean(voc.astype(np.float64) ** 2) + 1e-12)
    rm = np.sqrt(np.mean(bgm.astype(np.float64) ** 2) + 1e-12)
    bgm_gain = rv / (10 ** (target_diff / 20)) / max(rm, 1e-6)
    # sidechain duck: pull the backing down while the vocal is sounding so words stay readable
    duck_db = float(getattr(a, "duck_db", 0.0))
    if duck_db > 0:
        hop = int(0.01 * SR)
        nf = max(1, len(voc) // hop)
        env = np.sqrt(np.mean((voc[:nf * hop].reshape(nf, hop).astype(np.float64)) ** 2, axis=1) + 1e-12)
        thr = max(np.percentile(env, 70) * 0.45, 0.015)
        act = np.clip((env - thr) / (np.percentile(env, 90) + 1e-9), 0.0, 1.0)
        # smooth: fast attack (3 frames), slow release (18 frames)
        sm = np.zeros_like(act)
        v = 0.0
        for i in range(len(act)):
            v = act[i] if act[i] > v else v * 0.86 + act[i] * 0.14
            sm[i] = v
        depth = 1.0 - 10 ** (-duck_db / 20.0)
        g = 1.0 - depth * np.interp(np.arange(len(voc)), np.arange(nf) * hop + hop / 2, sm)
    else:
        g = np.ones(len(voc), dtype=np.float64)
    mix = bgm * (bgm_gain * g[None, :])
    mix = mix + voc[None, :] * float(a.vocal_gain)
    for item in (a.adlib or "").split(","):
        if not item.strip():
            continue
        parts = item.split("@")
        p = parts[0]
        t = float(parts[1]) if len(parts) > 1 else 0.0
        dg = float(parts[2]) if len(parts) > 2 else 0.5
        ad = load_audio(p, SR, True)
        i = int(t * SR)
        if i >= len(voc):
            continue
        seg = ad[:max(0, len(voc) - i)] * dg
        # mono adlib into both channels, slightly wide (delayed 9 ms on R for chaos feel)
        mix[0, i:i + len(seg)] += seg
        d = int(0.009 * SR)
        if i + d < len(voc):
            sr_ = seg[:max(0, len(voc) - i - d)]
            mix[1, i + d:i + d + len(sr_)] += sr_ * 0.92
            mix[1, i:i + len(sr_)] += seg[:len(sr_)] * 0.25
        else:
            mix[1, i:i + len(seg)] += seg * 0.9
    # master: normalise, soft-clip, then hit target loudness (LUFS -7 ± 1 like the references)
    peak = float(np.max(np.abs(mix))) + 1e-6
    x = mix / peak * float(a.drive)
    x = np.tanh(x) / np.tanh(float(a.drive))
    x = x / (float(np.max(np.abs(x))) + 1e-6) * 0.95
    tmp = str(Path(a.out).with_suffix(".premaster.wav"))
    save_wav(tmp, x.T, SR)
    src_master = tmp
    if getattr(a, "glue", False):
        tmpg = str(Path(a.out).with_suffix(".glue.wav"))
        run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af",
             "acompressor=threshold=0.18:ratio=2.0:attack=20:release=220:makeup=1", "-ar", str(SR),
             "-c:a", "pcm_s16le", tmpg])
        src_master = tmpg
    ok = loudnorm_two_pass(src_master, a.out, I=float(a.lufs), TP=0.0, LRA=float(a.lra))
    for _p in (tmp, str(Path(a.out).with_suffix(".glue.wav"))):
        try:
            os.remove(_p)
        except OSError:
            pass
    info = ebur128(a.out)
    info.update({"vocal_vs_music_target_db": target_diff, "bgm_gain_linear": round(float(bgm_gain), 4),
                 "drive": float(a.drive), "duck_db": duck_db, "bgm_carve_db": carve,
                 "vocal_fx": bool(getattr(a, "vocal_fx", True)), "vocal_reverb": rev,
                 "beds": len(getattr(a, "bed", None) or []), "glue": bool(getattr(a, "glue", False)),
                 "loudnorm_linear": ok, "target_lufs": float(a.lufs), "duration": round(len(voc) / SR, 2)})
    json.dump(info, open(str(Path(a.out).with_suffix(".mix.json")), "w", encoding="utf-8"), indent=1)
    print("mixed ->", a.out, info)


# ---------------------------------------------------------------- video
def _font(size, bold=False, cjk=True):
    from PIL import ImageFont
    cands = []
    if cjk:
        cands += ["C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
                  "C:/Windows/Fonts/simhei.ttf", "/System/Library/Fonts/PingFang.ttc",
                  "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
                  "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"]
    else:
        cands += ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/arial.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
    for p in cands:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def cmd_video(a):
    if getattr(a, "style", "meme") == "meme":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import meme_video
        return meme_video.render_meme(a)
    from PIL import Image, ImageDraw
    timeline = json.load(open(a.timeline, encoding="utf-8"))
    bpm = float(timeline.get("bpm", 128))
    beat = 60.0 / bpm
    y = load_audio(a.audio, SR, True)
    dur = len(y) / SR
    W, H, FPS = a.width, a.height, a.fps
    sr_v = 22050
    y22 = resample_array(y, SR, sr_v)
    frame_n = int(math.ceil(dur * FPS))
    outdir = Path(a.out).with_suffix("")
    fdir = outdir / "frames"
    fdir.mkdir(parents=True, exist_ok=True)
    notes = timeline.get("timeline", [])
    plan_notes = timeline.get("plan", {}).get("notes", [])
    # lines from timeline order: consecutive notes with same line text
    lines = []
    for n in notes:
        prev = lines[-1]["notes"][-1] if lines else None
        same_phrase = (prev is not None and n["line"] and lines[-1]["text"] == n["line"]
                       and int(n.get("k", 0)) == int(prev.get("k", 0)) + 1)
        if same_phrase:
            lines[-1]["end"] = n["end"]
            lines[-1]["notes"].append(n)
        else:
            lines.append({"text": n["line"] or n["char"], "start": n["start"], "end": n["end"], "notes": [n]})
    # colors per bar
    palettes = [(24, 12, 48), (46, 16, 60), (18, 40, 66), (64, 24, 32), (20, 52, 44), (52, 36, 14)]
    title = a.title or timeline.get("plan", {}).get("title", "OTTO 音MAD")
    font_big = _font(int(H * 0.13), bold=True)
    font_mid = _font(int(H * 0.075), bold=True)
    font_small = _font(int(H * 0.04), bold=True, cjk=False)
    font_cjk_small = _font(int(H * 0.04), bold=False)
    # downbeat times for bar index
    offset = float(timeline.get("offset", 0.0))
    # precompute spectrum bars per frame (32 bands, short fft)
    nfft = 1024
    rng = np.random.default_rng(0)
    glitch_boxes = [(rng.integers(0, W), rng.integers(0, H), rng.integers(20, 120), rng.integers(2, 8)) for _ in range(24)]
    for fi in range(frame_n):
        t = fi / FPS
        # background gradient by bar
        bar_i = max(0, int((t - offset) // (4 * beat)))
        base = palettes[bar_i % len(palettes)]
        img = Image.new("RGB", (W, H), base)
        dr = ImageDraw.Draw(img)
        # diagonal bars / scan lines
        for k in range(0, H, 24):
            if (k // 24 + int(t * 8)) % 3 == 0:
                dr.rectangle([0, k, W, k + 2], fill=tuple(min(255, c + 18) for c in base))
        # audio analysis window
        c = int(t * sr_v)
        seg = y22[c:c + nfft]
        if len(seg) < nfft:
            seg = np.pad(seg, (0, nfft - len(seg)))
        sp = np.abs(np.fft.rfft(seg * np.hanning(nfft)))
        bands = sp[:nfft // 2].reshape(32, -1).mean(axis=1)
        bands = bands / (np.max(bands) + 1e-6)
        # draw bottom equalizer
        bw = W // 32
        for b in range(32):
            h = int(bands[b] * H * 0.22)
            col = (120 + int(120 * bands[b]), 40, 200 - int(100 * bands[b]))
            dr.rectangle([b * bw + 2, H - h, (b + 1) * bw - 2, H], fill=col)
        # glitch pixels on beat
        if int(t / beat * 2) % 2 == 0:
            for (gx, gy, gw, gh) in glitch_boxes:
                if (gx + fi) % 5 == 0:
                    dr.rectangle([gx, gy, gx + gw, gy + gh], fill=(255, 255, 255) if (fi % 7 == 0) else tuple(min(255, cc + 50) for cc in base))
        # pick active line
        cur = None
        for ln in lines:
            if ln["start"] - 0.05 <= t <= ln["end"] + 0.15:
                cur = ln
                break
        # title
        dr.text((W // 2, int(H * 0.08)), title, font=font_mid, anchor="mm", fill=(255, 235, 80),
                stroke_width=4, stroke_fill=(20, 0, 30))
        # current line in the middle; active syllable highlighted yellow
        if cur:
            text = cur["text"]
            active_i = -1
            for n in cur["notes"]:
                if n["start"] <= t <= n["end"] + 0.03:
                    active_i = int(n.get("k", 0))
                    break
            # fit the line inside 90% of the frame width
            fsize = int(H * 0.13)
            fline = font_big
            widths = [dr.textlength(ch, font=fline) for ch in text]
            total_w = sum(widths)
            if total_w > W * 0.90:
                fsize = max(22, int(fsize * (W * 0.90) / total_w))
                fline = _font(fsize, bold=True)
                widths = [dr.textlength(ch, font=fline) for ch in text]
                total_w = sum(widths)
            x = (W - total_w) / 2
            yline = int(H * 0.48)
            ti = 0
            for ch in text:
                is_tok = bool(CJK.match(ch) or ch.isalnum())
                col = (245, 245, 245)
                if active_i >= 0 and is_tok:
                    if ti == active_i:
                        col = (255, 232, 60)
                    elif ti < active_i:
                        col = (170, 150, 200)
                    ti += 1
                dr.text((x, yline), ch, font=fline, fill=col, anchor="lm",
                        stroke_width=max(2, fsize // 12), stroke_fill=(18, 0, 26))
                x += dr.textlength(ch, font=fline)
        # footer
        dr.text((W // 2, int(H * 0.92)), "二创示例 · otto-yinmad / rea-video", font=font_cjk_small,
                anchor="mm", fill=(200, 190, 220))
        # progress bar
        dr.rectangle([0, H - 4, int(W * t / max(dur, 1e-6)), H], fill=(255, 220, 60))
        img.save(fdir / f"f_{fi:04d}.png")
    # encode
    run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(fdir / "f_%04d.png"),
         "-i", str(a.audio), "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(a.out)])
    print("video ->", a.out, f"{W}x{H} {FPS}fps {dur:.2f}s")


# ---------------------------------------------------------------- QA
def cmd_qa(a):
    import librosa
    y = load_audio(a.audio, SR, True)
    dur = len(y) / SR
    info = {"duration": round(dur, 2), "ebur128": ebur128(a.audio)}
    # stereo & clipping on original float decode (from ffmpeg directly)
    x = load_audio(a.audio, SR, False)
    mid = (x[0] + x[1]) / 2
    side = (x[0] - x[1]) / 2
    info["side_mid_db"] = round(rms_db(side) - rms_db(mid), 1)
    info["clip_frac"] = round(float(np.mean(np.abs(x) > 0.999)), 5)
    info["stereo_corr"] = round(float(np.corrcoef(x[0], x[1])[0, 1]), 3)
    # tempo/key on full mix
    an = analyze_audio(a.audio, melody=False)
    info["bpm"] = an["bpm"]
    info["key"] = an["key"]
    # vocal stem features if given
    if a.vocal and os.path.exists(a.vocal):
        vy = load_audio(a.vocal, SR, True)
        f0, midi = pyin_f0(vy, SR, fmin=65, fmax=1200)
        if f0 is not None:
            good = f0[~np.isnan(f0)]
            info["vocal_f0_median_hz"] = round(float(np.median(good)), 1)
            info["vocal_f0_range_p10_p90_st"] = round(float(12 * np.log2(np.percentile(good, 90) / np.percentile(good, 10))), 1)
            info["vocal_high_gt400_frac"] = round(float(np.mean(good > 400)), 3)
        # formant/envelope centroid (cepstral liftering)
        y22 = resample_array(vy, SR, 22050)
        S = np.abs(librosa.stft(y22, n_fft=1024, hop_length=256, window="hann"))
        r = np.sqrt((S ** 2).mean(axis=0))
        S = S[:, r > np.percentile(r, 60)]
        if S.shape[1]:
            cep = np.fft.irfft(np.log(S + 1e-6), axis=0)
            keep = int(22050 * 0.0015)
            L = np.zeros(cep.shape[0]); L[:keep] = 1; L[-keep + 1:] = 1
            env = np.exp(np.fft.rfft(cep * L[:, None], axis=0).real)
            fr = np.fft.rfftfreq(1024, 1 / 22050)
            m = (fr >= 100) & (fr <= 5000)
            w = env[m].mean(axis=1)
            info["vocal_envelope_centroid_hz"] = round(float((w * fr[m]).sum() / (w.sum() + 1e-9)), 1)
        # note segmentation on vocal stem
        y22 = resample_array(vy, SR, 22050)
        f0, _, _ = librosa.pyin(y22, fmin=65, fmax=1200, sr=22050, frame_length=2048, hop_length=256)
        t = librosa.times_like(f0, sr=22050, hop_length=256)
        notes = []
        i = 0
        while i < len(f0):
            if np.isnan(f0[i]):
                i += 1; continue
            m = int(round(69 + 12 * np.log2(f0[i] / 440)))
            j = i + 1
            while j < len(f0) and not np.isnan(f0[j]) and int(round(69 + 12 * np.log2(f0[j] / 440))) == m:
                j += 1
            d = (t[j - 1] - t[i]) if j - 1 < len(t) else 0
            if d >= 0.045:
                notes.append((float(t[i]), float(d), m))
            i = j
        if len(notes) > 2:
            info["note_rate_per_s"] = round(len(notes) / dur, 2)
            ivs = np.abs(np.diff([n[2] for n in notes]))
            info["interval_stepwise_frac"] = round(float(np.mean(ivs <= 2)), 3)
            info["interval_leap5_frac"] = round(float(np.mean(ivs >= 5)), 3)
            info["interval_same_frac"] = round(float(np.mean(ivs == 0)), 3)
            beat = 60.0 / max(info["bpm"], 1.0)
            durs = np.array([n[1] for n in notes])
            info["note_dur_median_sixteenths"] = round(float(np.median(durs) / (beat / 4)), 2)
    if a.bgm and os.path.exists(a.bgm):
        bg = load_audio(a.bgm, SR, True)
        vy = load_audio(a.vocal, SR, True) if a.vocal else y
        n = min(len(bg), len(vy))
        info["vocal_minus_music_db"] = round(rms_db(vy[:n]) - rms_db(bg[:n]), 1)
    if a.plan and os.path.exists(a.plan):
        pl = json.load(open(a.plan, encoding="utf-8"))
        pnotes = pl.get("notes", [])
        pm_nom = [float(n["midi"]) for n in pnotes]
        pm = [float(n["midi"]) + float(n.get("cents", 0.0)) / 100.0 for n in pnotes]
        if len(pm) > 2:
            piv = np.abs(np.diff(pm_nom))
            last_beat = max(float(n["t"]) + float(n["dur"]) for n in pnotes)
            f0p = [440.0 * 2 ** ((m - 69) / 12.0) for m in pm]
            dur16 = [float(n["dur"]) * 4.0 for n in pnotes]
            info["plan"] = {"n_notes": len(pm), "interval_stepwise_frac": round(float(np.mean(piv <= 2)), 3),
                            "interval_leap5_frac": round(float(np.mean(piv >= 5)), 3),
                            "interval_same_frac": round(float(np.mean(piv == 0)), 3),
                            "note_rate_per_s": round(len(pm) / max(info.get("duration") or (last_beat * 60.0 / float(pl.get("bpm", 128))), 1e-6), 2),
                            "f0_median_hz": round(float(np.median(f0p)), 1),
                            "note_dur_median_sixteenths": round(float(np.median(dur16)), 2),
                            "high_gt400_frac_notes": round(float(np.mean(np.array(f0p) > 400.0)), 3),
                            "with_cents_frac": round(float(np.mean([abs(float(n.get("cents", 0))) > 0 for n in pnotes])), 3),
                            "with_slide_frac": round(float(np.mean([bool(n.get("fall_st") or n.get("scoop_st")) for n in pnotes])), 3),
                            "with_vibrato_frac": round(float(np.mean([bool(n.get("vibrato_st")) for n in pnotes])), 3)}
    # reference ranges (from 19 otto 音MADs; see references/tuning-data.md)
    refs = {
        "f0_median_hz": (170, 410), "note_rate_per_s": (1.8, 5.2),
        "interval_stepwise_frac": (0.48, 0.78), "interval_leap5_frac": (0.10, 0.38),
        "note_dur_median_sixteenths": (0.7, 2.2), "lufs": (-12.5, -3.0),
        "vocal_envelope_centroid_hz": (1500, 2300),
    }
    chk = {}
    for k, (lo, hi) in refs.items():
        v = info.get("lufs") if k == "lufs" else info.get(k)
        src_ = "signal"
        if k in ("interval_stepwise_frac", "interval_leap5_frac", "note_rate_per_s",
                 "f0_median_hz", "note_dur_median_sixteenths") and "plan" in info:
            v = info["plan"].get(k, v); src_ = "plan"
        if k == "f0_median_hz":
            v = v if src_ == "plan" else None
        if isinstance(v, (int, float)):
            chk[k] = {"value": v, "range": [lo, hi], "pass": bool(lo <= v <= hi), "source": src_}
    info["checks"] = chk
    if a.out:
        json.dump(info, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(info, ensure_ascii=False, indent=1))


# ---------------------------------------------------------------- CLI
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("prep-corpus"); p.add_argument("--index", required=True); p.add_argument("--audio-dir", required=True)
    p.add_argument("--out", required=True); p.add_argument("--select", default=""); p.add_argument("--audio-suffix", default=".m4a")
    p.set_defaults(func=cmd_prep_corpus)

    p = sub.add_parser("analyze"); p.add_argument("audio"); p.add_argument("--out"); p.add_argument("--no-melody", action="store_true")
    p.set_defaults(func=cmd_analyze)

    p = sub.add_parser("align-lyrics", help="clean vocal stem + lyric lines -> per-syllable melody JSON")
    p.add_argument("--vocals", required=True); p.add_argument("--lyrics-file"); p.add_argument("--lines-json")
    p.add_argument("--out"); p.add_argument("--gap", type=float, default=0.20, help="merge speech gaps below this (s)")
    p.add_argument("--min-phrase", type=float, default=0.30)
    p.set_defaults(func=cmd_align_lyrics)

    p = sub.add_parser("bgm"); p.add_argument("--bpm", type=float, default=128); p.add_argument("--bars", type=int, default=8)
    p.add_argument("--progression", default="Am,F,C,G"); p.add_argument("--intro-beats", type=float, default=2.0)
    p.add_argument("--tail", type=float, default=1.2); p.add_argument("--out", required=True)
    p.add_argument("--break-bars", default="", help="comma list of 0-based bars to drop to pad-only (lets quiet lyrics read)")
    p.add_argument("--fit-plan", default="", help="plan.json: choose one major/minor triad per bar that fits its melody notes")
    p.set_defaults(func=cmd_bgm)

    p = sub.add_parser("tune"); p.add_argument("--plan", required=True); p.add_argument("--corpus", required=True)
    p.add_argument("--out", required=True); p.add_argument("--formant", default="preserved", choices=["preserved", "shifted"])
    p.add_argument("--jobs", type=int, default=6)
    p.add_argument("--max-tempo", type=float, default=2.0, help="cap source-to-target speedup (clarity vs fit)")
    p.add_argument("--min-tempo", type=float, default=0.25)
    p.add_argument("--match-rms", action=argparse.BooleanOptionalAction, default=True)
    p.add_argument("--method", choices=["rubberband", "resample"], default="rubberband",
                   help="rubberband: formant-preserving phase vocoder; resample: classic repitch (brighter, clearer at high shifts)")
    p.add_argument("--legato", action="store_true",
                   help="connect adjacent syllables: automatic portamento (prev->cur pitch scoop) + equal-power crossfade")
    p.add_argument("--porta-ms", type=float, default=45.0, help="auto portamento glide length in ms")
    p.add_argument("--crossfade-ms", type=float, default=10.0, help="legato crossfade overlap in ms")
    p.add_argument("--legato-gap-ms", type=float, default=180.0, help="max gap treated as connected")
    p.add_argument("--auto-vibrato", type=float, default=0.0,
                   help="auto vibrato depth (semitones) on notes >=0.30s without explicit vibrato_st (try 0.18-0.22)")
    p.set_defaults(func=cmd_tune)

    p = sub.add_parser("mix"); p.add_argument("--vocal", required=True); p.add_argument("--bgm"); p.add_argument("--out", required=True)
    p.add_argument("--vocal-vs-music-db", type=float, default=1.0); p.add_argument("--vocal-gain", type=float, default=1.0)
    p.add_argument("--adlib", default=""); p.add_argument("--drive", type=float, default=1.6)
    p.add_argument("--lufs", type=float, default=-7.0); p.add_argument("--lra", type=float, default=3.0)
    p.add_argument("--duck-db", type=float, default=0.0, help="duck backing under vocal by this many dB (clarity)")
    p.add_argument("--vocal-fx", action=argparse.BooleanOptionalAction, default=True,
                   help="HPF + presence EQ + gentle compression for clear consonants")
    p.add_argument("--bgm-carve-db", type=float, default=0.0,
                   help="dip the backing around 2.5 kHz by this much to unmask consonants")
    p.add_argument("--bed", action="append", default=[],
                   help="extra bed stem(s) mixed with --bgm (e.g. original effects/ambience track); repeatable")
    p.add_argument("--vocal-reverb", type=float, default=0.0,
                   help="wet ratio of synthetic room reverb added to the vocal (try 0.08-0.18)")
    p.add_argument("--reverb-ms", type=float, default=700.0, help="reverb impulse length in ms")
    p.add_argument("--glue", action="store_true", help="gentle bus compression before loudness normalisation")
    p.set_defaults(func=cmd_mix)

    p = sub.add_parser("video"); p.add_argument("--timeline", required=True); p.add_argument("--audio", required=True)
    p.add_argument("--out", required=True); p.add_argument("--title", default=""); p.add_argument("--width", type=int, default=1280)
    p.add_argument("--height", type=int, default=720); p.add_argument("--fps", type=int, default=30)
    p.add_argument("--style", choices=["meme", "clean"], default="meme",
                   help="meme: big-head stickers + TV overlays + chaotic cuts (海绵宝宝小风儿 style); clean: plain lyric card")
    p.add_argument("--face-image", action="append", default=[], help="photo to auto-cut into a big-head sticker (repeatable)")
    p.add_argument("--sticker-dir", default="", help="folder of PNG stickers (used together with --face-image)")
    p.add_argument("--bg-dir", default="", help="folder of background frames (jpg/png); random cut on beat grid")
    p.add_argument("--seed", type=int, default=20261221)
    p.set_defaults(func=cmd_video)

    p = sub.add_parser("qa"); p.add_argument("--audio", required=True); p.add_argument("--vocal"); p.add_argument("--bgm")
    p.add_argument("--plan"); p.add_argument("--out"); p.set_defaults(func=cmd_qa)

    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
