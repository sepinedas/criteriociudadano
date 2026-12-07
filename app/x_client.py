"""Cliente de X (Twitter) usando la API v2 a través de tweepy.

Lectura: X_BEARER_TOKEN
Publicación: X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_SECRET (contexto de usuario)
"""
import os

import tweepy


class XError(Exception):
    pass


def _env(name: str) -> str | None:
    v = os.getenv(name, "").strip()
    return v or None


def can_read() -> bool:
    return bool(_env("X_BEARER_TOKEN"))


def can_write() -> bool:
    return all(_env(k) for k in ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET"))


def _client() -> tweepy.Client:
    return tweepy.Client(
        bearer_token=_env("X_BEARER_TOKEN"),
        consumer_key=_env("X_API_KEY"),
        consumer_secret=_env("X_API_SECRET"),
        access_token=_env("X_ACCESS_TOKEN"),
        access_token_secret=_env("X_ACCESS_SECRET"),
        wait_on_rate_limit=False,
    )


def _wrap(e: Exception) -> XError:
    if isinstance(e, tweepy.TooManyRequests):
        return XError("X rechazó la solicitud por límite de uso (rate limit). Intenta más tarde.")
    if isinstance(e, tweepy.Unauthorized):
        return XError("Credenciales de X inválidas o vencidas.")
    if isinstance(e, tweepy.Forbidden):
        return XError("Tu plan de la API de X no permite esta operación (403). Revisa tu nivel de acceso.")
    return XError(f"Error de X: {e}")


def resolve_user(handle: str) -> dict:
    if not can_read():
        raise XError("Falta X_BEARER_TOKEN en .env")
    try:
        r = _client().get_user(username=handle.lstrip("@"), user_auth=False)
    except tweepy.TweepyException as e:
        raise _wrap(e)
    if not r.data:
        raise XError(f"No se encontró la cuenta @{handle}")
    return {"id": str(r.data.id), "name": r.data.name, "username": r.data.username}


def fetch_recent(user_id: str, since_id: str | None = None, max_results: int = 10) -> list[dict]:
    if not can_read():
        raise XError("Falta X_BEARER_TOKEN en .env")
    kwargs = dict(
        id=user_id,
        max_results=max(5, min(100, max_results)),
        exclude=["retweets", "replies"],
        tweet_fields=["created_at", "lang"],
        user_auth=False,
    )
    if since_id:
        kwargs["since_id"] = since_id
    try:
        r = _client().get_users_tweets(**kwargs)
    except tweepy.TweepyException as e:
        raise _wrap(e)
    out = []
    for t in r.data or []:
        out.append({
            "id": str(t.id),
            "text": t.text,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        })
    return out


def publish(text: str, quote_id: str | None = None) -> str:
    if not can_write():
        raise XError("Faltan credenciales de publicación de X en .env")
    try:
        r = _client().create_tweet(text=text, quote_tweet_id=quote_id, user_auth=True)
    except tweepy.TweepyException as e:
        raise _wrap(e)
    return str(r.data["id"])
