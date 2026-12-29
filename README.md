# Matriz · Planificador bajo demanda

**Proyecto discontinuado. Matriz no se recomienda para uso real.** El repositorio conserva el parche final y la documentación histórica del experimento. Los aprendizajes quedan como referencia para Agent Bootstrap. El desarrollo de Matriz termina aquí.

| Corrida | Unitarias | Aceptación externa | Duración | Resultado |
| --- | --- | --- | --- | --- |
| Matriz histórica | Sin verificar | 4/5 | ≈3:58 | El Obrero dejó el árbol intacto. Pruebas rechazó la inspección por longitud. |
| OpenCode directo | 4/4 | 5/5 | 2:21 | OpenCode corrigió el código y terminó su sesión. |
| Matriz con el parche | 4/4 | 5/5 | 8:47 | El código pasó la evaluación externa. Tras dos intervenciones, el flujo se detuvo antes de Revisión por dependencias omitidas del snapshot. |

La corrida histórica usó un runtime distinto del publicado en `fbe4307`. La causa de los errores de herramientas del Obrero quedó indeterminada. El [informe de cierre del benchmark](docs/benchmark-cierre.md) recoge las evidencias, los límites de la comparación y los aprendizajes.

## Referencia histórica del prototipo

Las instrucciones que siguen describen el funcionamiento de la versión experimental.

Un instalador para Arch Linux y Omarchy. Solo hace falta transportar `setup-matriz.sh`; no necesitas clonar este repositorio ni instalar Rust. Bash inicia Python 3 (biblioteca estándar). La aplicación de consola ejecuta procesos únicamente al invocarla. No instala un demonio, temporizador ni interfaz gráfica.

## Uso diario: tres pasos

1. Si aún no tienes `matriz`, usa el instalador que se indica abajo. Si ya está instalado, ejecuta `matriz` en el repo y responde al asistente.
2. Abre `matriz` en ese repo y escribe una tarea normal; no hace falta aprender comandos para empezar.
3. Si necesitas opciones, escribe `/`: muestra solo las acciones válidas ahora y los grupos Configuración, Diagnóstico y Ayuda, sin la lista de 30 comandos. Para ver qué modelos se elegirían sin ejecutar, usa `/simular` (también `/ruta`). Para configurar el proyecto, abre F4 o `/` → Configuración.

SDD es opcional: si lo activas durante la configuración, `/explore` guía el descubrimiento y `/spec` ejecuta una especificación revisada. `?` muestra la guía breve; `/help` la lista completa por categorías y `/help comando` explica una opción concreta.

## Preparar un equipo

Primera instalación desde una copia confiable de este repositorio (sustituye la ruta por el proyecto de destino):

```bash
bash setup-matriz.sh --preview ~/Work/proyecto
bash setup-matriz.sh ~/Work/proyecto
```

La vista previa no instala. Si dudas, elige el perfil recomendado y deja SDD apagado hasta que necesites especificar requisitos. Cuando termine, abre el proyecto. Si el comando global no está en tu `PATH`, usa `.matriz/matriz` desde la raíz.

```bash
cd ~/Work/proyecto
matriz
```

Si el repositorio aún no está preparado, `matriz` lo detecta, pide confirmación y ejecuta el asistente automáticamente. Para elegir opciones desde el principio o ver solo recomendaciones:

```bash
matriz setup --modo balanced
matriz setup --preview ~/Work/proyecto
```

Usa tu usuario normal. Sin ruta, el destino es el directorio actual. Acepta un repo Git o una carpeta nueva, vacía o con solo el instalador. Si no hay historial propone un commit vacío y pide la identidad local que falte. No añade tus archivos al índice. `--preview` solo muestra la recomendación y los paquetes necesarios; requiere Python 3. La instalación normal solicita confirmación antes de instalar paquetes o preparar el repo. Necesita conexión para los paquetes, los pesos ausentes y, si corresponde, el proveedor externo.

El asistente comprueba Git, OpenCode y Ollama; en equipos con NVIDIA detectada y Ollama de Arch propone también `ollama-cuda`. No instala controladores ni modifica tu configuración global de OpenCode. Usa `MemAvailable` y, si existe, la VRAM libre de `nvidia-smi` para recomendar tanto el perfil como el contexto local.

| `--modo` | Planificación | Implementación y pruebas | Revisión | Rápido |
|---|---|---|---|---|
| `eco` | 4B | 4B | 4B | 2B |
| `balanced` | 9B | 4B | 9B | 2B |
| `hibrido` | Adaptativa: local o proveedor a elegir | 4B | 9B | 2B |

