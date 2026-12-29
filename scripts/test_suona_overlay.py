# -*- coding: utf-8 -*-
"""Offline unit test for scripts/suona_overlay.py."""
from __future__ import annotations
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np
import cv2

SCRIPT = Path(__file__).resolve().with_name('suona_overlay.py')


class SuonaOverlayTests(unittest.TestCase):
    def test_windows_and_dudu_json_overlay(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            src = d / 'base.mp4'
            out = d / 'out.mp4'
            # 3s 640x360 dark-blue synthetic clip + silent audio
            subprocess.run([
                'ffmpeg', '-v', 'error', '-y',
                '-f', 'lavfi', '-i', 'color=c=0x102040:s=640x360:d=3.0:r=25',
                '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo',
                '-t', '3.0', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-shortest', str(src),
            ], check=True)
            arr = d / 'zoo_score.json'
            arr.write_text(json.dumps({
                'bpm': 120,
                'tracks': [
                    {'preset': 'otto_dudu', 'notes': [{'beat': 2, 'dur_beats': 2}]},  # 1.0 - 2.0s
                    {'preset': 'xuandog_aha', 'notes': [{'beat': 0, 'dur_beats': 2}]},  # ignored
                ],
            }), encoding='utf8')
            subprocess.run([
                sys.executable, str(SCRIPT),
                '--video', str(src),
                '--dudu-json', str(arr),
                '--scale', '0.35',
                '--margin-bottom', '50',
                '--bounce-bpm', '120',
                '--out', str(out),
            ], check=True)
            self.assertTrue(out.exists() and out.stat().st_size > 5000)

            cap = cv2.VideoCapture(str(out))
            self.assertTrue(cap.isOpened())
            fps = cap.get(cv2.CAP_PROP_FPS)
            n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            dur = n / max(fps, 1.0)
            self.assertAlmostEqual(dur, 3.0, delta=0.15)

            def frame_diff_from_bg(sec: float) -> float:
                cap.set(cv2.CAP_PROP_POS_MSEC, sec * 1000.0)
                ok, fr = cap.read()
                self.assertTrue(ok)
                bg = np.array([0x40, 0x20, 0x10], dtype=np.float32)  # BGR
                return float(np.mean(np.abs(fr.astype(np.float32) - bg)))

            d_before = frame_diff_from_bg(0.4)
            d_active = frame_diff_from_bg(1.5)
            d_after = frame_diff_from_bg(2.6)
            cap.release()
            # Active window [1.0, 2.0] must clearly display the suona overlay; outside must stay flat bg
            self.assertLess(d_before, 4.0)
            self.assertGreater(d_active, 3.5)
            self.assertLess(d_after, 4.0)


if __name__ == '__main__':
    unittest.main()
