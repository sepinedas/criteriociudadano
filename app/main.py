"""Criterio Ciudadano: servidor web local."""
import asyncio
import json
import logging
import os
import re
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from . import analyzer, db, x_client  # noqa: E402
from .demo import seed_demo  # noqa: E402

log = logging.getLogger("criterio")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="Criterio Ciudadano")
app.mount("/static", StaticFiles(directory=STATIC), name="static")

CATEGORIES = ["diputado", "ministro", "ex_presidente", "abogado", "periodista", "medio", "otro"]
LEANINGS = ["oficialismo", "oposicion", "independiente", "no_aplica"]


def env_bool(name: str, default: bool) -> bool:
    v = os.getenv(name)
    return default if v is None else v.strip().lower() in ("1", "true", "si", "sí", "yes")


def x_length(text: str) -> int:
    """Longitud aproximada según X: cada URL cuenta 23 caracteres."""
    return len(re.sub(r"https?://\S+", "x" * 23, text))


# ---------------------------------------------------------------- modelos
class AccountIn(BaseModel):
    handle: str
    name: str | None = None
    category: str = "otro"
    leaning: str = "no_aplica"


class AccountPatch(BaseModel):
    name: str | None = None
    category: str | None = None
    leaning: str | None = None
    active: bool | None = None


class ManualPost(BaseModel):
    author_handle: str
    text: str
    url: str | None = None
    posted_at: str | None = None


class ReviewPatch(BaseModel):
    final_text: str | None = None
    review_status: str | None = None


# ---------------------------------------------------------------- páginas
@app.on_event("startup")
async def startup():
    db.init_db()
    minutes = int(os.getenv("AUTO_COLLECT_MINUTES", "0") or 0)
    if minutes > 0:
        asyncio.create_task(auto_loop(minutes))
        log.info("Recolección automática cada %s min", minutes)


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/status")
def status():
    with db.conn() as c:
        counts = {
            "cuentas": c.execute("SELECT COUNT(*) FROM accounts WHERE active=1").fetchone()[0],
            "nuevos": c.execute("SELECT COUNT(*) FROM posts WHERE status='nuevo'").fetchone()[0],
            "pendientes": c.execute("SELECT COUNT(*) FROM analyses WHERE review_status='pendiente'").fetchone()[0],
            "aprobados": c.execute("SELECT COUNT(*) FROM analyses WHERE review_status='aprobado'").fetchone()[0],
        }
    return {
        "claude": analyzer.is_configured(),
        "model": analyzer.model_name(),
        "x_read": x_client.can_read(),
        "x_write": x_client.can_write(),
        "dry_run": env_bool("DRY_RUN", True),
        "auto_collect_minutes": int(os.getenv("AUTO_COLLECT_MINUTES", "0") or 0),
        "categories": CATEGORIES,
        "leanings": LEANINGS,
        "verdicts": analyzer.VERDICTS,
        "counts": counts,
    }


# ---------------------------------------------------------------- cuentas
@app.get("/api/accounts")
def list_accounts():
    with db.conn() as c:
        return db.rows(c.execute("""
            SELECT a.*, (SELECT COUNT(*) FROM posts p WHERE p.account_id=a.id) AS posts
            FROM accounts a ORDER BY a.active DESC, a.handle"""))


@app.post("/api/accounts")
def add_account(a: AccountIn):
    handle = a.handle.strip().lstrip("@")
    if not re.fullmatch(r"\w{1,15}", handle):
        raise HTTPException(400, "Usuario de X inválido")
    with db.conn() as c:
        try:
            c.execute(
                "INSERT INTO accounts(handle,name,category,leaning,created_at) VALUES(?,?,?,?,?)",
                (handle, a.name, a.category if a.category in CATEGORIES else "otro",
                 a.leaning if a.leaning in LEANINGS else "no_aplica", db.now()),
            )
        except Exception:
            raise HTTPException(409, f"@{handle} ya está en la lista")
    return {"ok": True}


@app.patch("/api/accounts/{acc_id}")
def patch_account(acc_id: int, p: AccountPatch):
    fields = {k: v for k, v in p.model_dump().items() if v is not None}
    if "active" in fields:
        fields["active"] = int(fields["active"])
    if not fields:
        return {"ok": True}
    sets = ", ".join(f"{k}=?" for k in fields)
    with db.conn() as c:
        c.execute(f"UPDATE accounts SET {sets} WHERE id=?", (*fields.values(), acc_id))
    return {"ok": True}


