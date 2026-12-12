# Project 2 · Kubernetes checklist

Follow [KUBERNETES.md](KUBERNETES.md) from `single-node/voting-pr2`. Use context `kind-voting` and namespace `voting-pr2`. Completed items below reflect the cluster and namespace creation reported in this session.

## 1. Capture the Compose baseline

- [x] Run the Compose smoke check in the README.
- [x] Save evidence of a queued ballot, its resulting tally, and persistence after database container replacement.
- [x] Stop Compose with `docker compose down` to free ports 5000 and 5001.
- [x] Optionally run the upstream Docker voting example in a disposable cluster for comparison, using NodePorts 31000 and 31001.

## 2. Prepare the cluster and images

- [x] Create the kind cluster `voting` with context `kind-voting`.
- [x] Verify the cluster nodes.
- [x] Check that StorageClass `standard` uses `rancher.io/local-path`, `WaitForFirstConsumer`, and reclaim policy `Delete`.
- [x] Build `voting-vote:0.1.0`, `voting-result:0.1.0`, and `voting-worker:0.1.0` with Compose.
- [x] Pull `postgres:17-alpine` and `redis:7-alpine`.
- [x] Load all five images into cluster `voting`. Use the image archive fallback in the walkthrough if needed.
- [x] Set container image pull policies to `IfNotPresent`. Use a new application image tag for subsequent rollout builds.

## 3. Create configuration

- [x] Create namespace `voting-pr2` in context `kind-voting`.
- [x] Create ConfigMap `voting-schema` from `postgres/001-votes.sql`.
- [x] Generate a database password locally and create Secret `voting-db` with keys `POSTGRES_DB`, `POSTGRES_USER`, and `POSTGRES_PASSWORD`.
- [x] Remove the temporary Secret file and keep credential values out of the repository.
- [x] Reference each Secret key explicitly through `env[].valueFrom.secretKeyRef` in the database, result, worker, and database-wait init containers.

## 4. Write persistent workloads and Services

- [x] Create a local `k8s/` directory.
- [x] Define namespace `voting-pr2` and [matching Pod labels, controller selectors, and Service selectors](k8s/README.md) for the manifests below.
- [x] Write `k8s/db.yaml` with headless Service `db` on port 5432 and a one-replica PostgreSQL StatefulSet.
- [x] Add the `pgdata` claim template with `ReadWriteOnce`, StorageClass `standard`, and `1Gi`. Mount it at `/var/lib/postgresql/data`.
- [x] Mount `voting-schema` read-only at `/docker-entrypoint-initdb.d` and retain the default StatefulSet claim retention behavior.
- [x] Write `k8s/redis.yaml` with headless Service `redis` on port 6379 and a one-replica Redis StatefulSet using the Compose Redis command array.
- [x] Add the `redisdata` claim template with `ReadWriteOnce`, StorageClass `standard`, and `1Gi`. Mount it at `/data`.

## 5. Write application Deployments and Services

- [x] Write `k8s/vote.yaml` with a one-replica Deployment, image `voting-vote:0.1.0`, port 8080, `REDIS_HOST=redis`, and `RESULT_URL=http://localhost:5001`.
- [x] Add ClusterIP Service `vote` with port 8080 targeting port 8080.
- [x] Write `k8s/result.yaml` with a one-replica Deployment, image `voting-result:0.1.0`, port 8080, `POSTGRES_HOST=db`, and database Secret references.
- [x] Add ClusterIP Service `result` with port 8080 targeting port 8080.
- [ ] Write `k8s/worker.yaml` with a one-replica Deployment, image `voting-worker:0.1.0`, probe port 8080, `REDIS_HOST=redis`, `POSTGRES_HOST=db`, and database Secret references.
- [ ] Add `wait-for-db` init containers to result and worker using `postgres:17-alpine`, the database Secret references, and the authenticated schema query loop from the walkthrough.

## 6. Set resources and probes

- [ ] Apply the walkthrough's CPU and memory requests and limits to every application, data, and init container.
- [ ] Add HTTP startup and liveness probes for `/healthz` and readiness probes for `/readyz` on port 8080 to vote, result, and worker.
- [ ] Add Redis startup, liveness, and readiness exec probes using `redis-cli ping`.
- [ ] Add PostgreSQL startup and liveness exec probes using `pg_isready -h 127.0.0.1 -p 5432`.
- [ ] Add a PostgreSQL readiness exec probe using the authenticated schema query in the walkthrough.
- [ ] Configure startup probes with a 2-second period and 30 allowed failures. Configure liveness with a 10-second period and readiness with a 5-second period, both with a 4-second timeout and three allowed failures.
- [ ] Inspect Pod `status.qosClass` after deployment and confirm Burstable QoS.

## 7. Deploy and verify

- [ ] Validate `k8s/` using `kubectl --context kind-voting -n voting-pr2 apply --dry-run=server -f k8s/`.
- [ ] Apply all five manifest files.
- [ ] Wait for StatefulSets `db` and `redis` and Deployments `vote`, `result`, and `worker` to finish rolling out.
- [ ] Inspect Pods, Services, PVCs, and EndpointSlices.
- [ ] Verify claims `pgdata-db-0` and `redisdata-redis-0` are Bound.
- [ ] Inspect `wait-for-db` init container logs and observe startup waiting if possible.
- [ ] Forward Service `vote` from local port 5000 to port 8080 and Service `result` from local port 5001 to port 8080 in separate terminals.
- [ ] Open the voting page, cast a vote, and follow the results link.
- [ ] Run `python3 scripts/smoke.py` while the poll is idle.

## 8. Prove persistence and diagnose failures

Restore healthy rollout status after each drill before starting the next one.

- [ ] Capture the idle tally and the UIDs of Pod `db-0` and PVC `pgdata-db-0`.
- [ ] Delete Pod `db-0`, wait for recovery, and verify a new Pod UID, the same PVC UID, and identical tallies.
- [ ] Temporarily set the worker init container's password Secret key reference to `MISSING_PASSWORD`. Reapply and capture the init configuration error and event naming the missing key.
- [ ] Restore the Secret key reference, reapply, and verify worker recovery.
- [ ] Temporarily set the result container's memory request and limit to `8Mi`. Reapply and inspect termination state, events, and previous logs for `OOMKilled`. If needed, inspect Pending events or lower the limit further as described in the walkthrough.
- [ ] Restore the original memory settings, reapply, verify recovery, and restart the result port-forward if needed.
- [ ] Scale worker to zero and wait for its Pod to terminate.
- [ ] Cast a vote from a fresh browser session, confirm the tally holds, and inspect Redis stream length with `redis-cli XLEN votes`.
- [ ] Scale worker back to one, wait for rollout, and verify the tally increases by one and the stream drains.

## 9. Record evidence and finish

- [ ] Record each drill's starting configuration, change, observed resource state and events, and recovery evidence.
- [ ] Compare namespace, database storage, credential references, probes, resource sizing, and database startup ordering against the chosen baseline.
- [ ] Save the experiment results and stop both port-forwards.
- [ ] Choose whether to keep the cluster for further exercises or delete it with `kind delete cluster --name voting`, which removes its node-local data.

