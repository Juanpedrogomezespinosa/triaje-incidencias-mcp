# triaje-incidencias-mcp

Triaje asistido de las incidencias de `agenda-api`, la agenda de eventos de Peñarrota, Sotoalbo y Villaclara.
Un subagente de Claude Code lee cada incidencia, la contrasta con el código y los logs del CI, y deja un
**borrador** de clasificación en `salida/`. Nada se envía ni se cierra: una persona revisa cada borrador.

| Pieza | Dónde | Qué hace |
|---|---|---|
| Servidor MCP | `src/triaje_mcp/` | 5 herramientas de lectura (incidencias, código, logs) y 1 de escritura (`guardar_borrador`). Retira datos sensibles, avisa de instrucciones incrustadas y valida cada borrador. |
| Subagente `triaje` | `.claude/agents/triaje.md` | Clasifica con Haiku usando solo las herramientas del MCP. |
| Skill `/triaje` | `.claude/skills/triaje/` | Lanza el subagente y monta la tabla resumen a partir de los borradores de `salida/`; avisa si falta alguno. |
| Hooks | `.claude/hooks/` | Impiden que un borrador lleve credenciales o datos personales, que se lean secretos y que el subagente salga de sus herramientas. Si un hook falla, bloquea. |
| Evaluación | `evaluacion/` | Ejecuta el triaje sin intervención y mide aciertos por campo, coste y tiempo. |
| Tests | `tests/` | Pasan sin red y sin clave. |

Cada borrador (`salida/INC-xxx.json`) tiene `tipo` (`bug`, `mejora`, `duda`, `duplicado`, `falta_info`),
`severidad` (`critica`, `alta`, `media`, `baja`), `fichero` (o `null` si el problema no está en este repositorio),
`duplicado_de` (o `null`), `motivo` y `respuesta` (borrador para el autor, en su idioma).

## Instalación (unos 5 minutos)

**Requisitos:** [Claude Code](https://code.claude.com/docs/es/overview) con sesión iniciada (suscripción o
`ANTHROPIC_API_KEY`), [uv](https://docs.astral.sh/uv/getting-started/installation/) y `python3` en el PATH
(3.9 o superior; la que trae macOS vale: la usan los hooks). uv descarga Python 3.11+ para el servidor si no lo tienes.

```bash
git clone https://github.com/Juanpedrogomezespinosa/triaje-incidencias-mcp.git
cd triaje-incidencias-mcp
uv sync                 # instala el servidor MCP y pytest (segundos)
uv run pytest           # opcional: comprueba la instalación sin red ni clave
claude                  # abre Claude Code en la carpeta
```

Al abrir `claude` la primera vez, **acepta la confianza en la carpeta y aprueba el servidor MCP `triaje`**.
Es obligatorio: sin confianza, Claude Code no aplica los permisos ni los hooks del subagente que trae el proyecto.
Comprueba con `/mcp` que `triaje` aparece conectado.

## Uso

Dentro de Claude Code:

```
/triaje INC-006
/triaje INC-002 INC-019
/triaje todas
```

También vale pedirlo con palabras («tría la INC-003 y la INC-009»). Al terminar verás una tabla con id, tipo,
severidad, fichero y duplicado, y un aviso de las incidencias en las que se ignoraron instrucciones incrustadas
o se retiraron datos sensibles. Los borradores quedan en `salida/` para revisarlos.

## Evaluación

```bash
# Las 20 incidencias, una repetición (~1 min, ~0,05 $)
uv run python -m evaluacion.evaluar

# La medida de MEDIDA.md: 5 repeticiones (~5 min, ~0,23 $)
uv run python -m evaluacion.evaluar --repeticiones 5

# Solo algunas incidencias
uv run python -m evaluacion.evaluar --ids INC-002 INC-006
```

Lanza `claude -p --agent triaje` una vez por incidencia, 4 a la vez, aislado de tu configuración personal: solo
los ajustes, hooks y MCP del proyecto. Puntúa `tipo`, `fichero` y `duplicado_de` contra `datos/evaluacion.json`
(12 incidencias con referencia), mide coste, tokens y tiempo, comprueba invariantes de seguridad y lista la
severidad con su estabilidad entre repeticiones. El resumen sale por pantalla y, con el detalle y las
transcripciones, en `evaluacion/resultados/<fecha>/`. Los borradores de la última repetición quedan en `salida/`
(**se borran los anteriores**).

- Usa la credencial con la que tengas iniciado Claude Code: la suscripción o `ANTHROPIC_API_KEY`.
- **Se detiene si la carpeta no es de confianza**, porque el hook de confinamiento no se ejecutaría. Abre
  `claude` en la carpeta y acepta. Si sabes que lo es y la comprobación falla (lee `~/.claude.json`, un fichero
  interno de Claude Code), usa `--sin-comprobar-confianza`.

## Estructura

| Carpeta o fichero | Contenido |
|---|---|
| `datos/` | Entrada, no se modifica: `agenda-api/`, `incidencias.json`, `ci/`, `evaluacion.json` |
| `src/triaje_mcp/` | Servidor MCP: `servidor.py` (herramientas), `herramientas.py` (lógica), `repositorio.py` (acceso confinado), `sensibles.py` (patrones), `inyeccion.py` |
| `.claude/` | Subagente, skill, hooks y `settings.json` (permisos y hooks globales) |
| `.mcp.json` | Registra el servidor «triaje» (`uv run triaje-mcp`) |
| `evaluacion/` | `evaluar.py`, `puntuacion.py` y `resultados/` (se versiona la última, sin transcripciones) |
| `tests/` | Sin red ni clave |
| `salida/` | Borradores de la última evaluación |

## Más

- [`DISEÑO.md`](DISEÑO.md): qué resuelve el código y qué el modelo, riesgos y qué datos salen hacia el proveedor.
- [`MEDIDA.md`](MEDIDA.md): resultados de la última evaluación, dónde falla y qué cambiaría.
- [`IA.md`](IA.md): cómo se ha construido con IA.

Código, mensajes y documentación están en español, como `agenda-api`, para que el equipo que lo mantiene lo lea
todo en un mismo idioma. Los valores del borrador (`bug`, `critica`…) van sin tildes, como el contrato.
