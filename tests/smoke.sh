#!/usr/bin/env bash
# Git real, entorno efímero. Sin llamadas a modelos, paquetes o servicios reales.
set -euo pipefail
src=$(cd "$(dirname "$0")/.." && pwd)
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
cd "$d"
cp "$src/setup-matriz.sh" setup-matriz.sh
export HOME=$d PATH=$d/bin:/usr/bin GIT_CONFIG_NOSYSTEM=1 LC_ALL=C.UTF-8
mkdir bin
cat >bin/ollama <<'EOF'
#!/bin/bash
set -eu
echo "$*" >> "$HOME/ollama.log"
case "$1" in
 list) [[ ! -f "$HOME/private" || -e "$HOME/server" ]] ;;
 serve) echo $$ > "$HOME/server"; trap 'rm -f "$HOME/server"; exit 0' TERM; while true; do sleep .03; done ;;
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
cat >bin/opencode <<'EOF'
#!/usr/bin/python3
import os,json,sys
args=sys.argv[1:]
if '--help' in args: print('--standalone'); sys.exit()
cfg=json.loads(os.getenv('OPENCODE_CONFIG_CONTENT','{}'))
if args[0]=='models':
 print('ejemplo/matriz\nanthropic/claude-prueba\ngoogle/gemini-prueba\nopenai/gpt-prueba\nopenrouter/otro/modelo')
 for m in cfg.get('provider',{}).get('ollama',{}).get('models',{}):print('ollama/'+m)
 sys.exit()
assert args[0]=='run' and '--standalone' in args and (os.getcwd().endswith('-worker') or os.getcwd()==os.environ['HOME']+'/directo')
assert cfg['model']==args[args.index('--model')+1]
if cfg['model'].startswith('ollama/'):
 name=cfg['model'].split('/',1)[1]
 expected=int(name.rsplit(':',1)[1][:-1])*1024
 assert cfg['provider']['ollama']['models'][name]['limit']['context']==expected
role=args[args.index('--title')+1].split()[-1]
if not cfg['model'].startswith('ollama/'):
 assert role=='plan' and args[args.index('--agent')+1]=='plan' and cfg['permission']['edit']=='deny'
if 'REFERENCIA' in args[-1] and role in ('obrero','test','revisar'):
 assert 'Plan de referencia' in args[-1]
if role=='explore': assert cfg['permission']['bash']=='deny' and cfg['permission']['edit']=='deny'
if '--- ESPECIFICACIÓN ---' in args[-1]:
 assert 'AC-42' in args[-1]
 with open(os.environ['HOME']+'/spec-calls','a') as out:print(role,file=out)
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
 with open(os.environ['HOME']+'/docs','a') as f: print('plan',file=f)
with open(os.environ['HOME']+'/runs','a') as out: print(cfg['model'],file=out)
if 'FALLA' in args[-1]: sys.exit(17)
if 'DIVIDIR-TUI' in args[-1]:
 assert role=='plan'
 print(json.dumps({'type':'text','part':{'text':'TAREA: Primero | límite | prueba A\nTAREA: Segundo | diálogo | prueba B'}}))
 sys.exit(0)
if 'Objetivo: Segundo' in args[-1]:
 assert 'Primero' not in args[-1] and 'prueba A' not in args[-1] and 'prueba B' in args[-1] and 'AC-01: diálogo' in args[-1]
 with open(os.environ['HOME']+'/seleccion','a') as f: print(role,file=f)
 if role=='test':
  print(json.dumps({'type':'tool_use','part':{'tool':'bash','callID':'runner','state':{'status':'completed','input':{'command':'pytest -q tests/dialogo.py'},'output':'no-publicar\n12/40 tests'}}}))
