# Project 2 · Persistent voting app

Weekend Poll is an original five-service implementation of the roadmap's voting lab. It uses a Python worker and keeps the separate Python voting service, Node.js results service, Redis queue, and PostgreSQL database.

```mermaid
flowchart LR
    Browser -->|Cast vote| Vote
    Vote -->|Enqueue ballot| Redis
    Redis -->|Deliver and replay| Worker
    Worker -->|Upsert latest ballot| PostgreSQL
    Results -->|Query totals| PostgreSQL
    Browser -->|Poll totals| Results
```

| Compose service | Source and role |
| --- | --- |
| `vote` | [Flask API](backend/vote/app.py) and [voting page](frontend/vote/index.html). Returns HTTP 202 after Redis accepts the ballot. |
| `redis` | Redis Stream named `votes`. Append-only persistence uses the `redisdata` volume. |
| `worker` | [Python consumer](backend/worker/worker.py). Commits to PostgreSQL before acknowledging the Redis message. |
| `db` | PostgreSQL 17 with the `pgdata` volume. The [schema](postgres/001-votes.sql) initializes a fresh data directory. |
| `result` | [Node.js API](backend/result/server.js) and [results page](frontend/result/index.html). Refreshes totals every two seconds. |

A browser cookie holds a voter ID. Submitting again replaces the previous choice for that ID. The worker reclaims pending messages after an interruption. PostgreSQL uses the Redis Stream ID to keep the newest ballot per voter, so duplicate deliveries and out-of-order retries leave the tally consistent. A queued ballot may take a moment to appear. The voter cookie is suitable for the lab and can be cleared or changed by the client.

## Run locally with Compose

From the repository root, with Docker and the Compose plugin available:

```sh
cd single-node/voting-pr2
cp -n .env.example .env
docker compose up --build --wait
docker compose ps
```

- Vote at [localhost:5000](http://localhost:5000) and see the tally at [localhost:5001](http://localhost:5001).
- `POST /api/vote` accepts JSON such as `{"choice":"mountains"}`. Choices are `mountains` and `coast`.
- `GET /api/results` returns the count for each choice and their total.
- `GET /healthz` checks the application process. `GET /readyz` checks each application's dependencies or, for the worker, recent consumer progress. Redis and PostgreSQL are reachable from the Compose network.

The default password is for local use. Set the database values before the first start. The PostgreSQL image uses them when it initializes the volume. Changing the database credentials in `.env` later requires a matching change inside PostgreSQL. If you change `VOTE_PORT` or `RESULT_PORT`, pass the corresponding URLs to the smoke script with `--vote-url` and `--result-url`.

### Verify the vote flow and persistence

Run the smoke check with the poll idle so it can compare exact counts. Python 3.9 or newer is sufficient. Each run adds two voters.

```sh
python3 scripts/smoke.py
curl -fsS http://127.0.0.1:5001/api/results
docker compose up -d --force-recreate --no-deps --wait db
curl -fsS --retry 10 --retry-delay 1 http://127.0.0.1:5001/api/results
```

The two tallies should match. To observe queue recovery, stop `worker`, cast a vote in the browser, then run `docker compose start worker` and watch the results update. Use `docker compose logs -f worker db` to investigate processing or database errors. Run `docker compose down` when done. Add `--volumes` only when you intend to erase both stores.

## Deploy it yourself on Kubernetes

Follow the [step-by-step kind walkthrough](KUBERNETES.md) to write the manifests, validate the services, prove that ballots survive PostgreSQL Pod replacement, and diagnose the failure drills.
