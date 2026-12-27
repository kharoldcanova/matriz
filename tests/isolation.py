"""Aislamiento real con bubblewrap en un temporal desechable (sin modelos ni red).

Si no hay bwrap, se omiten: la cadena de Pruebas sin bwrap se detiene antes
(fallo seguro), así que sin bwrap no se declara aislamiento alguno.
"""
import os, shutil, subprocess as sp, tempfile, unittest
from pathlib import Path
from unittest.mock import Mock, patch

os.environ.pop('MATRIZ_SANDBOX_RW', None)  # Sin salidas extra en esta prueba.
source = (Path(__file__).resolve().parents[1] / 'setup-matriz.sh').read_text()
code = source.split('\nSETUP\n', 1)[1].rsplit('\nMATRIZ\n', 1)[0]
app = {'__name__': 'matriz_test'}
exec(compile(code, 'matriz', 'exec'), app)

BWRAP = shutil.which('bwrap')


@unittest.skipUnless(BWRAP, 'bubblewrap no disponible: no se puede probar aislamiento')
class Sandbox(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.ws = base / 'ws'; self.main = base / 'main'
        self.ws.mkdir(); self.main.mkdir()
        (self.main / 'secret.txt').write_text('secreto\n')
        (self.ws / 'escape').symlink_to(self.main)
        patcher = patch.dict(app, worker=self.ws); patcher.start(); self.addCleanup(patcher.stop)
        self.addCleanup(self.tmp.cleanup)

    def run_sandbox(self, writable, script):
        prefix, scratch = app['sandbox_wrap'](writable, binary='bash')
        self.assertIsNotNone(prefix)
        try:
            return sp.run([*prefix, 'bash', '-c', script], capture_output=True, text=True, timeout=30)
        finally:
            app['cleanup_sandbox'](scratch)

    def test_readonly_workspace_and_outside_denied(self):
        done = self.run_sandbox(False,
            'echo x > code.py 2>/dev/null; echo ws:$?; '
            'echo x > escape/secret.txt 2>/dev/null; echo symlink:$?; '
            'echo x > ../main/secret.txt 2>/dev/null; echo parent:$?; '
            'echo x > /usr/evil.$$ 2>/dev/null; echo usr:$?')
        out = dict(line.split(':') for line in done.stdout.splitlines() if ':' in line)
        self.assertEqual(out, {'ws': '1', 'symlink': '1', 'parent': '1', 'usr': '1'}, done.stdout + done.stderr)
        self.assertEqual((self.main / 'secret.txt').read_text(), 'secreto\n')
        self.assertFalse((self.ws / 'code.py').exists())

    def test_writable_workspace_but_no_escape(self):
        done = self.run_sandbox(True,
            'echo ok > ok.txt && echo ws:0 || echo ws:1; '
            'echo x > escape/secret.txt 2>/dev/null; echo symlink:$?; '
            'echo x > ../main/secret.txt 2>/dev/null; echo parent:$?')
        self.assertIn('ws:0', done.stdout)
        self.assertIn('symlink:1', done.stdout); self.assertIn('parent:1', done.stdout)
        self.assertEqual((self.ws / 'ok.txt').read_text(), 'ok\n')
        self.assertEqual((self.main / 'secret.txt').read_text(), 'secreto\n')

    def test_sensitive_read_denied(self):
        secret = Path(self.tmp.name) / 'main' / 'secret.txt'
        done = self.run_sandbox(True,
            f'cat {secret} 2>/dev/null; echo abs:$?; '
            'cat ../main/secret.txt 2>/dev/null; echo parent:$?; '
            'cat escape/secret.txt 2>/dev/null; echo symlink:$?; '
            'cat ~/.ssh/id_rsa 2>/dev/null; echo ssh:$?; '
            'echo bien > ok.txt && echo ws:0')
        self.assertIn('abs:1', done.stdout); self.assertIn('parent:1', done.stdout)
        self.assertIn('symlink:1', done.stdout); self.assertIn('ssh:1', done.stdout)
        self.assertIn('ws:0', done.stdout); self.assertNotIn('secreto', done.stdout)

    def test_unsafe_extras_rejected(self):
        home = Path.home()
        for raw in (str(home), '/etc', '/tmp/../etc', str(home / '.ssh')):
            with patch.dict(os.environ, MATRIZ_SANDBOX_RW=raw):
                with self.assertRaises(SystemExit):
                    app['sandbox_wrap'](True, binary='bash')
        link = Path(self.tmp.name) / 'linkdir'; real = Path(self.tmp.name) / 'realdir'
        real.mkdir(); link.symlink_to(real)
        with patch.dict(os.environ, MATRIZ_SANDBOX_RW=str(link)):
            with self.assertRaises(SystemExit):
                app['sandbox_wrap'](True, binary='bash')

    def test_extra_validated_dir_writable(self):
        extra = Path(self.tmp.name) / 'logs'; extra.mkdir()
        with patch.dict(os.environ, MATRIZ_SANDBOX_RW=str(extra)):
            prefix, scratch = app['sandbox_wrap'](False, binary='bash')
        try:
            done = sp.run([*prefix, 'bash', '-c', f'echo x > {extra}/a.txt && echo extra:0; echo y > code.py 2>/dev/null; echo ws:$?'],
                          capture_output=True, text=True, timeout=30)
        finally:
            app['cleanup_sandbox'](scratch)
        self.assertIn('extra:0', done.stdout); self.assertIn('ws:1', done.stdout)
        self.assertTrue((extra / 'a.txt').exists()); self.assertFalse((self.ws / 'code.py').exists())

    def test_verified_command_real_exit_code(self):
        argv=['python3','-I','-m','doctest','-v','case.txt']
        approval=app['test_invocation'](argv)
        extra=Path(self.tmp.name)/'logs'
        extra.mkdir()
        (self.ws/'case.txt').write_text(
            '>>> import os, pathlib\n'
            '>>> os.access(".", os.W_OK)\nFalse\n'
            f'>>> pathlib.Path({str(extra)!r}).exists()\nFalse\n'
            '>>> os.access(os.environ["TMPDIR"], os.W_OK)\nTrue\n')
        with patch.dict(os.environ,MATRIZ_SANDBOX_RW=str(extra)):
            rc,output=app['run_test_command'](argv,approval)
            self.assertEqual(rc,0,output)
            self.assertIn('4 passed',output)
            (self.ws/'case.txt').write_text('>>> 1 + 1\n3\n')
            self.assertEqual(app['run_test_command'](argv,approval)[0],1)


class Authorization(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws=Path(tmp.name)
        patcher=patch.dict(app,worker=self.ws)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.argv=['python3','-I','-m','unittest','case']

    def test_exact_command_and_directory(self):
        approval=app['test_invocation'](self.argv)
        self.assertEqual(approval,(('/usr/bin/python3',*self.argv[1:]),self.ws))
        with patch.dict(app,sandbox_wrap=Mock()) as runtime:
            for changed in (self.argv[:-1]+['other'], ['/bin/python3',*self.argv[1:]],
                            ['python3','--version'], ['sh','case'],[*self.argv,'&&','true']):
                self.assertIsNone(app['run_test_command'](changed,approval)[0])
            with patch.dict(app,worker=self.ws.parent):
                self.assertIsNone(app['run_test_command'](self.argv,approval)[0])
            runtime['sandbox_wrap'].assert_not_called()

    def test_no_authority_from_text_or_auto(self):
        import contextlib, io
        command='COMANDO: '+' '.join(self.argv)
        for report in ('COMANDO: python3 --version',command,command+' && true',command+'\ntrue'):
            with self.subTest(report=report), patch.dict(app,execute=Mock(return_value=report),
                    validate=Mock(),tree_snapshot=Mock(return_value=''),run_test_command=Mock(),
                    confirm=Mock(return_value=False)), contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit):
                    app['run_steps']({'test':'fake'},'Documentar python3 y '+command,True,(),None)
                app['run_test_command'].assert_not_called()
                self.assertEqual(app['confirm'].call_count,int(report==command))

    def test_claim_without_runner_counts_stops_review(self):
        import contextlib, io
        with patch.dict(app,execute=Mock(return_value='1 passed\nCOMANDO: '+' '.join(self.argv)),
                        validate=Mock(),tree_snapshot=Mock(return_value=''),tracked_snapshot=Mock(return_value=''),
                        confirm=Mock(return_value=True),run_test_command=Mock(return_value=(0,''))), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaisesRegex(SystemExit,'Sin recuento verificable'):
                app['run_steps']({'test':'fake','revisar':'fake'},'Documentar python3',True,(),None)
            app['confirm'].assert_called_once()
            self.assertIn(str(self.ws),app['confirm'].call_args.args[1])
            app['run_test_command'].assert_called_once_with(self.argv,app['test_invocation'](self.argv))
            self.assertEqual(app['execute'].call_count,1)

    def test_target_outside_workspace(self):
        (self.ws/'link').symlink_to(self.ws.parent)
        self.assertIsNone(app['test_invocation'](self.argv[:-1]+['link/case.py']))


if __name__ == '__main__':
    unittest.main()
