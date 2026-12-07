import os
from uuid import UUID, uuid4

from flask import Flask, make_response, render_template, request
from redis import Redis
from redis.exceptions import RedisError

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024
queue = Redis(host=os.getenv("REDIS_HOST", "redis"), socket_connect_timeout=1, socket_timeout=1)
choices = {"mountains", "coast"}
result_url = os.getenv("RESULT_URL", "http://localhost:5001")


def voter_id():
    try:
        return str(UUID(request.cookies.get("voter_id", "")))
    except ValueError:
        return None


def set_voter_cookie(response, voter):
    response.set_cookie(
        "voter_id", voter, max_age=31536000, httponly=True, samesite="Lax",
        secure=os.getenv("COOKIE_SECURE") == "true",
    )
    return response


@app.after_request
def disable_caching(response):
    if request.endpoint != "static":
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
def index():
    response = make_response(render_template("index.html", result_url=result_url))
    if not voter_id():
        set_voter_cookie(response, str(uuid4()))
    return response


@app.get("/healthz")
def health():
    return {"status": "ok"}


@app.get("/readyz")
def ready():
    try:
        queue.ping()
    except RedisError:
        return {"status": "redis unavailable"}, 503
    return {"status": "ready"}


@app.post("/api/vote")
def vote():
    payload = request.get_json(silent=True)
    choice = payload.get("choice") if isinstance(payload, dict) else None
    if not isinstance(choice, str) or choice not in choices:
        return {"error": "Choose mountains or coast."}, 400

    existing_voter = voter_id()
    voter = existing_voter or str(uuid4())
    try:
        queue.xadd("votes", {"voter_id": voter, "choice": choice})
    except RedisError:
        app.logger.warning("Could not confirm vote enqueue", exc_info=True)
        return {"error": "The vote could not be confirmed. Try again shortly."}, 503

    response = make_response({"status": "queued", "choice": choice}, 202)
    if not existing_voter:
        set_voter_cookie(response, voter)
    return response
