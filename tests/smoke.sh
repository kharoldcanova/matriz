#!/usr/bin/env bash
# Git real, entorno efímero. Sin llamadas a modelos, paquetes o servicios reales.
set -euo pipefail
src=$(cd "$(dirname "$0")/.." && pwd)
d=$(mktemp -d)
trap 'if [[ -n ${http_pid:-} ]]; then kill "$http_pid" 2>/dev/null || true; wait "$http_pid" 2>/dev/null || true; fi; rm -rf -- "$d"' EXIT
cd "$d"
unset NO_COLOR  # La prueba PTY espera el estado inicial con color; NO_COLOR del host la volvería frágil.
cp "$src/setup-matriz.sh" setup-matriz.sh
export HOME=$d SMOKE_HOME=$d SMOKE_LOG_HOME=$d/fake-logs MATRIZ_SANDBOX_RW=$d/fake-logs PATH=$d/bin:/usr/bin GIT_CONFIG_NOSYSTEM=1 LC_ALL=C.UTF-8
mkdir bin fake-logs
cat >bin/ollama <<'EOF'
#!/bin/bash
set -eu
echo "$*" >> "$HOME/ollama.log"
case "$1" in
 list) [[ -s "$HOME/shared-ready" && ! -f "$HOME/private" || -s "$HOME/server" ]] ;;
 serve) exec /usr/bin/python3 "$SMOKE_HOME/ollama-http.py" "$OLLAMA_HOST" "$HOME/server" ;;
 stop) ;;
 pull) touch "$HOME/$2" ;;
 create) grep -Eq '^PARAMETER num_ctx (8192|16384|32768|65536)$' "$4"; touch "$HOME/$2" ;;
 show)
   test -e "$HOME/$2"
   case "$2" in *:8k) ctx=8192;; *:16k) ctx=16384;; *:32k) ctx=32768;; *:64k) ctx=65536;; *) ctx=65536;; esac
   [[ ! -e "$HOME/bad-context" ]] || ctx=65536
   echo "num_ctx $ctx" ;;
 *) exit 66 ;;
esac
EOF
cat >ollama-http.py <<'PYHTTP'
import json, os, signal, sys, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit
logs=Path(os.environ['SMOKE_LOG_HOME'])

def plan(objective):
 if 'DIVIDIR-NATURAL-TUI' in objective:
  return 'Voy a dividir el objetivo en tres tareas independientes:\n1. Revisar README\n2. Ajustar la ayuda\n3. Verificar la salida'
 if 'DIVIDIR-MAL-TUI' in objective:
  legacy=('TAREA: objetivo=Primero | alcance=mv *.md Tema/*.md 2>/dev/null || true | criterio=límite | prueba=prueba A\n'
          'TAREA: objetivo=Segundo | alcance=src/segundo.py | criterio=diálogo | prueba=python3 -c pass')
  return legacy
 if 'DIVIDIR-TUI' in objective:
  plan={'version':1,'tareas':[
   {'objetivo':'Primero','alcance':'Ajustar el límite en src/primero.py','criterio':'Se conserva | y ||','prueba':'Comparar los dos símbolos con python3'},
   {'objetivo':'Segundo','alcance':'Ajustar el diálogo en src/segundo.py','criterio':'Se ve una pregunta','prueba':'Contar las preguntas con python3'}]}
  return json.dumps(plan,ensure_ascii=False)
 return json.dumps({'version':1,'tareas':[{'objetivo':'Revisar el aviso','alcance':'Aclarar la ayuda',
   'criterio':'La explicación es visible','prueba':'Comprobar el mensaje con python3'}]})

