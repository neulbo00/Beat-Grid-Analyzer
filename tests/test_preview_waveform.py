import unittest

from beatgrid.preview import _waveform_column_range


class PreviewWaveformMappingTests(unittest.TestCase):
    def test_columns_cover_all_bins_without_gaps(self):
        ranges = [
            _waveform_column_range(10, 4, column)
            for column in range(4)
        ]
        self.assertEqual(ranges[0][0], 0)
        self.assertEqual(ranges[-1][1], 10)
        self.assertEqual(
            [index for start, end in ranges for index in range(start, end)],
            list(range(10)),
        )

    def test_more_pixels_than_bins_reuses_non_empty_bin_ranges(self):
        ranges = [
            _waveform_column_range(3, 5, column)
            for column in range(5)
        ]
        self.assertTrue(all(end > start for start, end in ranges))
        self.assertTrue(all(0 <= start < 3 for start, _end in ranges))
        self.assertTrue(all(end <= 3 for _start, end in ranges))

    def test_invalid_column_or_empty_dimensions_return_empty_range(self):
        self.assertEqual(_waveform_column_range(0, 10, 0), (0, 0))
        self.assertEqual(_waveform_column_range(10, 0, 0), (0, 0))
        self.assertEqual(_waveform_column_range(10, 5, -1), (0, 0))
        self.assertEqual(_waveform_column_range(10, 5, 5), (0, 0))


if __name__ == "__main__":
    unittest.main()
