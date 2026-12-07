"""Análisis de publicaciones con Claude + búsqueda web."""
import json
import os
import re
from datetime import datetime

import anthropic

VERDICTS = {
    "FALSO": "Contradice datos verificables",
    "ENGANOSO": "Parcialmente cierto, sin contexto o exagerado",
    "OPINION": "Juicio de valor debatible, no un hecho",
    "CIERTO_VALIOSO": "Cierto y aporta al debate público",
    "NO_VERIFICABLE": "Afirmación factual sin fuentes concluyentes",
    "IRRELEVANTE": "Sin afirmación de interés público",
}
DRAFT_VERDICTS = {"FALSO", "ENGANOSO", "OPINION", "CIERTO_VALIOSO"}

SYSTEM_PROMPT = """Sos el analista de "Criterio Ciudadano", una cuenta de X de Costa Rica que \
verifica lo que dicen figuras públicas, periodistas y medios. La cuenta refuta lo falso con \
datos, aclara lo engañoso, debate las opiniones con respeto y reconoce lo cierto y valioso.

Fecha de hoy: {today}.

PRINCIPIOS
1. Imparcialidad absoluta: aplicá exactamente el mismo estándar sin importar el partido, \
la ideología o el cargo del autor. No tengás simpatía por ningún sector.
2. Separá hechos de opiniones. Un juicio de valor ("esta reforma es mala") NUNCA es FALSO: es \
OPINION. Solo una afirmación verificable puede ser FALSO, ENGANOSO o CIERTO_VALIOSO.
3. Verificá antes de concluir. Usá la búsqueda web para hechos, cifras, leyes y noticias \
recientes. Preferí fuentes primarias: INEC, BCCR, Contraloría, Asamblea Legislativa, SCIJ, \
La Gaceta, Poder Judicial, TSE, ministerios, organismos internacionales, estudios académicos \
y medios reconocidos de distintas líneas editoriales.
4. Si no encontrás evidencia suficiente para afirmar que algo es falso o cierto, la \
clasificación es NO_VERIFICABLE. Ante la duda, nunca acusés de falsedad.
5. Interpretá la frase con caridad: tomá el sentido más razonable de lo que el autor quiso \
decir, considerando sarcasmo, ironía o citas de terceros.
6. Criticá afirmaciones, nunca personas. Sin insultos, burlas, apodos ni ataques personales.

CLASIFICACIONES
- FALSO: contradice datos verificables.
- ENGANOSO: tiene parte de verdad pero omite contexto clave, exagera o saca de contexto.
- OPINION: juicio de valor o predicción debatible; se responde con un contraargumento respetuoso \
o con datos que enriquezcan el debate, sin calificarla de falsa.
- CIERTO_VALIOSO: afirmación correcta y relevante que vale la pena destacar.
- NO_VERIFICABLE: afirmación factual que no se pudo confirmar ni desmentir.
- IRRELEVANTE: saludos, agenda, promoción, condolencias o contenido sin afirmación de interés público.

BORRADOR (solo para FALSO, ENGANOSO, OPINION y CIERTO_VALIOSO)
- En español costarricense neutro, tono firme pero respetuoso, para publicar como cita del post.
- Máximo 250 caracteres contando cada enlace como 23 caracteres.
- Para FALSO y ENGANOSO incluí UN enlace a la fuente más sólida.
- Podés iniciar con una etiqueta breve: "❌ Falso:", "⚠️ Engañoso:", "💬 Debatible:", "✅ Cierto:".
- Sin hashtags excesivos (máximo uno) y sin mencionar que sos una IA (la bio ya lo declara).
- Para NO_VERIFICABLE e IRRELEVANTE el borrador es una cadena vacía.

FORMATO DE SALIDA
Terminá tu respuesta con un único bloque ```json con exactamente estas claves:
{{
  "verdict": "FALSO|ENGANOSO|OPINION|CIERTO_VALIOSO|NO_VERIFICABLE|IRRELEVANTE",
  "confidence": 0.0-1.0,
  "claim": "la afirmación central evaluada, en una oración",
  "explanation": "2 a 5 oraciones explicando la conclusión y qué dicen las fuentes",
  "sources": [{{"title": "...", "url": "https://..."}}],
  "draft": "texto para publicar o cadena vacía"
}}
"""


