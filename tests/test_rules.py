import unittest
import numpy as np
from src.clean import fill_short_gaps
from src.common import twh_factor
from src.scrape import parse_years, clean_text


class Rules(unittest.TestCase):
    def test_gap_of_two_is_filled(self):
        self.assertEqual(list(fill_short_gaps([1, np.nan, np.nan, 4])[0]), [1, 2, 3, 4])

    def test_gap_of_three_and_edges_stay_empty(self):
        self.assertEqual(int(fill_short_gaps([np.nan, 1, np.nan, np.nan, np.nan, 5, np.nan])[1].sum()), 0)

    def test_units(self):
        self.assertEqual(twh_factor("BKWH"), 1.0)
        self.assertEqual(twh_factor("gwh"), 0.001)
        self.assertTrue(np.isnan(twh_factor("QBTU")))

    def test_text(self):
        self.assertEqual(clean_text("3,200 MW[12]"), "3,200 MW")
        self.assertEqual(parse_years("2010–15"), (2010, 2015))


if __name__ == "__main__":
    unittest.main()