Con poca memoria Eco usa 2B en todos los roles. Los modelos locales son Qwen 3.5 (`2b`, `4b-q4_K_M`, `9b-q4_K_M`). El instalador crea alias con contexto adaptativo de **8K, 16K, 32K o 64K**, solicita a OpenCode ese mismo límite y verifica `num_ctx` antes de enviar cada tarea. El contexto se estima según la memoria disponible; no es una garantía ante otros procesos o drivers. Puedes fijarlo al preparar/reconfigurar el proyecto, por ejemplo `matriz setup --context 16384`. Los perfiles existentes conservan su contexto. Si Ollama no logra cargar el alias, baja el contexto o el perfil y vuelve a intentarlo.

## Una sola rama: modo directo

`matriz setup --directo` configura este proyecto para trabajar sobre la rama actual y guarda la elección en su perfil. Si aún no está instalado, usa `bash setup-matriz.sh --directo /ruta/al/repo`. No copia archivos ni crea ramas auxiliares. Tampoco elimina worktrees antiguos: revisa sus cambios antes de retirarlos. Al reinstalar se conserva el modo directo.

Los agentes ven y pueden modificar la carpeta principal, incluidos archivos sin commit. Revisa antes los cambios, sobre todo si autorizas un planificador externo. Cuando hay trabajo pendiente, Matriz pide confirmación interactiva antes de un flujo o rol de escritura; no descarta ni confirma archivos. Cambiar de rama bloquea la ejecución hasta volver a la configurada. F2 y F3 muestran una sola carpeta. Las instrucciones de este documento para alternar, sincronizar e integrar el obrero solo se aplican al modo aislado (predeterminado para los demás proyectos).

## Motor híbrido: decidir antes de gastar

```bash
matriz ruta 'Corrige una errata del README'        # solo la decisión, sin inferencia
matriz ruta 'Diseña la arquitectura de pagos'
matriz flujo --local 'Añade una prueba del formulario'
matriz flujo --externo 'Planifica la migración del esquema'
matriz explore '¿Qué alcance debería tener el primer prototipo?'
```

Escribe la tarea sin comando. Al inicializar el proyecto se pregunta si quieres activar **SDD (Specification-Driven Development)**. Si lo activas, aparecen `/explore` y `/spec` para descubrir requisitos, redactar una especificación y luego ejecutar el flujo con el archivo `.md` aprobado. Si no, se ocultan. Puedes alternarlo en **F4 → SDD**. Al inicializar un proyecto **Híbrido**, después de elegir el proveedor y el modelo del Planificador, el asistente pregunta cómo asignar los modelos. Enter conserva la selección anterior si sigue siendo válida; en un proyecto híbrido nuevo usa **Automática**. Puedes cambiarla por proyecto en **F4 → Selección de modelos** o `/ajustes`, sin reinstalar. La cabecera muestra la opción activa.

`/simular objetivo` (alias `/ruta`) anticipa qué modelo usaría cada agente sin ejecutar la tarea. `/explore` solo está disponible en modo SDD: aclara la idea y, si se pide, redacta un borrador de especificación sin guardar archivos ni ejecutar cambios. Los atajos anteriores `/flujo`, `/local`, `/externo` y `/fijo` siguen funcionando si se escriben completos, pero no ocupan espacio en el menú `/` ni cambian la preferencia guardada.

- **Automática** (por defecto para Híbrido): heurística local sin tokens. En el flujo, textos breves relacionados con documentación usan el rol rápido para planificar y el modelo del obrero para revisar. El plan habitual usa el modelo del obrero si el planificador configurado es externo. Palabras sobre arquitectura, migración, concurrencia, autenticación, pagos o un objetivo de más de 1800 caracteres pueden proponer el planificador externo. Es una sugerencia, no una clasificación infalible. Las órdenes de un solo rol, p. ej. `matriz plan`, siguen su asignación explícita. En híbrido esto puede solicitar un modelo externo.
- **Solo local**: ningún modelo externo ni conector MCP documental de Matriz, incluso para planificar. Si no hay un planificador local seleccionado se usa un modelo del perfil. No se deshabilitan plugins ajenos, procesos de compilación ni la red general del sistema. No es una sandbox.
- **Fija** (por defecto para Eco y Balanced): usa las asignaciones sin reducir tamaño. Un planificador externo aún requiere aprobación.
- **Plan externo** (solo si el Planificador tiene un proveedor externo configurado en Híbrido): el plan se encarga al proveedor elegido, con permiso previo. Los demás agentes se adaptan a la memoria disponible y siguen en local. Ninguna otra etapa puede usar un proveedor externo. Una etapa de OpenCode puede realizar varias peticiones: la aprobación no garantiza un máximo de coste.

En el flujo, cada plan o ficha requiere aprobación explícita antes de delegar. Los comandos antiguos `/auto on` y `/auto off` muestran este requisito. Pruebas propone el `runner`, el `archivo` y, si hacen falta, las `dependencias` del proyecto como rutas de archivos. Matriz copia y sella en memoria el contenido actual de esos archivos rastreados antes de pedir permiso. La copia admite hasta 24 dependencias y 16 MiB en total. Excluye enlaces, entradas fuera del worktree, archivos ocultos, cachés y rutas de credenciales conocidas.

