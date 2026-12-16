import ast
import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch

class IntegrationAllShiftsTests(unittest.TestCase):
    def test_all_shifts_preserves_each_trip_team_and_exact_filter(self):
        tree=ast.parse(Path('app.py').read_text(encoding='utf-8-sig'))
        function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='consultar_fluxo_transbordos')
        function.decorator_list=[]
        context={'headers_integracao_vira':lambda:{},'nome_turno':str}
        exec(compile(ast.Module(body=[function],type_ignores=[]),'integration','exec'),context)
        rows=[dict(id='a',data_operacional='2026-12-16',turno='A',tipo='Recebimento',paletes=5),
              dict(id='b',data_operacional='2026-12-16',turno='B',tipo='Carregamento',paletes=7),
              dict(id='other-date',data_operacional='2026-12-17',turno='B',tipo='Carregamento',paletes=99)]
        for shift,expected in [('Todos',2),('B',1)]:
            with patch('urllib.request.urlopen',return_value=io.StringIO(json.dumps(rows))):
                result=context['consultar_fluxo_transbordos']('2026-12-16',shift)
            self.assertEqual(len(result['detalhes']),expected)
            self.assertEqual(result['detalhes'][-1]['Turno'],'B')
            self.assertEqual(result['Carregamento']['paletes'],7)
