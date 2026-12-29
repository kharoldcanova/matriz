# Cierre del benchmark de Matriz

**Matriz queda discontinuado y no se recomienda para uso real.** Este informe conserva el resultado del experimento y los aprendizajes para Agent Bootstrap.

## Caso y resultados

El benchmark parte de `benchmark-base` (`14ec3f6`). El encargo consistía en rechazar el primer ID repetido de un CSV con el mensaje y el código de salida especificados, preservar los bytes del archivo de entrada y mantener la salida de los CSV válidos. La comparación usó Qwen 3.5 con contexto de 32K. Matriz asignó 9B a Planificación y Revisión y 4B a Obrero y Pruebas. OpenCode directo usó el mismo alias 4B que el Obrero.

| Corrida | Unitarias | Aceptación externa | Duración | Código entregado | Resultado del flujo |
| --- | --- | --- | --- | --- | --- |
| Matriz histórica | Sin verificar | 4/5 | ≈3:58 | Sin cambios en el worktree del Obrero. El caso de ID duplicado siguió fallando. | Plan aprobado. Pruebas rechazó la inspección por superar 2048 caracteres. |
| OpenCode directo | 4/4 | 5/5 | 2:21 | Autocorrección en `support_summary/reader.py` y `support_summary/cli.py`. | La sesión de OpenCode terminó correctamente. |
| Matriz con el parche | 4/4 | 5/5 | 8:47 | El código de OpenCode pasó ambas suites originales. El diff quedó limitado a los mismos dos archivos. | El verificador sellado salió con código 1. Matriz se detuvo antes de Revisión. |

En la corrida final hubo dos intervenciones de operador. La primera aprobó el plan. La segunda autorizó la invocación exacta y su manifiesto. OpenCode corrigió el código a partir de sus propias comprobaciones. La corrida final empezó en un worktree limpio, usó el objetivo completo y fijó los aliases de 32K para evitar sustituciones por disponibilidad de memoria. La evaluación externa usó las suites y los fixtures originales.

## Diagnóstico de la corrida histórica

| Runtime | SHA-256 |
| --- | --- |
| Instalado durante la corrida histórica | `6cb6bd19274b074ae2fa50f3b44d500aa8a23d103fc65d50da110a3c43582380` |
| Extraído del instalador publicado en `fbe4307` | `dfce423db2a515b8c27cdf0512a6d133871aa1a08483138fc3bc08a1a3270505` |
| Extraído del instalador con el parche y ejecutado en la corrida final | `135a9b37d9c803afe827819c4e2ae29a78236cbd82dabfbf283f3c8ed79a60d5` |

El Obrero histórico lanzó OpenCode en modo `run --standalone`, con el agente `build`, salida JSON, su worktree montado en lectura y escritura y acceso a directorios externos denegado. Su proceso devolvió código 0. El registro muestra cuatro errores en herramientas de búsqueda o lectura, un evento `execute` completado y ninguna edición registrada. El estado y el diff del worktree estaban vacíos. OpenCode directo usó su TUI habitual y registró lecturas, ediciones y comandos de prueba.

El registro histórico de Matriz conserva el estado de las llamadas. El objetivo enviado, los argumentos y los mensajes de error detallados quedaron fuera de ese registro. Se reprodujo el fallo del enlace Git del worktree dentro del aislamiento y se comprobó por separado que OpenCode podía leer y buscar allí con rutas válidas. La causa de los errores históricos quedó indeterminada. La evidencia disponible no permite atribuirlos al modelo.

## Parche y verificación

- Matriz conserva el objetivo completo al pegar varias líneas y al aprobar una ficha única. El flujo se detiene si el Obrero deja el árbol intacto y falta evidencia confirmada. Los encargos de lectura tienen un cierre explícito.
- La inspección devuelve un JSON compacto con `runner`, `archivo` y `dependencias`. Matriz rechaza una respuesta que supera 2048 caracteres antes de autorizarla. El verificador conserva la validación de archivos rastreados, el consentimiento por invocación, el snapshot sellado de solo lectura, `shell=False` y la ejecución sin red.
- Pasaron las 32 pruebas focalizadas, las pruebas de terminal en dos tamaños y el smoke de integración con Git y Bubblewrap reales y dobles locales de OpenCode y Ollama. Las regresiones cubren el Obrero sin cambios, la conservación del objetivo y el rechazo por longitud.

La inspección final produjo un JSON válido dentro del límite. El manifiesto autorizado incluyó `acceptance/test_cli_acceptance.py` y `acceptance/fixtures/duplicado.csv`. Faltaron el paquete `support_summary` que la suite ejecuta y los otros cuatro CSV que utiliza. El verificador registró cinco casos ejecutados y código 1 para el manifiesto `8af7af23d5559d5ba2408dd2fe0d68b5ea2161a583804af92699b14057c11005`. La evaluación externa de ese mismo diff pasó 4/4 unitarias y 5/5 de aceptación. El resultado de esa evaluación acredita el código entregado. El flujo de Matriz quedó interrumpido.

## Límites y aprendizajes para Agent Bootstrap

La duración histórica de Matriz se estimó con los registros disponibles. La de OpenCode directo corresponde a su sesión. La corrida final incluye las dos aprobaciones y excluye la evaluación externa posterior. Dos intentos previos del parche terminaron en Planificación en 4:36 y 1:36, el primero al dividir el objetivo en seis fichas y el segundo al rechazar una ficha con un comando literal. Estas mediciones describen un solo caso y los modos de ejecución tenían diferencias de configuración y permisos.

- Registrar la procedencia del runtime, la configuración efectiva y qué objetivo llegó al agente permite atribuir fallos con evidencia.
- Conservar el objetivo y los criterios en cada traspaso da al agente margen para comprobar y corregir su trabajo. Un código de salida 0 acredita el proceso. El estado del árbol y la verificación acreditan el resultado.
- Una propuesta puede cumplir el esquema y seguir omitiendo dependencias. La cobertura de entradas de la prueba y el resultado externo deben constar por separado del estado del flujo.
- Contabilizar autorizaciones y tiempo por etapa hace visible el coste de la orquestación. Los aprendizajes se conservan como referencia para Agent Bootstrap y el trabajo en Matriz queda cerrado.
