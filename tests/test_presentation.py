import unittest
from presentation import nome_lider, nome_turno

class PresentationTests(unittest.TestCase):
    def test_leaders_use_two_names_without_changing_source(self):
        original='ALAN MACHADO DO NASCIMENTO'
        self.assertEqual(nome_lider(original),'Alan Machado')
        self.assertEqual(original,'ALAN MACHADO DO NASCIMENTO')
        self.assertEqual(nome_lider('GUILHERME DE ARAUJO PEREIRA SILVA'),'Guilherme Silva')
        self.assertEqual(nome_lider('FRANCISCO FERREIRA CARNEIRO JUNIOR'),'Francisco Carneiro')
        self.assertEqual(nome_lider('LUCIANO ALVES DA SILVA JUNIOR'),nome_lider('LUCIANO ALVES'))

    def test_team_labels_keep_stock_teams_distinct_and_are_idempotent(self):
        for code in 'ABCD':
            self.assertEqual(nome_turno(code),'2x2 '+code)
            self.assertEqual(nome_turno(nome_turno(code)),'2x2 '+code)
        self.assertEqual(nome_turno('2X2 1A'),'2x2 1A')
        self.assertNotEqual(nome_turno('2X2 1A'),nome_turno('2X2 2A'))