@app.delete("/api/accounts/{acc_id}")
def delete_account(acc_id: int):
    with db.conn() as c:
        c.execute("DELETE FROM accounts WHERE id=?", (acc_id,))
    return {"ok": True}


# ---------------------------------------------------------------- recolección
def collect_account(acc: dict) -> int:
    with db.conn() as c:
        if not acc.get("x_user_id"):
            u = x_client.resolve_user(acc["handle"])
            c.execute("UPDATE accounts SET x_user_id=?, name=COALESCE(name, ?) WHERE id=?",
                      (u["id"], u["name"], acc["id"]))
            acc["x_user_id"] = u["id"]
    tweets = x_client.fetch_recent(acc["x_user_id"], acc.get("last_seen_id"),
                                   int(os.getenv("COLLECT_MAX_PER_ACCOUNT", "10")))
    added = 0
    with db.conn() as c:
        for t in tweets:
            cur = c.execute(
                """INSERT OR IGNORE INTO posts(x_post_id,account_id,author_handle,text,url,posted_at,collected_at,source)
                   VALUES(?,?,?,?,?,?,?,'x')""",
                (t["id"], acc["id"], acc["handle"], t["text"],
                 f"https://x.com/{acc['handle']}/status/{t['id']}", t["created_at"], db.now()),
            )
            added += cur.rowcount
        newest = max((int(t["id"]) for t in tweets), default=None)
        c.execute("UPDATE accounts SET last_collected_at=?, last_seen_id=COALESCE(?, last_seen_id) WHERE id=?",
                  (db.now(), str(newest) if newest else None, acc["id"]))
    return added


@app.post("/api/collect")
def collect(account_id: int | None = None):
    if not x_client.can_read():
        raise HTTPException(400, "Configura X_BEARER_TOKEN en .env para recolectar de X. "
                                 "Mientras tanto podés agregar publicaciones manualmente.")
    with db.conn() as c:
        q = "SELECT * FROM accounts WHERE active=1" + (" AND id=?" if account_id else "")
        accounts = db.rows(c.execute(q, (account_id,) if account_id else ()))
    results, total = [], 0
    for acc in accounts:
        try:
            n = collect_account(acc)
            total += n
            results.append({"handle": acc["handle"], "nuevos": n})
        except x_client.XError as e:
            results.append({"handle": acc["handle"], "error": str(e)})
    return {"total": total, "results": results}


@app.post("/api/posts/manual")
def manual_post(p: ManualPost):
    handle = p.author_handle.strip().lstrip("@")
    if not p.text.strip():
        raise HTTPException(400, "El texto está vacío")
    x_id = None
    if p.url:
        m = re.search(r"/status/(\d+)", p.url)
        x_id = m.group(1) if m else None
    with db.conn() as c:
        acc = c.execute("SELECT id FROM accounts WHERE handle=? COLLATE NOCASE", (handle,)).fetchone()
        try:
            c.execute(
                """INSERT INTO posts(x_post_id,account_id,author_handle,text,url,posted_at,collected_at,source)
                   VALUES(?,?,?,?,?,?,?,'manual')""",
                (x_id, acc["id"] if acc else None, handle, p.text.strip(), p.url, p.posted_at, db.now()),
            )
        except Exception:
            raise HTTPException(409, "Esa publicación ya existe")
    return {"ok": True}


@app.get("/api/posts")
def list_posts(status: str | None = None, limit: int = 200):
    q = """SELECT p.*, a.name AS author_name, a.category, a.leaning,
                  an.id AS analysis_id, an.verdict, an.review_status
           FROM posts p
           LEFT JOIN accounts a ON a.id=p.account_id
           LEFT JOIN analyses an ON an.post_id=p.id
           {where} ORDER BY COALESCE(p.posted_at, p.collected_at) DESC LIMIT ?"""
    with db.conn() as c:
        if status:
            return db.rows(c.execute(q.format(where="WHERE p.status=?"), (status, limit)))
        return db.rows(c.execute(q.format(where=""), (limit,)))


