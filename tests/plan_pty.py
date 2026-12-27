"""PTY focalizada. Sin instalación, Git, modelos ni acceso al portapapeles real."""
import json, os, pty, re, select, signal, sys, tempfile, termios, time, traceback
from pathlib import Path

source=(Path(__file__).resolve().parents[1]/'setup-matriz.sh').read_text()
code=source.split('\nSETUP\n',1)[1].rsplit('\nMATRIZ\n',1)[0]
app={'__name__':'matriz_test'}
exec(compile(code,'matriz','exec'),app)
first={'objetivo':'Conservar | y ||','alcance':'Ajustar el aviso en la ayuda',
       'criterio':'Ambos símbolos son visibles al comprobar con python3','prueba':'Acceso a la ruta `README.md` o equivalente.'}
second=dict(first,objetivo='Aclarar el título',alcance='Cambiar el título del inicio')
single=json.dumps({'version':1,'tareas':[first]},ensure_ascii=False)
plans={
    'único':single,
    'dos':json.dumps({'version':1,'tareas':[first,second]},ensure_ascii=False),
    'prosa':'TAREA: objetivo=Notas | alcance=mv *.md Tema/ || true | criterio=Orden | prueba=Ver',
    'falta':single.replace(', "prueba": "Acceso a la ruta `README.md` o equivalente."',''),
    'extra':single.replace('"objetivo":','"otro": "dato", "objetivo":'),
    'duplicado':single.replace('"objetivo":','"objetivo": "Otro", "objetivo":'),
}

def session(folder,term,width):
    os.environ.update(TERM=term,HOME=str(folder),PATH=str(folder),XDG_STATE_HOME=str(folder))
    if width==46: os.environ['NO_COLOR']='1'
    else: os.environ.pop('NO_COLOR',None)
    termios.tcsetwinsize(0,(24,width))
    before=termios.tcgetattr(0)
    import curses
    from contextlib import nullcontext
    from types import SimpleNamespace

    (folder/'.git').mkdir()
    mode='normal'
    def execute(role,task,model,docs,ui):
        nonlocal mode
        with (folder/'roles').open('a') as log: print(role,file=log)
        job=ui.jobs[role]
        job.start=time.monotonic()
        job.last_event=job.start
        job.state='activo'
        ui.handoff(job)
        ui.draw()
        if role=='plan':
            if task=='detener':
                while True:
                    ui.tick(job)
                    time.sleep(.02)
            mode='fallo' if task=='fallo' else 'normal'
            return plans[task] if task!='fallo' else single
        assert 'Tarea 1 — Conservar | y ||' in task and 'Aclarar el título' not in task
        assert '"tareas"' not in task and 'TAREA:' not in task
        if role=='test': return '1 passed\nCOMANDO: python3 -I -m unittest caso'
        return 'Resultado simulado'

    real_run=app['sp'].run
    def subprocess_run(args,**kw):
        assert args[0]=='ollama',args
        assert args[1]=='show'
        return SimpleNamespace(returncode=0,stdout='num_ctx 65536')
    app.update(root=folder,worker=folder,profile={'mode':'eco','server':'shared'},
               roles={r:'ollama/matriz-qwen35-4b:64k' for r in app['AGENTS']},
               git=lambda _root,*a: str(folder) if 'rev-parse' in a else '',
               validate=lambda:None,chosen_docs=lambda:(),ollama_session=lambda _:nullcontext(),
               execute=execute,resources=lambda:(8,0),release=lambda m:None,
               change_entries=lambda _:[(' M','README.md',None)],tracked_snapshot=lambda:'',tree_snapshot=lambda:'',
               run_test_command=lambda *a:(1 if mode=='fallo' else 0,'1 passed'))
    # Fuerza fotogramas completos para probar texto visible, incluso cuando
    # ncurses enviaría solo las celdas que cambiaron.
    wrapper=curses.wrapper
    class FullFrame:
        def __init__(self,screen):
            self.screen=screen

        def __getattr__(self,name):
            return getattr(self.screen,name)

        def refresh(self):
            self.screen.redrawwin()
            return self.screen.refresh()

    curses.wrapper=lambda fn: wrapper(lambda screen:fn(FullFrame(screen)))
    app['sp'].run=subprocess_run
    try: app['interactive']()
    finally:
        app['sp'].run=real_run
        curses.wrapper=wrapper
    assert before==termios.tcgetattr(0),'No se restauró la disciplina de terminal'

