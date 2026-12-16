import unittest
from datetime import date
from unittest.mock import patch
from headcount_ui import mostrar_configuracao_headcount

def setUpModule():
    global listar_patch
    listar_patch=patch('headcount_ui.listar_headcounts', return_value=[])
    listar_patch.start()

def tearDownModule():
    listar_patch.stop()

class FakeUI:
    def __init__(self, submit=True, confirm=True):
        self.submit,self.confirm,self.messages=submit,confirm,[]
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def expander(self,*args,**kwargs): return self
    def form(self,*args,**kwargs): return self
    def caption(self,*args): pass
    def selectbox(self,*args,**kwargs): return 'C'
    def date_input(self,*args,**kwargs): return kwargs['value']
    def number_input(self,*args,**kwargs): return 12
    def text_input(self,*args,**kwargs): return 'Responsável'
    def text_area(self,*args,**kwargs): return 'Validação oficial'
    def checkbox(self,*args,**kwargs): return self.confirm
    def form_submit_button(self,*args): return self.submit
    def error(self,text): self.messages.append(('error',text))
    def success(self,text): self.messages.append(('success',text))

class HeadcountFormTests(unittest.TestCase):
    def test_opening_or_unconfirmed_submit_does_not_write(self):
        for ui in (FakeUI(submit=False),FakeUI(confirm=False)):
            with patch('headcount_ui.gravar_headcount') as save:
                mostrar_configuracao_headcount(ui,lambda:None,'CDA 02',date(2026,12,16))
                save.assert_not_called()

    def test_confirmed_submit_saves_and_failure_is_not_reported_as_success(self):
        ui=FakeUI()
        with patch('headcount_ui.gravar_headcount',return_value=42) as save:
            mostrar_configuracao_headcount(ui,lambda:None,'CDA 02',date(2026,12,16))
            self.assertEqual(save.call_args.args[1:5],('CDA 02','C',date(2026,12,16),12))
            self.assertEqual(ui.messages[-1][0],'success')
        ui=FakeUI()
        with patch('headcount_ui.gravar_headcount',side_effect=ValueError('Vigência sobreposta')):
            mostrar_configuracao_headcount(ui,lambda:None,'CDA 02',date(2026,12,16))
            self.assertEqual(ui.messages,[('error','Vigência sobreposta')])

class PasswordlessHeadcountTests(unittest.TestCase):
    def test_confirmed_form_uses_declared_responsible_without_login(self):
        ui=FakeUI()
        with patch('headcount_ui.gravar_headcount',return_value=42) as save:
            mostrar_configuracao_headcount(ui,lambda:None,'CDA 02',date(2026,12,16))
            self.assertEqual(save.call_args.args[5], 'Responsável')
            self.assertEqual(ui.messages[-1][0], 'success')

    def test_missing_responsible_does_not_write(self):
        ui=FakeUI()
        ui.text_input=lambda *args,**kwargs: ''
        with patch('headcount_ui.gravar_headcount') as save:
            mostrar_configuracao_headcount(ui,lambda:None,'CDA 02',date(2026,12,16))
            save.assert_not_called()
            self.assertEqual(ui.messages[-1][0],'error')

class HeadcountListingFailureTests(unittest.TestCase):
    def test_missing_schema_or_failed_read_prevents_write(self):
        for result in (None, RuntimeError('offline')):
            ui=FakeUI()
            kwargs={'side_effect':result} if isinstance(result,Exception) else {'return_value':result}
            with patch('headcount_ui.listar_headcounts',**kwargs), patch('headcount_ui.gravar_headcount') as save:
                ui.info=lambda text:ui.messages.append(('info',text))
                mostrar_configuracao_headcount(ui,lambda:None,'CDA 02',date(2026,12,16))
                save.assert_not_called()
                self.assertIn(ui.messages[-1][0],('info','error'))