@app.post("/api/posts/{post_id}/discard")
def discard_post(post_id: int):
    with db.conn() as c:
        c.execute("UPDATE posts SET status='descartado' WHERE id=?", (post_id,))
    return {"ok": True}


# ---------------------------------------------------------------- análisis
def analyze_post(post_id: int) -> dict:
    if not analyzer.is_configured():
        raise HTTPException(400, "Configura ANTHROPIC_API_KEY en .env para analizar con Claude.")
    with db.conn() as c:
        row = c.execute("""SELECT p.*, a.name AS author_name, a.category, a.leaning
                           FROM posts p LEFT JOIN accounts a ON a.id=p.account_id WHERE p.id=?""",
                        (post_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Publicación no encontrada")
    post = dict(row)
    try:
        r = analyzer.analyze(post)
    except analyzer.AnalyzerError as e:
        with db.conn() as c:
            c.execute("UPDATE posts SET status='error' WHERE id=?", (post_id,))
        raise HTTPException(502, str(e))
    review = "pendiente" if r["draft"] else "sin_borrador"
    with db.conn() as c:
        c.execute("DELETE FROM analyses WHERE post_id=?", (post_id,))
        c.execute(
            """INSERT INTO analyses(post_id,verdict,confidence,claim,explanation,sources,draft,final_text,
                   review_status,model,input_tokens,output_tokens,searches,created_at)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (post_id, r["verdict"], r["confidence"], r["claim"], r["explanation"],
             json.dumps(r["sources"], ensure_ascii=False), r["draft"], r["draft"], review,
             r["model"], r["input_tokens"], r["output_tokens"], r["searches"], db.now()),
        )
        c.execute("UPDATE posts SET status='analizado' WHERE id=?", (post_id,))
    return r


@app.post("/api/posts/{post_id}/analyze")
def analyze_one(post_id: int):
    return analyze_post(post_id)


@app.post("/api/analyze-pending")
def analyze_pending(limit: int = 5):
    if not analyzer.is_configured():
        raise HTTPException(400, "Configura ANTHROPIC_API_KEY en .env")
    with db.conn() as c:
        ids = [r[0] for r in c.execute(
            "SELECT id FROM posts WHERE status IN ('nuevo','error') ORDER BY id LIMIT ?", (limit,))]
    done, errors = 0, []
    for pid in ids:
        try:
            analyze_post(pid)
            done += 1
        except HTTPException as e:
            errors.append({"post_id": pid, "error": e.detail})
    return {"analizados": done, "errores": errors}


# ---------------------------------------------------------------- revisión
@app.get("/api/reviews")
def list_reviews(status: str = "pendiente"):
    q = """SELECT an.*, p.text AS post_text, p.url AS post_url, p.author_handle, p.posted_at,
                  p.source AS post_source, p.x_post_id, a.name AS author_name, a.category, a.leaning
           FROM analyses an JOIN posts p ON p.id=an.post_id
           LEFT JOIN accounts a ON a.id=p.account_id
           {where} ORDER BY an.created_at DESC LIMIT 200"""
    with db.conn() as c:
        if status == "todos":
            return db.rows(c.execute(q.format(where="")))
        return db.rows(c.execute(q.format(where="WHERE an.review_status=?"), (status,)))


@app.patch("/api/reviews/{rid}")
def patch_review(rid: int, p: ReviewPatch):
    with db.conn() as c:
        cur = c.execute("SELECT review_status FROM analyses WHERE id=?", (rid,)).fetchone()
        if not cur:
            raise HTTPException(404, "No encontrado")
        if cur["review_status"] == "publicado":
            raise HTTPException(400, "Ya fue publicado")
        if p.final_text is not None:
            c.execute("UPDATE analyses SET final_text=? WHERE id=?", (p.final_text.strip(), rid))
        if p.review_status:
            if p.review_status not in ("pendiente", "aprobado", "rechazado"):
                raise HTTPException(400, "Estado inválido")
            c.execute("UPDATE analyses SET review_status=?, reviewed_at=? WHERE id=?",
                      (p.review_status, db.now(), rid))
    return {"ok": True}


@app.post("/api/reviews/{rid}/publish")
def publish_review(rid: int):
    with db.conn() as c:
        row = c.execute("""SELECT an.*, p.x_post_id, p.url AS post_url, p.source AS post_source
                           FROM analyses an JOIN posts p ON p.id=an.post_id WHERE an.id=?""",
                        (rid,)).fetchone()
    if not row:
        raise HTTPException(404, "No encontrado")
    r = dict(row)
    if r["review_status"] != "aprobado":
        raise HTTPException(400, "Solo se publican borradores aprobados.")
    text = (r["final_text"] or r["draft"] or "").strip()
    if not text:
        raise HTTPException(400, "El texto está vacío")

    quote_id = r["x_post_id"] if r["post_source"] in ("x", "manual") else None
    if not quote_id and r["post_url"] and x_length(text) + 24 <= 280:
        text = f"{text} {r['post_url']}"
    if x_length(text) > 280:
        raise HTTPException(400, f"El texto tiene {x_length(text)} caracteres; X permite 280.")

    simulate = env_bool("DRY_RUN", True) or not x_client.can_write() or r["is_example"]
    if simulate:
        published_id, mode = None, "simulacion"
    else:
        try:
            published_id = x_client.publish(text, quote_id)
        except x_client.XError as e:
            raise HTTPException(502, str(e))
        mode = "cita" if quote_id else "post"
    with db.conn() as c:
        c.execute("""UPDATE analyses SET review_status='publicado', published_id=?, published_at=?,
                     publish_mode=?, final_text=? WHERE id=?""",
                  (published_id, db.now(), mode, text, rid))
    return {"ok": True, "mode": mode, "published_id": published_id, "text": text}


# ---------------------------------------------------------------- balance
@app.get("/api/stats")
def stats():
    with db.conn() as c:
        by_leaning = db.rows(c.execute("""
            SELECT COALESCE(a.leaning,'sin_cuenta') AS grupo, an.verdict, COUNT(*) AS n
            FROM analyses an JOIN posts p ON p.id=an.post_id LEFT JOIN accounts a ON a.id=p.account_id
            GROUP BY grupo, an.verdict"""))
        by_category = db.rows(c.execute("""
            SELECT COALESCE(a.category,'sin_cuenta') AS grupo, an.verdict, COUNT(*) AS n
            FROM analyses an JOIN posts p ON p.id=an.post_id LEFT JOIN accounts a ON a.id=p.account_id
            GROUP BY grupo, an.verdict"""))
        published = db.rows(c.execute("""
            SELECT COALESCE(a.leaning,'sin_cuenta') AS grupo, an.verdict, COUNT(*) AS n
            FROM analyses an JOIN posts p ON p.id=an.post_id LEFT JOIN accounts a ON a.id=p.account_id
            WHERE an.review_status='publicado' GROUP BY grupo, an.verdict"""))
        followed = db.rows(c.execute(
            "SELECT leaning AS grupo, COUNT(*) AS n FROM accounts WHERE active=1 GROUP BY leaning"))
        usage = dict(c.execute("""SELECT COALESCE(SUM(input_tokens),0) AS input_tokens,
                                         COALESCE(SUM(output_tokens),0) AS output_tokens,
                                         COALESCE(SUM(searches),0) AS searches,
                                         COUNT(*) AS analyses
                                  FROM analyses WHERE is_example=0""").fetchone())
    return {"by_leaning": by_leaning, "by_category": by_category, "published": published,
            "followed": followed, "usage": usage}


# ---------------------------------------------------------------- demo
@app.post("/api/demo")
def demo():
    return seed_demo()


# ---------------------------------------------------------------- automático
async def auto_loop(minutes: int):
    limit = int(os.getenv("AUTO_ANALYZE_LIMIT", "5"))
    while True:
        await asyncio.sleep(minutes * 60)
        try:
            if x_client.can_read():
                r = await asyncio.to_thread(collect)
                log.info("Recolección automática: %s nuevas", r["total"])
            if analyzer.is_configured() and limit > 0:
                r = await asyncio.to_thread(analyze_pending, limit)
                log.info("Análisis automático: %s", r["analizados"])
            # Nunca se publica automáticamente: la aprobación es siempre humana.
        except Exception as e:  # noqa: BLE001
            log.warning("Ciclo automático falló: %s", e)
