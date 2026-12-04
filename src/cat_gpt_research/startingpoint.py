"""Reference sketch: auth + streaming proxy for the cat-GPT gateway.

SKETCH, not a complete or tested application. Notes, sources and what is missing on purpose:
gpt-oss-deployment/flask-gateway-and-security.md section 8.
Run under gunicorn -k gthread (or gevent) behind nginx, never `flask run`.
"""

import hashlib, hmac, json, os, secrets
import httpx
from flask import Flask, Response, abort, request

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 512 * 1024  # Flask answers 413 above this
PEPPER = bytes.fromhex(
    os.environ["GATEWAY_PEPPER_HEX"]
)  # 32 random bytes, never stored in the DB
SALT_KEY = bytes.fromhex(
    os.environ["CACHE_SALT_KEY_HEX"]
)  # separate secret for per-user cache_salt
MODEL, MAX_OUT = os.environ["SERVED_MODEL_NAME"], 4096
ALLOWED = {
    "messages",
    "temperature",
    "top_p",
    "stop",
    "stream",
    "tools",
    "tool_choice",
    "reasoning_effort",
    "seed",
    "max_tokens",
    "max_completion_tokens",
}
VLLM = httpx.Client(
    base_url=os.environ["VLLM_URL"],  # e.g. http://127.0.0.1:18000 (SSH tunnel)
    headers={"Authorization": "Bearer " + os.environ["VLLM_API_KEY"]},
    timeout=httpx.Timeout(10.0, read=600.0),
)


def issue_key():
    """Return (full key, shown once; key_id; digest to store)."""
    key_id = secrets.token_hex(6)
    key = f"cat_{key_id}_{secrets.token_urlsafe(32)}"
    return key, key_id, hmac.digest(PEPPER, key.encode(), "sha256")


def authenticate():
    scheme, _, key = request.headers.get("Authorization", "").partition(" ")
    parts = key.split("_", 2)  # the secret part may contain "_"
    if scheme.lower() != "bearer" or len(parts) != 3 or parts[0] != "cat":
        abort(401)
    row = lookup_key(parts[1])  # {"digest", "revoked", "user_id"} or None
    if row is None or row["revoked"]:
        abort(401)
    if not hmac.compare_digest(
        hmac.digest(PEPPER, key.encode(), "sha256"), row["digest"]
    ):
        abort(401)
    return parts[1], row


@app.post("/v1/chat/completions")
def chat_completions():
    key_id, row = authenticate()
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or not isinstance(body.get("messages"), list):
        abort(400)
    body = {
        k: v for k, v in body.items() if k in ALLOWED
    }  # drops n, chat_template*, cache_salt, ...
    mct, mt = body.pop("max_completion_tokens", None), body.pop("max_tokens", None)
    asked = mct or mt or MAX_OUT
    if not isinstance(asked, int) or asked < 1:
        abort(400)
    stream = body.get("stream") is True
    body.update(
        model=MODEL,
        max_completion_tokens=min(asked, MAX_OUT),
        cache_salt=hmac.new(
            SALT_KEY, row["user_id"].encode(), hashlib.sha256
        ).hexdigest(),
    )
    if stream:
        body["stream_options"] = {"include_usage": True}
    reserve_quota(
        key_id, body["max_completion_tokens"]
    )  # abort(429) when over rate or token quota
    try:
        upstream = VLLM.send(
            VLLM.build_request("POST", "/v1/chat/completions", json=body), stream=True
        )
    except httpx.TransportError:
        abort(502)
    if upstream.status_code != 200 or not stream:
        data = upstream.read()
        upstream.close()
        settle_quota(
            key_id,
            json.loads(data).get("usage") if upstream.status_code == 200 else None,
        )
        return Response(data, status=upstream.status_code, mimetype="application/json")

    def relay():
        buf, usage = b"", None
        try:
            for chunk in upstream.iter_bytes():
                yield chunk  # pass SSE bytes through unchanged
                buf += chunk
                *events, buf = buf.split(b"\n\n")
                for ev in events:
                    if ev.startswith(b"data: {"):
                        usage = json.loads(ev[6:]).get("usage") or usage
        finally:  # runs on normal end AND client disconnect (PEP 3333 close())
            upstream.close()  # vLLM sees the disconnect and cancels the request
            settle_quota(key_id, usage)  # usage None -> charge the reservation

    return Response(
        relay(),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# Placeholders for the DB/Redis code.
def lookup_key(key_id):
    """Return {"digest", "revoked", "user_id"} for key_id, or None."""
    raise NotImplementedError


def reserve_quota(key_id, tokens):
    """Reserve tokens; abort(429) when over rate or token quota."""
    raise NotImplementedError


def settle_quota(key_id, usage):
    """Settle the reservation from vLLM's usage (None -> charge the reservation)."""
    raise NotImplementedError
