import unittest
from central_home import resumo_estoque

class StockSummaryTests(unittest.TestCase):
    def test_weight_is_converted_from_recorded_kg(self):
        self.assertEqual(resumo_estoque([{'p':100,'kg':123450},{'p':50,'kg':100000}],'p','kg','recebidos'),
                         '150 paletes recebidos · 223,4 t')

    def test_missing_weight_is_not_estimated_from_pallets(self):
        self.assertEqual(resumo_estoque([{'p':100,'kg':None}],'p','kg','abastecidos'),
                         '100 paletes abastecidos · Peso não informado')
