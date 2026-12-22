#!/usr/bin/env bash
# Uso: ./setup-orchestrator.sh [ruta-del-repo] (por defecto, el directorio actual).
set -euo pipefail
unset CDPATH GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR
fail() { printf 'Error: %s\n' "$*" >&2; exit 1; }
(( $# <= 1 )) || fail "Uso: $0 [ruta-del-repo]"

missing=()
for cmd in git ollama opencode; do
  command -v "$cmd" >/dev/null || missing+=("$cmd")
done
(( ${#missing[@]} == 0 )) || fail "Faltan en PATH: ${missing[*]}"

repo=$(git -C "${1:-.}" rev-parse --show-toplevel 2>/dev/null) || fail 'Indica un repositorio Git no bare.'
cd -P -- "$repo"
git rev-parse --verify --quiet 'HEAD^{commit}' >/dev/null || fail 'El repo necesita un primer commit.'
worker="${PWD}-worker"
branch=orchestrator/worker
helper=.orchestrator/delegar-obrero.sh
marker='<!-- astra:orchestrator -->'

for path in .orchestrator "$helper" AGENTS.md "$worker"; do
  [[ ! -L $path ]] || fail "No se modificará el enlace simbólico: $path"
done
[[ ! -e .orchestrator || -d .orchestrator ]] || fail '.orchestrator no es un directorio.'
[[ ! -e AGENTS.md || -f AGENTS.md ]] || fail 'AGENTS.md no es un archivo normal.'
if [[ -e $worker ]]; then
  [[ -f $worker/.git && $(git -C "$worker" rev-parse --show-toplevel) == "$worker" &&
     $(git -C "$worker" rev-parse --path-format=absolute --git-common-dir) == "$(git rev-parse --path-format=absolute --git-common-dir)" &&
     $(git -C "$worker" symbolic-ref -q HEAD) == "refs/heads/$branch" ]] || fail "Destino ocupado por otro árbol o rama: $worker"
elif git show-ref --verify --quiet "refs/heads/$branch"; then
  fail "La rama $branch ya existe sin el worktree esperado. Revisa git worktree list."
fi

# MemTotal se expresa en KiB. El umbral de 16 GB es de 16 000 000 000 bytes.
ram_kib=$(awk '/^MemTotal:/ {print $2; exit}' /proc/meminfo)
[[ $ram_kib =~ ^[1-9][0-9]*$ ]] || fail 'No se pudo leer la RAM.'
coder=qwen2.5-coder:3b
if (( ram_kib * 1024 >= 16000000000 )); then coder=qwen2.5-coder:7b; fi
fast=llama3.2:3b

# Preparar el contenido antes de descargar; no sobrescribir ediciones locales.
render_helper() {
  printf '#!/usr/bin/env bash\ncoder=%q\nfast=%q\n' "$coder" "$fast"
  cat <<'WORKER'
set -euo pipefail
unset CDPATH GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR
model=$coder
if [[ ${1:-} == --rapido ]]; then model=$fast; shift; fi
if [[ -z ${1:-} ]]; then
  echo 'Uso: .orchestrator/delegar-obrero.sh [--rapido] "tarea"' >&2
  exit 2
fi
cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
worker="${PWD}-worker"
common=$(git rev-parse --path-format=absolute --git-common-dir)
if [[ -L $worker || ! -f $worker/.git ||
      $(git -C "$worker" rev-parse --show-toplevel) != "$worker" ||
      $(git -C "$worker" rev-parse --path-format=absolute --git-common-dir) != "$common" ||
      $(git -C "$worker" symbolic-ref -q HEAD) != refs/heads/orchestrator/worker ]]; then
  echo 'No se encontró el worktree esperado en la rama orchestrator/worker.' >&2
  exit 1
fi
cd -- "$worker"

# Configuración exclusiva de este proceso: no requiere editar la configuración global.
export OPENCODE_CONFIG_CONTENT="$(cat <<JSON
{
  "enabled_providers": ["ollama"],
  "model": "ollama/$model",
  "small_model": "ollama/$fast",
  "provider": {
    "ollama": {
      "npm": "@ai-sdk/openai-compatible",
      "name": "Ollama local",
      "options": {"baseURL": "http://127.0.0.1:11434/v1", "apiKey": "ollama"},
      "models": {
        "$coder": {"name": "$coder"},
        "$fast": {"name": "$fast"}
      }
    }
  }
}
JSON
)"
prompt="Eres el obrero local, no Astra. Trabaja solo en este worktree, sin delegar ni hacer commit, push o despliegues. Respeta AGENTS.md. Resume cambios, pruebas y bloqueos en un máximo de cinco líneas. Tarea: $*"
rc=0
opencode run --agent build --model "ollama/$model" "$prompt" </dev/null 2>&1 | tail -n 12 || rc=$?
git --no-pager diff --stat HEAD --
exit "$rc"
WORKER
}

if [[ -e $helper ]]; then
  [[ -f $helper ]] && render_helper | cmp -s - "$helper" || fail "Ya existe un archivo distinto: $helper. Revísalo antes de continuar."
fi
export OLLAMA_HOST=http://127.0.0.1:11434
ollama list >/dev/null 2>&1 || fail 'Ollama no responde en localhost:11434. Inicia el servicio o ejecuta ollama serve en otra terminal.'
for model in "$coder" "$fast"; do
  ollama show "$model" >/dev/null 2>&1 || ollama pull "$model"
done

if [[ ! -e $worker ]]; then
  git worktree add -b "$branch" "$worker" HEAD
fi
mkdir -p .orchestrator
if [[ ! -e $helper ]]; then
  (set -C; render_helper > "$helper")
fi
chmod u+x "$helper"
if [[ ! -f AGENTS.md ]] || ! grep -Fxq -- "$marker" AGENTS.md; then
  if [[ -s AGENTS.md ]]; then printf '\n\n' >> AGENTS.md; fi
  cat >> AGENTS.md <<'RULE'
<!-- astra:orchestrator -->
## Astra: planificación y delegación local

- Solo Astra delega. Planifica y encarga al obrero la implementación y las pruebas desde la raíz con `.orchestrator/delegar-obrero.sh 'objetivo, alcance y criterio de aceptación'`. Para tareas breves usa `--rapido` antes de la tarea. El obrero no vuelve a delegar.
- Envía rutas y requisitos concretos, no historiales ni archivos completos. Usa el resumen y las estadísticas; consulta solo los fragmentos necesarios para verificar el resultado o investigar un fallo.
- El obrero trabaja en `../<nombre-repo>-worker`, rama `orchestrator/worker`. Parte de HEAD al crearse; no recibe automáticamente cambios posteriores. Comprueba su base y estado antes de delegar, incluidos archivos nuevos que no figuran en `git diff --stat`. No ejecutes tareas en paralelo sobre ese árbol.
- No hagas commits, integraciones, push ni despliegues sin autorización.
RULE
fi
printf 'Listo. Repo: %s\nWorktree: %s\nCódigo: %s | Rápido: %s\n' "$PWD" "$worker" "$coder" "$fast"