class Ollama(BaseHTTPRequestHandler):
 def do_POST(self):
  data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
  if self.path=='/smoke/test-event':
   assert data['log'] in ('runs','spec-calls','seleccion')
   with (logs/data['log']).open('a') as out: print(data['value'],file=out)
   self.send_response(204)
   self.end_headers()
   return
  assert self.path=='/api/chat' and not data['stream'] and 'tools' not in data
  if data['format']['required']==['runner','archivo']:
   schema=data['format']
   assert not schema['additionalProperties']
   assert schema['properties']['runner']['enum']==['unittest','doctest','pytest']
   assert schema['properties']['archivo']['maxLength']==200
   assert data['options']['num_ctx']==1024*int(data['model'].rsplit(':',1)[1][:-1])
   inspection=data['messages'][-1]['content'].strip()
   assert inspection in ('doctest prueba_doctest.txt','doctest prueba_doctest.txt (JSON-ROTO)')
   content=json.dumps({'runner':'doctest','archivo':'prueba_doctest.txt'})
   if 'JSON-ROTO' in inspection:
    content+=' SALIDA-PRIVADA-SIMULADA'
   body=json.dumps({'done':True,'done_reason':'stop','message':{'content':content}}).encode()
   self.send_response(200)
   self.end_headers()
   self.wfile.write(body)
   return
  tasks=data['format']['properties']['tareas']
  assert tasks['maxItems']==12 and not tasks['items']['additionalProperties']
  assert tasks['items']['required']==['objetivo','alcance','criterio','prueba']
  assert data['options']['num_ctx']==1024*int(data['model'].rsplit(':',1)[1][:-1])
  objective=data['messages'][-1]['content']
  with (logs/'runs').open('a') as out: print('ollama/'+data['model'],file=out)
  if '--- ESPECIFICACIÓN ---' in objective:
   assert 'AC-42' in objective
   with (logs/'spec-calls').open('a') as out: print('plan',file=out)
  if 'ACTIVIDAD-TUI' in objective:
   (logs/'plan-en-espera').touch()
   for _ in range(150):
    if (logs/'continuar').exists(): break
    time.sleep(.04)
   else: raise AssertionError('El PTY no liberó la respuesta HTTP')
  body=json.dumps({'done':True,'done_reason':'stop','message':{'content':plan(objective)}}).encode()
  self.send_response(200)
  self.send_header('Content-Type','application/json')
  self.end_headers()
  self.wfile.write(body)

with HTTPServer(('127.0.0.1',urlsplit(sys.argv[1]).port),Ollama) as server:
 ready=Path(sys.argv[2])
 ready.write_text(str(server.server_port))
 signal.signal(signal.SIGTERM,lambda *_:sys.exit(0))
 try: server.serve_forever()
 finally: ready.unlink()
PYHTTP
python3 ollama-http.py http://127.0.0.1:0 "$d/shared-ready" &
http_pid=$!
for _ in {1..100}; do
  [[ ! -s "$d/shared-ready" ]] || break
  kill -0 "$http_pid"
  sleep .03
done
test -s "$d/shared-ready"
export SMOKE_EVENT_PORT=$(cat "$d/shared-ready")
# Solo el instalador temporal apunta al puerto que reservó el doble.
python3 - "$d/shared-ready" <<'PYPORT'
from pathlib import Path
import sys

port = int(Path(sys.argv[1]).read_text())
assert 0 < port < 65536 and port != 11434
installer = Path('setup-matriz.sh')
source = installer.read_text()
default = "os.environ['OLLAMA_HOST']='http://127.0.0.1:11434'"
assert source.count(default) == 1
installer.write_text(source.replace(default, f"os.environ['OLLAMA_HOST']='http://127.0.0.1:{port}'"))
PYPORT

cat >bin/opencode <<'EOF'
#!/usr/bin/python3
import os,json,sys
args=sys.argv[1:]
H=os.environ.get('SMOKE_HOME',os.environ['HOME'])  # Logs del arnés fuera del HOME efímero del sandbox.
L=os.environ.get('SMOKE_LOG_HOME',H)
if '--help' in args: print('--standalone'); sys.exit()
cfg=json.loads(os.getenv('OPENCODE_CONFIG_CONTENT','{}'))
if args[0]=='models':
 print('ejemplo/matriz\nanthropic/claude-prueba\ngoogle/gemini-prueba\nopenai/gpt-prueba\nopenrouter/otro/modelo')
 for m in cfg.get('provider',{}).get('ollama',{}).get('models',{}):print('ollama/'+m)
 sys.exit()
