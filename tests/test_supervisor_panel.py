import unittest
from datetime import date
import pandas as pd
from supervisor_panel import passagens_periodo, vagas_atuais, percentual_presenca, serie_cronologica


class SupervisorTests(unittest.TestCase):
    def test_graph_across_months_uses_real_dates(self):
        dados=pd.DataFrame([dict(data='2026-12-01',cargas=2),dict(data='2026-11-30',cargas=1),dict(data='2026-12-01',cargas=3)])
        serie=serie_cronologica(dados,'data',['cargas'])
        self.assertEqual(serie.index.strftime('%Y-%m-%d').tolist(),['2026-11-30','2026-12-01'])
        self.assertEqual(serie['cargas'].tolist(),[1,5])

    def test_separacao_ciclo_e_ultima_versao(self):
        dados=pd.DataFrame([
            dict(id=1,data='2026-12-15',operacao='CDA 01 - Separação',turno='T3'),
            dict(id=2,data='2026-12-15',operacao='CDA 01 - Separação',turno='T3'),
            dict(id=3,data='2026-12-16',operacao='CDA 01 - Separação',turno='T3'),
            dict(id=4,data='2026-12-16',operacao='CDA 02',turno='A')])
        r=passagens_periodo(dados,date(2026,12,16),date(2026,12,16))
        self.assertEqual(r['id'].tolist(),[2,4])
        self.assertEqual(set(r['Data_ciclo']),{date(2026,12,16)})

    def test_vaga_encerrada_nao_permanece_pelo_maximo(self):
        dados=pd.DataFrame([dict(id=1,operacao='CDA 02',turno='A',vagas_contratacao=3),
                            dict(id=2,operacao='CDA 02',turno='A',vagas_contratacao=0)])
        self.assertEqual(vagas_atuais(dados)['vagas_contratacao'].tolist(),[0])

    def test_presenca_sem_base_nao_representa_zero(self):
        self.assertIsNone(percentual_presenca(pd.DataFrame([dict(headcount=0)])))
        self.assertIsNone(percentual_presenca(pd.DataFrame([dict(headcount=2,ausencias=3)])))
        self.assertAlmostEqual(percentual_presenca(pd.DataFrame([dict(headcount=10,ausencias=1),dict(headcount=30,atestados=1)])),5)
