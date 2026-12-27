# PR3 · Learn Kubernetes ReplicaSets

A **ReplicaSet (RS)** tries to keep a chosen number of Pods running.
What happens when one Pod disappears? What if it stays alive but stops serving traffic?

Start with NGINX. Each step links to the commands in the guide.
Then try the same ideas on [2048](#part-2--run-2048).

## Part 1 · Practice with NGINX

### 1. [Set up the lab](ReplicaSets-on-kind.md#2-prepare-a-safe-lab)

- [x] Open Bash and create a temporary lab directory.
- [x] Choose a kind cluster and verify its node is Ready.
- [x] Create a fresh namespace such as `rs-lab`.
- [ ] Copy the `rslab` helper from the guide.

Keep this terminal open. `rslab` runs kubectl in your lab namespace.

### 2. [Create three Pods](ReplicaSets-on-kind.md#3-build-your-first-replicaset)

- [x] Write `web-rs.yaml` using the guide.
- [x] Find the selector and the matching Pod label.
- [x] Run the server dry run, then apply the file.
- [x] Check the counts with `rslab get rs web`.

| Column | What it tells you |
| --- | --- |
| DESIRED | How many Pods you requested |
| CURRENT | How many active Pods the RS controls |
| READY | How many are ready to serve |

**Check** — Wait for all three counts to reach 3.

### 3. [Delete one Pod](ReplicaSets-on-kind.md#4-delete-a-pod-and-prove-it-was-replaced)

- [x] Copy the `first_web` and `show_web` helpers.
- [x] Run `show_web` and save the Pod IDs (UIDs).
- [x] Check that `rs/web` owns the Pod you plan to delete.
- [x] Delete that Pod and wait for three Ready Pods.
- [x] Run `show_web` again. Which UID changed?

**Check** — Two UIDs stay the same. One new UID proves a Pod was created.

### 4. [Scale up and down](ReplicaSets-on-kind.md#5-scale-up-down-and-back-to-the-file)

- [x] Scale from 3 to 5 Pods.
- [x] Scale down to 2 Pods.
- [x] Compare the live count with `web-rs.yaml`.
- [x] Reapply the file to restore 3 Pods.
- [x] Scale to 0 and check that the RS still exists.
- [x] Reapply the file before continuing.

### 5. [Make one Pod fail its readiness check](ReplicaSets-on-kind.md#6-keep-three-pods-and-take-one-out-of-traffic)

**Predict** — Will the RS create another Pod this time?

- [ ] Apply `web-svc.yaml` and copy the `backends` helper.
- [ ] Verify all three backends are ready.
- [ ] Move the NGINX index file in one Pod as shown in the guide.
- [ ] Run `rslab get rs web` and `backends`.
- [ ] Restore the file and compare UIDs and restart counts.

**Check** — During the failure, expect **3 desired, 3 current, 2 ready**.
The unready Pod still counts toward the target.

### 6. [Change a Pod label](ReplicaSets-on-kind.md#7-explore-labels-ownership-and-adoption)

- [ ] Change one Pod's label to `app=detached`.
- [ ] List all Pods with `rslab get pods --show-labels`.
- [ ] Check whether the detached Pod still has an owner.
- [ ] Delete the detached Pod once the replacement is ready.

**Check** — Can you explain why you briefly had four Pods but the RS controlled three?

### 7. [Change the Pod template](ReplicaSets-on-kind.md#8-change-the-template-and-predict-the-result)

- [ ] Change the template label from `v1` to `v2`.
- [ ] Run `show_web`. Did any existing Pod change?
- [ ] Delete one Pod and check the replacement's version.
- [ ] Remove the web Service and RS using the guide.

**Check** — Only the new Pod gets `v2`. The other two keep `v1`.

### 8. [Compare with a Deployment](ReplicaSets-on-kind.md#9-watch-a-deployment-manage-replicasets)

- [ ] Create the `shop` Deployment.
- [ ] Follow the ownership chain from Pod to RS to Deployment.
- [ ] Set `RELEASE=v2` and watch the new RS scale up.
- [ ] Undo the rollout. Which RS becomes active again?

## Part 2 · Run 2048

### 1. Build the image

- [ ] Check for `2048/index.html` in the [project directory](README.md).
- [ ] Run this block in the same Bash terminal to load the image into kind.

```bash
(
  set -e
  cd ~/Workspace/k8s-projs/single-node/learning-rs-2048
  docker compose build game
  kind load docker-image learning-rs-2048:local --name "$CLUSTER"
)
```

### 2. Write your own manifests

- [ ] Create `game-rs.yaml` in your lab directory.
- [ ] Create `game-svc.yaml` alongside it.

| Setting | ReplicaSet | Service |
| --- | --- | --- |
| Name | `game` | `game` |
| Selector | `app=game` | `app=game` |
| Ports | Container listens on 8080 | 8081 → 8080 |
| Configuration | 2 replicas | ClusterIP |

Use these settings in the **Pod template**.

- Labels — `app=game` and `release=blue`
- Image — `learning-rs-2048:local`
- Pull policy — `IfNotPresent`
- Readiness probe — HTTP GET `/` on port 8080

### 3. Play the game

- [ ] Validate both files, then apply them.

```bash
rslab apply --dry-run=server -f game-rs.yaml -f game-svc.yaml
rslab apply -f game-rs.yaml -f game-svc.yaml
rslab get rs game
```

- [ ] Wait for two Ready Pods, then start the tunnel.

```bash
rslab port-forward svc/game 8081:8081
```

- [ ] Open [2048](http://127.0.0.1:8081/) and play a move.
- [ ] Press Ctrl+C to stop the tunnel.

### 4. Predict the colors

- [ ] Change only the Pod template label to `release=green`.
- [ ] Reapply `game-rs.yaml`.
- [ ] Predict how many blue and green Pods you will have after scaling to 3.

```bash
rslab scale rs/game --replicas=3
rslab get pods -l app=game -L release
rslab get endpointslices -l kubernetes.io/service-name=game
```

**Check** — Once all Pods are ready, why does the Service include both colors?

## Part 3 · Review and clean up

- [ ] Try the [seven practice questions](ReplicaSets-on-kind.md#11-test-yourself-before-reading-the-answers).
- [ ] Use the [troubleshooting table](ReplicaSets-on-kind.md#10-debug-by-comparing-counts) for any unexpected results.
- [ ] Stop any watches and port forwards.
- [ ] Verify the context, namespace and resources.

```bash
printf 'Context %s | Namespace %s\n' "$CTX" "$NS"
rslab get all
```

- [ ] Delete the namespace **only if it contains just your disposable lab resources**.

```bash
kubectl --context "$CTX" delete namespace "$NS"
```
