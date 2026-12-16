"""Regression tests for BPM tempo-bin refinement.

librosa's beat_track reports only tempos whose period is a whole number of
analysis frames (a true 120 BPM click track comes back as 117.45 BPM).
refine_bpm() searches nearby BPM values for the beat grid that best aligns
with the percussive onset envelope. These synthetic tests check that the
refined value recovers the true tempo, that raw_bpm keeps the original
librosa value, and that manual BPM and degenerate inputs are untouched.
"""

import math
import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from beatgrid.analyzer import analyze, refine_bpm

SR = 22050


def click_track(bpm, duration=32.0, first=1.0):
    y = np.zeros(int(SR * duration), dtype=np.float32)
    t = np.arange(int(SR * 0.12)) / SR
    click = (np.sin(2 * math.pi * (110 - 40 * t) * t) * np.exp(-t * 16)).astype(
        np.float32
    )
    tt = np.arange(len(y)) / SR
    y += (0.07 * np.sin(2 * math.pi * 220 * tt)).astype(np.float32)
    beat = first
    count = 0
    while beat < duration - 0.1:
        start = int(beat * SR)
        end = min(len(y), start + len(click))
        y[start:end] += click[: end - start] * (1.0 if count % 4 == 0 else 0.65)
        beat += 60.0 / bpm
        count += 1
    return y


class RefineBpmTests(unittest.TestCase):
    def test_refines_quantized_tempo_toward_true_bpm(self):
        for true_bpm, detected in ((120.0, 117.45), (97.0, 95.70), (142.0, 143.55)):
            with self.subTest(true_bpm=true_bpm):
                refined = refine_bpm(click_track(true_bpm), SR, detected)
                self.assertLess(abs(refined - true_bpm), 0.5)
                self.assertLess(abs(refined - true_bpm), abs(detected - true_bpm))

    def test_silence_and_short_segments_fall_back(self):
        silence = np.zeros(SR * 16, dtype=np.float32)
        self.assertEqual(refine_bpm(silence, SR, 117.45), 117.45)
        short = click_track(120.0, duration=3.0)
        self.assertEqual(refine_bpm(short, SR, 117.45), 117.45)

    def test_invalid_inputs_fall_back(self):
        y = click_track(120.0)
        self.assertEqual(refine_bpm(y, 0, 117.45), 117.45)
        self.assertTrue(math.isnan(refine_bpm(y, SR, float("nan"))))

    def test_analyze_refines_automatic_bpm_but_preserves_raw(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "click120.wav"
            sf.write(path, click_track(120.0), SR)
            result = analyze(path)
        self.assertLess(abs(result.bpm - 120.0), 0.5)
        # raw_bpm remains the original quantized librosa estimate.
        self.assertGreater(abs(result.raw_bpm - 120.0), 1.0)

    def test_manual_bpm_is_never_overridden(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "click120.wav"
            sf.write(path, click_track(120.0), SR)
            result = analyze(path, bpm=100.0)
        self.assertEqual(result.bpm, 100.0)


if __name__ == "__main__":
    unittest.main()