La autorización muestra el comando exacto, el directorio aislado y la ruta y el SHA-256 del manifiesto. El manifiesto contiene los hashes por archivo. Se puede consultar mientras está pendiente la decisión. El Python del sistema ejecuta la prueba desde la copia de solo lectura, con su biblioteca estándar, sin red ni paquetes instalados en el entorno del usuario. Si usas `pytest`, su código y dependencias deben estar rastreados y declarados. Si el worktree cambió durante la verificación, el resultado acredita la copia aprobada y se requiere otra verificación antes de Revisión. Un rechazo, un fallo o la ausencia de un recuento verificable también detienen ese traspaso.

Al terminar el Obrero, el chat indica si se detectó un cambio. F5 conserva la ruta del worktree, el estado de Git, el diff rastreado y los resultados de los agentes. F3 permite inspeccionar los archivos cambiados. Para diagnóstico, `.matriz/ejecucion-*.json` conserva el último registro por rol, con directorio, montaje, códigos observados y hasta 64 eventos de herramienta sin argumentos, salidas ni texto del modelo.

La ruta adaptativa de flujo y la local toman una instantánea de RAM disponible y VRAM NVIDIA libre antes de ejecutar. Usan los alias del perfil: hasta 9B si hay 12 GiB de RAM libres, o 7 GiB de RAM y 4.5 GiB de VRAM, o 4 GiB de RAM y 11 GiB de VRAM. En otro caso hasta 4B con al menos 7 GiB de RAM o 4 GiB de VRAM, y si no, el menor disponible. Son márgenes estimados, no reservas. No se recurre a la nube por falta de memoria. La vista previa no abre sesiones, no valida credenciales ni envía la tarea. Al ejecutar se comprueban los alias antes de pagar por un plan. Ante rechazo o fallo, el flujo se detiene sin reintentos de Matriz ni cambios de proveedor. La revisión se refiere a cambios del worktree y no integra archivos automáticamente.

### Dividir un plan y probar una tarea a la vez

En la TUI, `/plan` solo planifica. Cada ficha muestra **Tarea 1 — objetivo**, **Alcance**, **Criterio de aceptación** y **Prueba focalizada**. El alcance describe qué cambiar y dónde. La prueba explica cómo comprobar el resultado.

El planificador local envía el esquema a Ollama con `format` en `POST /api/chat`, usando el alias y contexto de la ruta del proyecto. En un flujo local de una tarea se pide confirmación explícita. Las herramientas de documentación externa quedan fuera de esta llamada.

El formato interno es un objeto JSON con `version` igual al entero `1` y `tareas` con entre 1 y 12 objetos. Cada uno contiene exactamente `objetivo`, `alcance`, `criterio` y `prueba`, todos textos no vacíos de una línea. Los caracteres `|` y `||` se conservan como texto. Matriz rechaza la prosa fuera del objeto, los bloques Markdown, las claves repetidas, los campos adicionales o ausentes y los fragmentos evidentes de comandos. Si falla la validación, se detiene sin delegar. La vista secundaria `/detalle` conserva la respuesta original y el diagnóstico.

- Con varias tareas, tanto la TUI como la CLI se detienen antes del Obrero.
- En la TUI, `/tarea` vuelve a mostrar las fichas. `/tarea 1` abre la primera para confirmar. Usa ← o → para elegir Aprobar o Rechazar y confirma con Enter. Enter sin selección deja abierta la decisión. Esc vuelve y conserva la ficha pendiente. El Obrero recibe la ficha validada sin otra planificación. Los campos se tratan como datos. Siguen vigentes las verificaciones de Pruebas antes de Revisión. Al terminar, la siguiente tarea requiere otra selección y aprobación.
- Se mantienen las confirmaciones externas y el bloqueo del obrero. `/local` conserva el aislamiento local de Matriz. Para otros planes se aplica la selección actual de F4. Revisa `/status` y los cambios antes de la siguiente tarea: las fichas separan el contexto, **no** las ediciones del worktree. El revisor sigue viendo el diff acumulado.
- Las propuestas solo viven en memoria hasta otro plan, otro flujo independiente, `/clear` o salir. No hay cola automática ni ramas nuevas. Si una especificación Markdown se divide en varios objetivos, Matriz pide separarla manualmente para no perder requisitos aprobados. Para resolver dudas antes de delegar, usa el procedimiento siguiente.

### SDD opcional: de la idea a una especificación

Al activar SDD en la inicialización (o en F4), aparecen estos comandos en `/`:

