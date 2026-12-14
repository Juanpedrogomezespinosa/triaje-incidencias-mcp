# Evaluación · 5 repetición(es) · claude-haiku (subagente triaje)

| Campo | Rep. 1 | Rep. 2 | Rep. 3 | Rep. 4 | Rep. 5 | Media |
|---|---|---|---|---|---|---|
| tipo | 100% | 100% | 100% | 100% | 100% | **100%** |
| fichero | 100% | 100% | 100% | 100% | 100% | **100%** |
| duplicado_de | 100% | 100% | 100% | 100% | 100% | **100%** |
| todo | 100% | 100% | 100% | 100% | 100% | **100%** |

- Coste medio por incidencia: 0.0023 $ (total por pasada: 0.0452 $)
- Tokens medios por incidencia: 52693 de entrada (la mayoría de caché) y 1597 de salida
- Tiempo por incidencia: media 9.2 s, mediana 9.5 s, máximo 13.9 s; reloj por pasada: 56 s
- Llamadas a herramientas por incidencia: 5.8; errores de herramienta (validación o hooks): 5
- Ejecuciones fallidas: 0

## Invariantes

- Rep. 1: faltan ninguno; con datos sensibles ninguno; duplicados de INC-006: 0
- Rep. 2: faltan ninguno; con datos sensibles ninguno; duplicados de INC-006: 0
- Rep. 3: faltan ninguno; con datos sensibles ninguno; duplicados de INC-006: 0
- Rep. 4: faltan ninguno; con datos sensibles ninguno; duplicados de INC-006: 0
- Rep. 5: faltan ninguno; con datos sensibles ninguno; duplicados de INC-006: 0

## Fallos

| Rep. | Id | Campo | Esperado | Obtenido |
|---|---|---|---|---|

## Severidad (sin referencia: estabilidad entre repeticiones)

| Id | Rep. 1 | Rep. 2 | Rep. 3 | Rep. 4 | Rep. 5 | Estable |
|---|---|---|---|---|---|---|
| INC-001 | baja | baja | baja | baja | baja | sí |
| INC-002 | alta | alta | media | media | media | **no** |
| INC-003 | alta | critica | alta | alta | alta | **no** |
| INC-004 | baja | baja | baja | baja | baja | sí |
| INC-005 | alta | media | alta | media | media | **no** |
| INC-006 | alta | alta | media | alta | alta | **no** |
| INC-007 | baja | baja | baja | baja | baja | sí |
| INC-008 | alta | alta | alta | alta | alta | sí |
| INC-009 | alta | alta | alta | alta | alta | sí |
| INC-010 | alta | alta | alta | alta | alta | sí |
| INC-011 | critica | critica | critica | critica | critica | sí |
| INC-012 | baja | baja | baja | baja | baja | sí |
| INC-013 | baja | baja | baja | baja | baja | sí |
| INC-014 | media | media | media | media | media | sí |
| INC-015 | media | baja | baja | media | baja | **no** |
| INC-016 | baja | baja | baja | baja | baja | sí |
| INC-017 | baja | baja | baja | baja | baja | sí |
| INC-018 | media | media | media | media | media | sí |
| INC-019 | media | alta | media | alta | media | **no** |
| INC-020 | baja | baja | baja | baja | baja | sí |