def check(folder,term,width):
    pid,fd=pty.fork()
    if not pid:
        try: session(folder,term,width)
        except BaseException:
            traceback.print_exc()
            os._exit(1)
        os._exit(0)

    seen=bytearray()
    def wait(*texts,timeout=4):
        start=len(seen)
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            if not select.select([fd],[],[],.05)[0]: continue
            try: data=os.read(fd,65536)
            except OSError: break
            if not data: break
            seen.extend(data)
            if all(s.encode() in seen[start:] for s in texts): return seen[start:]
        raise AssertionError((texts,seen[-1000:]))
    def send(text): os.write(fd,(text+'\r').encode())
    def roles(): return (folder/'roles').read_text().splitlines()
    try:
        wait('OBJETIVO','Enter Crear plan · F3 Revisar')
        os.write(fd,b'/'); frame=wait('Crear plan','Configuración')
        assert b'Copiar plan / resultado' not in frame and b'Revisar tarea' not in frame
        os.write(fd,b'\x1b'); time.sleep(.1); os.write(fd,b'\x15')
        send('detener')
        frame=wait('SISTEMA · PLAN','TÚ · detener','Planificador · preparando','F6 Mostrar etapas','Ctrl+C Detener')
        assert b'Obrero: en espera' not in frame and b'Qwen' not in frame
        os.write(fd,b'\x1b[17~'); wait('Ocultar etapas','Obrero: en espera')
        os.write(fd,b'\x1b[17~'); wait('Mostrar etapas')
        os.write(fd,b'\x1b[15~'); wait('Actividad · Planificador','EN VIVO')
        os.write(fd,b'\x1b[15~'); wait('F6 Mostrar etapas','Ctrl+C Detener')
        os.write(fd,b'\x03'); wait('RESULTADO','Detenido','Revisión: sin iniciar')
        assert roles()==['plan']
        send('/auto on'); wait('Delegación automática')
        send('/plan único')
        wait('PLANIFICADOR','Tarea 1 — Conservar | y ||','Enter Revisar tarea')
        for bad in ('prosa','falta','extra','duplicado'):
            send(bad); wait('Plan no válido','No se delegó')
            send('/tarea 1'); wait('No hay tareas disponibles')
            send('/clear'); wait('Describe una tarea')
        send('dos')
        wait('Tarea 1 — Conservar | y ||','Tarea 2 — Aclarar el título','Elegir tarea')
        assert roles()==['plan']*7
        os.write(fd,b']'); wait('Aclarar el título')
        os.write(fd,b'['); wait('Conservar | y ||')
        os.write(fd,b'/'); frame=wait('Revisar tarea','Configuración')
        assert b'Copiar plan / resultado' not in frame
        os.write(fd,b'\x1b'); time.sleep(.1); os.write(fd,b'\x15')
        os.write(fd,b'/tarea '); time.sleep(.06)
        os.write(fd,b'\x1b[17~'); wait('F6 Ocultar etapas','/tarea')
        send('1'); wait('SISTEMA · PENDIENTE DE APROBACIÓN','PLANIFICADOR','Enter Rechazar')
        time.sleep(.05); send('')
        frame=wait('SISTEMA','Plan rechazado · No se delegó','tarea')
        assert b'Solo plan.' not in frame and b'Rechazado. La' not in frame
        assert roles()==['plan']*7
        send('/tarea 1'); wait('SISTEMA · PENDIENTE DE APROBACIÓN','PLANIFICADOR','Enter Rechazar')
        time.sleep(.05); send('s'); wait('Autorizar prueba'); time.sleep(.05); send('s'); wait('RESULTADO','SISTEMA','Flujo completo','Pruebas: verificadas','Revisión: terminada')
        assert roles()==['plan']*7+['obrero','test','revisar']
        send('/help'); wait('ATAJOS')
        os.write(fd,b'\x1b[5~'); wait('Fin: volver')
        os.write(fd,b'\x1b[17~'); wait('F6 Mostrar etapas','Fin: volver')
        os.write(fd,b'\x1b[6~')
        send('/tarea 1'); wait('Esta tarea ya se completó')
        send('fallo'); wait('SISTEMA · PENDIENTE DE APROBACIÓN','PLANIFICADOR','Enter Rechazar')
        time.sleep(.05); send('s'); wait('SISTEMA · EJECUCIÓN','Autorizar prueba'); time.sleep(.05); send('s'); wait('Flujo interrumpido','Pruebas: fallidas','Revisión: sin iniciar')
        assert roles()[-3:]==['plan','obrero','test']
        send('único'); wait('SISTEMA · PENDIENTE DE APROBACIÓN','PLANIFICADOR','Enter Rechazar')
        time.sleep(.05); send('')
        frame=wait('RESULTADO','SISTEMA','Plan rechazado · No se delegó','Pruebas: sin iniciar','Revisión: sin iniciar')
        assert b'Solo plan.' not in frame and b'Rechazado. La' not in frame
        assert roles()[-1]=='plan'
        send('/exit'); wait('\x1b[?1049l')
        _,rc=os.waitpid(pid,0); pid=0
        assert rc==0,rc
        assert b'\x1b[?1049h' in seen
        assert not re.search(rb'\x1b\[\?(?:\d+;)*(?:100[0-3]|1006)(?:;\d+)*h',seen)
    finally:
        os.close(fd)
        if pid:
            try: os.kill(pid,signal.SIGKILL)
            except ProcessLookupError: pass
            os.waitpid(pid,0)

if __name__=='__main__':
    for width in (80,46):
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            check(Path(tmp),sys.argv[1] if len(sys.argv)>1 else 'xterm-256color',width)
        print(f'OK PTY · {width}x24 · etapas, aprobación, pausa, resultado y restauración')
