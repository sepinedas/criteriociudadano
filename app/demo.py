"""Datos de demostración con cuentas y análisis FICTICIOS para probar la interfaz."""
import json

from . import db

ACCOUNTS = [
    ("DiputadoEjemplo", "Diputado Ejemplo (ficticio)", "diputado", "oposicion"),
    ("MinistraEjemplo", "Ministra Ejemplo (ficticia)", "ministro", "oficialismo"),
    ("PeriodistaEjemplo", "Periodista Ejemplo (ficticio)", "periodista", "no_aplica"),
    ("ExpresidenteEj", "Expresidente Ejemplo (ficticio)", "ex_presidente", "independiente"),
    ("MedioEjemplo", "Medio Ejemplo (ficticio)", "medio", "no_aplica"),
    ("AbogadaEjemplo", "Abogada Ejemplo (ficticia)", "abogado", "independiente"),
]

EX = "https://example.org/"

POSTS = [
    ("DiputadoEjemplo",
     "Gracias a nuestras propuestas, la inseguridad bajó a la mitad en todo el país este año.",
     {"verdict": "FALSO", "confidence": 0.86,
      "claim": "La inseguridad se redujo a la mitad a nivel nacional este año.",
      "explanation": "EJEMPLO ILUSTRATIVO con datos ficticios. Así se vería un análisis: las cifras "
                     "oficiales de homicidios y delitos del período no muestran una reducción del 50 %, "
                     "y las propuestas mencionadas aún no han sido aprobadas, por lo que no pueden ser la causa.",
      "sources": [{"title": "Estadísticas oficiales (ejemplo)", "url": EX + "estadisticas"}],
      "draft": "❌ Falso: las cifras oficiales no muestran que la inseguridad bajara a la mitad este año, "
               "y esas propuestas aún no se han aprobado. Datos: " + EX + "estadisticas"}),
    ("MinistraEjemplo",
     "Este año inauguramos 40 nuevos EBAIS en todo el territorio nacional.",
     {"verdict": "ENGANOSO", "confidence": 0.72,
      "claim": "Se inauguraron 40 EBAIS nuevos este año.",
      "explanation": "EJEMPLO ILUSTRATIVO con datos ficticios. La cifra mezcla sedes nuevas con "
                     "remodelaciones: según el informe institucional, solo una parte son edificaciones nuevas.",
      "sources": [{"title": "Informe institucional (ejemplo)", "url": EX + "informe"}],
      "draft": "⚠️ Engañoso: de los 40 EBAIS mencionados, la mayoría son remodelaciones y no sedes nuevas, "
               "según el informe institucional: " + EX + "informe"}),
    ("PeriodistaEjemplo",
     "Ningún gobierno ha sabido resolver las presas de la capital, y este tampoco lo hará.",
     {"verdict": "OPINION", "confidence": 0.9,
      "claim": "Ningún gobierno resolverá el problema de las presas.",
      "explanation": "EJEMPLO ILUSTRATIVO. Es una predicción y un juicio de valor, no un hecho verificable. "
                     "Se puede enriquecer el debate con datos sobre proyectos en curso.",
      "sources": [],
      "draft": "💬 Debatible: es un problema de décadas, pero hay obras en ejecución cuyo impacto se podrá "
               "medir. ¿Qué indicador usaríamos para evaluarlas con justicia?"}),
    ("ExpresidenteEj",
     "Recordemos que la educación pública preescolar, general básica y diversificada es gratuita y "
     "obligatoria según nuestra Constitución.",
     {"verdict": "CIERTO_VALIOSO", "confidence": 0.93,
      "claim": "La Constitución establece educación pública gratuita y obligatoria hasta diversificada.",
      "explanation": "EJEMPLO ILUSTRATIVO. Así se vería un reconocimiento: la afirmación coincide con el "
                     "texto constitucional y aporta contexto útil al debate educativo.",
      "sources": [{"title": "Texto constitucional (ejemplo)", "url": EX + "constitucion"}],
      "draft": "✅ Cierto: la Constitución garantiza educación pública gratuita y obligatoria desde "
               "preescolar hasta diversificada. Un buen recordatorio para el debate presupuestario."}),
    ("MedioEjemplo", "Buenos días ☀️ Este es nuestro resumen de noticias de hoy.",
     {"verdict": "IRRELEVANTE", "confidence": 0.98, "claim": "",
      "explanation": "EJEMPLO ILUSTRATIVO. Saludo sin afirmaciones de interés público.",
      "sources": [], "draft": ""}),
    ("AbogadaEjemplo",
     "La nueva reforma obliga a todas las empresas a dar 20 días de vacaciones al año.", None),
]


def seed_demo() -> dict:
    with db.conn() as c:
        for handle, name, cat, lean in ACCOUNTS:
            c.execute("""INSERT OR IGNORE INTO accounts(handle,name,category,leaning,active,created_at)
                         VALUES(?,?,?,?,0,?)""", (handle, name, cat, lean, db.now()))
        added = 0
        for handle, text, analysis in POSTS:
            if c.execute("SELECT 1 FROM posts WHERE text=?", (text,)).fetchone():
                continue
            acc_id = c.execute("SELECT id FROM accounts WHERE handle=?", (handle,)).fetchone()[0]
            cur = c.execute(
                """INSERT INTO posts(account_id,author_handle,text,posted_at,collected_at,source,status)
                   VALUES(?,?,?,?,?,'demo',?)""",
                (acc_id, handle, text, db.now(), db.now(), "analizado" if analysis else "nuevo"))
            added += 1
            if analysis:
                c.execute(
                    """INSERT INTO analyses(post_id,verdict,confidence,claim,explanation,sources,draft,
                           final_text,review_status,model,is_example,created_at)
                       VALUES(?,?,?,?,?,?,?,?,?,'ejemplo',1,?)""",
                    (cur.lastrowid, analysis["verdict"], analysis["confidence"], analysis["claim"],
                     analysis["explanation"], json.dumps(analysis["sources"], ensure_ascii=False),
                     analysis["draft"], analysis["draft"],
                     "pendiente" if analysis["draft"] else "sin_borrador", db.now()))
    return {"ok": True, "agregados": added}
