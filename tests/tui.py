"""PTY test: run from smoke.sh with its disposable project and fake executables."""
import json, os, pty, runpy, select, signal, struct, termios, time, fcntl
from pathlib import Path

ns=runpy.run_path('.matriz/matriz',init_globals={'roles':{'test':'ollama/matriz-qwen35-4b:64k'}})
suggest=ns['suggestions']
commands=ns['commands_for']
assert '/explore' not in commands(False) and '/spec' not in commands(False)
assert {'/explore','/spec'}<=set(commands(True))
assert '/explore' not in [x[0] for x in suggest('/ex')] and '/explore' in [x[0] for x in suggest('/ex',True)]
assert [x[0] for x in suggest('/sp',True)]==['/spec']
assert 'desactivado' in ns['command_help']('explore',False)
assert '/explore idea' in ns['command_help']('explore',True)
assert [x[0] for x in suggest('/')]==['@accion:crear','@grupo:configuracion','@grupo:diagnostico','@grupo:ayuda']
assert [ns['entry_label'](name) for name,_,_ in suggest('/')]==['Crear plan','Configuración','Diagnóstico','Ayuda']
assert [ns['entry_label'](name) for name,_,_ in suggest('/',False,{'tasks':True})]==[
    'Crear plan','Revisar tarea','Configuración','Diagnóstico','Ayuda']
assert [ns['entry_label'](name) for name,_,_ in suggest('/',False,{'confirming':True})]==[
    'Aprobar/Rechazar','Detener','Configuración','Diagnóstico','Ayuda']
assert not set(ns['COMMANDS']).intersection(name for name,_,_ in suggest('/'))
assert not set(ns['COMMANDS']).intersection(('/flujo','/local','/fijo','/externo'))
for shortcut in ns['FLOW_SHORTCUTS']:
    assert suggest(shortcut) is None and 'F4' in ns['command_help'](shortcut)
for name in (*ns['COMMANDS'],*ns['ALIASES']): assert suggest(name)[0][0]==name
assert [name for name,_,_ in suggest('/mo')]==['/models']
assert suggest('/auto ') is None
assert suggest('/inexistente')==[] and suggest('texto /') is None and suggest('/plan tarea') is None

assert ns['command_help']('/ruta')==ns['command_help']('ruta')
assert '/ruta corrige el README' in ns['command_help']('ruta')
assert '/simular corrige el README' in ns['command_help']('simular')
assert '[redactado]' in ns['tool_action']({'tool':'bash','state':{'input':{'command':'API_KEY=no-publicar pytest -q'},'output':'no-publicar'}})
assert '[redactado]' in ns['tool_action']({'tool':'bash','state':{'input':{'command':'pytest --token no-publicar'},'output':'no-publicar'}})
assert '[credenciales]@' in ns['tool_action']({'tool':'bash','state':{'input':{'command':'curl https://user:no-publicar@example.org'},'output':'no-publicar'}})
assert 'pytest -q' in ns['tool_action']({'tool':'bash','state':{'input':{'command':'pytest -q'},'output':'no-publicar'}})
assert 'no-publicar' not in ns['tool_action']({'tool':'read','state':{'input':{'filePath':'src/prueba.py'},'output':'no-publicar'}})
assert ns['test_progress']('12/40 tests')=='Pruebas: 12/40'
assert ns['test_progress']('7 passed, 2 failed, 1 skipped')=='Pruebas: 10/10 · 7 aprobadas, 2 fallidas, 1 omitidas'
assert ns['test_progress']('sin resultados reconocibles') is None
m=ns['Meter']('test')
m.event({'type':'tool_use','part':{'tool':'bash','callID':'tests','state':{'status':'running','output':'12/40 tests'}}})
assert m.test_summary=='Pruebas: 12/40'
m.event({'type':'tool_use','part':{'tool':'bash','callID':'tests','state':{'status':'completed','output':'12/40 tests'}}})
for count in (1400,2100):
    m.event({'type':'step_finish','part':{'cost':0.02,'tokens':{'input':count,'cache':{'read':350,'write':50},'output':23}}})
assert m.context==2500 and m.tokens['input']==3500 and m.tokens['output']==46 and m.money()=='$0.04000'
assert '2500/65536' in m.context_label()
m.event({'type':'tool_use','part':{'tool':'grep','callID':'a','state':{'status':'running'}}})
assert m.active=={'a':'grep'}
m.event({'type':'tool_use','part':{'tool':'grep','callID':'a','state':{'status':'completed'}}})
assert m.active=={}
near=ns['Meter']('test','ollama/matriz-qwen35-4b:64k')
near.limit=10000
near.event({'type':'step_finish','part':{'tokens':{'input':8999}}})
assert near.context_notice is None
near.event({'type':'step_finish','part':{'tokens':{'input':8400,'cache':{'read':500,'write':100}}}})
assert near.context_notice and '90%' in near.context_notice
near.context_notice=None
near.event({'type':'step_finish','part':{'tokens':{'input':9600}}})
assert near.context_notice is None