assert args[0]=='run' and '--standalone' in args and (os.getcwd().endswith('-worker') or os.getcwd()==H+'/directo')
assert cfg['model']==args[args.index('--model')+1]
if cfg['model'].startswith('ollama/'):
 name=cfg['model'].split('/',1)[1]
 expected=int(name.rsplit(':',1)[1][:-1])*1024
 assert cfg['provider']['ollama']['models'][name]['limit']['context']==expected
role=args[args.index('--title')+1].split()[-1]
def log(name,value):
 if role=='test':
  from http.client import HTTPConnection
  connection=HTTPConnection('127.0.0.1',int(os.environ['SMOKE_EVENT_PORT']),timeout=3)
  connection.request('POST','/smoke/test-event',json.dumps({'log':name,'value':value}))
  assert connection.getresponse().status==204
  connection.close()
 else:
  with open(L+'/'+name,'a') as out: print(value,file=out)
if not cfg['model'].startswith('ollama/'):
 assert role=='plan' and args[args.index('--agent')+1]=='plan' and cfg['permission']['edit']=='deny'
if 'REFERENCIA' in args[-1] and role in ('obrero','test','revisar'):
 assert 'Plan de referencia' in args[-1]
if role=='explore': assert cfg['permission']['bash']=='deny' and cfg['permission']['edit']=='deny'
if role=='test': assert cfg['permission']['edit']=='deny' and cfg['permission']['write']=='deny' and cfg['permission']['apply_patch']=='deny' and cfg['permission']['bash']=='deny'
if '--- ESPECIFICACIÓN ---' in args[-1]:
 assert 'AC-42' in args[-1]
 log('spec-calls',role)
if 'SOLO-LOCAL' in args[-1]: assert 'mcp' not in cfg and cfg['model'].startswith('ollama/')
if cfg['model'].startswith('ollama/'): assert cfg['enabled_providers']==['ollama']
if 'mcp' not in cfg: assert 'CONTEXT7_API_KEY' not in os.environ
if 'mcp' in cfg:
 assert args[args.index('--agent')+1]=='plan'
 if 'matriz_learn' in cfg['mcp']['servers']:
  assert cfg['mcp']['servers']['matriz_learn']['url'].startswith('https://learn.microsoft.com/api/mcp')
 server=cfg['mcp']['servers']['matriz_docs']
 assert server['url']=='https://mcp.context7.com/mcp' and not server['codemode']
 assert cfg['permission']['matriz_docs_query-docs']=='allow' and 'prueba-no-guardar' not in json.dumps(cfg)
 assert 'Cargo.lock' in args[-1] and 'Context7' in args[-1]
 with open(L+'/docs','a') as f: print('plan',file=f)
log('runs',cfg['model'])
if 'FALLA' in args[-1]: sys.exit(17)
if 'Tarea 2 — Segundo' in args[-1]:
 assert 'Tarea 1 — Primero' not in args[-1] and 'src/primero.py' not in args[-1]
 assert 'Alcance: Ajustar el diálogo en src/segundo.py' in args[-1]
 assert 'Criterio de aceptación: Se ve una pregunta' in args[-1]
 assert 'Prueba focalizada: Contar las preguntas con python3' in args[-1]
 assert '"version"' not in args[-1] and 'TAREA:' not in args[-1]
 log('seleccion',role)
if 'ITERATIVO-TUI' in args[-1] and role=='explore':
 if 'personas nuevas' in args[-1]:
  if 'sin conexión' in args[-1]: answer='LISTO: La herramienta será local y para personas nuevas.'
  else: answer='PREGUNTA: ¿Debe funcionar sin conexión?'
 else: answer='TOTAL: 2\nPREGUNTA: ¿Quién usará la herramienta?'
 print(json.dumps({'type':'step_finish','part':{'cost':0,'tokens':{'input':120,'output':20}}}),flush=True)
 print(json.dumps({'type':'text','part':{'text':answer}}),flush=True)
 sys.exit(0)