if 'ITERATIVO-TUI' in args[-1] and role=='explore':
 if 'personas nuevas' in args[-1]:
  if 'sin conexión' in args[-1]: answer='LISTO: La herramienta será local y para personas nuevas.'
  else: answer='PREGUNTA: ¿Debe funcionar sin conexión?'
 else: answer='TOTAL: 2\nPREGUNTA: ¿Quién usará la herramienta?'
 print(json.dumps({'type':'step_finish','part':{'cost':0,'tokens':{'input':120,'output':20}}}),flush=True)
 print(json.dumps({'type':'text','part':{'text':answer}}),flush=True)
 sys.exit(0)
if 'ACTIVIDAD-TUI' in args[-1] and role=='plan':
 import time
 print(json.dumps({'type':'step_start'}),flush=True)
 print(json.dumps({'type':'text','part':{'text':'Inspección inicial'}}),flush=True)
 for status in ('running','completed'):
  print(json.dumps({'type':'tool_use','part':{'tool':'read','callID':'a','state':{'status':status,'input':{'filePath':'src/prueba.py'},'output':'no-publicar'}}}),flush=True)
  if status=='running':
   for _ in range(150):
    if os.path.exists(os.environ['HOME']+'/continuar'): break
    time.sleep(.04)
   else: sys.exit(99)