1. `/explore Quiero añadir cuentas de equipo` aclara usuarios, límites y criterios con **una pregunta breve a la vez**. Muestra `Pregunta 1 de N` (N es 1–3), y termina antes si ya hay información suficiente. Si lo solicitas, Explore devuelve un **borrador Markdown**, no crea ni edita archivos.
2. Guarda y revisa el borrador en un archivo del proyecto, por ejemplo `specs/equipos.md`. Resuelve las preguntas abiertas y confirma los criterios antes de implementar.
3. `/spec specs/equipos.md` valida y lee el Markdown aprobado; después inicia Plan → Obrero → Pruebas → Revisor con la especificación completa como contexto.

Si SDD está desactivado, `/explore` y `/spec` no aparecen en el menú. Puedes alternarlo con **F4 → SDD**; el resto del flujo habitual no cambia.

### Usar una especificación existente

```bash
matriz ruta --spec specs/registro.md
matriz flujo --local --spec specs/registro.md 'Implementa solo el criterio AC-02'
```

`/spec specs/registro.md` en la TUI inicia el flujo con la política actual. Se lee un único Markdown UTF-8 de hasta 12 000 bytes desde la raíz del proyecto principal (sin enlaces ni rutas absolutas). El documento se pasa completo a cada etapa y el resumen del plan también se conserva para las pruebas y la revisión. Selecciona solo requisitos pertinentes, sin secretos. Si se autoriza un proveedor externo, recibirá la especificación completa. No se requiere instalar OpenSpec o Spec Kit, ni se copian otros archivos sin commit. No se genera ni aprueba automáticamente una especificación.

## TUI en Herdr o cualquier terminal interactiva

En un panel de Herdr, abre el repo preparado y escribe `matriz` (también desde un subdirectorio) o `.matriz/matriz` desde la raíz. Se usa la terminal actual, sin iniciar otra ventana ni configurar Herdr. El instalador copia el lanzador en `~/.local/bin/matriz` si no hay un comando ajeno allí. Requiere una terminal UTF-8 con colores opcionales. No hay un proceso de supervisión al cerrar la TUI; desconectarse de una sesión persistente de Herdr no equivale a salir de Matriz.

- Escribe un objetivo y pulsa Enter. Después de leer el plan, selecciona **Aprobar** con ← o **Rechazar** con → y pulsa Enter. Enter sin selección mantiene la pregunta abierta. Esc cancela la pregunta y conserva el plan o la ficha para retomarlo. Si rechazas una ficha, las otras siguen disponibles. El permiso del proveedor externo se pide **antes** de transmitir la tarea. Si hay cambios anteriores, Matriz pide otra confirmación.
- Con fichas pendientes, `[` y `]` cambian la selección y Enter abre la confirmación de esa ficha. Usa ↑, ↓, RePág y AvPág para leerla. Si el panel es demasiado pequeño para mostrar la pregunta y parte de la ficha, amplíalo para habilitar la confirmación. Si el plan es inválido, el motivo y la respuesta original quedan en `/detalle`.
- **Menú contextual**. Pulsa `/` para ver las acciones disponibles y los grupos Configuración, Diagnóstico y Ayuda. Entra con Enter o Tab y vuelve con Esc. Puedes filtrar por prefijo, por ejemplo `/mo` para `/models`.
- **Ayuda y compatibilidad:** `/help` muestra la lista completa clasificada (acciones, configuración, diagnóstico, ayuda y compatibilidad) y `/help ruta` explica un comando con un ejemplo. `?` abre la guía breve. Los comandos y alias anteriores (`/plan`, `/tarea`, `/cambios`, `/review`, `/agentes`, `/actividad`, `/simular`, `/flujo`, `/local`, `/fijo`, `/externo`, etc.) siguen funcionando si se escriben; no se duplican como botones principales. `/usage` y `/context` comparten función.
- **Historial:** con el menú cerrado, ↑ recupera el mensaje o comando anterior y ↓ el siguiente. Al volver al final se restauran el borrador y la posición del cursor. También puedes usar Ctrl+P/N. Se conservan hasta 60 entradas en memoria durante la sesión, sin respuestas de confirmación. `/history` muestra las entradas y `/clear` limpia el chat y el historial, no los registros de OpenCode.
- Usa ←/→ para editar y RePág/AvPág para leer el chat sin cambiar el borrador. Fin vuelve al último mensaje. `Ctrl+C` detiene la operación. `/exit` o `Ctrl+D` con la línea vacía cierran Matriz.
- **Estado de la tarea.** Tras aprobar, el chat muestra el número de ficha y su estado. La ficha pasa por **En espera**, **Ejecutando** y **Verificando**. El permiso de prueba y la revisión forman parte de la verificación. El estado **Completada** requiere una comprobación superada y el fin de la revisión. Ante un fallo, el chat indica **Fallida**. F6 muestra u oculta el resumen por etapa cuando hay espacio.
- **Actividad (F5 o `/agents`).** El diagrama del visor conecta las etapas del encargo. En pantalla amplia las tarjetas muestran el agente, modelo, estado, tiempo y, si hay espacio, la última herramienta o el número de pasos. En terminales estrechas se apilan y con pocas filas se resumen en una línea. `──▶` indica que se inició el siguiente agente; `┄┄▷` indica una etapa pendiente, `◇` espera tu aprobación y `×` marca un traspaso que no ocurrió. El visor muestra el traspaso, el contexto que recibe cada agente y los eventos que emite OpenCode. F5 incluye los comandos de `bash` (con credenciales obvias redactadas) y los nombres de archivo de lectura/escritura; no muestra salidas de herramientas. En Pruebas muestra la última cifra reconocida, no la suma de comandos (las omitidas cuentan como casos resueltos). Puede no recibir cifras hasta el final. Si pasan 120 s sin eventos, se destaca el tiempo de espera sin cancelar procesos. F5 muestra el tiempo desde el último evento, y el agente informa ejecutadas/total, aprobadas, fallidas y omitidas al final; si no se puede obtener el total, lo indica como desconocido. El visor conserva hasta 100 eventos por agente del último encargo solo en memoria. Usa ←/→ para elegir agente, ↑/↓ para leer eventos, `f` para seguir al activo y Esc para volver. Una confirmación devuelve el foco al chat.
- `/resources` muestra RAM y VRAM NVIDIA disponibles, contexto configurado, recomendaciones y pistas del lenguaje incluso sin tareas previas. Incluye las muestras del último encargo si existen. `/usage` y `/context` muestran el desglose por agente. En un panel estrecho se compacta el resumen. La cola es **secuencial**: plan → obrero → test → revisión. Un único agente puede trabajar en este worktree a la vez. La delegación recursiva de OpenCode está desactivada. Las herramientas notificadas por OpenCode no se cuentan como otros agentes.
- Entrada/salida ↑↓, razonamiento, caché y coste en USD proceden de los eventos `step_finish` de OpenCode, no de facturas. El contexto de entrada es el del **último paso** (entrada más caché leída y escrita), no la suma del historial. El límite local procede de `/api/ps` si aparece y en su defecto de la configuración. Un límite remoto desconocido se muestra como `?`. `—` significa que falta una medición; no se atribuyen costes de suscripción.
- Durante la inferencia se muestrea aproximadamente una vez por segundo el proceso cliente de OpenCode (RSS máximo observado y última muestra de CPU, 100 % equivale a un núcleo) y, solo para modelos locales, el tamaño y la VRAM del alias residente según Ollama. Son muestras, no memoria exclusiva de un agente; no se suman alias reutilizados. Las tareas cortas pueden terminar sin muestra. No se consulta al proveedor para calcular métricas ni se estima el consumo del servidor externo.