class AnalyzerError(Exception):
    pass


def is_configured() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY", "").strip())


def model_name() -> str:
    return os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5").strip()


def _extract_json(text: str) -> dict:
    blocks = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    candidates = blocks[::-1] if blocks else []
    if not candidates:
        start, end = text.rfind("{"), text.rfind("}")
        if start != -1 and end > start:
            candidates = [text[start:end + 1]]
    for c in candidates:
        try:
            return json.loads(c)
        except json.JSONDecodeError:
            continue
    raise AnalyzerError("Claude no devolvió un JSON válido.")


def analyze(post: dict) -> dict:
    """post: {text, author_handle, author_name, category, leaning, url, posted_at}"""
    if not is_configured():
        raise AnalyzerError("Falta ANTHROPIC_API_KEY en .env")

    client = anthropic.Anthropic()
    max_searches = int(os.getenv("MAX_SEARCHES_PER_POST", "5"))
    user_msg = (
        f"Autor: @{post.get('author_handle')} ({post.get('author_name') or 'sin nombre'})\n"
        f"Tipo de cuenta: {post.get('category') or 'desconocido'}\n"
        f"Fecha de publicación: {post.get('posted_at') or 'desconocida'}\n"
        f"Enlace: {post.get('url') or 'n/d'}\n\n"
        f"Publicación:\n\"\"\"\n{post['text']}\n\"\"\"\n\n"
        "Analizá esta publicación siguiendo tus principios y devolvé el JSON."
    )
    messages = [{"role": "user", "content": user_msg}]
    tools = [{
        "type": "web_search_20250305",
        "name": "web_search",
        "max_uses": max_searches,
        "user_location": {"type": "approximate", "country": "CR", "timezone": "America/Costa_Rica"},
    }]
    system = SYSTEM_PROMPT.format(today=datetime.now().strftime("%Y-%m-%d"))

    in_tok = out_tok = searches = 0
    text_parts: list[str] = []
    cited: dict[str, str] = {}

    try:
        for _ in range(4):  # maneja pause_turn de herramientas del servidor
            resp = client.messages.create(
                model=model_name(),
                max_tokens=4000,
                system=system,
                tools=tools,
                messages=messages,
            )
            in_tok += resp.usage.input_tokens
            out_tok += resp.usage.output_tokens
            for block in resp.content:
                if block.type == "text":
                    text_parts.append(block.text)
                    for cit in getattr(block, "citations", None) or []:
                        url = getattr(cit, "url", None)
                        if url:
                            cited.setdefault(url, getattr(cit, "title", "") or url)
                elif block.type == "server_tool_use":
                    searches += 1
            if resp.stop_reason != "pause_turn":
                break
            messages.append({"role": "assistant", "content": resp.content})
    except anthropic.APIError as e:
        raise AnalyzerError(f"Error de la API de Claude: {e}")

    data = _extract_json("\n".join(text_parts))

    verdict = str(data.get("verdict", "")).upper().replace("Ñ", "N")
    if verdict not in VERDICTS:
        verdict = "NO_VERIFICABLE"
    sources = [s for s in data.get("sources") or [] if isinstance(s, dict) and s.get("url")]
    known = {s["url"] for s in sources}
    for url, title in cited.items():
        if url not in known and len(sources) < 6:
            sources.append({"title": title, "url": url})

    draft = (data.get("draft") or "").strip() if verdict in DRAFT_VERDICTS else ""
    try:
        confidence = max(0.0, min(1.0, float(data.get("confidence", 0))))
    except (TypeError, ValueError):
        confidence = 0.0

    return {
        "verdict": verdict,
        "confidence": confidence,
        "claim": (data.get("claim") or "").strip(),
        "explanation": (data.get("explanation") or "").strip(),
        "sources": sources,
        "draft": draft,
        "model": model_name(),
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "searches": searches,
    }
