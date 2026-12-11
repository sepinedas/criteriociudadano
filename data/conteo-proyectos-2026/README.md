# Conteo de proyectos de ley presentados desde mayo de 2026

Datos usados para revisar si el Gobierno y Pueblo Soberano (PPSO) "inundan" la Asamblea con proyectos, y para ubicar las reformas sobre la Corte y el TSE citadas en el análisis [Oficialismo contra la Sala IV](https://criteriociudadanocr.com/articulos/oficialismo-vs-sala-iv/).

## Fuente

Fichas de expedientes del seguimiento legislativo de Delfino (`https://delfino.cr/asamblea/proyecto/N`), descargadas el 10 de diciembre de 2026 con una pausa de 1,2 segundos entre consultas.

## Archivos

| Archivo | Contenido |
|---|---|
| `expedientes-25500-26010.jsonl` | Una línea por expediente del 25.500 al 26.010 (2026). Los que no existen tienen `status` 404; el último existente al momento de la descarga era el 25.943. |
| `expedientes-23080-23500.jsonl` | Lo mismo para el 23.080 al 23.500, para comparar con el mismo período de 2022. |
| `proyectos.json` | Expedientes presentados entre el 4 de mayo y el 10 de diciembre de 2026, con fecha, origen, estado, título, categoría y firma. |
| `semanas.json` | Conteo semanal (semanas de lunes a domingo) por origen. |
| `chart.json` | Los mismos datos en formato largo, para graficar. |
| `scrape_del.py` | Descarga y extrae las fichas: `python3 -I scrape_del.py INICIO FIN SALIDA.jsonl` |
| `analiza.py` | Clasifica y cuenta: `python3 -I analiza.py expedientes-25500-26010.jsonl` (escribe `semanas.json` y `proyectos.json` en la carpeta actual). |

## Clasificación por origen

- **Ejecutivo:** el campo de firma empieza con "Gobierno" (por ejemplo, "Gobierno Fernández Delgado").
- **PPSO:** la firma principal es de un diputado de Pueblo Soberano.
- **Oposición:** la firma principal es de un diputado de otro partido.
- **Otro:** Poder Legislativo, Poder Judicial, Contraloría y casos sin dato.

## Resultados principales (4 de mayo al 10 de diciembre de 2026)

- 355 proyectos: 150 de PPSO, 137 de la oposición, 49 del Ejecutivo y 19 de otros orígenes.
- Mismo período de 2022: 402 proyectos, 39 del Ejecutivo.
- El Ejecutivo presenta en paquetes (10 proyectos de seguridad la semana del 15 de junio; 9 con el informe de los 100 días, la semana del 17 de agosto).
- Picos de PPSO: 14 proyectos la semana del 3 de agosto, 14 la del 17 de agosto y 15 la del 31 de agosto, con las reformas sobre la Corte (25.687, 25.692, 25.693, 25.694, 25.719), la reelección de magistrados (25.770) y del TSE (25.771) y seis reformas al Reglamento (25.760 a 25.763, 25.766 y 25.767).

## Limitaciones

- Solo cuenta proyectos de ley; no incluye decretos, conferencias de prensa ni publicaciones en redes.
- En 2022, cerca de 100 fichas tienen la firma en otro formato, así que el número del Ejecutivo de 2022 podría estar subestimado.
- La última semana de 2026 está incompleta: los expedientes posteriores al 25.943 todavía no aparecían en Delfino.
- La clasificación por partido viene de Delfino y no se verificó contra el Sistema de Información Legislativa.