node=ns['Meter']('obrero','modelo')
link=ns['flow_link']
assert link(node)[0]=='┄┄▷' and link(node,True)[0]=='─◇─'
for state in ('omitido','cancelado','error'):
    node.state=state
    assert link(node)[1]=='×'
# Un error posterior al arranque no borra el traspaso que sí ocurrió.
node.start=1
assert link(node)[0]=='──▶' and link(node)[1]=='↓'

md=list(ns['markdown_rows']('## Cambios\n- **Hecho** en `api.py`\n```python\n    a = 1\n```'))
assert md[0][0]==('Cambios','heading')
assert ('Hecho','strong') in md[1] and ('api.py','inline') in md[1]
assert md[3]==[('│     a = 1','code')]
base=Path.cwd()
from tempfile import TemporaryDirectory
import subprocess as sp
with TemporaryDirectory() as d:
    folder=Path(d)
    def git(*args): sp.run(['git',*args],cwd=folder,check=True)
    git('init','-q'); (folder/'antes.txt').write_text('cambio\n'); (folder/'borrar').write_text('viejo\n')
    git('add','.'); git('-c','user.name=Prueba','-c','user.email=test@example.org','commit','-qm','base')
    git('mv','antes.txt','después a.txt'); (folder/'borrar').unlink()
    (folder/'nueva línea\n.txt').write_text('contenido')
    changed=list(ns['change_entries'](folder))
    assert ('R ','después a.txt','antes.txt') in changed and (' D','borrar',None) in changed
    assert ('??','nueva línea\n.txt',None) in changed
    assert '-viejo' in ns['preview_file'](folder,'borrar',True)[1]
    (folder/'fuera').symlink_to(base)
    try: ns['preview_file'](folder,'fuera/AGENTS.md')
    except OSError: pass
    else: raise AssertionError('symlink fuera del árbol')

editor=Path.home()/'bin'/'test-editor'
editor.write_text('#!/bin/sh\nprintf \"%s\" \"$1\" > \"$HOME/opened-file\"\n')
editor.chmod(0o755)
pid,fd=pty.fork()
if not pid:
    os.environ.update(TERM='xterm-256color',LANG='C.UTF-8',LC_ALL='C.UTF-8')
    os.environ.update(EDITOR='test-editor',VISUAL='')
    os.execl(str(Path.home()/'.local/bin/matriz'),'matriz')

def size(h,w):
    fcntl.ioctl(fd,termios.TIOCSWINSZ,struct.pack('HHHH',h,w,0,0))
def send(text): os.write(fd,(text+'\r').encode())
seen=bytearray()
def wait(text,timeout=6):
    wanted=[text] if isinstance(text,str) else list(text)
    out=b''; deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if select.select([fd],[],[],.1)[0]:
            try: data=os.read(fd,65536)
            except OSError: break
            out+=data; seen.extend(data)
            assert b'no-publicar' not in out
            if all(t.encode() in out for t in wanted): return out
    raise AssertionError((text,out[-800:]))
