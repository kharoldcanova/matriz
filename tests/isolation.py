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


def track(worktree,*names):
    sp.run(['git','init','-q',str(worktree)],check=True)
    sp.run(['git','-C',str(worktree),'add','--',*names],check=True)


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
        proposal={'runner':'doctest','archivo':'case.txt'}
        extra=Path(self.tmp.name)/'logs'
        extra.mkdir()
        (self.ws/'case.txt').write_text(
            '>>> import os, pathlib, sys\n'
            '>>> os.access(".", os.W_OK)\nFalse\n'
            f'>>> os.readlink("/proc/self/ns/net") == {os.readlink("/proc/self/ns/net")!r}\nFalse\n'
            f'>>> pathlib.Path({str(extra)!r}).exists()\nFalse\n'
            f'>>> pathlib.Path({str(self.ws)!r}).exists()\nFalse\n'
            '>>> bool(sys.flags.no_site)\nTrue\n'
            '>>> os.access(os.environ["TMPDIR"], os.W_OK)\nTrue\n')
        track(self.ws,'case.txt')
        with patch.dict(os.environ,MATRIZ_SANDBOX_RW=str(extra),PATH=str(self.ws)):
            with app['prepare_test_snapshot'](proposal) as approval:
                rc,output=app['run_test_command'](approval)
            self.assertEqual(rc,0,output)
            self.assertIn('7 passed',output)
            (self.ws/'case.txt').write_text('>>> 1 + 1\n3\n')
            with app['prepare_test_snapshot'](proposal) as approval:
                self.assertEqual(app['run_test_command'](approval)[0],1)

    def test_doctest_loads_the_approved_python_file_even_with_a_stdlib_name(self):
        (self.ws/'os.py').write_text('"""Example.\n\n>>> 2 + 3\n5\n"""\n')
        track(self.ws,'os.py')
        with app['prepare_test_snapshot']({'runner':'doctest','archivo':'os.py'}) as approval:
            rc,output=app['run_test_command'](approval)
        self.assertEqual(rc,0,output)
        self.assertIn('1 passed',output)

    def test_unittest_runs_frozen_sources_and_data(self):
        test=self.ws/'test_calc.py'
        calc=self.ws/'calc.py'
        data=self.ws/'data'/'value.txt'
        data.parent.mkdir()
        data.write_text('5\n')
        calc.write_text('value=5\n')
        test.write_text('import os, unittest, calc\nfrom pathlib import Path\n'
                        'class Calc(unittest.TestCase):\n'
                        ' def test_value(self):\n'
                        '  self.assertEqual(calc.value, int(Path("data/value.txt").read_text()))\n'
                        '  self.assertFalse(os.access("data", os.W_OK))\n'
                        '  self.assertFalse(Path("test_other.py").exists())\n')
        (self.ws/'test_other.py').touch()
        track(self.ws,'test_calc.py','calc.py','data/value.txt','test_other.py')
        proposal={'runner':'unittest','archivo':'test_calc.py','dependencias':['calc.py','data/value.txt']}
        with app['prepare_test_snapshot'](proposal) as approval:
            def replace_inputs():
                test.write_text('raise RuntimeError("prueba posterior a la aprobación")\n')
                calc.write_text('value=-1\n')
                data.write_text('42\n')

            with patch.dict(app,worker=None), patch('builtins.input',return_value='s'):
                self.assertTrue(app['confirm'](None,approval.digest))
                replace_inputs()
                rc,output=app['run_test_command'](approval)
        self.assertEqual(rc,0,output)
        self.assertIn('Ran 1 test',output)
        self.assertFalse((self.ws/'__pycache__').exists())

    def test_undeclared_dependency_cannot_resolve_from_original(self):
        (self.ws/'calc.py').write_text('value=5\n')
        (self.ws/'test_calc.py').write_text('import calc\n')
        track(self.ws,'test_calc.py','calc.py')
        with app['prepare_test_snapshot']({'runner':'unittest','archivo':'test_calc.py'}) as approval:
            rc,output=app['run_test_command'](approval)
        self.assertNotEqual(rc,0,output)
        self.assertIn("No module named 'calc'",output)

    def test_pytest_uses_the_declared_local_runner(self):
        (self.ws/'pytest').mkdir()
        (self.ws/'pytest/__init__.py').touch()
        (self.ws/'pytest/__main__.py').write_text('import runpy, sys\nrunpy.run_path(sys.argv[1])\nprint("1 passed")\n')
        (self.ws/'case.py').write_text('assert __file__.endswith("/case.py") or __file__=="case.py"\n')
        dependencies=['pytest/__init__.py','pytest/__main__.py']
        track(self.ws,'case.py',*dependencies)
        proposal={'runner':'pytest','archivo':'case.py','dependencias':dependencies}
        with app['prepare_test_snapshot'](proposal) as approval:
            rc,output=app['run_test_command'](approval)
        self.assertEqual(rc,0,output)
        self.assertIn('1 passed',output)