if args[args.index('--agent')+1]=='build': open('nuevo.txt','w').write('ok')
print(json.dumps({'type':'step_finish','part':{'cost':0.02,'tokens':{'input':2200,'output':42,'cache':{'read':300}}}}))
print(json.dumps({'type':'text','part':{'text':'\n'.join(map(str,range(25)))}}))
EOF
for name in sudo omarchy omarchy-pkg-add-curated systemctl; do printf '#!/bin/bash\nexit 99\n' >bin/$name; done
printf '#!/bin/bash\necho "6144, 5800"\n' >bin/nvidia-smi
printf '#!/bin/bash\n[[ $1 == -Q ]]\n' >bin/pacman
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
touch ../bad-context
if .matriz/matriz flujo 'no iniciar con alias incorrecto'; then exit 1; fi
rm ../bad-context
[[ ! -e ../runs ]]
.matriz/matriz flujo 'prueba' >../respuesta
[[ $(wc -l < ../runs) == 4 && -e "../$repo-worker/nuevo.txt" && ! -f nuevo.txt ]]
if .matriz/matriz flujo 'ocupado'; then exit 1; fi
[[ ! -e ../docs ]]
if .matriz/matriz plan --context7 'cancelar' <<<'n'; then exit 1; fi
[[ ! -e ../docs && $(wc -l <../runs) == 4 ]]
rm -- "../$repo-worker/nuevo.txt"
touch "../$repo-worker/Cargo.lock"
git -C "../$repo-worker" -c user.name=Test -c user.email=test@example.org add Cargo.lock
git -C "../$repo-worker" -c user.name=Test -c user.email=test@example.org commit -qm 'test: fixture de versiones'
git merge --ff-only matriz/worker
CONTEXT7_API_KEY=prueba-no-guardar .matriz/matriz flujo --context7 'consulta simulada' <<<'s' >../respuesta
[[ $(wc -l <../docs) == 1 && $(wc -l <../runs) == 8 ]]
grep -q 'no se observó una consulta' ../respuesta
.matriz/delegar-obrero.sh --rapido 'resumen' >../resumen
[[ $(wc -l <../resumen) == 12 && $(tail -1 ../runs) == ollama/matriz-qwen35-2b:* ]]
rc=0; .matriz/delegar-obrero.sh 'FALLA' || rc=$?; [[ $rc == 17 ]]
# Selección inicial, persistencia y ejecución de roles que no usan al planificador.
../setup-matriz.sh --modo híbrido <<<'s
s
ejemplo
1
4'
.matriz/matriz ruta 'corrige el README' | grep -q 'plan: ejemplo/matriz'
.matriz/matriz explore 'solo aclarar' </dev/null >../aclaracion
[[ $(tail -1 ../runs) == ollama/* ]]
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
[[ $(tail -1 ../runs) == ejemplo/matriz ]]
python3 "$src/tests/routing.py"
python3 "$src/tests/tasks.py"
rm -- "../$repo-worker/nuevo.txt"
cp .matriz/perfil.json ../before
cp ../ollama.log ../before-ollama
cp ../runs ../before-runs
matriz="$HOME/.local/bin/matriz"
"$matriz" ruta 'corrige el README' >../preview
grep -q 'plan: ollama/' ../preview
"$matriz" ruta 'Diseña la arquitectura' | grep -q 'plan: ejemplo/matriz'
cmp ../before-ollama ../ollama.log; cmp ../before-runs ../runs
printf '# Criterios\nAC-42: conservar el texto de la nota.\n' >'mi nota.md'
ln -s ../before bad.md
if "$matriz" ruta --spec bad.md; then exit 1; fi
if "$matriz" ruta --spec ../privado.md; then exit 1; fi
"$matriz" ruta --spec 'mi nota.md' >../preview
! grep -q 'AC-42' ../preview
cmp ../before-ollama ../ollama.log; cmp ../before-runs ../runs
if "$matriz" flujo 'Diseña la arquitectura' <<<'n'; then exit 1; fi
cmp ../before-runs ../runs
"$matriz" flujo --local --spec 'mi nota.md' </dev/null >../flow
[[ $(wc -l <../spec-calls) == 4 ]]
rm -- ../"$repo-worker"/nuevo.txt bad.md 'mi nota.md'
"$matriz" flujo 'corrige el README REFERENCIA' </dev/null >../flow
[[ $(tail -4 ../runs | grep -c '^ollama/') == 4 ]]
rm -- "../$repo-worker/nuevo.txt"
"$matriz" flujo 'Diseña la arquitectura REFERENCIA' <<<'s' >../flow
[[ $(tail -4 ../runs | head -1) == ejemplo/matriz && $(tail -3 ../runs | grep -c '^ollama/') == 3 ]]
rm -- "../$repo-worker/nuevo.txt"
rc=0; "$matriz" flujo --externo 'FALLA' <<<'s' >../flow || rc=$?
[[ $rc == 17 && $(tail -1 ../runs) == ejemplo/matriz && ! -e "../$repo-worker/nuevo.txt" ]]
cmp .matriz/perfil.json ../before
python3 - <<'DOCS'
import json,pathlib
p=pathlib.Path('.matriz/perfil.json'); c=json.loads(p.read_text());c['docs']=['context7','learn'];p.write_text(json.dumps(c))
DOCS
"$matriz" flujo --local 'SOLO-LOCAL arquitectura' </dev/null >../flow
[[ $(tail -4 ../runs | grep -c '^ollama/') == 4 ]]
"$matriz" explore 'probar documentación' <<<'s' >../flow
[[ $(tail -1 ../runs) == ollama/* && $(wc -l <../docs) == 2 ]]
cp ../before .matriz/perfil.json
printf 'OK: rutas automáticas, previsualización, permisos, proveedor, plan y aislamiento local\n'
calls=$(wc -l <../ollama.log)
for provider in anthropic google openai openrouter; do
 .matriz/matriz proveedor <<<"$provider
1
s"
 .matriz/matriz plan 'plan' <<<'s'
 [[ $(tail -1 ../runs) == "$provider/"* ]]
done
[[ $(wc -l <../ollama.log) == "$calls" ]]
if .matriz/matriz plan 'cancelado' <<<'n'; then exit 1; fi
.matriz/delegar-obrero.sh 'local' >../resumen
[[ $(tail -1 ../runs) == ollama/matriz-qwen35-4b:* ]]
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
git add AGENTS.md .gitignore; git commit -qm 'Proyecto directo de prueba'
.matriz/matriz flujo 'directo' </dev/null >../resultado-directo
[[ -e nuevo.txt && ! -e ../directo-worker ]]
git switch -qc otra
if .matriz/matriz plan 'rama incorrecta' </dev/null; then exit 1; fi
printf 'OK: modo directo, reinstalación, protección de cambios y rama activa\n'