try:
    size(34,115);wait(('OBJETIVO','Enter Crear plan'))
    assert b'Revisar tarea' not in seen and b'Aprobar/Rechazar' not in seen
    send('/clear')
    os.write(fd,b'/')
    frame=wait(('Modelos, modo local/externo','Ctrl+C Detener'))
    assert b'Ctrl+C Detener' in frame
    for _ in range(1 if b'Acciones  1/4' in frame else 2): os.write(fd,b'\x1bOB');time.sleep(.03)
    os.write(fd,b'\r')  # Abre Configuración con 6 opciones.
    wait((f"Configuración  1/{len(ns['group_options']('configuracion'))}",'Ajustes'))
    os.write(fd,b'\x1b');wait('Escribe el objetivo')
    os.write(fd,b'/')
    frame=wait(('Modelos, modo local/externo',))
    for _ in range(3 if b'Acciones  1/4' in frame else 4): os.write(fd,b'\x1bOB');time.sleep(.03)
    os.write(fd,b'\r');wait('Ayuda  1/2')
    os.write(fd,b'\x1bOB');time.sleep(.05);os.write(fd,b'\r');wait('SEGURIDAD')
    assert b'Crear plan' in seen and b'Lista completa' in seen
    send('/clear');wait('Describe una tarea')
    # Plan natural con lista numerada: error claro y ninguna tarea accionable.
    seen_before=len(seen)
    send('DIVIDIR-NATURAL-TUI');wait(('Plan no válido','No se delegó','/detalle'))
    assert b'1. Revisar README' not in seen[seen_before:]
    assert not Path('../mi repo-worker/nuevo.txt').exists()
    send('/tarea 1');wait('No hay tareas disponibles')
    # Formato TAREA legado con || y alcance shell: se rechaza y el bruto solo va a /detalle.
    seen_before=len(seen)
    send('DIVIDIR-MAL-TUI');wait(('Plan no válido','No se delegó','/detalle'))
    assert b'TAREA: objetivo=Primero' not in seen[seen_before:]
    send('/detalle');wait(('Detalle técnico del plan','Motivo:','TAREA: objetivo=Primero','|| true'))
    os.write(fd,b'\x1b');wait('Escribe el objetivo')
    assert not Path('../mi repo-worker/nuevo.txt').exists()
    send('/clear');wait('Describe una tarea')
    send('/resources');wait('RAM libre')
    os.write(fd,b'/ex');wait('explore idea')
    os.write(fd,b'\x1b\x15');wait('Escribe el objetivo')
    # Menú en vivo: flecha CSI y Tab preparan /ruta, sin ejecutar un agente.
    os.write(fd,b'/ru');wait('Simular qué agentes y modelos elegiría Matriz')
    os.write(fd,b'\t');wait('/ruta')
    send('revisar README');wait('MCP documental')
    os.write(fd,b'/mo');wait('Ver el modelo de cada rol')
    send('');wait('plan: ollama/')
    # Esc solo cierra el menú. Recorre comandos sin reabrirlo, recupera el cursor del borrador.
    os.write(fd,b'/hlp\x1b');wait('historial')
    os.write(fd,b'\x1bOD\x1bOD\x1bOA\x1b[A');wait('revisar README')
    os.write(fd,b'\x1bOB\x1b[B');send('e');wait('Ctrl+C Detener')
    send('/auto off');wait('aprobación explícita')
    send('/help ruta');wait('Para ejecutar')
    send('/clear');wait('Describe una tarea')
    send('/help');wait('SEGURIDAD')
    send('/explore ITERATIVO-TUI');wait('Pregunta 1 de 2');wait('¿Quién usará la herramienta?')
    send('personas nuevas');wait('Pregunta 2 de 2');wait('¿Debe funcionar sin conexión?')
    send('sí, sin conexión');wait('personas nuevas')
    size(16,48);time.sleep(.1);size(36,118);time.sleep(.1)
    send('Crear módulo de prueba ACTIVIDAD-TUI');wait('Planificador · preparando')
    # El doble HTTP retiene la respuesta mientras se inspecciona F5.
    for _ in range(100):
        if (Path(os.environ['SMOKE_LOG_HOME'])/'plan-en-espera').exists(): break
        time.sleep(.03)
    else: raise AssertionError('El planificador local no llegó al doble HTTP')
    os.write(fd,b'\x1b[15~');wait('EN VIVO')
    size(23,46);wait('┊');size(36,118);wait('▷')
    (Path(os.environ['SMOKE_LOG_HOME'])/'continuar').touch();wait('Delegar este plan');time.sleep(.08);os.write(fd,b'\x1bOC');wait(('›','‹'));send('');wait('Plan rechazado · No se delegó ninguna tarea')
    time.sleep(.1);os.write(fd,b'\x1b[15~');wait('Actividad · Planificador')
    os.write(fd,b'\x1bOC');wait('No se inició este agente')
    os.write(fd,b'q');time.sleep(.1)
    assert not Path('../mi repo-worker/nuevo.txt').exists()
    send('/auto on');wait('aprobación explícita')
    send('DIVIDIR-TUI');wait(('Enter Revisar tarea','Alcance: Ajustar el límite en src/primero.py','Alcance: Ajustar el diálogo en src/segundo.py'))
    assert not Path('../mi repo-worker/nuevo.txt').exists()
    os.write(fd,b'/');frame=wait(('Revisar tarea','Configuración'))
    assert b'Copiar plan / resultado' not in frame
    os.write(fd,b'\x1b');time.sleep(.1);os.write(fd,b'\x15')
    send('/tarea 3');wait('Número no válido')
    send('/tarea 1');wait('solo esta tarea');time.sleep(.1);os.write(fd,b'\x1bOC');wait(('›','‹'));send('');wait('Tarea 1 rechazada · No se delegó')
    assert not Path('../mi repo-worker/nuevo.txt').exists()
    send('/auto off');wait('aprobación explícita')
    send('/tarea 2');wait(('solo esta tarea','Ctrl+C Detener'));time.sleep(.1);os.write(fd,b'\x1bOD');wait(('›','‹'));send('')
    wait('Autorizar prueba');time.sleep(.1);send('s')
    # Un único búfer nuevo tras aprobar la tarea 2 conserva todo el resumen,
    # incluso cuando ncurses escribe las tres líneas en la misma lectura.
    wait(('Flujo completo','Pruebas: verificadas','Revisión: terminada'))
    print('OK: resumen de la tarea 2 · Flujo completo · Pruebas: verificadas · Revisión: terminada',flush=True)
    time.sleep(.1)
    assert (Path(os.environ['SMOKE_LOG_HOME'])/'seleccion').read_text().splitlines()==['obrero','test','revisar']
    # Las respuestas a confirmaciones no aparecen en el historial de mensajes.
    os.write(fd,b'\x1bOA');wait('/tarea 2')
    os.write(fd,b'\x1b[A');wait('auto off')
    os.write(fd,b'\x1b[B\x1bOB');wait('Escribe el objetivo')
    send('/agents');wait('Actividad · Revisor')
    size(22,46);time.sleep(.12);size(36,118);time.sleep(.12)
    os.write(fd,b'\x1bOD');wait('Pruebas: 1/1')
    os.write(fd,b'q');time.sleep(.1)
    send('/usage');wait('Contexto de entrada')
    time.sleep(.1)
    # Sin captura de ratón: RePág/AvPág desplazan el chat y la edición sigue disponible.
    os.write(fd,b'/mo\x1b[5~');wait('Fin: volver')
    os.write(fd,b'\x1b[6~');send('dels');wait('plan: ollama/')
    send('/cambios');wait('Enter abrir')
    send('');wait('Archivo · Obrero · nuevo.txt')
    os.write(fd,b'e');wait('Archivo · Obrero · nuevo.txt')
    assert (Path.home()/'opened-file').read_text()==str(base.parent/'mi repo-worker/nuevo.txt')
    os.write(fd,b'q');wait('Enter abrir');os.write(fd,b'q');time.sleep(.12)
    send('/archivos');wait('principal/obrero')
    os.write(fd,b'w');wait('-worker');os.write(fd,b'q');time.sleep(.12)
    size(17,46);time.sleep(.08);send('/ajustes');wait('Modelos por rol')
    send('');wait('Este proyecto');send('k');wait('Modelos por rol')
    assert json.loads(Path('.matriz/perfil.json').read_text())['routing']=='local'
    send('j');wait('SDD desactivado')
    assert json.loads(Path('.matriz/perfil.json').read_text())['sdd'] is False
    send('');wait('SDD activado')
    assert json.loads(Path('.matriz/perfil.json').read_text())['sdd'] is True
    os.write(fd,b'q');wait('Escribe el objetivo')
    os.write(fd,b'/ex');wait('explore idea')
    os.write(fd,b'\x1b\x15');wait('Escribe el objetivo')
    send('/ajustes');wait('Modelos por rol');send('jjj');wait('Modelo · Obrero')
    send('k');wait('Guardar · Obrero');send('j');wait('Usar ollama/')
    os.write(fd,b'q');time.sleep(.12)
    final_profile=json.loads(Path('.matriz/perfil.json').read_text())
    assert final_profile['roles']['obrero']==f'ollama/matriz-qwen35-2b:{final_profile["context"]//1024}k' and final_profile['sdd'] is True
    send('/contraste');wait('Alto contraste');send('/exit')
    for _ in range(40):
        done,rc=os.waitpid(pid,os.WNOHANG)
        if done: pid=0;assert rc==0;break
        time.sleep(.05)
    assert not pid
    for label in (b'Crear plan',b'Revisar tarea',b'Enter Confirmar',b'Ctrl+C Detener'):
        assert label in seen,label
