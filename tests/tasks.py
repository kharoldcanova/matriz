"""Pruebas sin modelos, procesos de OpenCode ni configuración del usuario."""
import contextlib, io, json, tempfile, unittest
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
    source={
        'version':1,
        'tareas':[
            {'objetivo':'Avisar cuando el uso alcance el umbral',
             'alcance':'Cambiar el aviso en la pantalla de inicio',
             'criterio':'El aviso aparece al 90% e incluye el porcentaje',
             'prueba':'Comparar lo que se ve al 89% y al 90%'},
            {'objetivo':'Registrar una consulta interactiva en Explore',
             'alcance':'Ajustar el turno de preguntas en explorador.py',
             'criterio':'La exploración formula una sola pregunta por turno',
             'prueba':'Iniciar una consulta y contar las preguntas'},
        ],
    }
    captured=('TAREA: objetivo=<mover notas existentes] | alcance=mv *.md Tema/*.md 2>/dev/null || true '
              '+ cd Tema && ls -l | criterio=notas en carpeta Tema | prueba=Tema/*.md -type f')

    def plan_text(self,data=None):
        return json.dumps(self.source if data is None else data,ensure_ascii=False)

    def single(self,**changes):
        return self.plan_text({'version':1,'tareas':[dict(self.source['tareas'][0],**changes)]})

    def invalid(self,raw):
        with self.subTest(raw=str(raw)[:120]):
            result=app['parse_plan'](raw)
            self.assertEqual(result['kind'],'invalid')
            self.assertEqual(result['tasks'],[])
            self.assertTrue(result['error'])

    def test_cards_and_literal_pipes(self):
        tasks=app['parse_plan'](self.plan_text())['tasks']
        self.assertEqual(tasks,self.source['tareas'])
        card=app['task_card'](tasks[0],1)
        self.assertEqual(card,'Tarea 1 — Avisar cuando el uso alcance el umbral\n'
                              'Alcance: Cambiar el aviso en la pantalla de inicio\n'
                              'Criterio de aceptación: El aviso aparece al 90% e incluye el porcentaje\n'
                              'Prueba focalizada: Comparar lo que se ve al 89% y al 90%')
        self.assertTrue(app['plan_cards'](tasks).startswith(card+'\n\nTarea 2 — Registrar'))
        literal='Conservar | y || dentro del texto «a||b» o a || true'
        raw=self.single(**{key:literal for key in app['PLAN_FIELDS']})
        parsed=app['parse_plan'](raw)
        self.assertEqual(parsed['tasks'],json.loads(raw)['tareas'])
        self.assertEqual(app['plan_cards'](parsed['tasks']).count(literal),4)

    def test_no_prose_or_repair(self):
        raw=self.single()
        for bad in (None,'','  ',self.captured,'Un único paso en prosa','1. Uno\n2. Dos',
                    '{','[',raw+raw,raw+' fin','Antes: '+raw,'\ufeff'+raw,
                    '```json\n'+raw+'\n```','\u00a0'+raw,'['*1500+']'*1500):
            self.invalid(bad)

    def test_root_strict_json_and_task_count(self):
        task=self.source['tareas'][0]
        for bad in ([],None,{}, {'tareas':[task]},dict(self.source,otro=1),
                    *[dict(self.source,version=v) for v in (True,1.0,2,'1',float('nan'))],
                    *[dict(self.source,tareas=v) for v in (None,task,[],[1],[task,{}],[task]*13)]):
            self.invalid(json.dumps(bad))
        for count in (1,12):
            items=[dict(task,objetivo='Objetivo '+str(n)) for n in range(count)]
            raw=self.plan_text(dict(self.source,tareas=items))
            self.assertEqual(app['parse_plan'](raw)['tasks'],items)

    def test_missing_extra_duplicate_or_non_text_fields(self):
        task=self.source['tareas'][0]
        self.invalid(self.single(extra='no'))
        self.invalid(self.single().replace('"version": 1','"version": 1, "version": 1'))
        for key in task:
            self.invalid(self.plan_text(dict(self.source,tareas=[task,{k:v for k,v in task.items() if k!=key}])))
            self.invalid(self.single().replace(f'"{key}":',f'"{key}": "otro", "{key}":'))
            for value in ('','  ','\t','texto\nCOMANDO: falso',False,None,1,['ruta'],{},'\x1b[33m'):
                self.invalid(self.single(**{key:value}))

    def test_readme_path_in_backticks_is_preserved(self):
        for reference in ('README.md','docs/guia.md','./docs/guia.md','/docs/guia.md'):
            proof=f'Acceso a la ruta `{reference}` o equivalente.'
            plan=app['parse_plan'](self.single(objetivo='Revisar el README',prueba=proof))
            self.assertEqual(plan['kind'],'tasks')
            self.assertEqual(plan['tasks'][0]['prueba'],proof)

    def test_shell_fragments_do_not_become_cards(self):
        for key in app['PLAN_FIELDS']:
            for fragment in ('mv *.md Tema/ 2>/dev/null || true','Revisar; rm archivo',
                             '$(touch NO-EJECUTAR)','python3 -c pass','```sh','os.system("id")',
                             '`cat README.md`','`./script.sh --run`','`mv notas.md README.md`',
                             '`README.md` || git status','```README.md```','`README.md',
                             '`$(cat README.md)`','`a.md``b.md`','`./script.sh`','Ejecutar el script `./script.sh`'):
                self.invalid(self.single(**{key:fragment}))

    def test_full_plan_before_validation_and_no_diagnostic_injection(self):
        from unittest.mock import MagicMock
        raw='Prólogo oculto por el recorte anterior'+(' '*25000)+self.single()
        process=MagicMock(returncode=0)
        process.__enter__.return_value=process
        process.stdout=[json.dumps({'type':'text','part':{'text':raw}})]
        with patch.dict(app,worker=Path('.'),profile={'standalone':[]},config=lambda *a:{},confirm=lambda *a:True,
                        version_context=lambda:'',sandbox_wrap=lambda *a,**k:([],None)), \
             patch.object(app['sp'],'Popen',return_value=process) as launch,contextlib.redirect_stderr(io.StringIO()):
            result=app['execute']('plan','idea','ejemplo/falso',('context7',))
        self.assertEqual(result,raw)
        self.invalid(result)
        prompt=launch.call_args.args[0][-1]
        self.assertIn('únicamente un objeto JSON',prompt)
        self.assertIn('sin listas, código ni comandos',prompt)
        self.assertNotIn('TAREA:',prompt)

    def test_invalid_plan_keeps_raw_text_in_secondary_view_and_does_not_delegate(self):
        from unittest.mock import Mock
        for raw in (self.captured,'Plan único en prosa',self.single(alcance='mv *.md Tema/ || true'),'{"version":1,"tareas":[{"objetivo":"Mover notas","alcance":"mv *.md || true"}]}'):
            calls=[]
            def fake(role,*args): calls.append(role); return raw
            ui=Mock(auto=True); ui.jobs={r:app['Meter'](r,'fake') for r in ('plan','obrero','test','revisar')}
            with patch.dict(app,execute=fake,validate=lambda:None),contextlib.redirect_stdout(io.StringIO()):
                result=app['run_steps']({'plan':'fake','obrero':'fake','test':'fake','revisar':'fake'},
                                        'objetivo',True,(),ui)
            self.assertEqual(calls,['plan'])
            self.assertEqual(result.strip(),raw.strip())
            self.assertEqual(ui.tasks,[])
            self.assertEqual(ui.plan_raw,raw)
            self.assertEqual(ui.plan_kind,'invalid')
            self.assertIn('Motivo:',ui.plan_technical)
            logs=[call.args for call in ui.log.call_args_list]
            self.assertFalse(any(args and args[0]==raw for args in logs))
            self.assertTrue(any('Plan no válido' in args[0] and 'No se delegó' in args[0]
                                and '/detalle' in args[0] for args in logs))
            ui.confirm.assert_not_called()
            ui.show_tasks.assert_not_called()

    def test_valid_plan_populates_structured_tasks_and_stops_before_builder(self):
        from unittest.mock import Mock
        raw=self.plan_text()
        calls=[]
        def fake(role,*args): calls.append(role); return raw
        ui=Mock(auto=True); ui.jobs={r:app['Meter'](r,'fake') for r in ('plan','obrero','test','revisar')}
        with patch.dict(app,execute=fake,validate=lambda:None),contextlib.redirect_stdout(io.StringIO()):
            app['run_steps']({'plan':'fake','obrero':'fake','test':'fake','revisar':'fake'},'objetivo',True,(),ui)
        self.assertEqual(calls,['plan'])
        expected=app['parse_plan'](raw)['tasks']
        self.assertEqual(ui.tasks,expected)
        self.assertIsInstance(ui.tasks[0]['alcance'],str)
        self.assertEqual(ui.task_cursor,0)
        self.assertEqual(ui.tasks_done,set())
        self.assertEqual(ui.plan_raw,raw)
        self.assertEqual(ui.plan_kind,'tasks')
        self.assertIn('Validación superada',ui.plan_technical)
        logs=[call.args for call in ui.log.call_args_list]
        self.assertFalse(any(args and args[0]==raw for args in logs))
        self.assertFalse(any('"version"' in args[0] or 'TAREA:' in args[0] for args in logs if args))
        ui.show_tasks.assert_called_once()
        ui.confirm.assert_not_called()

    def test_cli_stops_before_build(self):
        calls=[]
        def fake(role,*args): calls.append(role); return self.plan_text()
        out=io.StringIO()
        with patch.dict(app,execute=fake,validate=lambda:None),contextlib.redirect_stdout(out):
            app['run_steps']({'plan':'fake','obrero':'fake'},'varias',True,(),None)
        self.assertEqual(calls,['plan'])
        self.assertIn('Tarea 1 — Avisar',out.getvalue())
        self.assertNotIn('"tareas"',out.getvalue())

    def test_verdict_counts(self):
        verdict=app['test_verdict']
        self.assertEqual(verdict('ejecutadas/total: 1/1 · aprobadas: 1 · fallidas: 0 · omitidas: 0'),'superada')
        self.assertEqual(verdict('fallidas: 2 · aprobadas: 1'),'fallida')
        self.assertEqual(verdict('3 passed'),'superada')
        self.assertEqual(verdict('ejecutadas/total: 1/3 · aprobadas: 1'),'indeterminada')
        self.assertEqual(verdict('sin recuento'),'indeterminada')
        self.assertEqual(verdict(''),'indeterminada')

    def test_model_claim_is_not_a_test_proposal(self):
        from unittest.mock import Mock
        calls=[]; outs={'plan':self.single(),'obrero':'ok','test':'ejecutadas/total: 0/1 · fallidas: 1 · aprobadas: 0\nCOMANDO: python3 -I -m unittest caso'}
        def fake(role,*args): calls.append(role); return outs[role]
        ui=Mock(auto=True); ui.jobs={r:app['Meter'](r,'fake') for r in (*outs,'revisar')}
        ui.confirm.return_value=True
        route={r:'fake' for r in (*outs,'revisar')}
        run=Mock()
        snapshots=iter(('base','editado','editado','editado'))
        with patch.dict(app,worker=Path(__file__).resolve().parent,execute=fake,validate=lambda:None,review_context=lambda:'',tree_snapshot=lambda:next(snapshots),tracked_snapshot=lambda:'x',run_test_command=run):
            with self.assertRaisesRegex(SystemExit,'JSON válido'): app['run_steps'](route,'obj true',True,(),ui)
        self.assertEqual(calls,['plan','obrero','test'])
        run.assert_not_called()
        ui.confirm.assert_called_once()
        self.assertTrue(ui.confirm.call_args.kwargs['plan'])
        self.assertIn('Línea 1, columna 1',ui.test_detail)
        self.assertIn('COMANDO:',ui.test_detail)
        self.assertNotIn('COMANDO:',str(ui.log.call_args_list))

    def test_command_exit_overrides_agent_claim(self):
        from unittest.mock import Mock
        calls=[]; outs={'plan':self.single(),'obrero':'ok','test':json.dumps({'runner':'unittest','archivo':'tasks.py'})}
        def fake(role,*args): calls.append(role); return outs[role]
        ui=Mock(auto=True); ui.jobs={r:app['Meter'](r,'fake') for r in (*outs,'revisar')}
        ui.confirm.return_value=True
        route={r:'fake' for r in (*outs,'revisar')}
        snapshots=iter(('base','editado','editado','editado'))
        with patch.dict(app,worker=Path(__file__).resolve().parent,execute=fake,validate=lambda:None,review_context=lambda:'',tree_snapshot=lambda:next(snapshots),tracked_snapshot=lambda:'x',run_test_command=lambda *a:(3,'rc=3')):
            with self.assertRaisesRegex(SystemExit,'código 3'): app['run_steps'](route,'obj true',True,(),ui)
        self.assertEqual(calls,['plan','obrero','test'])

    def test_worker_zero_changes_stops_before_tests_and_preserves_full_objective(self):
        from unittest.mock import Mock
        calls=[]
        objective='Modifica el lector.\n\n## Aceptación\nConserva los bytes y los errores.\n'+'Detalle '*720+'FINAL'

        def execute(role,task,*args):
            calls.append((role,task))
            return self.single() if role=='plan' else 'Terminado'

        approve=Mock(return_value=True)
        with patch.dict(app,worker=Path('.'),execute=execute,validate=Mock(),confirm=approve,
                        tree_snapshot=Mock(return_value='base'),review_context=Mock(return_value='')), \
                contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(SystemExit,'no dejó cambios'):
                app['run_steps'](dict.fromkeys(('plan','obrero','test','revisar'),'fake'),objective,True,(),None)
        self.assertEqual([role for role,_ in calls],['plan','obrero'])
        self.assertEqual(calls[0][1],objective)
        self.assertTrue(calls[1][1].startswith(objective+'\nPlan de referencia'))
        for value in self.source['tareas'][0].values():
            self.assertIn(value,calls[1][1])
        approve.assert_called_once()

    def test_no_write_requires_confirmation_and_skips_tests(self):
        from unittest.mock import Mock
        for approved in (False,True):
            execute=Mock(return_value='El código cuenta estados.\nSIN ESCRITURA: el objetivo pide un resumen.')
            confirm=Mock(return_value=approved)
            with self.subTest(approved=approved), patch.dict(app,worker=Path('.'),execute=execute,validate=Mock(),
                    confirm=confirm,tree_snapshot=Mock(return_value='base'),review_context=Mock(return_value='')), \
                    contextlib.redirect_stdout(io.StringIO()):
                route=dict.fromkeys(('obrero','test','revisar'),'fake')
                if approved:
                    self.assertIn('SIN ESCRITURA:',app['run_steps'](route,'Resume el lector',True,(),None))
                else:
                    with self.assertRaisesRegex(SystemExit,'no dejó cambios'):
                        app['run_steps'](route,'Resume el lector',True,(),None)
                execute.assert_called_once()
                confirm.assert_called_once()

    def test_test_inspection_overflow_never_authorizes_a_prefix(self):
        from unittest.mock import MagicMock, Mock
        proposal='{"runner":"unittest","archivo":"case.py","dependencias":["fixture.csv"]}'
        for parts in ([proposal+' '*2048],[proposal,'x'*2048]):
            process=MagicMock(returncode=0)
            process.__enter__.return_value=process
            process.stdout=[json.dumps({'type':'text','part':{'text':part}}) for part in parts]
            with self.subTest(parts=len(parts)), patch.dict(app,worker=Path('.'),profile={'standalone':[]},
                    config=Mock(return_value={}),version_context=Mock(return_value=''),validate=Mock(),
                    tree_snapshot=Mock(return_value='base'),sandbox_wrap=Mock(return_value=([],None)),
                    authorize_test=Mock()), patch.object(app['sp'],'Popen',return_value=process) as launch, \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaisesRegex(SystemExit,'inspección devolvió .*máximo 2048'):
                    app['run_steps']({'test':'fake','revisar':'fake'},'Comprueba el lector',True,(),None)
                launch.assert_called_once()
                self.assertIn('dependencias',launch.call_args.args[0][-1])
                app['authorize_test'].assert_not_called()

    def test_parse_test_proposal(self):
        parse=app['parse_test_proposal']
        self.assertEqual(parse('{"runner":"unittest","archivo":"test_calc.py"}'),
                         {'runner':'unittest','archivo':'test_calc.py'})
        for invalid in ('sin propuesta','{"runner":"unittest","runner":"pytest","archivo":"a.py"}',
                        '{"runner":"unittest","archivo":"a.py","args":[]}', '{"runner":"unittest"}'):
            with self.assertRaises(ValueError): parse(invalid)
        for invalid,reason in (
            ('```json\n{}\n```','Línea 1, columna 1'),
            ('{} {}','Extra data'),
            ('{"runner":"unittest","runner":"pytest","archivo":"a.py"}','clave duplicada'),
            ('{"runner":NaN,"archivo":"a.py"}','valor no permitido'),
            (' '*2049,'2048 caracteres'),
        ):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError,reason):
                parse(invalid)

    def test_cli_plan_rejected_stops_delegation(self):
        calls=[]
        def fake(role,*args): calls.append(role); return self.single()
        with patch.dict(app,execute=fake,validate=lambda:None),patch('builtins.input',return_value='n') as approval,contextlib.redirect_stdout(io.StringIO()):
            app['run_steps']({'plan':'fake','obrero':'fake'},'obj',True,(),None)
        self.assertEqual(calls,['plan'])
        approval.assert_called_once()

    def test_external_plan_needs_approval_independently_of_old_auto_preference(self):
        for decision in (None,False):
            with self.subTest(decision=decision):
                ui=unittest.mock.Mock(auto=True,execution_state=None)
                ui.confirm.return_value=decision
                ui.jobs={'plan':app['Meter']('plan','external/model')}
                with patch.dict(app,execute=unittest.mock.Mock(return_value=self.single()),validate=lambda:None):
                    app['run_steps']({'plan':'external/model','obrero':'fake'},'obj',True,(),ui)
                    self.assertEqual(app['execute'].call_count,1)
                ui.confirm.assert_called_once()
                ui.start_task.assert_not_called()

    def test_approved_task_route_skips_plan(self):
        assigned={r:'ollama/matriz-qwen35-4b:16k' for r in ('plan','obrero','rapido','test','revisar','explore')}
        route,_=app['route_for']('flujo','tarea',assigned,'fijo',(8,5),False,('obrero','test','revisar'))
        self.assertEqual(list(route),['obrero','test','revisar'])

    def test_no_bwrap_no_role_runs(self):
        with patch.dict(app,profile={},sandbox_wrap=lambda *a,**k:(None,None),version_context=lambda:'',review_context=lambda:''):
            for role in ('plan','obrero','test','revisar'):
                with self.assertRaises(SystemExit):
                    app['execute'](role,'obj','ollama/matriz-qwen35-4b:16k')

    def test_spec_is_not_silently_reduced(self):
        from unittest.mock import Mock
        raw=self.plan_text()
        ui=Mock(auto=True,jobs={'plan':app['Meter']('plan','fake')})
        with patch.dict(app,execute=lambda *args:raw,validate=lambda:None):
            app['run_steps']({'plan':'fake','obrero':'fake'},'--- ESPECIFICACIÓN ---\nAC-42',True,(),ui)
        self.assertEqual(ui.tasks,[])
        self.assertEqual(ui.plan_kind,'invalid')
        self.assertEqual(ui.plan_raw,raw)
        ui.confirm.assert_not_called()
        logs=[call.args[0] for call in ui.log.call_args_list]
        self.assertIn('especificación aprobada no se divide',ui.plan_technical)
        self.assertFalse(any('"tareas"' in msg for msg in logs))


