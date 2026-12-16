import json
from datetime import date, datetime, timedelta
from pathlib import Path
import subprocess
import unittest
from operational_rules import (contexto_2x2, turmas_2x2, janela, trabalha, situacao_passagem,
                               presenca, presenca_ponderada, headcount_vigente, liderancas_novas,
                               ciclo_operacional, liderancas_para_data, FUSO)

class CalendarTests(unittest.TestCase):
    def test_official_boundaries(self):
        cases = [('16T06:00','A','16'),('16T17:59','A','16'),('16T18:00','B','16'),
                 ('17T03:00','B','16'),('17T06:00','A','17'),('18T05:59','B','17'),
                 ('18T06:00','C','18'),('18T18:00','D','18'),('20T06:00','A','20')]
        for clock, turno, dia in cases:
            with self.subTest(clock=clock):
                self.assertEqual(contexto_2x2(datetime.fromisoformat('2026-12-'+clock+'-03:00')),
                                 {'turno':turno,'data':date(2026,12,int(dia))})
        with self.assertRaises(ValueError): contexto_2x2(datetime(2026,12,16,5,59,tzinfo=FUSO))
        with self.assertRaises(ValueError): contexto_2x2(datetime(2026,12,16,6))

    def test_python_and_vira_agree_through_leap_day(self):
        instants=[]
        day=date(2026,12,16)
        while day <= date(2028,3,2):
            for clock in ('06:00','17:59','18:00','23:59'):
                instants.append(f'{day.isoformat()}T{clock}:00-03:00')
            instants.append(f'{(day+timedelta(days=1)).isoformat()}T05:59:59-03:00')
            day += timedelta(days=1)
        module=Path(__file__).resolve().parents[2]/'transbordos-cda02'/'operational-time.js'
        script="const fs=require('fs'),{resolve}=require(process.argv[1]);console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,'utf8')).map(x=>resolve(x))));"
        results=json.loads(subprocess.run(['node','-e',script,str(module)],input=json.dumps(instants),
                                         text=True,capture_output=True,check=True).stdout)
        for instant, actual in zip(instants, results):
            expected=contexto_2x2(datetime.fromisoformat(instant))
            self.assertEqual(actual['turno'],expected['turno'],instant)
            self.assertEqual(actual['data'],expected['data'].isoformat(),instant)

    def test_status_waits_for_shift_end_and_respects_rest(self):
        day=date(2026,12,16)
        for clock, expected in [('05:59','Aguardando início'),('06:00','Em andamento'),('17:59','Em andamento'),('18:00','Pendente')]:
            self.assertEqual(situacao_passagem(day,'A',datetime.fromisoformat('2026-12-16T'+clock+'-03:00')),expected)
        self.assertEqual(situacao_passagem(day,'C',datetime(2026,12,17,8,tzinfo=FUSO)),'Folga programada')
        self.assertEqual(situacao_passagem(day,'B',datetime(2026,12,17,5,59,tzinfo=FUSO)),'Em andamento')
        self.assertEqual(situacao_passagem(day,'B',datetime(2026,12,17,6,tzinfo=FUSO)),'Pendente')
        self.assertEqual(situacao_passagem(day,'A',datetime(2026,12,16,18,tzinfo=FUSO),True),'Concluída')

    def test_5x2_weekend_exceptions_and_old_t3(self):
        self.assertFalse(trabalha(date(2026,12,19),'T1'))
        self.assertFalse(trabalha(date(2026,12,20),'T3'))
        self.assertTrue(trabalha(date(2026,12,19),'T1',{date(2026,12,19):True}))
        self.assertEqual(janela(date(2026,12,16),'T1')[1].strftime('%H:%M'),'15:24')
        self.assertEqual(janela(date(2026,12,16),'T2')[1].strftime('%H:%M'),'23:44')
        old=janela(date(2026,12,15),'T3')
        self.assertEqual(old[0].strftime('%H:%M'),'22:35')
        self.assertEqual(old[1],datetime(2026,12,16,6,18,tzinfo=FUSO))
        self.assertEqual(ciclo_operacional(date(2026,12,15),'T3','CDA 01 - Separação'),date(2026,12,16))
        self.assertEqual(ciclo_operacional(date(2026,12,16),'B','CDA 01 - Carregamento'),date(2026,12,16))

