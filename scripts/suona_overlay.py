#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Overlay animated Otto suona-blowing clip synced to otto_dudu active windows.

Uses the bundled alpha-transparent VP9 clip assets/suona/suona_alpha_loop.webm by default
(or a raw green-screen MP4 with --chroma). Leaves audio stream untouched (-c:a copy).

Examples:
  python scripts/suona_overlay.py --video in.mp4 --windows "12.0-18.5,64.0-72.0" --out out.mp4
  python scripts/suona_overlay.py --video in.mp4 --dudu-json work/zoo_score.json --bounce-bpm 128 --out out.mp4
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ASSET = ROOT / 'assets' / 'suona' / 'suona_alpha_loop.webm'


def parse_windows(spec: str) -> List[Tuple[float, float]]:
    wins: List[Tuple[float, float]] = []
    if not spec:
        return wins
    for part in spec.split(','):
        part = part.strip()
        if not part:
            continue
        if '-' not in part:
            raise ValueError(f'Invalid window "{part}", expected "start-end"')
        a_s, b_s = part.split('-', 1)
        a, b = float(a_s), float(b_s)
        if not (math.isfinite(a) and math.isfinite(b) and 0.0 <= a < b):
            raise ValueError(f'Invalid window bounds: {part}')
        wins.append((a, b))
    return wins


def merge_windows(wins: List[Tuple[float, float]], merge_gap: float = 0.6) -> List[Tuple[float, float]]:
    if not wins:
        return []
    ordered = sorted((float(a), float(b)) for a, b in wins if b > a)
    out = [ordered[0]]
    for a, b in ordered[1:]:
        pa, pb = out[-1]
        if a <= pb + merge_gap:
            out[-1] = (pa, max(pb, b))
        else:
            out.append((a, b))
    return out


def extract_dudu_windows(json_path: Path, merge_gap: float = 0.6, preset_key: str = 'otto_dudu') -> List[Tuple[float, float]]:
    """Extract active time intervals for otto_dudu from an arrangement, tracks, or events JSON."""
    data = json.loads(json_path.read_text(encoding='utf-8-sig'))
    raw: List[Tuple[float, float]] = []

    def handle_notes(notes_list):
        for n in notes_list:
            if not isinstance(n, dict):
                continue
            if 'start' in n and 'end' in n:
                raw.append((float(n['start']), float(n['end'])))
            elif 't' in n and 'dur' in n:
                raw.append((float(n['t']), float(n['t']) + float(n['dur'])))
            elif 'start' in n and 'dur' in n:
                raw.append((float(n['start']), float(n['start']) + float(n['dur'])))

    def is_dudu(obj: dict) -> bool:
        p = str(obj.get('preset', '')).lower()
        name = str(obj.get('name', obj.get('id', ''))).lower()
        return (preset_key.lower() in p) or ('dudu' in p) or ('dudu' in name) or ('suona' in name) or ('唢呐' in name)

    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict) and ('start' in item or 't' in item):
                if 'preset' in item and not is_dudu(item):
                    continue
                handle_notes([item])
    elif isinstance(data, dict):
        bpm = float(data.get('bpm', 0.0) or 0.0)
        beat_s = 60.0 / bpm if bpm > 0 else 0.0
        for key in ('tracks', 'voices', 'layers'):
            if isinstance(data.get(key), list):
                for tr in data[key]:
                    if isinstance(tr, dict) and is_dudu(tr):
                        if isinstance(tr.get('windows'), list):
                            for w in tr['windows']:
                                if isinstance(w, (list, tuple)) and len(w) == 2:
                                    raw.append((float(w[0]), float(w[1])))
                        if isinstance(tr.get('notes'), list):
                            for n in tr['notes']:
                                if isinstance(n, dict):
                                    if 'start' in n and 'end' in n:
                                        raw.append((float(n['start']), float(n['end'])))
                                    elif 't' in n and 'dur' in n:
                                        raw.append((float(n['t']), float(n['t']) + float(n['dur'])))
                                    elif beat_s > 0 and 'beat' in n:
                                        s = float(n['beat']) * beat_s
                                        d = float(n.get('dur_beats', 1.0)) * beat_s
                                        raw.append((s, s + d))
        if isinstance(data.get('events'), list):
            for ev in data['events']:
                if isinstance(ev, dict) and ('preset' not in ev or is_dudu(ev)):
                    handle_notes([ev])
        if isinstance(data.get('windows'), list) and not raw:
            for w in data['windows']:
                if isinstance(w, (list, tuple)) and len(w) == 2:
                    raw.append((float(w[0]), float(w[1])))

    return merge_windows(raw, merge_gap=merge_gap)


def probe_video_size(path: Path) -> Tuple[int, int, float]:
    out = subprocess.check_output([
        'ffprobe', '-v', 'error',
        '-select_streams', 'v:0',
        '-show_entries', 'stream=width,height:format=duration',
        '-of', 'json', str(path),
    ]).decode('utf-8')
    j = json.loads(out)
    st = j['streams'][0]
    return int(st['width']), int(st['height']), float(j['format']['duration'])