class Authorization(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws=Path(tmp.name)
        patcher=patch.dict(app,worker=self.ws)
        patcher.start()
        self.addCleanup(patcher.stop)
        (self.ws/'case.py').touch()
        (self.ws/'other.py').touch()
        track(self.ws,'case.py','other.py')
        self.proposal={'runner':'unittest','archivo':'case.py'}

    def test_exact_command_and_directory(self):
        with app['prepare_test_snapshot'](self.proposal) as approval, patch.dict(app,sandbox_wrap=Mock()) as runtime:
            self.assertEqual(approval.argv,('/usr/bin/python3','-I','-S','-B','-','case.py','.','.'))
            self.assertEqual(approval.cwd,Path('/matriz-prueba'))
            for changed in (approval._replace(argv=(*approval.argv,'other.py')),
                            approval._replace(cwd=Path('/otra-copia'))):
                rc,reason=app['run_test_command'](changed)
                self.assertIsNone(rc)
                self.assertIn('manifiesto',reason)
            runtime['sandbox_wrap'].assert_not_called()
            name,fd,_=approval.files[0]
            self.assertEqual(name,'case.py')
            with self.assertRaises(PermissionError):
                os.write(fd,b'# no editable\n')
            approval.manifest.chmod(0o600)
            approval.manifest.write_text('{}')
            rc,reason=app['run_test_command'](approval)
            self.assertIsNone(rc)
            self.assertIn('manifiesto',reason)
            runtime['sandbox_wrap'].assert_not_called()
        self.assertFalse(approval.manifest.exists())
        with self.assertRaises(OSError):
            os.fstat(fd)

    def test_no_authority_from_text_or_auto(self):
        import contextlib, io, json
        command=json.dumps(self.proposal)
        for report in ('python3 --version',command,command+' && true',command+'\ntrue'):
            with self.subTest(report=report), patch.dict(app,execute=Mock(return_value=report),
                    validate=Mock(),tree_snapshot=Mock(return_value=''),tracked_snapshot=Mock(return_value='base'),run_test_command=Mock(),
                    confirm=Mock(return_value=False)), contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit):
                    app['run_steps']({'test':'fake'},'Documentar python3 y '+command,True,(),None)
                app['run_test_command'].assert_not_called()
                self.assertEqual(app['confirm'].call_count,int(report==command))

    def test_exit_zero_without_runner_counts_stops_review(self):
        import contextlib, io, json
        with patch.dict(app,execute=Mock(return_value=json.dumps(self.proposal)),
                        validate=Mock(),tree_snapshot=Mock(return_value=''),tracked_snapshot=Mock(return_value='base'),
                        confirm=Mock(return_value=True),run_test_command=Mock(return_value=(0,''))), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaisesRegex(SystemExit,'Sin recuento verificable'):
                app['run_steps']({'test':'fake','revisar':'fake'},'Documentar python3',True,(),None)
            app['confirm'].assert_called_once()
            prompt=app['confirm'].call_args.args[1]
            approval=app['run_test_command'].call_args.args[0]
            self.assertIn(str(approval.cwd),prompt)
            self.assertIn(approval.digest,prompt)
            self.assertFalse(approval.manifest.exists())
            app['run_test_command'].assert_called_once()
            self.assertEqual(app['execute'].call_count,1)

    def test_rejects_untracked_private_and_linked_inputs(self):
        (self.ws/'missing.py').touch()  # Existe en el host, pero no está rastreado.
        (self.ws/'config').mkdir()
        (self.ws/'config/.env').touch()
        (self.ws/'data.txt').write_text('-----BEGIN PRIVATE KEY-----\n')
        (self.ws/'linked.py').write_text('# archivo ordinario en el índice\n')
        track(self.ws,'config/.env','data.txt','linked.py')
        (self.ws/'linked.py').unlink()
        (self.ws/'linked.py').symlink_to(self.ws/'other.py')
        for path,reason in (('missing.py','sin seguimiento'),('config/.env','privado'),('data.txt','clave privada'),
                            ('linked.py','sin enlaces'),('../other.py','rutas relativas')):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError,reason):
                with app['prepare_test_snapshot']({**self.proposal,'dependencias':[path]}):
                    self.fail('Entrada insegura admitida')

    def test_pytest_requires_declared_runner_files(self):
        with self.assertRaisesRegex(ValueError,'pytest requiere su código'):
            with app['prepare_test_snapshot']({**self.proposal,'runner':'pytest'}):
                self.fail('Se admitió un pytest externo')

    def test_worktree_changes_block_review_after_running_frozen_copy(self):
        import contextlib, io, json

        tracked='inicial'
        def approve(*_):
            nonlocal tracked
            tracked='cambió mientras se mostraba la pregunta'
            (self.ws/'case.py').write_text('# versión posterior\n')
            return True

        def verify(approval,_):
            self.assertEqual(os.pread(approval.files[0][1],30,0),b'')
            return 0,'1 passed'

        with patch.dict(app,execute=Mock(return_value=json.dumps(self.proposal)),
                        validate=Mock(),tree_snapshot=Mock(return_value=''),tracked_snapshot=lambda:tracked,
                        confirm=approve,run_test_command=Mock(side_effect=verify)), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaisesRegex(SystemExit,'el worktree cambió'):
                app['run_steps']({'test':'fake','revisar':'fake'},'objetivo',True,(),None)
            app['run_test_command'].assert_called_once()
            app['execute'].assert_called_once()


if __name__ == '__main__':
    unittest.main()