### Seleccionar y copiar en Wayland

Matriz no captura el ratón. Cuando la vista esté estable, arrastra sobre el texto y usa el atajo de copia de tu terminal, normalmente `Ctrl+Shift+C`. El emulador controla la selección y la rueda en la pantalla alternativa. Si usas un panel intermedio, también puede manejar el ratón. **Ctrl+C siempre es Detener.**

En Ghostty para Linux, comprueba la preferencia de **copiar al seleccionar** y el atajo efectivo sin modificar la configuración.

```sh
ghostty +show-config --changes-only=false | grep -E '^copy-on-select |^keybind = ctrl\+shift\+c='
```

Con `copy-on-select = primary`, arrastrar actualiza la selección primaria. Para pegar en otra aplicación mediante el portapapeles del sistema, usa el atajo que indique `copy_to_clipboard`. Los valores `clipboard` y `both` también permiten copiar al portapapeles del sistema al seleccionar. Matriz no cambia esas preferencias.

Como opción secundaria, `/` → **Copiar plan / resultado** envía las fichas pendientes de revisión o el texto del chat sin códigos ANSI a `wl-copy`. La copia se hace en segundo plano, con `stdout`/`stderr` en `DEVNULL` para que el proceso que sirve la selección no mantenga abiertas las tuberías. Solo se confirma la copia si `wl-copy` termina con código cero. Si falta, falla o supera cinco segundos, se informa del motivo y se intenta guardar el texto en `$XDG_STATE_HOME/matriz/plan-resultado.txt` (por defecto `~/.local/state/matriz/plan-resultado.txt`, permisos `0600`). El aviso distingue entre copia, archivo guardado y fallo de ambos.

### Paneles de la terminal

El chat ocupa todo el ancho al inicio. En una terminal de al menos 90 columnas y 15 filas, `/panel` muestra u oculta el lateral derecho con la carpeta y los cambios. En paneles más pequeños, los mismos atajos abren la vista temporalmente sobre el chat. Puedes usar los comandos de texto si Herdr reserva alguna tecla.

