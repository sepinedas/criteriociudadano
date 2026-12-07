# Criterio Ciudadano

Sistema web local para la cuenta de X **Criterio Ciudadano**. Recolecta lo que publican las cuentas que seguís (figuras políticas, diputados, ministros, expresidentes, juristas, periodistas y medios), lo verifica con Claude y búsqueda web, y prepara borradores para que vos los revisés y aprobés antes de publicar.

```
 X (cuentas seguidas) ──► Recolectar ──► Analizar con Claude ──► Revisión humana ──► Publicar en X
                                         (búsqueda web +                (aprobar, editar,     (como cita del
                                          clasificación)                 rechazar)             post original)
```

**Nada se publica sin tu aprobación.** La recolección y el análisis pueden ser automáticos; la publicación, nunca.

## Clasificaciones

| Veredicto | Significado | ¿Genera borrador? |
|---|---|---|
| ❌ Falso | Contradice datos verificables | Sí, con fuente |
| ⚠️ Engañoso | Tiene parte de verdad pero omite contexto o exagera | Sí, con fuente |
| 💬 Opinión debatible | Juicio de valor; se debate, no se "refuta" | Sí |
| ✅ Cierto y valioso | Correcto y relevante; se reconoce | Sí |
| No verificable | No hay fuentes concluyentes | No |
| Irrelevante | Saludos, agenda, promoción | No |

El prompt de Claude está en `app/analyzer.py` (`SYSTEM_PROMPT`). Exige imparcialidad, separar hechos de opiniones, preferir fuentes primarias costarricenses y, ante la duda, no acusar de falsedad.

## Requisitos

- Python 3.10 o superior
- Una clave de la API de Claude: <https://console.anthropic.com>
- Para recolectar y publicar en X: una app en <https://developer.x.com> con un plan que permita **leer timelines** de otras cuentas (el plan gratuito no siempre lo permite; revisá los planes y precios vigentes).

## Instalación y uso

**macOS / Linux**
```bash
./iniciar.sh
```

**Windows**: doble clic en `iniciar.bat`.

La primera vez se crea un entorno virtual, se instalan las dependencias y se genera el archivo `.env`. Abrilo, completá tus claves y volvé a iniciar. Luego abrí <http://localhost:8000>.

Para probar la interfaz sin claves, en la pestaña **Revisión** tocá **Cargar datos de ejemplo**: se agregan cuentas y análisis ficticios.

### Flujo de trabajo

1. **Cuentas**: agregá las cuentas a seguir, con su tipo y afinidad (oficialismo, oposición, independiente). La afinidad solo sirve para medir el balance; Claude no la ve.
2. **Publicaciones**: tocá *Recolectar de X* (o agregá un post a mano pegando el texto y el enlace). Luego *Analizar pendientes*.
3. **Revisión**: leé el veredicto, la explicación y las fuentes. Editá el borrador si hace falta y aprobalo o rechazalo.
4. **Publicar**: los aprobados se publican como **cita** del post original. Con `DRY_RUN=true` (por defecto) solo se simula.
5. **Balance**: revisá que las refutaciones y los reconocimientos no se concentren en un solo sector.

## Configuración (`.env`)

| Variable | Para qué |
|---|---|
| `ANTHROPIC_API_KEY` | Análisis con Claude |
| `CLAUDE_MODEL` | Modelo (por defecto `claude-sonnet-5-5`) |
| `MAX_SEARCHES_PER_POST` | Límite de búsquedas web por análisis (controla el costo) |
| `X_BEARER_TOKEN` | Leer publicaciones de X |
| `X_API_KEY`, `X_API_SECRET`, `X_ACCESS_TOKEN`, `X_ACCESS_SECRET` | Publicar desde la cuenta (la app necesita permiso *Read and write*) |
| `DRY_RUN` | `true` = no publica nada de verdad |
| `COLLECT_MAX_PER_ACCOUNT` | Posts por cuenta en cada recolección |
| `AUTO_COLLECT_MINUTES` | Recolección + análisis automático cada N minutos (0 = apagado) |
| `AUTO_ANALYZE_LIMIT` | Cuántos posts analizar en cada ciclo automático |

Los datos se guardan en `data/criterio.db` (SQLite). Para empezar de cero, borrá ese archivo.

## Recomendaciones antes de publicar en serio

- Revisá personalmente las fuentes de todo lo que vayás a calificar como **falso** o **engañoso**, sobre todo si la confianza es menor al 70 %. Claude puede equivocarse, y una acusación errónea contra una figura pública puede traer consecuencias legales.
- Marcá la cuenta como **automatizada** en la configuración de X y declarala en la bio ("con apoyo de IA").
- Corregí públicamente cuando te equivoqués. Es lo que más credibilidad da.
- Seguí cuentas de todo el espectro en proporciones similares y vigilá la pestaña **Balance**.

## Estructura

```
app/
  main.py        API y servidor (FastAPI)
  analyzer.py    Análisis con Claude + búsqueda web
  x_client.py    Lectura y publicación en X (tweepy)
  db.py          Base de datos SQLite
  demo.py        Datos ficticios de ejemplo
  static/        Interfaz web
```
