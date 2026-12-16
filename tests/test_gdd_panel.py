import unittest
from gdd_panel import presenca_consolidada

class GDDTests(unittest.TestCase):
    def test_weighted_presence_uses_scheduled_absences(self):
        p=presenca_consolidada([dict(headcount=20,ferias=2,afastamentos=1,folgas=2,ausencias=1,atestados=2),
                               dict(headcount=85)])
        self.assertEqual(p['efetivo'],100)
        self.assertEqual(p['presentes'],97)
        self.assertEqual(p['absenteismo'],3)

    def test_missing_invalid_and_zero_denominator(self):
        self.assertIsNone(presenca_consolidada([]))
        self.assertIsNone(presenca_consolidada([dict(headcount=0),dict(headcount=10)])['absenteismo'])
        for r in [dict(headcount=-1),dict(headcount=2,ausencias=3),dict(headcount=1.5)]:
            with self.assertRaises(ValueError):
                presenca_consolidada([r])