class PresenceTests(unittest.TestCase):
    def test_scheduled_absences_are_removed_before_unplanned(self):
        actual=presenca(20,ferias=2,afastamentos=1,folgas=2,faltas=1,atestados=2)
        self.assertEqual(actual['efetivo'],15)
        self.assertEqual(actual['presentes'],12)
        self.assertEqual(actual['absenteismo'],20)

    def test_invalid_numbers_and_zero_denominator(self):
        for values in [dict(headcount=-1),dict(headcount=2,ferias=3),dict(headcount=2,faltas=3),dict(headcount=2.5),dict(headcount=True)]:
            with self.assertRaises(ValueError): presenca(**values)
        self.assertIsNone(presenca(0)['absenteismo'])

    def test_weighted_and_unique(self):
        self.assertEqual(presenca_ponderada([('A',dict(headcount=10,faltas=1)),('B',dict(headcount=90,faltas=0))]),1)
        with self.assertRaises(ValueError): presenca_ponderada([('A',dict(headcount=10)),('A',dict(headcount=10))])
        self.assertIsNone(presenca_ponderada([]))

    def test_headcount_is_validated_and_effective_dated(self):
        configs=[dict(equipe='C',inicio=date(2026,12,16),fim=date(2027,1,1),validado=True,headcount=12),
                 dict(equipe='C',inicio=date(2027,1,1),fim=None,validado=True,headcount=13),
                 dict(equipe='A',inicio=date(2026,12,16),validado=False,headcount=12)]
        self.assertEqual(headcount_vigente(configs,'C',date(2026,12,31)),12)
        self.assertEqual(headcount_vigente(configs,'C',date(2027,1,1)),13)
        self.assertIsNone(headcount_vigente(configs,'A',date(2026,12,16)))
        with self.assertRaises(ValueError): headcount_vigente(configs+[configs[0]],'C',date(2026,12,16))

    def test_stock_leadership_is_preserved(self):
        stock={'ANILSON APARECIDO PEDROSO':dict(operacao='Estoque',turno='2X2 2A',supervisor='Wagner'),
               'JOHN':dict(operacao='Estoque',turno='2X2 2B',supervisor='Wagner')}
        result=liderancas_novas(stock)
        self.assertEqual(result['MÁRIO GODOY'],stock['ANILSON APARECIDO PEDROSO'])
        self.assertEqual(result['JOHN'],stock['JOHN'])
        self.assertIn('ANILSON APARECIDO PEDROSO',stock)
        self.assertEqual(result['ALAN MACHADO DO NASCIMENTO']['turno'],'C')
        self.assertEqual(result['WESLEY VITOR RODRIGUES']['turno'],'C')
        self.assertEqual(result['ALISON RIBEIRO DE OLIVEIRA']['escala'],'5x2')

    def test_late_old_passage_keeps_old_leader_and_shift(self):
        legacy={'ALAN MACHADO DO NASCIMENTO':('CDA 02','Francisco','T2'),
                'ANILSON APARECIDO PEDROSO':('Estoque','Wagner','2X2 2A'),
                'JOHN':('Estoque','Wagner','2X2 2B')}
        old=liderancas_para_data(date(2026,12,15),legacy)
        new=liderancas_para_data(date(2026,12,16),legacy)
        self.assertEqual(old['ALAN MACHADO DO NASCIMENTO']['turno'],'T2')
        self.assertEqual(new['ALAN MACHADO DO NASCIMENTO']['turno'],'C')
        self.assertEqual(new['MÁRIO GODOY']['turno'],'2X2 2A')
        self.assertEqual(new['JOHN']['turno'],old['JOHN']['turno'])

if __name__=='__main__': unittest.main()