def build_position_expr(pos: str, margin_x: int, margin_top: int, margin_bottom: int, bounce_bpm: float) -> Tuple[str, str]:
    if pos == 'bottom-right':
        x_expr = f'W-w-{margin_x}'
        y_base = f'H-h-{margin_bottom}'
    elif pos == 'bottom-left':
        x_expr = f'{margin_x}'
        y_base = f'H-h-{margin_bottom}'
    elif pos == 'top-right':
        x_expr = f'W-w-{margin_x}'
        y_base = f'{margin_top}'
    elif pos == 'top-left':
        x_expr = f'{margin_x}'
        y_base = f'{margin_top}'
    elif pos == 'center':
        x_expr = '(W-w)/2'
        y_base = '(H-h)/2'
    else:
        raise ValueError(f'Unknown pos: {pos}')
    if bounce_bpm > 0.0:
        freq = bounce_bpm / 60.0
        # Slight upward bounce synced to beat
        y_expr = f'{y_base}-abs(sin(PI*{freq:.6f}*t))*14'
    else:
        y_expr = y_base
    return x_expr, y_expr


def main() -> int:
    ap = argparse.ArgumentParser(description='Overlay animated Otto suona clip synced to otto_dudu segments.')
    ap.add_argument('--video', required=True, help='Input video path')
    ap.add_argument('--out', required=True, help='Output video path')
    ap.add_argument('--windows', default='', help='Comma-separated active intervals in seconds, e.g. "12.0-18.5,64.0-72.0"')
    ap.add_argument('--dudu-json', default='', help='Arrangement/events JSON containing otto_dudu active times')
    ap.add_argument('--merge-gap', type=float, default=0.6, help='Merge nearby dudu windows separated by <= gap seconds')
    ap.add_argument('--asset', default=str(DEFAULT_ASSET), help='Overlay clip (default: assets/suona/suona_alpha_loop.webm)')
    ap.add_argument('--pos', choices=['bottom-right', 'top-right', 'bottom-left', 'top-left', 'center'], default='bottom-right')
    ap.add_argument('--scale', type=float, default=0.30, help='Overlay height as fraction of output video height')
    ap.add_argument('--margin-x', type=int, default=36)
    ap.add_argument('--margin-top', type=int, default=36)
    ap.add_argument('--margin-bottom', type=int, default=110, help='Clear bottom karaoke lyric zone (720p default)')
    ap.add_argument('--bounce-bpm', type=float, default=0.0, help='Optional BPM-synced vertical bounce')
    ap.add_argument('--mirror', action='store_true', help='Flip overlay horizontally')
    ap.add_argument('--chroma', default='', help='Optional hex chroma key color (e.g. 0x13FF08) when using raw GB mp4')
    ap.add_argument('--chroma-sim', type=float, default=0.28)
    ap.add_argument('--chroma-blend', type=float, default=0.08)
    ap.add_argument('--crf', type=int, default=20)
    a = ap.parse_args()

    vid = Path(a.video)
    out = Path(a.out)
    asset = Path(a.asset)
    if not vid.exists():
        raise SystemExit(f'Missing input video: {vid}')
    if not asset.exists():
        raise SystemExit(f'Missing suona asset: {asset}')

    wins: List[Tuple[float, float]] = []
    if a.windows:
        wins.extend(parse_windows(a.windows))
    if a.dudu_json:
        wins.extend(extract_dudu_windows(Path(a.dudu_json), merge_gap=a.merge_gap))
    wins = merge_windows(wins, merge_gap=a.merge_gap)
    if not wins:
        raise SystemExit('No active windows resolved; pass --windows "s-e,..." or --dudu-json <file>')

    _, vh, vdur = probe_video_size(vid)
    target_h = max(32, int(round(vh * a.scale / 2.0) * 2))

    # Build overlay filter chain
    ov_chain = []
    if a.chroma:
        hex_c = a.chroma if a.chroma.startswith('0x') else f'0x{a.chroma.lstrip("#")}'
        ov_chain.append(f'chromakey={hex_c}:{a.chroma_sim}:{a.chroma_blend}')
        ov_chain.append('despill=type=green:mix=0.6:expand=0.0')
    ov_chain.append('format=yuva420p')
    if a.mirror:
        ov_chain.append('hflip')
    ov_chain.append(f'scale=-2:{target_h}')
    ov_filters = ','.join(ov_chain)

    enable_expr = '+'.join(f'between(t,{s:.4f},{e:.4f})' for s, e in wins)
    x_expr, y_expr = build_position_expr(a.pos, a.margin_x, a.margin_top, a.margin_bottom, a.bounce_bpm)

    # IMPORTANT: put -c:v libvpx-vp9 before VP9 alpha input so ffmpeg decodes alpha plane!
    input_args = []
    if asset.suffix.lower() == '.webm':
        input_args.extend(['-c:v', 'libvpx-vp9'])
    input_args.extend(['-stream_loop', '-1', '-i', str(asset)])

    fc = f'[1:v]{ov_filters}[ov];[0:v][ov]overlay=x=\'{x_expr}\':y=\'{y_expr}\':shortest=1:enable=\'{enable_expr}\'[v]'
    cmd = [
        'ffmpeg', '-v', 'error', '-y',
        '-i', str(vid),
        *input_args,
        '-filter_complex', fc,
        '-map', '[v]', '-map', '0:a?',
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(a.crf), '-pix_fmt', 'yuv420p',
        '-c:a', 'copy',
        '-movflags', '+faststart',
        str(out),
    ]
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(cmd, check=True)
    print(f'wrote {out} (dur={vdur:.2f}s, windows={[(round(s,3), round(e,3)) for s, e in wins]}, scale_h={target_h})')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
