import unittest
from datetime import date
from central_home import registros_do_dia, absenteismo

class HomeTests(unittest.TestCase):
    def test_previous_t3_and_latest_record(self):
        rows=[dict(id=1,data=date(2026,12,15),turno='T3',operacao='CDA 01 - Separação'),
              dict(id=2,data=date(2026,12,16),turno='A',operacao='CDA 02'),
              dict(id=3,data=date(2026,12,16),turno='A',operacao='CDA 02')]
        self.assertEqual([r['id'] for r in registros_do_dia(rows,date(2026,12,16))],[1,3])

    def test_weighted_absence_and_missing_denominator(self):
        self.assertEqual(absenteismo([dict(headcount=10,ausencias=1),dict(headcount=90)]),1)
        for rows in ([],[dict(headcount=0)],[dict(headcount=2,ausencias=3)],[dict(headcount=-1)]):
            self.assertIsNone(absenteismo(rows))
