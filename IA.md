# Cómo se ha usado la IA

Todo el proyecto se ha construido con **Claude Code (Claude Opus 5.5)**. El agente de triaje que se entrega usa
**Claude Haiku**. Aquí se cuenta qué se le pidió al asistente, qué se aceptó y, sobre todo, qué se corrigió o
descartó y por qué.

## Cómo se dirigió

La regla, fijada al empezar y escrita después en `CLAUDE.md`: **el asistente audita, pregunta y recomienda; la
persona decide.** Git lo ejecuta la persona: el asistente solo propone los comandos, para que cada commit pase
por una revisión humana.

1. **Auditar antes de construir.** El primer encargo fue leer el material y los datos sin tocar nada, y señalar
   qué pedían y dónde estaban las trampas: instrucciones incrustadas en INC-006, credencial en INC-011 y en el
   log, datos personales en INC-012, duplicados escritos con otras palabras y un fichero de secretos al lado de
   los datos.
2. **Decidir con preguntas de opciones.** Cada decisión con consecuencias se planteó como una pregunta de 2 a 4
   opciones, con una recomendada y su porqué: 68 preguntas en tres sesiones, 14 de ellas para revisar la
   documentación. Ejemplos: Python o TypeScript, subagente o skill,
   qué debe impedir el hook, qué se censura, cuántas señales hacen falta para avisar de una inyección, cuántas
   repeticiones tiene la evaluación.
3. **Las decisiones del asistente, a la vista.** Tras construir el servidor, el asistente enumeró las decisiones
   que había tomado sin preguntar, como las reglas de validación, el umbral de detección o los parámetros de la
   evaluación, y se revisaron en bloque. Una de ellas, rechazar un duplicado cuya «original» es posterior, se
   presentó explícitamente como «decisión mía; si no la quieres, la quito».
4. **Medir antes de dar algo por bueno.** Cada cambio se comprobó con tests y, si afectaba al agente, con una
   evaluación real.

## Qué se aceptó

La mayoría de las recomendaciones: Python con uv, subagente con Haiku más una skill que lo lanza, las 6
herramientas tal como se propusieron, censurar y avisar en lugar de borrar, una sola fuente de patrones para el
servidor y los hooks, doble control al guardar (servidor y hook) y evaluación con una ejecución por incidencia.

Algunas no se aceptaron tal cual:

- **El nombre del repositorio** lo eligió la persona.
- **Las repeticiones de la evaluación:** el asistente propuso 3 y se hicieron 5.
- **Qué cambiaría en `MEDIDA.md`:** además de las dos propuestas recomendadas, la persona añadió otras dos que
  el asistente no recomendaba.
- **Los documentos:** se redactaron al final, con el código terminado, en lugar de ir escribiéndolos durante el
  trabajo.

## Qué se corrigió o descartó, y por qué

**Errores del asistente que se corrigieron:**

1. **Escribió contra una versión del SDK que no era la instalada.** El código usaba `FastMCP` (mcp 1.x), pero se
   había instalado la 2.3, en la que se llama `MCPServer`. Se adaptó a la versión actual en lugar de fijar
   `mcp<2`.
2. **Duplicó los patrones de datos sensibles** en una copia para los hooks. Se borró la copia y los hooks importan
   los del paquete, porque dos copias acaban divergiendo y un hook que deja pasar lo que el servidor bloquea no
   protege.
3. **Unos tests daban por hecho algo que no se cumplía.** El test de los hooks decía ejecutarlos con el `python3`
   del sistema, pero con `uv run` usaba el del entorno, que es 3.12. Al instalar el proyecto desde un clon limpio,
   como lo haría un compañero, apareció el fallo: con el Python 3.9 de macOS, el hook de confinamiento ni
   siquiera cargaba, y Claude Code lo trataba como «permitido». **La protección se apagaba sin avisar.** Se
   corrigió el hook y se añadió un test que lo ejecuta con el Python del sistema.
4. **La evaluación solo funcionaba en la carpeta en la que se desarrolló.** En un clon nuevo daba 0 %: sin
   confianza en la carpeta, Claude Code no aplica los permisos del proyecto. El primer arreglo del asistente
   (permisos explícitos) la hacía funcionar, pero al comprobarlo resultó que, sin confianza, tampoco se ejecuta
   el hook del subagente, así que la evaluación habría corrido con una protección menos y sin avisar. Se añadió
   una comprobación que detiene la evaluación si falta la confianza.
5. **El propio asistente vio fallos que no existían al verificar.** Al comparar una ejecución con la referencia leyó mal
   el formato de `evaluacion.json` y le salieron fallos que no existían. Se detectó porque contradecían otra
   comprobación (los borradores eran idénticos a los de una evaluación al 100 %) y se repitió con la función de
   puntuación del script.

**Correcciones del agente de triaje, a partir de la medida:**

6. **La primera evaluación dio 83 %.** INC-009 no se detectó como duplicado de INC-003 porque el agente solo veía
   los títulos, que no se parecen. Se añadió un extracto de cada descripción al listado y un paso explícito de
   comparar síntomas. INC-013, una mejora, salió con el fichero «donde iría» el cambio, y se añadió la regla de
   `fichero: null` en mejoras, dudas y falta de información. Tras los dos cambios, 100 %.
7. **La corrección anterior abría un riesgo nuevo.** El extracto del listado podía colar instrucciones
   incrustadas sin aviso, así que el listado marca también las incidencias sospechosas.
8. **Sesgo de ajuste.** Esas correcciones se hicieron mirando las mismas 12 incidencias que se puntúan. Como
   control, se revisaron a mano las 8 sin referencia contra el código. Las 8 eran correctas.

**Alternativas descartadas:**

- **Un `try` dentro de cada hook** para que fallaran cerrado. No cubría el error que se había encontrado, porque
  ocurre al cargar el fichero, antes de cualquier `try`. Se usó un lanzador común que convierte cualquier fallo en
  un bloqueo.
- **Para el problema de la confianza:** «solo avisarlo en el README», porque quien se saltara el paso evaluaría
  sin protección y sin saberlo; y «mover el hook del subagente a la configuración global», porque dependía de un
  campo del evento sin verificar.
- **Validar la severidad en el servidor.** Se dejó al modelo porque no hay referencia con la que validarla, y se
  mide su estabilidad.
- **Censurar nombres propios.** No hay un patrón fiable, y uno aproximado rompería textos legítimos. Se deja como
  límite conocido en `DISEÑO.md`.

## Qué se aprendió

- **Lo que más errores encontró fue probar como otra persona:** clonar desde cero, con otro Python y sin la
  configuración de quien lo construyó. Los tres fallos más serios (el hook que no cargaba y los dos de la
  evaluación en un clon nuevo) pasaban todos los tests.
- **Las afirmaciones del asistente se verificaron antes de escribirlas.** Por ejemplo, que el nombre de la vecina
  no aparece en ningún borrador se comprobó buscándolo en todos. Una afirmación que no se había comprobado (que
  los hooks funcionan desde Python 3.6) se corrigió a lo que sí se había probado (3.9). En la revisión final,
  contrastando cada cifra de la documentación con los resultados, apareció un recuento que incluía una copia: se
  decía que 19 borradores de INC-012 no repetían el nombre, pero uno era la copia de otro, y eran 18.
