# Evaluación de Matriz: experiencia de usuario y viabilidad

**Alcance:** revisión heurística del instalador, la TUI, los comandos, SDD opcional y el flujo local/híbrido. No es una prueba formal con participantes ni una previsión comercial.

## Evaluación como usuario nuevo

### Antes de empezar

El primer uso presenta varias decisiones seguidas: perfil de modelos, proveedor híbrido, contexto, SDD, Git, worktree y permisos. Son decisiones reales, pero el vocabulario de implementación aparece antes de que el usuario entienda qué hará Matriz. «Explore», «plan», «ruta», «fijo», 64K y MCP no se explican todos en el punto de uso.

### Primera tarea

Antes de simplificar, la interfaz mostraba muchos comandos juntos y `/ruta` parecía una forma de trabajo cuando en realidad era una simulación. El uso normal requiere solo describir una tarea y confirmar el plan, pero esa ruta principal competía visualmente con opciones avanzadas.

### Aprendizaje por nivel

- **Uso básico:** basta con abrir `matriz`, escribir una petición y aprobar o rechazar el plan. No hay que memorizar comandos.
- **Uso ocasional de opciones:** `/` pone primero `/plan`, `/simular`, `/ruta` y `/help`. `/simular` deja explícito que es una vista previa. `/help` empieza por lo esencial; `/help comando` da el detalle.
- **Uso avanzado:** el usuario aprende F4 (modelos y SDD), F5 (diagrama), roles individuales, proveedor, MCP y especificaciones cuando los necesita. SDD no añade comandos si se desactiva.

La meta es **descubrimiento progresivo**: no aprender todo antes de usar la primera tarea. El nivel avanzado conserva una curva moderada porque elegir modelos, proveedores y permisos sí requiere entender sus efectos.

## Cambios implementados

1. Añadí «Uso diario: tres pasos» al README y una ayuda breve ordenada por tareas, no por implementación.
2. Reordené `/` para priorizar acciones frecuentes y añadí `/simular` como nombre comprensible para la vista previa `/ruta`.
3. Convertí `/explore` en un diálogo SDD de una pregunta corta por turno, con un total visible de 1–3 y opción de terminar antes. No guarda especificaciones por su cuenta.
4. El instalador elige contexto Ollama de 8K/16K/32K/64K según la memoria disponible, configura el mismo límite en OpenCode y verifica `num_ctx` antes de enviar cada tarea. Los perfiles existentes conservan su contexto; `--context` permite fijarlo.
5. Al 90% del contexto local, Matriz avisa y recomienda dividir la tarea o reducir la especificación. Cada tarea nueva abre una ejecución nueva; `/clear` no libera el contexto activo.

## Viabilidad del proyecto

### Viabilidad técnica: favorable para el alcance actual

Matriz tiene un alcance coherente como asistente de desarrollo de una persona: se distribuye con Python estándar, Ollama, OpenCode y Git; puede trabajar localmente, mantiene cambios aislados en un worktree y prueba rutas, permisos y TUI con ejecutables simulados. La selección adaptativa y la comprobación de `num_ctx` reducen fallos previsibles en equipos nuevos.

### Límites que impiden prometer fiabilidad universal

- RAM/VRAM libres son una estimación. Otro proceso, una GPU compartida o un driver pueden impedir cargar un modelo aunque el perfil recomiende un contexto.
- Un contexto inferior reduce memoria a costa de cuánto código y especificación cabe en una ejecución. Los avisos ayudan, pero no deciden si una tarea quedó completa.
- La calidad del plan y del código depende del modelo; las pruebas que un agente dice haber ejecutado se deben verificar en Git.
- El proveedor externo puede tener coste y recibir datos con autorización explícita. La política local no es una sandbox general.
- Los agentes son secuenciales y el obrero usa un único worktree. No hay concurrencia multiusuario ni sincronización distribuida.
- El runtime va embebido en el instalador para mantener distribución de un solo archivo. Esto simplifica la instalación, pero aumenta el coste de cambios y exige conservar pruebas de extracción, hashes y sincronización.

### Dictamen

**Viable como herramienta local para una persona o un equipo pequeño que revise los cambios.** No está lista para presentarse como plataforma multiusuario, sistema autónomo de cambios ni garantía de ejecución en cualquier hardware. Para ampliar el alcance conviene priorizar compatibilidad de versiones de Ollama/OpenCode, recuperación clara de errores de memoria y pruebas en equipos de poca RAM antes que añadir más comandos o agentes paralelos.

## Validación pendiente con usuarios

Las mejoras son hipótesis de diseño, no una medición de usabilidad. El siguiente paso útil es observar a 3–5 personas nuevas en una sesión breve: preparar un repo, entender la aprobación, probar `/simular` y, si eligen SDD, completar `/explore` y `/spec`. Registrar dónde dudan, cuántas veces usan ayuda y si entienden cuándo se envían datos externos; no medir solo si logran completar la tarea.

