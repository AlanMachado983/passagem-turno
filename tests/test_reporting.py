import ast
from pathlib import Path
import unittest
import pandas as pd
from reporting import presenca_por_grupo


class ReportingTests(unittest.TestCase):
    def test_invalid_team_does_not_become_valid_consolidated_rate(self):
        dados=pd.DataFrame([dict(id=1,operacao='CDA 02',headcount=0,Efetivo=0,Ausencias_total=0),
                            dict(id=2,operacao='CDA 02',headcount=10,Efetivo=10,Ausencias_total=0)])
        self.assertTrue(pd.isna(presenca_por_grupo(dados,['operacao']).iloc[0]['Absenteísmo (%)']))

    def test_display_function_is_not_overwritten_by_a_table(self):
        tree=ast.parse((Path(__file__).parents[1]/'app.py').read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if isinstance(node,ast.Assign):
                self.assertFalse(any(isinstance(t,ast.Name) and t.id=='quadro' for t in node.targets))
