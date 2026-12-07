import json
import logging
import os
import signal
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Event, Thread
from time import monotonic
from uuid import UUID, uuid4

import psycopg
from redis import Redis
from redis.exceptions import RedisError, ResponseError

STREAM = "votes"
GROUP = "postgres"
CONSUMER = f"{socket.gethostname()}-{uuid4().hex[:8]}"
UPSERT = """
    INSERT INTO votes (voter_id, choice, stream_ms, stream_seq)
    VALUES (%s, %s, %s, %s)
    ON CONFLICT (voter_id) DO UPDATE SET
        choice = EXCLUDED.choice,
        stream_ms = EXCLUDED.stream_ms,
        stream_seq = EXCLUDED.stream_seq
    WHERE (votes.stream_ms, votes.stream_seq) < (EXCLUDED.stream_ms, EXCLUDED.stream_seq)
"""
stop = Event()
last_loop = monotonic()
last_success = None


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/healthz":
            healthy = monotonic() - last_loop < 45
        elif self.path == "/readyz":
            healthy = last_success is not None and monotonic() - last_success < 10
        else:
            self.send_error(404)
            return
        body = json.dumps({"status": "ok" if healthy else "unavailable"}).encode()
        self.send_response(200 if healthy else 503)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


def connect_db():
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "db"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=3,
        options="-c statement_timeout=3000",
    )


def ensure_group(queue):
    try:
        queue.xgroup_create(STREAM, GROUP, id="0-0", mkstream=True)
    except ResponseError as error:
        if not str(error).startswith("BUSYGROUP"):
            raise


def persist(queue, db, message_id, message):
    try:
        voter = UUID(message["voter_id"])
        choice = message["choice"]
        if choice not in {"mountains", "coast"}:
            raise ValueError("invalid choice")
    except (KeyError, ValueError):
        logging.error("Discarding invalid vote message %s", message_id)
    else:
        stream_ms, stream_seq = map(int, message_id.split("-"))
        with db.transaction():
            db.execute(UPSERT, (voter, choice, stream_ms, stream_seq))
    # A worker can die after the commit. Replaying the same ID leaves the row unchanged.
    with queue.pipeline() as transaction:
        transaction.xack(STREAM, GROUP, message_id)
        transaction.xdel(STREAM, message_id)
        transaction.execute()


def consume(queue, db):
    global last_loop, last_success
    db.execute("SELECT 1 FROM votes LIMIT 0")
    ensure_group(queue)
    cursor = "0-0"
    logging.info("Consuming votes as %s", CONSUMER)
    while not stop.is_set():
        last_loop = monotonic()
        cursor, pending, _ = queue.xautoclaim(
            STREAM, GROUP, CONSUMER, min_idle_time=5000, start_id=cursor, count=10,
        )
        for message_id, message in pending:
            if stop.is_set():
                return
            persist(queue, db, message_id, message)
        reading = queue.xreadgroup(GROUP, CONSUMER, {STREAM: ">"}, count=1, block=1000)
        for _, messages in reading:
            for message_id, message in messages:
                persist(queue, db, message_id, message)
        db.execute("SELECT 1")
        last_success = monotonic()


def main():
    global last_loop, last_success
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.set())

    queue = Redis(
        host=os.getenv("REDIS_HOST", "redis"), decode_responses=True,
        socket_connect_timeout=2, socket_timeout=3,
    )
    with ThreadingHTTPServer(("0.0.0.0", 8080), HealthHandler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            while not stop.is_set():
                last_loop = monotonic()
                try:
                    with connect_db() as db:
                        db.autocommit = True
                        consume(queue, db)
                except (psycopg.Error, RedisError) as error:
                    last_success = None
                    logging.warning("Vote processing unavailable, retrying: %s", error)
                    stop.wait(2)
        finally:
            server.shutdown()
            queue.close()


if __name__ == "__main__":
    main()