class EditShiftTests(unittest.TestCase):
    def test_new_teams_are_available_only_in_migrated_operations(self):
        from operational_rules import turnos_edicao
        for operation in ('CDA 02', 'CDA 01 - Carregamento'):
            self.assertEqual(turnos_edicao(operation), ['T1','T2','T3','A','B','C','D'])
        self.assertEqual(turnos_edicao('CDA 01 - Separação'), ['T1','T2','T3'])
        self.assertEqual(turnos_edicao('Estoque'), ['2X2 1A','2X2 1B','2X2 2A','2X2 2B'])

    def test_original_code_is_preserved_without_duplicates(self):
        from operational_rules import turnos_edicao
        self.assertEqual(turnos_edicao('CDA 02', 'C').count('C'), 1)
        self.assertIn('LEGADO', turnos_edicao('Estoque', 'LEGADO'))

class PanelShiftTests(unittest.TestCase):
    def test_panel_uses_working_pair_and_keeps_registered_legacy_codes(self):
        from operational_rules import turnos_painel
        self.assertEqual(turnos_painel(date(2026,12,16)), ['T1','T2','T3','A','B'])
        self.assertEqual(turnos_painel(date(2026,12,18), incluir_5x2=False), ['C','D'])
        self.assertEqual(turnos_painel(date(2026,12,15)), ['T3','T1','T2'])
        self.assertEqual(turnos_painel(date(2026,12,18), ['T2','C'], False), ['C','D','T2'])

class PassageStatusPanelTests(unittest.TestCase):
    def test_night_is_in_progress_and_rest_team_is_not_pending(self):
        from operational_rules import quadro_passagens_2x2
        rows=quadro_passagens_2x2(date(2026,12,16),'CDA 02',['A'],
                                datetime.fromisoformat('2026-12-17T02:00:00-03:00'))
        states={r['Turma']:r['Situação'] for r in rows}
        self.assertEqual(states, {'A':'Concluída','B':'Em andamento','C':'Folga programada','D':'Folga programada'})
        rows=quadro_passagens_2x2(date(2026,12,16),'CDA 02',['A'],
                                datetime.fromisoformat('2026-12-17T06:00:00-03:00'))
        self.assertEqual(rows[1]['Situação'], 'Pendente')

    def test_other_operations_and_legacy_dates_do_not_get_2x2_status(self):
        from operational_rules import quadro_passagens_2x2
        now=datetime(2026,12,17,8,tzinfo=FUSO)
        self.assertEqual(quadro_passagens_2x2(date(2026,12,15),'CDA 02',[],now), [])
        self.assertEqual(quadro_passagens_2x2(date(2026,12,16),'Estoque',[],now), [])

class HeadcountConfigurationTests(unittest.TestCase):
    def test_invalid_approved_configuration_is_rejected(self):
        base=dict(equipe='C', validado=True, inicio=date(2026,12,16), headcount=12)
        for patch in [dict(headcount=-1),dict(headcount=True),dict(headcount=12.5),
                      dict(validado='sim'),dict(fim=date(2026,12,15)),
                      dict(fim=date(2026,12,16)),dict(inicio='2026-12-16')]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                headcount_vigente([{**base,**patch}], 'C', date(2026,12,18))

    def test_unapproved_values_are_not_used_and_zero_is_explicit(self):
        base=dict(equipe='C', inicio=date(2026,12,16), headcount=0)
        self.assertIsNone(headcount_vigente([{**base,'validado':False}], 'C', date(2026,12,18)))
        self.assertEqual(headcount_vigente([{**base,'validado':True}], 'C', date(2026,12,18)), 0)

    def test_overlapping_future_periods_are_rejected_before_they_take_effect(self):
        configs=[
            dict(equipe='C',validado=True,inicio=date(2027,1,1),fim=date(2027,3,1),headcount=12),
            dict(equipe='C',validado=True,inicio=date(2027,2,1),headcount=13)]
        with self.assertRaises(ValueError):
            headcount_vigente(configs, 'C', date(2026,12,18))