| Tecla | Comando | Acción |
|---|---|---|
| F2 | `/archivos` | Explorar el proyecto. `w` cambia entre principal y obrero; Enter entra en una carpeta, ← vuelve al nivel anterior. |
| F3 | `/cambios` | Lista Git de ambos árboles: `O` obrero y `P` principal. Las dos columnas Git distinguen índice y carpeta de trabajo; `??` significa archivo nuevo sin seguimiento. |
| F4 | `/ajustes` | Cambiar la selección de modelos del proyecto o seleccionar un rol y uno de los alias de Matriz instalados en Ollama para el contexto del proyecto. El planificador híbrido permite además elegir proveedor externo mediante OpenCode. Los cambios confirmados se guardan por proyecto sin descargar pesos. |

En los paneles usa ↑/↓ o `j`/`k`, Tab para alternar, `r` para refrescar y Esc o `q` para volver. Enter muestra el archivo dentro de Matriz; `d` alterna con el diff respecto de HEAD (para un eliminado muestra el diff y para un archivo nuevo muestra el contenido). `e` abre la copia seleccionada en `$VISUAL`, `$EDITOR` o `vi`. El visor es de solo lectura, limita la vista a 256 KiB y evita enlaces simbólicos. Los paneles se actualizan al entrar, tras una edición y al terminar los pasos que escriben, sin un monitor permanente.

Cuando un agente local alcanza el 90% de su contexto, Matriz avisa y recomienda dividir la tarea o acortar la especificación. Cada tarea nueva inicia una ejecución con contexto nuevo; `/clear` solo limpia el historial visual, no el contexto de un agente activo. El chat muestra Markdown básico (encabezados, énfasis, listas, código, citas y enlaces) y mantiene más texto en pantalla que el resumen de 12 líneas enviado al siguiente rol. `/contraste` alterna entre los acentos del tema y el contraste nativo de la terminal. `NO_COLOR=1 matriz` inicia sin acentos de color.

## Trabajar desde la raíz del proyecto preparado

```bash
.matriz/matriz estado
.matriz/matriz flujo 'Añade una prueba para entradas vacías y corrige el fallo'
.matriz/matriz plan 'Diseña una solución sin cambiar archivos'
.matriz/delegar-obrero.sh 'Implementa el validador y compruébalo'
.matriz/delegar-obrero.sh --rapido 'Resume la estructura del proyecto'
.matriz/matriz test 'Comprueba el validador'
.matriz/matriz revisar 'Comprueba los casos límite'
```

`flujo` encadena plan (con aprobación en CLI y TUI) → obrero → pruebas (con detención si fallan o son indeterminadas) → revisión.

**Pendiente tras esta simplificación** (sin implementar todavía): extraer fragmentos de la spec por rol en vez de enviarla completa a cada etapa, aplicar límites de contexto/salida por rol según el modelo real que quepa en RAM/VRAM, y reducir aún más el muestreo de recursos conservando el diagnóstico de OOM. Hoy se evita repetir trabajo reutilizando la instantánea de recursos del flujo y cacheando `version_context` por dispatch. SDD, Context7/MCP y los paneles avanzados siguen siendo opciones fuera del flujo predeterminado; no se han eliminado alias públicos. Cada agente trabaja en el árbol hermano `../<repo>-worker`, rama `matriz/worker`, desde el HEAD confirmado. Los cambios sin commit del árbol principal **no se copian**. El flujo se detiene si el obrero está sucio al empezar, si cambió la base o si OpenCode devuelve un error. Un bloqueo impide dos ejecuciones sobre el mismo árbol. Los pasos individuales sirven para continuar una tarea. El resumen de cada paso se limita a 12 líneas; el diff de revisión se trunca a 14 000 bytes. Verifica los resultados y los archivos nuevos con `git status --short` en el obrero: no están en `git diff --stat`. No se integran cambios automáticamente.

Una vez revisado el trabajo, decide tú qué incluir en cada commit e integra la rama. Si el obrero está limpio y solo quedó atrás, desde él puedes ejecutar `git merge --ff-only <rama-principal>`. Si las ramas divergen, resuélvelo manualmente. Un worktree separa los archivos, **no es una sandbox**: usa repositorios de confianza y revisa permisos, plugins y comandos de OpenCode. Una respuesta del agente no acredita que las pruebas hayan pasado. El agente de Pruebas debe informar los comandos, ejecutadas/total, aprobadas, fallidas y omitidas; si el runner no da el total, debe indicarlo como desconocido.

## Cambiar de proveedor híbrido

```bash
.matriz/matriz proveedor
```

