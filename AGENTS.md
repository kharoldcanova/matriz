<!-- matriz:orquestador:v1 -->
## Matriz: planificación con el Planificador y delegación local

- Para el Planificador de Matriz: planifica y delega implementación y pruebas desde la raíz con `.matriz/delegar-obrero.sh 'objetivo, rutas y criterio de aceptación'`. Para tareas simples añade `--rapido` antes del encargo. No copies historiales, secretos ni archivos completos; pide un resumen y revisa sólo el diff necesario.
- El obrero no vuelve a delegar. Trabaja directamente en la raíz de este proyecto, sin crear ramas ni worktrees. Conserva los cambios previos y no ejecutes dos tareas a la vez.
- Revisa `git status --short` en la carpeta de trabajo, incluidos archivos nuevos que no aparecen en `git diff --stat`. No hagas commits, integraciones, push ni despliegues sin permiso.