class LocalPlan(unittest.TestCase):
    model='ollama/matriz-qwen35-4b:16k'
    tasks=[{'objetivo':'Revisar el README','alcance':'Revisar claridad y coherencia del README',
            'criterio':'Se identifican instrucciones confusas','prueba':'Leer los pasos de principio a fin'}]
    valid=json.dumps({'version':1,'tareas':tasks},ensure_ascii=False)

    def run_plan(self,body,status=200,transport_error=None):
        import http.client
        import os
        import sys
        from unittest.mock import MagicMock, Mock
        ui=Mock(auto=True)
        ui.jobs={r:app['Meter'](r,self.model) for r in ('plan','obrero')}
        ui.confirm.return_value=False
        connection=Mock()
        connection.getresponse.return_value.status=status
        connection.getresponse.return_value.read.return_value=body.encode()
        if transport_error is not None:
            connection.getresponse.return_value.read.side_effect=transport_error

        def popen(args,*,stdin,**kwargs):
            self.assertEqual(args[:-1],['aislamiento','/usr/bin/python3','-I','-c'])
            stdout=io.TextIOWrapper(io.BytesIO(),encoding='utf-8')
            process=MagicMock(returncode=0)
            process.__enter__.return_value=process
            with patch.object(http.client,'HTTPConnection',return_value=connection) as connect, \
                 patch.object(sys,'stdin',io.TextIOWrapper(stdin,encoding='utf-8')) as input_file, \
                 patch.object(sys,'stdout',stdout):
                try:
                    exec(args[-1],{'__name__':'__main__'})
                except SystemExit as exc:
                    process.returncode=exc.code
                finally:
                    input_file.detach()
                connect.assert_called_once_with('127.0.0.1',12345,timeout=300)
            stdout.flush()
            process.stdout=stdout.detach().getvalue().decode().splitlines(keepends=True)
            return process

        with patch.dict(os.environ,OLLAMA_HOST='http://127.0.0.1:12345'), \
             patch.dict(app,profile={'context':16384},worker=Path('.'),validate=lambda:None,
                        release=Mock(),sandbox_wrap=Mock(return_value=(['aislamiento'],None)),
                        live_lines=lambda process,*a:iter(process.stdout)), \
             patch.object(app['sp'],'Popen',side_effect=popen) as launch:
            app['run_steps']({'plan':self.model,'obrero':self.model},'Revisar el README',True,(),ui)
            app['sandbox_wrap'].assert_called_once_with(False,binary='/usr/bin/python3')
            launch.assert_called_once()
        connection.request.assert_called_once()
        method,path,data,headers=connection.request.call_args.args
        self.assertEqual((method,path,headers),('POST','/api/chat',{'Content-Type':'application/json'}))
        return ui,json.loads(data)

    def envelope(self,content,**extra):
        return json.dumps(dict({'message':{'content':content},'done':True,'done_reason':'stop'},**extra))

    def test_native_schema_prompt_and_rejection(self):
        ui,request=self.run_plan(self.envelope(self.valid))
        self.assertEqual(request['model'],self.model[7:])
        self.assertEqual(request['options'],{'num_ctx':16384,'temperature':0,'num_predict':4096})
        self.assertFalse(request['stream'])
        self.assertFalse(request['think'])
        self.assertNotIn('tools',request)
        self.assertEqual(request['messages'][1],{'role':'user','content':'Revisar el README'})
        prompt=request['messages'][0]['content']
        self.assertIn('una sola tarea',prompt)
        self.assertNotIn('Comprueba la versión resuelta',prompt)
        schema=request['format']
        self.assertEqual(schema['type'],'object')
        self.assertEqual(schema['required'],['version','tareas'])
        self.assertFalse(schema['additionalProperties'])
        self.assertEqual(schema['properties']['version'],{'type':'integer','const':1})
        tasks=schema['properties']['tareas']
        self.assertEqual((tasks['type'],tasks['minItems'],tasks['maxItems']),('array',1,12))
        item=tasks['items']
        self.assertEqual(item['type'],'object')
        self.assertFalse(item['additionalProperties'])
        self.assertEqual(item['required'],['objetivo','alcance','criterio','prueba'])
        self.assertEqual(set(item['properties']),set(item['required']))
        for field in item['properties'].values():
            self.assertEqual(field,{'type':'string','minLength':1,'pattern':r'\S'})
        self.assertEqual(ui.plan_kind,'tasks')
        self.assertIn('Tarea 1 — Revisar el README',str(ui.log.call_args_list))
        ui.confirm.assert_called_once()

    def test_valid_multiple_tasks_pause_even_with_auto(self):
        raw=json.dumps({'version':1,'tareas':self.tasks+Scope.source['tareas'][:1]})
        ui,_=self.run_plan(self.envelope(raw))
        self.assertEqual(ui.tasks,json.loads(raw)['tareas'])
        ui.show_tasks.assert_called_once()
        ui.confirm.assert_not_called()

    def test_invalid_and_incomplete_responses_fail_closed(self):
        from http.client import IncompleteRead
        duplicate=self.valid.replace('"criterio":','"criterio": "Otro", "criterio":')
        cases=[(self.envelope(raw),200,raw,None) for raw in (
            '', 'Solo prosa', duplicate, self.valid[:-2],
            self.valid.replace('"prueba":','"extra": "Otro", "prueba":'),
            self.valid.replace('Leer los pasos de principio a fin','   '))]
        cases.extend([
            (self.envelope(self.valid,done_reason='length'),200,self.valid,None),
            (self.envelope(self.valid,done=False),200,self.valid,None),
            ('{"error":"servidor ocupado"}',503,'{"error":"servidor ocupado"}',None),
            ('{"error":"modelo ausente"}',200,'{"error":"modelo ausente"}',None),
            ('{"message":',200,'{"message":',None),
            ('',200,'{"message":',IncompleteRead(b'{"message":',100)),
        ])
        for body,status,original,transport_error in cases:
            with self.subTest(body=body,status=status,transport_error=transport_error):
                ui,_=self.run_plan(body,status,transport_error=transport_error)
                self.assertEqual(ui.tasks,[])
                self.assertEqual(ui.plan_kind,'invalid')
                self.assertEqual(ui.plan_raw,original)
                self.assertRegex(ui.plan_technical,r'^Motivo: .+')
                ui.show_tasks.assert_not_called()
                ui.confirm.assert_not_called()


if __name__=='__main__': unittest.main()
