#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Backwards-compatible wrapper for Otto 'dududu' pseudo-suona lead.

Delegates directly to scripts/vocal_instrument.py (--preset otto_dudu --mode lead)
while preserving all legacy CLI flags and output filenames:
  music_shifted.wav, dudu_notes.json, dudu_lead.wav, music_dudu.wav.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

DEFAULT_OTTO_P2 = "D:/program/videomake/projects/jishazima-otto-v5/work/otto_p2.wav"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--music", required=True, help="original accompaniment stem wav")
    ap.add_argument("--transpose", type=float, default=0.0, help="semitones to shift music via ffmpeg rubberband")
    ap.add_argument("--otto-p2", default=DEFAULT_OTTO_P2, help="source otto_p2.wav containing 'dududu'")
    ap.add_argument("--groups-json", default="", help="optional groups.json for vocal-section ducking (-12dB)")
    ap.add_argument("--scale", default="0,3,5,7,10", help="comma-separated pitch classes (0=C) for pentatonic quantization")
    ap.add_argument("--passing", default="2,8", help="optional passing pitch classes allowed on high-confidence frames")
    ap.add_argument("--dudu-gain-db", type=float, default=1.2, help="active dudu level relative to backing RMS in instrumental sections")
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()

    vi = Path(__file__).resolve().with_name("vocal_instrument.py")
    cmd = [
        sys.executable, str(vi),
        "--preset", "otto_dudu",
        "--mode", "lead",
        "--music", a.music,
        "--transpose", str(a.transpose),
        "--scale", a.scale,
        "--passing", a.passing,
        "--gain-db", str(a.dudu_gain_db),
        "--out-stem-prefix", "dudu",
        "--out-dir", a.out_dir,
    ]
    if a.groups_json:
        cmd += ["--groups-json", a.groups_json]
    if a.otto_p2 and Path(a.otto_p2).exists():
        cmd += ["--sample", a.otto_p2]
    raise SystemExit(subprocess.run(cmd).returncode)


if __name__ == "__main__":
    main()
