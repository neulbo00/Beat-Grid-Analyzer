import unittest

from beatgrid.audio_volume import volume_fraction


class AudioVolumeMappingTests(unittest.TestCase):
    def test_percentage_maps_to_qt_volume_fraction(self):
        self.assertEqual(volume_fraction(0), 0.0)
        self.assertEqual(volume_fraction(40), 0.4)
        self.assertEqual(volume_fraction(100), 1.0)

    def test_percentage_is_clamped_to_supported_range(self):
        self.assertEqual(volume_fraction(-10), 0.0)
        self.assertEqual(volume_fraction(110), 1.0)


if __name__ == "__main__":
    unittest.main()
