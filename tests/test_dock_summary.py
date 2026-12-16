import unittest
from datetime import date
from central_home import resumo_doca

class DockSummaryTests(unittest.TestCase):
    def test_same_operational_day_all_shifts_and_both_directions(self):
        def consultar(dia,turno):
            self.assertEqual((dia,turno),('2026-12-16','Todos'))
            return {'Recebimento':{'paletes':77},'Carregamento':{'paletes':70}}
        self.assertEqual(resumo_doca(consultar,date(2026,12,16)),
                         '147 paletes na doca · 77 entrada / 70 saída')

    def test_failure_is_not_shown_as_zero(self):
        def consultar(*args):
            raise ConnectionError()
        self.assertEqual(resumo_doca(consultar,date(2026,12,16)),'Doca: consulta indisponível')
