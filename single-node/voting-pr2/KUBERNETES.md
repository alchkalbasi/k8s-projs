# Project 2 · Deploy Weekend Poll on kind

Run these steps from `single-node/voting-pr2`. You will write the manifests and apply them to a dedicated kind cluster. Keep your YAML in a local `k8s/` directory and record the results of each drill before changing the next setting.

## 1. Capture the Compose baseline

Run the [Compose smoke check](README.md#verify-the-vote-flow-and-persistence). Save one example of a queued ballot, its resulting tally, and the tally after a database container replacement. Stop the local stack with `docker compose down` to free ports 5000 and 5001 for port-forwarding.

For the roadmap's upstream comparison, you can separately try the [Docker voting example](https://github.com/dockersamples/example-voting-app) in a disposable cluster. Use its own manifests and NodePorts 31000 and 31001 for that baseline. This guide uses the custom images built here and the Services below.

## 2. Create a dedicated cluster and load the images

```sh
kind create cluster --name voting-pr2
kubectl --context kind-voting-pr2 get nodes
kubectl --context kind-voting-pr2 get storageclass standard -o yaml

APP_VERSION=0.1.0 docker compose build vote result worker
docker pull postgres:17-alpine
docker pull redis:7-alpine
kind load docker-image --name voting-pr2 voting-vote:0.1.0 voting-result:0.1.0 voting-worker:0.1.0 postgres:17-alpine redis:7-alpine
```

Set `imagePullPolicy: IfNotPresent` on your containers. If direct loading fails with the containerd image store, save the images with `docker image save -o voting-images.tar` followed by the same five image names, and run `kind load image-archive --name voting-pr2 voting-images.tar`. Use a new application image tag when rebuilding a rollout. [kind Quick Start](https://kind.sigs.k8s.io/docs/user/quick-start/) · [kind Known Issues](https://kind.sigs.k8s.io/docs/user/known-issues/)

Check that the stock kind `standard` class uses `rancher.io/local-path`, `WaitForFirstConsumer`, and the `Delete` reclaim policy. Provisioning can wait until a Pod needs the claim. The volume is tied to a node and stored inside its container. It survives Pod replacement and is lost when that node container or the cluster is deleted. [kind storage defaults](https://raw.githubusercontent.com/kubernetes-sigs/kind/main/pkg/build/nodeimage/const_storage.go)

## 3. Create the Namespace, Secret, and ConfigMap

```sh
kubectl --context kind-voting-pr2 create namespace voting-pr2
kubectl --context kind-voting-pr2 -n voting-pr2 create configmap voting-schema \
  --from-file=001-votes.sql=postgres/001-votes.sql
```

Create a Secret named `voting-db` with keys `POSTGRES_DB`, `POSTGRES_USER`, and `POSTGRES_PASSWORD`. Generate the password locally. With Bash or Zsh and OpenSSL:

```sh
umask 077
secret_file=$(mktemp)
{
  printf 'POSTGRES_DB=voting\nPOSTGRES_USER=voting\nPOSTGRES_PASSWORD='
  openssl rand -hex 24
} > "$secret_file"
kubectl --context kind-voting-pr2 -n voting-pr2 create secret generic voting-db --from-env-file="$secret_file"
rm -f -- "$secret_file"
```

Map each of the three keys explicitly with `env[].valueFrom.secretKeyRef` in the database, worker, result, and database-wait init containers. This lets you see exactly which reference fails in the Secret drill. Record the Secret's name and keys in your manifests and keep its values out of the repo.

## 4. Write Services and persistent workloads

Use `metadata.namespace: voting-pr2` and give each workload a label such as `app: db`. Match the Services' selectors and controller selectors to the corresponding Pod labels.

| File to write | Objects and settings |
| --- | --- |
| `k8s/db.yaml` | Headless Service `db` with `clusterIP: None` and port 5432. StatefulSet `db`, `serviceName: db`, one replica, image `postgres:17-alpine`. Add a `pgdata` claim template with `ReadWriteOnce`, `storageClassName: standard`, and `1Gi` requested. Mount `pgdata` at `/var/lib/postgresql/data`. Mount the `voting-schema` ConfigMap at `/docker-entrypoint-initdb.d` read-only. |
| `k8s/redis.yaml` | Headless Service `redis` with `clusterIP: None` and port 6379. StatefulSet `redis`, `serviceName: redis`, one replica, image `redis:7-alpine`. Set `args` to the Compose Redis command array starting with `redis-server`. Add a `redisdata` claim template with `ReadWriteOnce`, `storageClassName: standard`, and `1Gi` requested. Mount it at `/data`. |

For PostgreSQL, the SQL runs only when the image initializes a fresh data directory. Changing the ConfigMap or Secret after that requires a deliberate schema change or database credential change. Leave claim retention at the StatefulSet defaults for this lab. [StatefulSets](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/)

## 5. Write application Deployments and Services

| File to write | Objects and settings |
| --- | --- |
| `k8s/vote.yaml` | Deployment `vote`, image `voting-vote:0.1.0`, one replica, container port 8080. Set `REDIS_HOST=redis` and `RESULT_URL=http://localhost:5001`. Add ClusterIP Service `vote`, port 8080 to container port 8080. |
| `k8s/result.yaml` | Deployment `result`, image `voting-result:0.1.0`, one replica, container port 8080. Set `POSTGRES_HOST=db`, map the Secret keys, and add the init container below. Add ClusterIP Service `result`, port 8080 to container port 8080. |
| `k8s/worker.yaml` | Deployment `worker`, image `voting-worker:0.1.0`, one replica, container port 8080 for probes. Set `REDIS_HOST=redis` and `POSTGRES_HOST=db`, map the Secret keys, and add the init container below. |

The workloads share a namespace, so the short Service DNS names `db` and `redis` resolve from their Pods. The result URL is consumed by the browser and points to the host port-forward.

For `result` and `worker`, use an init container named `wait-for-db` from `postgres:17-alpine` with the same Secret references and `POSTGRES_HOST=db`. Use `command: ["sh", "-ec"]` and supply this shell script as the single string in `args`:

```sh
until PGPASSWORD="$POSTGRES_PASSWORD" PGCONNECT_TIMEOUT=3 \
  psql -w -h "$POSTGRES_HOST" -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
  -tAc 'SELECT 1 FROM votes LIMIT 0'; do
  sleep 2
done
```

The query verifies authentication and the schema before the main process starts. Standard init containers run to completion. The init command itself is the startup gate. [Init containers](https://kubernetes.io/docs/concepts/workloads/pods/init-containers/)

## 6. Set resources and probes

These are lab starting values. Apply requests and limits to every app, data, and init container.

| Container | CPU and memory requests | CPU and memory limits |
| --- | --- | --- |
| vote | 50m / 64Mi | 250m / 192Mi |
| result | 50m / 64Mi | 250m / 192Mi |
| worker | 50m / 48Mi | 250m / 128Mi |
| redis | 50m / 32Mi | 250m / 128Mi |
| db | 100m / 128Mi | 500m / 512Mi |
| wait-for-db | 25m / 32Mi | 100m / 64Mi |

| Container | Startup | Liveness | Readiness |
| --- | --- | --- | --- |
| vote, result, worker | HTTP `/healthz` port 8080 | HTTP `/healthz` port 8080 | HTTP `/readyz` port 8080 |
| redis | Exec `redis-cli ping` | Exec `redis-cli ping` | Exec `redis-cli ping` |
| db | TCP `pg_isready` command below | TCP `pg_isready` command below | Authenticated schema query below |

For the PostgreSQL exec startup and liveness probes, run `pg_isready -h 127.0.0.1 -p 5432`. For readiness, use `sh -ec` and run `PGPASSWORD="$POSTGRES_PASSWORD" psql -w -h 127.0.0.1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc 'SELECT 1 FROM votes LIMIT 0'`. Probing via TCP avoids treating the image's temporary initialization server as ready.

Start with a startup period of 2 seconds and 30 allowed failures, a liveness period of 10 seconds, and a readiness period of 5 seconds. Use a 4-second timeout and three allowed failures for liveness and readiness. Inspect a Pod's `status.qosClass` after applying the manifests. The suggested unequal requests and limits put these Pods in Burstable QoS. [Kubernetes probe configuration](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)

## 7. Apply and verify the whole system

The commands below assume the five files from steps 4 and 5 are in `k8s/`. Start the app while PostgreSQL is still coming up if you want to observe the init containers waiting.

```sh
kubectl --context kind-voting-pr2 -n voting-pr2 apply --dry-run=server -f k8s/
kubectl --context kind-voting-pr2 -n voting-pr2 apply -f k8s/
kubectl --context kind-voting-pr2 -n voting-pr2 rollout status statefulset/db --timeout=120s
kubectl --context kind-voting-pr2 -n voting-pr2 rollout status statefulset/redis --timeout=120s
for workload in vote result worker; do
  kubectl --context kind-voting-pr2 -n voting-pr2 rollout status "deployment/$workload" --timeout=120s
done
kubectl --context kind-voting-pr2 -n voting-pr2 get pods,svc,pvc,endpointslices -o wide
```

Check init container logs with `kubectl --context kind-voting-pr2 -n voting-pr2 logs deployment/worker -c wait-for-db`. Check the expected claims `pgdata-db-0` and `redisdata-redis-0` are Bound.

In two other terminals:

```sh
kubectl --context kind-voting-pr2 -n voting-pr2 port-forward svc/vote 5000:8080
```

```sh
kubectl --context kind-voting-pr2 -n voting-pr2 port-forward svc/result 5001:8080
```

Open [the voting page](http://localhost:5000), follow its results link, then run `python3 scripts/smoke.py`. Check the Services' EndpointSlices if a port-forward fails to find a ready Pod. A port-forward may need restarting after its selected Pod gets replaced.

## 8. Prove persistence and diagnose failures

Run the drills one at a time in this lab namespace. Restore healthy rollout status before starting the next drill.

### Replace the PostgreSQL Pod

With the poll idle, use the result port-forward to capture the tally. Record the Pod and claim UIDs before and after the delete.

```sh
curl -fsS http://127.0.0.1:5001/api/results
kubectl --context kind-voting-pr2 -n voting-pr2 get pod db-0 -o jsonpath='{.metadata.uid}{"\n"}'
kubectl --context kind-voting-pr2 -n voting-pr2 get pvc pgdata-db-0 -o jsonpath='{.metadata.uid}{"\n"}'
kubectl --context kind-voting-pr2 -n voting-pr2 delete pod db-0
kubectl --context kind-voting-pr2 -n voting-pr2 rollout status statefulset/db --timeout=120s
kubectl --context kind-voting-pr2 -n voting-pr2 get pod db-0 -o jsonpath='{.metadata.uid}{"\n"}'
kubectl --context kind-voting-pr2 -n voting-pr2 get pvc pgdata-db-0 -o jsonpath='{.metadata.uid}{"\n"}'
curl -fsS --retry 10 --retry-delay 1 http://127.0.0.1:5001/api/results
```

Success means a new Pod UID, the same claim UID, and identical tallies. Readiness may briefly fail while the database reconnects.

### Use the wrong Secret key

In `k8s/worker.yaml`, temporarily change the init container's `secretKeyRef.key` for `POSTGRES_PASSWORD` to `MISSING_PASSWORD`. Reapply the file. List Pods to find the newest worker, then use `kubectl --context kind-voting-pr2 -n voting-pr2 describe pod <new-worker-pod>`. The Pod should show an init configuration error and an event naming the missing key. Restore the key, reapply the file, and wait for the worker Deployment to roll out.

### Trigger a memory limit failure

In `k8s/result.yaml`, temporarily lower both the result container's memory request and limit to `8Mi`. Reapply the file. Inspect the new Pod with `kubectl --context kind-voting-pr2 -n voting-pr2 describe pod <new-result-pod>`. Look for a termination reason of `OOMKilled` in the current or last container state. Check `kubectl --context kind-voting-pr2 -n voting-pr2 logs <new-result-pod> --previous` after a restart. If the Pod is Pending, inspect scheduling events first. If the container stays up with that limit, record its behavior and lower the limit further. Restore the original values and reapply the file. Restart the result port-forward if needed.

### Queue a vote while the worker is down

Scale the worker to zero with `kubectl --context kind-voting-pr2 -n voting-pr2 scale deployment/worker --replicas=0` and wait for its Pod to terminate. Cast a ballot using a fresh browser session. Confirm the vote is queued and the tally holds. Inspect the queue with `kubectl --context kind-voting-pr2 -n voting-pr2 exec redis-0 -- redis-cli XLEN votes`. Scale the worker back to one, wait for the rollout, and check that the tally increases by one and the stream drains.

## 9. Record the evidence and clean up

In your experiment log, record the starting configuration, the change you applied, the observed resource state and events, and the evidence of recovery. For a before-and-after table, compare the namespace, database storage, credential references, probes, resource sizing, and database startup ordering against your chosen baseline.

When you have saved the results, stop both forwards. `kind delete cluster --name voting-pr2` removes the cluster and its node-local data. Keep the cluster if you want to follow this lab with more exercises using the same votes.