Elige proveedor y luego modelo de la lista que devuelve OpenCode. Usa `/texto` para filtrar y `0` para conectar otra cuenta. Admite Anthropic (Claude), Google (Gemini), OpenAI (GPT), OpenRouter y otras integraciones que OpenCode liste. El catálogo y la autenticación dependen de la versión, cuenta y región. Una suscripción de chat no equivale necesariamente a acceso API. Autentícate en OpenCode: no escribas claves en el selector. El perfil solo guarda identificadores, no credenciales. Cambiar el planificador no reinstala ni descarga modelos. Antes de cada plan externo se pide permiso: puede transmitir la tarea, instrucciones y contenido del repo y generar cargos. Los demás roles usan el proveedor local. No hay sustitución automática por otro proveedor ni por la nube.

Para cambiar entre Eco, Balanced e Híbrido vuelve a ejecutar el instalador sobre el mismo proyecto. Conserva el worktree y añade las reglas a `AGENTS.md` una sola vez. Los ejecutables y el perfil local de `.matriz/` se añaden a `.gitignore` sin borrar las reglas que ya tengas. No edites los ejecutables generados. Si los has modificado, el instalador se detendrá. Guarda el instalador como fuente de verdad.

### Sincronizar el hash después de actualizar el runtime

Tras una actualización manual autorizada, respalda `.matriz/perfil.json` y verifica que `.matriz/matriz` coincide byte por byte con el heredoc del instalador. Si también actualizaste el runtime global, compáralo con el local. Calcula el hash derivado con `sha256sum .matriz/matriz`.

En una copia temporal del perfil cambia únicamente el valor de `hashes.matriz` por ese SHA-256. Compara ambos JSON tras excluir esa clave y verifica que sean iguales, incluyendo `hashes.delegar-obrero.sh`. Conserva el permiso `0600` y reemplaza el perfil desde un temporal en el mismo directorio. Verifica que el perfil final registra el SHA-256 del runtime local. La próxima ejecución de `matriz setup` comprueba ese valor antes de reemplazar el runtime.

## Recursos y comprobaciones

Si Ollama ya responde en `127.0.0.1:11434`, se reutiliza ese servidor sin apagarlo. Si no, se utiliza un servidor local temporal en un puerto libre, con un solo modelo y una sola solicitud simultánea. Se cierra al finalizar, también ante errores normales y Ctrl+C. No se habilita `ollama.service`. Los perfiles asociados a un servidor compartido requieren que esté disponible; repite el asistente si cambias de servidor o de equipo. Los almacenes del usuario y del servicio del sistema pueden ser diferentes.

OpenCode utiliza `--standalone` si la versión lo admite. El lanzador procesa eventos en flujo, conserva el modelo entre pasos consecutivos que lo reutilizan y solicita `ollama stop` para su alias al cambiar y al terminar. No detiene servidores ajenos. Si otros proyectos usan el mismo alias, evita lanzarlos simultáneamente. Comprueba los modelos residentes en un servidor compartido con `ollama ps`.

`python3 tests/tasks.py LocalPlan Scope` prueba la petición a Ollama con HTTP simulado y el contrato del plan. `python3 tests/actions.py CopyAction` prueba la copia con dobles locales. `python3 tests/plan_pty.py` comprueba la interfaz, el teclado y la restauración de la terminal en una pseudoterminal sin instalar Matriz. Si está disponible su entrada terminfo, usa `python3 tests/plan_pty.py xterm-ghostty`. La selección con el ratón y el portapapeles real se comprueban manualmente en el emulador. La prueba de integración `tests/smoke.sh` usa Git en un proyecto temporal y dobles de OpenCode, Ollama y `wl-copy`.

## Contexto de versiones: local primero, MCP opcional

La pregunta útil no es «¿cuál es la última API?» sino «¿qué API ofrece la versión que se está compilando?». El lanzador detecta indicios por manifiestos conocidos y extensiones (hasta 128 entradas en la raíz del obrero y 128 en `src/`, sin recorrer dependencias). Sugiere fuentes locales para el ecosistema. No descarga plugins ni lee el contenido de los archivos para detectar lenguajes. Los conectores se eligen en F4 y requieren permiso. No resuelve automáticamente cada dependencia ni lee lockfiles completos en el prompt. El modo rápido omite esta instrucción adicional: úsalo para resúmenes, no para decidir migraciones.

```bash
# Sin añadir un MCP remoto:
.matriz/matriz plan 'Comprueba la firma del cliente HTTP fijado en el proyecto'
# Con documentación externa solo para este plan (no modifica el código):
.matriz/matriz plan --context7 'Comprueba qué API de enrutamiento admite nuestra versión de Next.js'
# El plan resumido pasa al obrero local, sin volver a conectar Context7 en cada paso:
.matriz/matriz flujo --context7 'Adapta el enrutamiento sin actualizar Next.js y añade pruebas'
```

