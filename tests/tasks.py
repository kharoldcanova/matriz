"""Pruebas sin modelos, procesos de OpenCode ni configuración del usuario."""
import contextlib, io, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

source=(Path(__file__).resolve().parents[1]/'setup-matriz.sh').read_text()
code=source.split('\nSETUP\n',1)[1].rsplit('\nMATRIZ\n',1)[0]
app={'__name__':'matriz_test'}
exec(compile(code,'matriz','exec'),app)

class Explore(unittest.TestCase):
    def test_single_question(self):
        parse=app['explore_result']
        self.assertEqual(parse('TOTAL: 7\nPREGUNTA: ¿Qué? ¿Por qué?\nLISTO: texto'),('pregunta','¿Qué?',3))
        self.assertEqual(parse('Primero decidamos:\n¿Quién?\n¿Dónde?')[1],'¿Quién?')
        self.assertEqual(parse('LISTO: cero preguntas'),('listo','cero preguntas',3))

    def test_pair_and_limit(self):
        prompts=[]
        def fake(role,task,*args):
            prompts.append(task)
            if len(prompts)==1: return 'TOTAL: 1\nPREGUNTA: ¿Quién?\nPREGUNTA: ¿Cuándo?'
            return 'LISTO: solo lectores'
        out=io.StringIO()
        with patch.dict(app,execute=fake),patch('builtins.input',return_value='lectores'),contextlib.redirect_stdout(out):
            self.assertEqual(app['run_explore']('idea','modelo',(),None),'solo lectores')
        self.assertEqual(len(prompts),2)
        self.assertIn('¿Quién? → lectores',prompts[-1])
        self.assertIn('Ya no hagas preguntas',prompts[-1])
        self.assertNotIn('Cuándo',out.getvalue())

class Diagnostics(unittest.TestCase):
    def test_language_and_privacy(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'Cargo.lock').write_text('NO-COPIAR')
            (root/'src').mkdir()
            (root/'src'/'secreto.py').touch()
            (root/'package.json').symlink_to(root/'Cargo.lock')
            hints=app['project_hints'](root)
            self.assertEqual([x[0] for x in hints],['Python','Rust'])
            with patch.dict(app,worker=root): msg=app['version_context']()
            self.assertIn('Cargo.lock',msg)
            self.assertNotIn('NO-COPIAR',msg)
            self.assertNotIn('secreto',msg)

    def test_resource_advice(self):
        report=app['resource_report']
        hints=[('.NET','global.json','SDK')]
        self.assertIn('Microsoft Learn',report((10,6),16384,'auto',(),hints))
        self.assertNotIn('Microsoft Learn',report((10,6),16384,'local',(),hints))
        self.assertIn('16K',report((4,None),65536,'fijo',(),[]))
        self.assertNotIn('ajustada',report((None,None),8192,'auto',(),[]))

    def test_silence_is_not_idle_cpu(self):
        m=app['Meter']('test','ollama/test')
        m.start=10; m.state='activo'
        with patch('time.monotonic',return_value=140):
            self.assertEqual(m.silence(),130)
            m.event({'type':'step_start'})
            self.assertEqual(m.silence(),0)
        self.assertNotIn('CPU',m.resource_line())
        m.cpu=1.0
        self.assertIn('CPU CLI 1%',m.resource_line())

    def test_only_recognized_counts(self):
        parse=app['test_progress']
        for sample in ('src/1/20/file', '3/10 paquetes', '500 total', 'Test Suites: 3 passed, 3 total', '2 errors'):
            self.assertIsNone(parse(sample))
        self.assertIn('12/40',parse('Pruebas: 12/40'))
        self.assertIn('3/4',parse('Tests: 1 pending, 3 passed, 4 total'))
        self.assertIn('3/3',parse('1/3 tests\nTests  3 passed (3)'))
        self.assertIn('1/1',parse('15 passed\n1 passed in 0.1s'))
        self.assertIn('2/?',parse('Ran 2 tests in 0.03s'))

    def test_common_auth_values_not_shown(self):
        for command in ('curl -H "Authorization: Bearer secreto"', "TOKEN='mi secreto' pytest", 'cmd --password "otro secreto"'):
            label=app['tool_action']({'tool':'bash','state':{'input':{'command':command}}})
            self.assertNotIn('secreto',label)

class Scope(unittest.TestCase):
    plan='TAREA: Aviso | AC al 90% | umbral\nTAREA: Explore | una pregunta | diálogo'

    def test_scoped_spec(self):
        tasks=app['task_specs'](app['task_lines'](self.plan))
        self.assertEqual(len(tasks),2)
        self.assertNotIn('Explore',tasks[0])
        self.assertIn('AC-01: AC al 90%',tasks[0])
        self.assertIn('Prueba focalizada: umbral',tasks[0])
        self.assertFalse(app['task_specs'](['A | | test']))
        self.assertFalse(app['task_lines']('1. Leer\n2. Implementar\n3. Probar'))

    def test_cli_stops_before_build(self):
        calls=[]
        def fake(role,*args): calls.append(role); return self.plan
        with patch.dict(app,execute=fake,validate=lambda:None),contextlib.redirect_stdout(io.StringIO()):
            app['run_steps']({'plan':'fake','obrero':'fake'},'varias',True,(),None)
        self.assertEqual(calls,['plan'])

    def test_spec_is_not_silently_reduced(self):
        from unittest.mock import Mock
        ui=Mock(auto=True,jobs={'plan':app['Meter']('plan','fake')})
        with patch.dict(app,execute=lambda *args:self.plan,validate=lambda:None):
            app['run_steps']({'plan':'fake','obrero':'fake'},'--- ESPECIFICACIÓN ---\nAC-42',True,(),ui)
        self.assertEqual(ui.tasks,[])
        ui.confirm.assert_not_called()

if __name__=='__main__': unittest.main()