finally:
    os.close(fd)
    if pid:
        try: os.kill(pid,signal.SIGKILL)
        except ProcessLookupError: pass
        os.waitpid(pid,0)
# Segunda sesión: NO_COLOR y terminal estrecha siguen siendo usables.
pid,fd=pty.fork()
if not pid:
    os.environ.update(TERM='xterm-256color',NO_COLOR='1')
    os.environ.update(LANG='C.UTF-8',LC_ALL='C.UTF-8')
    os.execl(str(Path.home()/'.local/bin/matriz'),'matriz')
try:
    size(24,46);wait(('Describe una tarea','Enter Crear plan'))
    os.write(fd,b'/');wait('Acciones')
    os.write(fd,b'\x1b\x15');time.sleep(.05)
    send('/help ruta');wait('Para ejecutar')
    send('/clear');wait('Describe una tarea')
    size(7,24);frame=wait('Enter Crear plan')
    send('/exit')
    for _ in range(40):
        done,rc=os.waitpid(pid,os.WNOHANG)
        if done: pid=0;assert rc==0;break
        time.sleep(.05)
    assert not pid
finally:
    os.close(fd)
    if pid:
        try: os.kill(pid,signal.SIGKILL)
        except ProcessLookupError: pass
        os.waitpid(pid,0)
print('OK: TUI, acciones primarias, grupos, diagrama, comandos, historial, Markdown, desplazamiento, archivos, cambios, modelos, métricas, NO_COLOR y salida')