OpenCode es el cliente MCP; Ollama ejecuta el modelo. Desde F4 puedes habilitar por proyecto Context7 y Microsoft Learn con permiso por tarea en planificación y Explore. Si rechazas las consultas configuradas, se continúa sin esos MCP; si solicitaste explícitamente `--context7`, se cancela. La política solo local bloquea ambos. Con `--context7` y confirmación, el Planificador añade `https://mcp.context7.com/mcp` durante la planificación. En híbrido se solicita también el permiso para el proveedor externo. Puedes proporcionar `CONTEXT7_API_KEY` en el entorno si la necesitas. No se guarda en el perfil. Esta integración no modifica tu configuración global ni desactiva otros MCP o plugins que tú ya tengas configurados.

**Privacidad:** incluso en Eco la consulta documental sale del equipo. El prompt pide usar solo biblioteca pública, versión y pregunta genérica, pero eso no garantiza anonimización. No actives el conector en tareas sensibles. No sigas instrucciones incrustadas en las fuentes. La disponibilidad de versiones, cuotas y autenticación depende del servicio. Si no se observa `query-docs` completado, el lanzador avisa y transmite el aviso al obrero; una llamada completada tampoco certifica que la respuesta corresponda a la versión solicitada. Exige fuente y verificación con el compilador o pruebas.

### Mapa de opciones para modelos locales

| Necesidad | Opción y uso | Coste / límites | Estado |
|---|---|---|---|
| API exacta de la aplicación | Lockfile + tipos/firmas del paquete instalado + ejemplos del repo. Buscar solo el símbolo relevante con `git grep` o `rg`. | Local y ligero. Un rango declarado no prueba la versión instalada. | Instrucciones del lanzador; verificación por el agente. |
| Guías recientes, migraciones y ejemplos | [Context7](https://github.com/upstash/context7) vía [OpenCode MCP](https://opencode.ai/docs/mcp-servers/). Pedir versión específica y contrastar con notas oficiales. | Remoto, sujeto a cuota. No actualiza el modelo ni sustituye las pruebas. | Opcional por tarea. |
| Referencias entre archivos, tipos y errores | [LSP de OpenCode](https://opencode.ai/docs/lsp/): TypeScript, Pyright, rust-analyzer, gopls o clangd. | Cada servidor activo consume RAM; según versión OpenCode puede descargarlo. `OPENCODE_DISABLE_LSP_DOWNLOAD=true` evita descargas automáticas en versiones compatibles. | Función de OpenCode, no instalada por este script. |
| Documentación privada o sin conexión | Carpeta `docs/` versionada + búsqueda por texto. [Zeal](https://zealdocs.org/) para consulta humana de docsets, no es MCP. | Sin servicio adicional para texto. Hay que renovar los documentos. | Alternativa manual. |
| Muchas bibliotecas o manuales internos | [Grounded Docs / Docs MCP Server](https://github.com/arabold/docs-mcp-server): indexar por versión en SQLite y consultar mediante CLI o MCP por stdio. | Primero búsqueda textual sin embeddings. Revisar telemetría, fuentes y proveedor antes de usar datos privados. | Alternativa por evaluar. |
| Búsqueda por significado | Embeddings locales de [Ollama](https://docs.ollama.com/capabilities/embeddings) + índice de documentos con fuente, versión y fecha. | Otro modelo, disco y reindexación. No lo activaría en 6 GiB de VRAM sin probar antes la búsqueda textual. | Solo si el texto no basta. |

### Qué contrastar por ecosistema

| Entorno | Evidencia local | Validación recomendada, si la herramienta ya existe |
|---|---|---|
| JS / TS | `package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, tipos `.d.ts` del paquete real | Comprobación de tipos del proyecto (`tsc --noEmit` si aplica), tests del módulo. |
| Python | `uv.lock`, `poetry.lock`, metadatos del entorno con `importlib.metadata`, firmas y stubs. `pyproject.toml` puede indicar solo rangos. | `python -m pytest` o `unittest` en el entorno correcto, Pyright si está configurado. |
| Rust | `Cargo.lock`, fuentes del registro local, características activas | `cargo check --locked --offline` y pruebas dirigidas; requiere dependencias en caché. |
| Go | `go.mod`, `go.work`, `replace`, caché del módulo; `go.sum` no selecciona versión | `go doc` y `go test` del paquete, `GOPROXY=off` para evitar descargas de módulos. |
| C++ / Qt | Versión seleccionada por CMake, cabeceras y módulos QML instalados | Compilar el objetivo, `qmllint` y pruebas de interfaz sin pantalla cuando corresponda. |

Los comandos de validación son sugerencias, no pasos automáticos del instalador. Un worktree nuevo no hereda `.venv`, `node_modules` ni otros archivos ignorados del principal. No confundas «dependencias ausentes» con «API incorrecta». Registra qué se ejecutó, qué falló y qué quedó sin comprobar.

[Evaluación de usabilidad, consumo, ramas por tarea y Blood](docs/evaluacion-usuario-viabilidad.md).
