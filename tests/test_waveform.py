import tempfile
import unittest
from pathlib import Path

import numpy as np

from beatgrid.waveform import (
    build_waveform_envelope,
    load_waveform_cache,
    save_waveform_cache,
    waveform_cache_path,
)


class WaveformEnvelopeTests(unittest.TestCase):
    def test_known_impulses_keep_their_time_bins(self):
        samples = np.zeros(1000, dtype=np.float32)
        samples[250] = 1.0
        samples[470] = -0.75

        minimum, maximum, bin_duration = build_waveform_envelope(
            samples, sample_rate=1000, bins_per_second=10
        )

        self.assertEqual(bin_duration, 0.1)
        self.assertEqual(len(minimum), 10)
        self.assertAlmostEqual(float(maximum[2]), 1.0)
        self.assertAlmostEqual(float(minimum[4]), -0.75)
        self.assertAlmostEqual(float(maximum[4]), 0.0)

    def test_partial_final_bin_is_preserved_without_zero_padding(self):
        samples = np.zeros(1003, dtype=np.float32)
        samples[-1] = 0.4
        minimum, maximum, _bin_duration = build_waveform_envelope(
            samples, sample_rate=1000, bins_per_second=10
        )
        self.assertEqual(len(minimum), 11)
        self.assertAlmostEqual(float(maximum[-1]), 0.4)

    def test_empty_or_invalid_audio_is_rejected(self):
        with self.assertRaises(ValueError):
            build_waveform_envelope(np.array([], dtype=np.float32), 22050)
        with self.assertRaises(ValueError):
            build_waveform_envelope(np.array([0.0, np.nan]), 22050)

    def test_cache_round_trip_and_source_invalidation(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "sample.wav"
            source.write_bytes(b"source-audio")
            samples = np.zeros(2200, dtype=np.float32)
            samples[1100] = 0.8

            cache_path = save_waveform_cache(source, samples, 22050)
            self.assertTrue(cache_path.is_file())
            loaded = load_waveform_cache(source)
            self.assertIsNotNone(loaded)
            self.assertEqual(len(loaded["minimum"]), 10)
            self.assertAlmostEqual(
                float(np.max(loaded["maximum"])), 0.8, places=5
            )

            source.write_bytes(b"changed-source-audio")
            self.assertIsNone(load_waveform_cache(source))

    def test_corrupt_cache_is_ignored(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "sample.wav"
            source.write_bytes(b"source-audio")
            cache_path = waveform_cache_path(source)
            cache_path.parent.mkdir(parents=True)
            cache_path.write_bytes(b"not-an-npz-file")

            self.assertIsNone(load_waveform_cache(source))


if __name__ == "__main__":
    unittest.main()