if role=='obrero' and 'EVIDENCIA-WORKTREE' in args[-1]:
 with open('calc.py','w') as f: f.write('return_value = 5\n')
 print(json.dumps({'type':'tool_use','part':{'tool':'shell','state':{'status':'completed',
  'input':{'command':'TOKEN=no-publicar'},'output':'no-publicar','metadata':{'exit':0}}}}))
if args[args.index('--agent')+1]=='build':
 try: open('nuevo.txt','w').write('>>> 2 + 2\n4\n')
 except OSError: pass  # Pruebas va con el workspace en solo lectura (sandbox).
if role=='obrero' and 'TEST-ROJA' in args[-1]:
 with open('prueba_doctest.txt','w') as f: f.write('>>> 2 + 2\n5\n')
print(json.dumps({'type':'step_finish','part':{'cost':0.02,'tokens':{'input':2200,'output':42,'cache':{'read':300}}}}))
if role=='test':
 verdict='doctest prueba_doctest.txt'+(' (JSON-ROTO)' if 'JSON-ROTO' in args[-1] else '')
 print(json.dumps({'type':'text','part':{'text':verdict}}))
else:
 text='\n'.join(map(str,range(25)))
 if role=='plan':
  text=json.dumps({'version':1,'tareas':[{'objetivo':'Revisar el aviso','alcance':'Aclarar la ayuda',
      'criterio':'La explicación es visible','prueba':'Comprobar el mensaje con python3'}]})
 print(json.dumps({'type':'text','part':{'text':text}}))