## Decisiones para encargos con varios objetivos

### Alcance y coste

El caso observado (unos 45 minutos de OpenCode, `llama-server` con CPU alta y un alias 4B:64K repartido entre CPU y GPU) **no permite atribuir toda la demora a una suite, a una sola inferencia ni a la longitud del plan**. El límite de contexto no mide los tokens usados. No se conservó una traza de esa ejecución. Repetir el encargo completo para medirlo podría cambiar el worktree.

- En una petición amplia, usar `/plan`, verificar dependencias y seleccionar **una** propuesta con `/tarea N`. Mantener juntas las partes necesarias para un único criterio. Si hay ambigüedad, aclararla con `/explore` y guardar una especificación corta para `/spec`. No delegar un estudio de viabilidad como si fuese una orden de migración.
- Para el equipo observado, probar primero Eco con 16K en una tarea representativa y 8K si sigue faltando memoria. Comparar con la misma base, objetivo, modelo y comando de prueba. Anotar tiempo de cada etapa, pasos, último contexto, RAM y VRAM; comprobar que se cumple el mismo criterio. Más flujos también pueden implicar más arranques y costes: no iniciar todos de forma automática.
- En F5, un intervalo largo sin eventos es una señal para investigar, no una prueba de bloqueo. No terminar procesos ajenos ni cancelar una prueba larga solo por el tiempo transcurrido. Revisar el estado antes de reintentar. La suite completa tiene sentido como verificación de integración tras las pruebas focalizadas.

### Herramientas y experiencia de primer uso

Aplicación del criterio de simplicidad solicitado, no una afirmación sobre la implementación interna de Freehand: usar Git para el aislamiento, OpenCode para elegir herramientas dentro de sus permisos y Ollama para el modelo. No iniciar un indexador, un gestor de plugins ni un segundo monitor. El instalador explica el primer arranque y no requiere decidir sobre conectores. La selección del modelo, la revisión de permisos y la integración siguen siendo decisiones del usuario.

Las pistas locales sirven para localizar la API de la versión instalada, no para asegurar que el modelo conoce la última versión. Consultar primero firmas y documentación del proyecto. Si faltan, usar el conector existente adecuado (Microsoft Learn para .NET o Context7 para una biblioteca pública), con versión y permiso; no instalar un servidor por cada lenguaje detectado. No activar un LSP nuevo solo porque se encontró una extensión. Para un monorepo, comprobar el paquete afectado; la inspección inicial es intencionadamente superficial.

### ¿Una rama por tarea?

**Decisión: conservar el worktree único por defecto; no activar una ramificación automática.** El aislamiento ayuda a revisar y descartar experimentos independientes, no acelera la inferencia. Las tareas dependientes necesitarían una base común ya integrada. Cambiar de rama con ediciones sin confirmar puede arrastrarlas al siguiente encargo; crear una rama por sí solo no las aísla.

Para una opción futura de F4 «Aislar por tarea» (desactivada por defecto), usar `git worktree` con una rama `matriz/tarea-<id>` y una carpeta nueva desde un HEAD explícito. Mantener una ejecución a la vez, validar repo, rama y base en cada paso y hacer que F2/F3, revisión y reanudación apunten a ese mismo árbol. Mostrar el coste de disco, no copiar dependencias ni cambios sin commit y no borrar, integrar o confirmar archivos al desactivar. Antes de ofrecerlo: probar colisiones, cancelación, reinicio, base divergente y árboles con archivos nuevos. El validador actual exige `matriz/worker`; cambiar solo ese nombre invalidaría su protección. **No es una opción implementada.**

### ¿Migrar a Blood?

**Decisión: mantener el lanzador Python y Bash.** El [README oficial de Blood, revisión 0154c82](https://github.com/anomalyco/blood/blob/0154c82ca169f3809c1c4db43080b37073abb193/README.md) lo sitúa en prealfa, sin compatibilidad garantizada antes de 1.0. Ofrece compilación nativa, concurrencia estructurada y pruebas incrementales de código Blood. Estas últimas no acelerarían las suites Python o JS de los proyectos atendidos. La cadena para Linux x86-64 añade requisitos de compilación, entre ellos Clang 16+. Una distribución binaria requeriría probar arquitecturas y actualizar el instalador.

Cambiar el lenguaje del lanzador no cambia la inferencia de Ollama. Si las mediciones identifican un coste propio importante, el primer prototipo sería un lector aislado de eventos JSON sintéticos. Comparar salida, tiempo y memoria con Python; exigir paridad en cancelación, PTY, permisos, Git y distribución antes de considerar una reescritura. Evaluación documental: no se ha instalado Blood ni medido rendimiento nativo.
