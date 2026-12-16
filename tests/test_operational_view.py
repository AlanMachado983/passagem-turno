import unittest
from datetime import date, datetime
from operational_rules import FUSO
from operational_view import equipes_do_dia


class OperationalViewTests(unittest.TestCase):
    legados = {'ANILSON PEDROSO': ('Estoque', 'WAGNER SANCHES', '2X2 2A')}

    def quadro(self, registros=(), dia=date(2026,12,16), hora=None):
        return equipes_do_dia(registros, dia, self.legados,
                             hora or datetime(2026,12,16,15,tzinfo=FUSO))

    def test_folga_nao_vira_pendencia(self):
        estados = {e['turno']: e['estado'] for e in self.quadro() if e['operacao']=='CDA 02'}
        self.assertEqual(estados, {'A':'Em andamento','B':'Aguardando início','C':'Folga programada','D':'Folga programada'})

    def test_registro_antigo_nao_aparece_como_atual(self):
        registros = [dict(id=1,data='2026-12-15',operacao='CDA 02',turno='T2',responsavel='ALAN MACHADO')]
        self.assertFalse(any(e['registro'] for e in self.quadro(registros)))

    def test_t3_separacao_e_da_vespera(self):
        registros = [dict(id=2,data='2026-12-15',operacao='CDA 01 - Separação',turno='T3',responsavel='ANDERSON ALMEIDA')]
        equipe = next(e for e in self.quadro(registros) if e['operacao']=='CDA 01 - Separação' and e['turno']=='T3')
        self.assertEqual(equipe['estado'],'Concluída')
        self.assertEqual(equipe['registro']['id'],2)

    def test_noturno_nao_fica_pendente_a_meia_noite(self):
        equipes = self.quadro(hora=datetime(2026,12,17,2,tzinfo=FUSO))
        self.assertEqual(next(e for e in equipes if e['operacao']=='CDA 02' and e['turno']=='B')['estado'],'Em andamento')

    def test_estoque_nao_recebe_escala_inventada(self):
        equipe = next(e for e in self.quadro() if e['operacao']=='Estoque')
        self.assertEqual(equipe['estado'],'Escala própria')
        self.assertEqual(equipe['turno'],'2X2 2A')

    def test_legacy_cda01_preserva_operacao(self):
        legados = {'ALISON OLIVEIRA':('CDA 01','ANDRE FORTUNATO','T1'),
                   'WESLEY RODRIGUES':('CDA 01','MARCIO SCHAFFER','T2')}
        equipes = equipes_do_dia([],date(2026,12,15),legados,datetime(2026,12,16,15,tzinfo=FUSO))
        self.assertEqual({e['operacao'] for e in equipes},{'CDA 01 - Separação','CDA 01 - Carregamento'})