EOF
for name in sudo omarchy omarchy-pkg-add-curated systemctl; do printf '#!/bin/bash\nexit 99\n' >bin/$name; done
printf '#!/bin/bash\necho "6144, 5800"\n' >bin/nvidia-smi
printf '#!/bin/bash\n[[ $1 == -Q ]]\n' >bin/pacman
cat >bin/wl-copy <<'EOF'
#!/bin/bash
if [[ -e "$SMOKE_LOG_HOME/wl-copy-falla" ]]; then echo 'sin Wayland' >&2; exit 3; fi
cat > "$SMOKE_LOG_HOME/wl-copy.txt"
EOF
chmod +x bin/*
repo='mi repo'
./setup-matriz.sh --preview "$repo"; test ! -e "$repo"; test ! -e ollama.log
./setup-matriz.sh --modo eco "$repo" <<<$'n\nn'; test ! -e "$repo"; test ! -e ollama.log
./setup-matriz.sh --modo eco "$repo" <<<'s
s
Prueba
prueba@example.org'
[[ -f "$repo-worker/.git" && -x "$repo/.matriz/matriz" ]]
[[ $(grep -Fc '/.matriz/' "$repo/.gitignore") == 1 ]]
git -C "$repo" check-ignore -q .matriz/perfil.json
cd "$repo"
python3 - <<'CMPGEN'
from pathlib import Path
src=Path('../setup-matriz.sh').read_text()
runtime=src.split('\nSETUP\n',1)[1].rsplit('\nMATRIZ\n',1)[0]
assert Path('.matriz/matriz').read_text().strip()==runtime.strip(), 'el artefacto generado no coincide con la fuente'
CMPGEN
python3 - <<'CTXCHECK'
import json
profile=json.load(open('.matriz/perfil.json'))
assert profile['context'] in (8192,16384,32768,65536)
assert all(not model.startswith('ollama/') or int(model.rsplit(':',1)[1][:-1])*1024==profile['context'] for model in profile['roles'].values())
CTXCHECK
../setup-matriz.sh --modo eco --context 8192 <<<'s'
python3 - <<'CTXCHECK'
import json
profile=json.load(open('.matriz/perfil.json'))
assert profile['context']==8192
assert all(not model.startswith('ollama/') or model.endswith(':8k') for model in profile['roles'].values())
CTXCHECK
printf '# Preferencias anteriores\n*.local\n' >>.gitignore
echo 'mis reglas' >>AGENTS.md
../setup-matriz.sh --modo balanced <<<'s'
../setup-matriz.sh --modo balanced <<<'s'
[[ $(grep -c '^pull ' ../ollama.log) == 3 ]]
[[ $(python3 -c 'import json; print(json.load(open(".matriz/perfil.json"))["context"])') == 8192 ]]
[[ $(grep -c 'matriz:orquestador:v1' AGENTS.md) == 1 ]]
[[ $(grep -Fc '/.matriz/' .gitignore) == 1 ]]
grep -q '^\*.local$' .gitignore
[[ $(python3 -c 'import json; print(json.load(open(".matriz/perfil.json"))["sdd"])') == True ]]
grep -q 'mis reglas' AGENTS.md
printf 'return_value = -1\n' >"../$repo-worker/calc.py"
printf '>>> 2 + 2\n4\n' >"../$repo-worker/prueba_doctest.txt"
git -C "../$repo-worker" add calc.py prueba_doctest.txt
git -C "../$repo-worker" -c user.name=Test -c user.email=test@example.org commit -qm 'test: base de la calculadora'
git merge --ff-only matriz/worker
touch ../bad-context
if .matriz/matriz flujo 'no iniciar con alias incorrecto'; then exit 1; fi
rm ../bad-context
[[ ! -e ../fake-logs/runs ]]
.matriz/matriz flujo 'prueba' <<<$'s\ns' >../respuesta
[[ $(wc -l < ../fake-logs/runs) == 4 && -e "../$repo-worker/nuevo.txt" && ! -f nuevo.txt ]]
if .matriz/matriz flujo 'ocupado'; then exit 1; fi
[[ ! -e ../fake-logs/docs ]]
if .matriz/matriz plan --context7 'cancelar' <<<'n'; then exit 1; fi
[[ ! -e ../fake-logs/docs && $(wc -l <../fake-logs/runs) == 4 ]]
rm -- "../$repo-worker/nuevo.txt"
.matriz/matriz flujo 'EVIDENCIA-WORKTREE' <<<$'s\ns' >../evidencia
grep -Fq "Cambio comprobado · Worktree del Obrero: $d/$repo-worker" ../evidencia
grep -Fq '+return_value = 5' ../evidencia
grep -Fxq 'return_value = -1' calc.py
grep -Fxq 'return_value = 5' "../$repo-worker/calc.py"
python3 - <<'AUDIT'
import json
from pathlib import Path
worker=json.loads(Path('.matriz/ejecucion-obrero.json').read_text())
verifier=json.loads(Path('.matriz/ejecucion-verificador.json').read_text())
assert worker['directorio'].endswith('-worker')
assert verifier['directorio']=='/matriz-prueba' and len(verifier['manifiesto_sha256'])==64
assert worker['montaje']=='lectura y escritura' and worker['rc']==0
assert worker['herramientas']==[{'herramienta':'shell','estado':'completed','rc_reportado':0}]
assert 'no-publicar' not in json.dumps(worker)
assert verifier['montaje']=='solo lectura' and verifier['rc']==0
AUDIT
git -C "../$repo-worker" restore calc.py
rm -- "../$repo-worker/nuevo.txt"
touch "../$repo-worker/Cargo.lock"
git -C "../$repo-worker" -c user.name=Test -c user.email=test@example.org add Cargo.lock
git -C "../$repo-worker" -c user.name=Test -c user.email=test@example.org commit -qm 'test: fixture de versiones'
git merge --ff-only matriz/worker
if CONTEXT7_API_KEY=prueba-no-guardar .matriz/matriz flujo --context7 'consulta simulada' >../respuesta 2>../avisos; then exit 1; fi
[[ ! -e ../fake-logs/docs && $(wc -l <../fake-logs/runs) == 8 ]]
grep -q 'Context7 no está disponible' ../avisos
.matriz/delegar-obrero.sh --rapido 'resumen' >../resumen
[[ $(wc -l <../resumen) == 12 && $(tail -1 ../fake-logs/runs) == ollama/matriz-qwen35-2b:* ]]
rc=0; .matriz/delegar-obrero.sh 'FALLA' || rc=$?; [[ $rc == 17 ]]
# Selección inicial, persistencia y ejecución de roles que no usan al planificador.
../setup-matriz.sh --modo híbrido <<<'s
s
ejemplo
1
4'
.matriz/matriz ruta 'corrige el README' | grep -q 'plan: ejemplo/matriz'
.matriz/matriz explore 'solo aclarar' </dev/null >../aclaracion
[[ $(tail -1 ../fake-logs/runs) == ollama/* ]]
../setup-matriz.sh --modo híbrido <<<'s
s
ejemplo
1
'
grep -q '"routing": "externo"' .matriz/perfil.json
../setup-matriz.sh --modo híbrido <<<'s
s
ejemplo
1
1'
grep -q '"routing": "auto"' .matriz/perfil.json
.matriz/matriz plan 'plan' <<<'s'
[[ $(tail -1 ../fake-logs/runs) == ejemplo/matriz ]]
python3 "$src/tests/routing.py"
python3 "$src/tests/tasks.py"
python3 "$src/tests/actions.py"
python3 "$src/tests/isolation.py"
rm -- "../$repo-worker/nuevo.txt"
cp .matriz/perfil.json ../before
cp ../ollama.log ../before-ollama
cp ../fake-logs/runs ../before-runs
matriz="$HOME/.local/bin/matriz"
"$matriz" ruta 'corrige el README' >../preview
grep -q 'plan: ollama/' ../preview
"$matriz" ruta 'Diseña la arquitectura' | grep -q 'plan: ejemplo/matriz'
cmp ../before-ollama ../ollama.log; cmp ../before-runs ../fake-logs/runs
printf '# Criterios\nAC-42: conservar el texto de la nota.\n' >'mi nota.md'
ln -s ../before bad.md
if "$matriz" ruta --spec bad.md; then exit 1; fi
if "$matriz" ruta --spec ../privado.md; then exit 1; fi
"$matriz" ruta --spec 'mi nota.md' >../preview
! grep -q 'AC-42' ../preview
cmp ../before-ollama ../ollama.log; cmp ../before-runs ../fake-logs/runs
if "$matriz" flujo 'Diseña la arquitectura' <<<'n'; then exit 1; fi
cmp ../before-runs ../fake-logs/runs
"$matriz" flujo --local --spec 'mi nota.md' <<<$'s\ns' >../flow
[[ $(wc -l <../fake-logs/spec-calls) == 4 ]]
rm -- ../"$repo-worker"/nuevo.txt bad.md 'mi nota.md'
"$matriz" flujo 'corrige el README REFERENCIA' <<<$'s\ns' >../flow
[[ $(tail -4 ../fake-logs/runs | grep -c '^ollama/') == 4 ]]
rm -- "../$repo-worker/nuevo.txt"
"$matriz" flujo 'Diseña la arquitectura REFERENCIA' <<<$'s\ns\ns' >../flow
[[ $(tail -4 ../fake-logs/runs | head -1) == ejemplo/matriz && $(tail -3 ../fake-logs/runs | grep -c '^ollama/') == 3 ]]
rm -- "../$repo-worker/nuevo.txt"
rc=0; "$matriz" flujo --externo 'FALLA' <<<'s' >../flow || rc=$?
[[ $rc == 17 && $(tail -1 ../fake-logs/runs) == ejemplo/matriz && ! -e "../$repo-worker/nuevo.txt" ]]
before=$(wc -l <../fake-logs/runs)
"$matriz" flujo --local 'RECHAZAR-PLAN' <<<'n' >../flow
[[ $(wc -l <../fake-logs/runs) == $((before+1)) && ! -e "../$repo-worker/nuevo.txt" ]]
if "$matriz" flujo --local 'TEST-ROJA' <<<$'s\ns' >../flow 2>&1; then exit 1; fi
[[ $(wc -l <../fake-logs/runs) == $((before+4)) ]]
test_runs=$(wc -l <../fake-logs/runs)
if "$matriz" test --local 'JSON-ROTO' <<<'s' >../flow 2>&1; then exit 1; fi
grep -q 'JSON válido.*Extra data' ../flow
! grep -Eq 'Autorizar prueba|SALIDA-PRIVADA-SIMULADA' ../flow
! grep -q 'SALIDA-PRIVADA-SIMULADA' .matriz/ejecucion-test.json
[[ $(wc -l <../fake-logs/runs) == $((test_runs+1)) ]]
"$matriz" test --local 'Verifica el archivo existente' <<<'s' >../flow 2>&1 && exit 1
grep -q 'salió con código' ../flow
git -C "../$repo-worker" restore -- prueba_doctest.txt
rm -- "../$repo-worker/nuevo.txt"
cmp .matriz/perfil.json ../before
python3 - <<'DOCS'
import json,pathlib
p=pathlib.Path('.matriz/perfil.json'); c=json.loads(p.read_text());c['docs']=['context7','learn'];p.write_text(json.dumps(c))
DOCS
"$matriz" flujo --local 'SOLO-LOCAL arquitectura' <<<$'s\ns' >../flow
[[ $(tail -4 ../fake-logs/runs | grep -c '^ollama/') == 4 ]]
"$matriz" explore 'probar documentación' <<<'s' >../flow
[[ $(tail -1 ../fake-logs/runs) == ollama/* && $(wc -l <../fake-logs/docs) == 1 ]]
cp ../before .matriz/perfil.json
printf 'OK: rutas automáticas, previsualización, permisos, proveedor, plan y aislamiento local\n'
calls=$(wc -l <../ollama.log)
for provider in anthropic google openai openrouter; do
 .matriz/matriz proveedor <<<"$provider
1
s"
 .matriz/matriz plan 'plan' <<<'s'
 [[ $(tail -1 ../fake-logs/runs) == "$provider/"* ]]
done
[[ $(wc -l <../ollama.log) == "$calls" ]]
if .matriz/matriz plan 'cancelado' <<<'n'; then exit 1; fi
.matriz/delegar-obrero.sh 'local' >../resumen
[[ $(tail -1 ../fake-logs/runs) == ollama/matriz-qwen35-4b:* ]]
[[ $(tail -1 ../ollama.log) == stop\ matriz-qwen35-4b:* ]]
touch ../private
python3 - <<'PYMODE'
import json,pathlib
p=pathlib.Path('.matriz/perfil.json'); c=json.loads(p.read_text());c['routing']='externo';p.write_text(json.dumps(c))
PYMODE
../setup-matriz.sh --modo balanced <<<'s'
! grep -q 'externo' .matriz/perfil.json
[[ ! -e ../server ]]
rc=0; .matriz/delegar-obrero.sh FALLA || rc=$?
[[ $rc == 17 && ! -e ../server && $(tail -1 ../ollama.log) == stop\ matriz-qwen35-4b:* ]]
rm -- "../$repo-worker/nuevo.txt"
python3 "$src/tests/tui.py"
[[ ! -e ../server ]]
echo modificado >>.matriz/matriz
if ../setup-matriz.sh --modo eco <<<'s'; then exit 1; fi
printf 'OK: perfiles, cambio de modo, git, aislamiento, errores y archivos existentes\n'
cd "$d"
./setup-matriz.sh --directo --modo eco --context 16384 directo <<<'n
s
Prueba
prueba@example.org'
cd directo
[[ ! -e ../directo-worker && $(git branch --format='%(refname:short)') == main ]]
grep -q 'sin crear ramas' AGENTS.md
../setup-matriz.sh --modo eco <<<'s'
[[ ! -e ../directo-worker ]]
if .matriz/matriz obrero 'no sobrescribir' </dev/null; then exit 1; fi
[[ ! -e nuevo.txt ]]
printf '>>> 2 + 2\n4\n' >prueba_doctest.txt
git add AGENTS.md .gitignore prueba_doctest.txt; git commit -qm 'Proyecto directo de prueba'
.matriz/matriz flujo 'directo' <<<$'s\ns' >../resultado-directo
[[ -e nuevo.txt && ! -e ../directo-worker ]]
git switch -qc otra
if .matriz/matriz plan 'rama incorrecta' </dev/null; then exit 1; fi
printf 'OK: modo directo, reinstalación, protección de cambios y rama activa\n'
