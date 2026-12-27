# Kubernetes ReplicaSets on a single-node kind cluster

**Hands-on lesson · Bash · 45–60 minutes**

Imagine you run a booking API. You ask Kubernetes for three copies. One disappears, and a new one starts. Later, one stops answering HTTP requests, and Kubernetes leaves it there. Why the different response?

A **ReplicaSet** (RS) maintains a desired number of active Pods. **A Pod can count toward that target even when it cannot serve traffic.** You'll prove both parts of that statement on your own cluster.

Work through sections 1–8 in order. Section 9 is a separate Deployment exercise. Sections 10–12 contain troubleshooting, practice and cleanup. Outputs are illustrative. Your names, timings and IPs will differ.

## 1. Understand the control loop

A **Pod** is a scheduling unit containing one or more containers that share a network identity. A **replica** is one copy of that Pod. Three replicas of a Pod containing an API and a logging sidecar give you three Pods and six containers.

A ReplicaSet is an API object. Its **controller**, normally running inside kube-controller-manager, watches for changes and repeatedly reconciles what exists with what you requested.

| Desired | Active and controlled | Ready | Controller action |
|---:|---:|---:|---|
| 3 | 0 | 0 | Request three new Pods |
| 3 | 2 | 2 | Request one new Pod |
| 3 | 3 | 2 | Leave the count alone |
| 3 | 4 | 4 | Select one Pod for deletion |
| 0 | 3 | 3 | Request deletion of all three |

For ordinary Pods, active means the Pod is neither terminating nor in a terminal phase such as Failed or Succeeded. Pending Pods count. A Pod stuck pulling an image can count. A Pod with a repeatedly crashing container can count.

**Who does what when you apply a manifest?**

1. kubectl sends your desired configuration to the API server.
2. The ReplicaSet controller requests any missing Pods using the Pod template.
3. The scheduler assigns each unscheduled Pod to an eligible node that can accommodate its resource requests.
4. The kubelet on that node works with the container runtime to start containers and runs configured probes.
5. Status updates flow back through the API. Controllers keep responding to changes even after you close your terminal.

These steps take time. A snapshot can show intermediate states. During replacement you may briefly see three active Pods plus a fourth marked Terminating.

### What one node teaches you

In a typical single-node kind cluster, the control plane and your application run on the same node. Each Pod gets its own IP, so multiple NGINX Pods can all listen on port 80. They share the node's CPU and memory. Avoid setting hostPort here because binding the same node port can prevent scheduling additional replicas.

You can practice replacement, scaling, routing and updates. If the only node stops, all replicas and the control plane go down together. There is nowhere else to schedule them. Three replicas also do not copy files, synchronize sessions or replicate a database.

## 2. Prepare a safe lab

Use Bash with kind, kubectl and a running container provider. The optional image-loading commands assume Docker. Keep the same terminal for the main exercises. Use a fresh working directory so the commands below won't overwrite an existing manifest.

```bash
kind get clusters
kubectl config get-contexts
mkdir -p "$HOME/k8s-labs"
cd "$(mktemp -d "$HOME/k8s-labs/rs.XXXXXX")"
pwd
```

If you already have your single-node cluster, skip this creation command. Otherwise run it once.

```bash
kind create cluster --name rs-study --wait 120s
```

Set CLUSTER to the name printed by **kind get clusters**. For the default cluster use kind. For the new cluster above use rs-study. The corresponding contexts are kind-kind and kind-rs-study.

```bash
CLUSTER=kind
CTX="kind-$CLUSTER"
kubectl --context "$CTX" get nodes -o wide
```

**Stop if you don't see your intended kind node in Ready state.** The following helper pins every lab command to that context and a dedicated namespace. It leaves your default namespace unchanged.

```bash
NS=rs-lab
kubectl --context "$CTX" create namespace "$NS"
rslab() { kubectl --context "$CTX" --namespace "$NS" "$@"; }
rslab get pods
```

If creation says AlreadyExists, choose a fresh name such as rs-lab-2, set NS accordingly and repeat the creation and helper commands. Cleanup will delete everything in the selected namespace. If you open another terminal, repeat the CLUSTER, CTX, NS and function definitions there, using the same values. Skip namespace creation.

## 3. Build your first ReplicaSet

Copy this entire block, including the final YAML line. It writes a file in your lab directory. The namespace comes from the helper.

```bash
cat > web-rs.yaml <<'YAML'
apiVersion: apps/v1
kind: ReplicaSet
metadata:
  name: web
  labels:
    lab: replicasets
spec:
  replicas: 3
  minReadySeconds: 5
  selector:
    matchLabels:
      app: rs-web
  template:
    metadata:
      labels:
        app: rs-web
        version: v1
    spec:
      containers:
        - name: nginx
          image: nginx:alpine
          imagePullPolicy: IfNotPresent
          ports:
            - name: http
              containerPort: 80
          readinessProbe:
            httpGet:
              path: /index.html
              port: http
            periodSeconds: 2
            timeoutSeconds: 1
            failureThreshold: 2
          resources:
            requests:
              cpu: 20m
              memory: 32Mi
YAML
```

### Read the YAML from the outside in

| Field | Meaning in this lab |
|---|---|
| apiVersion and kind | Use the apps/v1 ReplicaSet API. |
| metadata.name | Address this object as rs/web. Generated Pods have names like web-7s8pq. |
| metadata.labels | Labels the ReplicaSet itself. These labels do not automatically appear on Pods. |
| spec.replicas | Target Pod count. Omission defaults to one. Zero is valid. |
| spec.minReadySeconds | A new Pod must stay Ready for five seconds without a container crash to count as Available. The default is zero. |
| spec.selector | Identifies candidate Pods in this namespace. The selector is immutable after creation. |
| spec.template.metadata.labels | Labels placed on each newly created Pod. They must satisfy the selector. Additional labels are allowed. |
| spec.template.spec | Describes the Pod. A ReplicaSet uses restartPolicy Always, which is the default. |
| containerPort | Names the port for the probe and Service. NGINX itself listens on 80. This field doesn't publish a port to your laptop. |
| readinessProbe | The kubelet checks an HTTP path every two seconds. Two consecutive failures mark a previously healthy container unready. |
| requests | Scheduling budget per Pod. 20m is 0.02 CPU. Three Pods request 60m CPU and 96 MiB in total. Requests are not usage caps. |

The image tag is convenient for a local lab and can change over time. For reproducible releases, pin an image digest. IfNotPresent allows kind to use a locally loaded image.

**Predict first.** If the template had only app=other, could the controller recognize its own new Pods? Kubernetes rejects that mismatch at validation time.

```bash
rslab apply --dry-run=server -f web-rs.yaml
rslab apply -f web-rs.yaml
rslab get rs web
rslab get pods -l app=rs-web -o wide --show-labels
rslab wait --for=jsonpath='{.status.availableReplicas}'=3 rs/web --timeout=180s
rslab get rs web
```

Expected steady state:

```text
NAME   DESIRED   CURRENT   READY   AGE
web    3         3         3       25s
```

DESIRED comes from spec.replicas. CURRENT is the controller's last reported count of active replicas. READY counts Pods with the Ready condition set to True. On a Pod row, 1/1 reports ready containers out of total regular containers in this example. Check the NODE column above. All three should share a node and have distinct Pod IPs.

```bash
rslab describe rs web
rslab get rs web -o custom-columns='TARGET:.spec.replicas,CURRENT:.status.replicas,READY:.status.readyReplicas,AVAILABLE:.status.availableReplicas'
rslab explain rs.spec
rslab explain rs.spec.template.spec.containers.readinessProbe
```

A missing zero-valued status field may display as <none>. If a wait times out, go to section 10 before continuing.

## 4. Delete a Pod and prove it was replaced

Optional in a second prepared terminal, run `rslab get pods -w`. Stop watching with Ctrl+C. This only stops the client.

In the main shell, define two helpers for the rest of the lesson.

```bash
first_web() { rslab get pods -l app=rs-web -o jsonpath='{.items[0].metadata.name}'; }
show_web() { rslab get pods -l app=rs-web -o custom-columns='POD:.metadata.name,UID:.metadata.uid,RESTARTS:.status.containerStatuses[0].restartCount,VERSION:.metadata.labels.version'; }
show_web
POD=$(first_web)
rslab get pod "$POD" -o jsonpath='{.metadata.ownerReferences}{"\n"}'
rslab get rs web -o jsonpath='{.metadata.uid}{"\n"}'
```

Find the owner with kind ReplicaSet, name web and controller true. Its UID should match the ReplicaSet UID. Labels determine eligibility. The controlling owner reference records which controller owns this particular Pod.

```bash
rslab delete pod "$POD"
rslab get pods -o wide
rslab wait --for=jsonpath='{.status.availableReplicas}'=3 rs/web --timeout=180s
show_web
rslab describe rs web
```

Compare the two UID lists. Two should be unchanged. The third belongs to a new object. In the ReplicaSet events, look for SuccessfulCreate. An IP may be reused, so UID is the better identity check. A replacement gets a fresh writable container layer. Files kept only inside the old container are gone.

**What if the process exits instead?** With restartPolicy Always, the kubelet normally starts a new container in the same Pod. Its restart count increases and the Pod UID stays the same. A standalone Pod gets that restart behavior too. Deleting a standalone Pod leaves no controller responsible for replacing it.

## 5. Scale up, down and back to the file

```bash
rslab scale rs/web --replicas=5
rslab wait --for=jsonpath='{.status.availableReplicas}'=5 rs/web --timeout=180s
rslab get pods -o wide
rslab scale rs/web --current-replicas=5 --replicas=2
rslab wait --for=jsonpath='{.status.replicas}'=2 rs/web --timeout=90s
rslab get rs web
```

The precondition checks the current **desired** count before writing. It helps avoid overwriting a concurrent change. The controller picks which Pods to remove. Avoid depending on any specific Pod surviving a scale-down.

Your file still says three. Compare the live object to the file, then restore it. A diff exit code of 1 means differences were found.

```bash
rslab diff -f web-rs.yaml
rslab apply -f web-rs.yaml
rslab wait --for=jsonpath='{.status.availableReplicas}'=3 rs/web --timeout=180s
```

To stop all copies while keeping the ReplicaSet, scale to zero. This interrupts service. Try it only in this lab.

```bash
rslab scale rs/web --replicas=0
rslab wait --for=delete pod -l app=rs-web --timeout=90s
rslab get rs web
rslab apply -f web-rs.yaml
rslab wait --for=jsonpath='{.status.availableReplicas}'=3 rs/web --timeout=180s
```

If the deletion wait reports no matching resources, confirm with `rslab get pods`. They may already be gone.

A ReplicaSet does not infer demand from CPU or request volume. A HorizontalPodAutoscaler can update the target count using metrics. A basic kind installation may lack a resource metrics provider. When an autoscaler owns scaling, coordinate your manifests so repeated applies don't reset its target.

## 6. Keep three Pods and take one out of traffic

A **Service** provides a stable address and selects backends by Pod labels. It can select Pods from different controllers. A ReplicaSet maintains count independently of whether a Service exists.

```bash
cat > web-svc.yaml <<'YAML'
apiVersion: v1
kind: Service
metadata:
  name: web
spec:
  type: ClusterIP
  selector:
    app: rs-web
  ports:
    - name: http
      port: 80
      targetPort: http
YAML
rslab apply -f web-svc.yaml
rslab get svc web
backends() { rslab get endpointslices -l kubernetes.io/service-name=web -o jsonpath='{range .items[*].endpoints[*]}{.targetRef.name}{" ready="}{.conditions.ready}{"\n"}{end}'; }
backends
```

After propagation, expect three ready=true lines. Inside the namespace, clients can use http://web. To try it from your laptop, run the following in a prepared second terminal.

```bash
rslab port-forward svc/web 8080:80
```

Open [localhost on port 8080](http://127.0.0.1:8080/) or run `curl -i http://127.0.0.1:8080/`. Look for HTTP 200. Stop port-forward with Ctrl+C before proceeding. It selects a single Pod for the tunnel, so refreshing the browser won't demonstrate load distribution.

### Break only the readiness check path

Use the main shell. Move the file that the probe requests inside one disposable NGINX container. The server process keeps running.

```bash
POD=$(first_web)
show_web
rslab exec "$POD" -- mv /usr/share/nginx/html/index.html /tmp/rs-index.html
rslab wait --for=condition=Ready=false "pod/$POD" --timeout=60s
rslab get pods
rslab get rs web
backends
rslab describe pod "$POD"
```

Look for a Running Pod with 0/1 ready containers and a probe failure such as HTTP 404. After status propagation, the ReplicaSet should show **3 desired, 3 current, 2 ready**. Run backends again if needed. The affected endpoint should show ready=false and stop receiving ordinary new Service traffic with this configuration.

Why no fourth Pod? The third still exists and counts. Readiness controls traffic eligibility. A failing **liveness** probe can trigger a container restart. A **startup** probe can defer readiness and liveness checks during slow initialization. This lab defines only readiness.

Restore the page and compare UIDs and restart counts with the earlier output.

```bash
rslab exec "$POD" -- mv /tmp/rs-index.html /usr/share/nginx/html/index.html
rslab wait --for=condition=Ready "pod/$POD" --timeout=60s
rslab wait --for=jsonpath='{.status.availableReplicas}'=3 rs/web --timeout=90s
show_web
backends
```

The same Pod recovered without a restart. If you lost the shell variable, use the name of the 0/1 Pod. Deleting that one lab Pod also restores the original image contents through replacement.

## 7. Explore labels, ownership and adoption

All matchLabels entries must match. For more flexible selection, matchExpressions supports In, NotIn, Exists and DoesNotExist. Requirements combine with logical AND. For example, this selector fragment requires the app label plus one of two versions. It is for reading only.

```yaml
selector:
  matchLabels:
    app: rs-web
  matchExpressions:
    - key: version
      operator: In
      values: [v1, v2]
```

Our live selector only requires app=rs-web. What happens if you change that label on a single Pod?

```bash
DETACHED=$(first_web)
rslab label pod "$DETACHED" app=detached --overwrite
rslab get pods --show-labels
rslab get pod "$DETACHED" -o jsonpath='{.metadata.ownerReferences}{"\n"}'
rslab get rs web
backends
```

Repeat the inspection commands after a few seconds. Expect four Pods in the namespace. The old one still runs, the ReplicaSet releases it, and a replacement joins the three matching Pods. The Service also loses the detached backend because its selector uses the same label. The released Pod's controlling reference should disappear.

**Adoption works in the other direction too.** A matching Pod in the same namespace without another controlling owner can be adopted even if its image differs from the template. Restoring the label now could create a surplus and trigger a deletion. Remove the detached Pod explicitly to get a predictable result.

```bash
rslab delete pod "$DETACHED"
rslab wait --for=jsonpath='{.status.availableReplicas}'=3 rs/web --timeout=180s
rslab get pods --show-labels
```

Avoid overlapping selectors between workload controllers. A Pod already controlled by another controller isn't normally stolen. Overlap still creates ambiguous adoption opportunities and can send Service traffic to unintended Pods.

## 8. Change the template and predict the result

This is the most important difference between a standalone ReplicaSet and a Deployment. We will change a **version label** so the result is visible without downloading another image. The NGINX binary stays the same.

```bash
show_web
rslab patch rs web --type=merge -p '{"spec":{"template":{"metadata":{"labels":{"version":"v2"}}}}}'
rslab get rs web -o jsonpath='{.spec.template.metadata.labels}{"\n"}'
show_web
```

The stored template says v2. Existing Pods still say v1. They all satisfy app=rs-web and there are already three of them. Now create a vacancy.

```bash
POD=$(first_web)
rslab delete pod "$POD"
rslab wait --for=jsonpath='{.status.availableReplicas}'=3 rs/web --timeout=180s
show_web
```

Expect **two v1 Pods and one v2 Pod**. Changing an image in a standalone ReplicaSet template has the same limitation. New Pods use the new template and existing ones remain untouched. Reapplying the original YAML changes the template back but leaves that existing v2 Pod alone.

Before the next exercise, remove these lab objects. Normal cascading deletion removes owned Pods. A Service has its own lifecycle, so delete it too.

```bash
rslab delete -f web-svc.yaml
rslab delete -f web-rs.yaml --cascade=foreground
rslab get pods,rs
```

The alternative flag `--cascade=orphan` leaves dependents behind. Those Pods can keep consuming resources and may later be adopted. Use it only when you intend to preserve them.

## 9. Watch a Deployment manage ReplicaSets

For a stateless web application, you normally create a Deployment. The Deployment controls ReplicaSets, and each ReplicaSet controls its own Pods. You can inspect all three layers.

```bash
rslab create deployment shop --image=nginx:alpine --replicas=3
rslab rollout status deployment/shop --timeout=180s
rslab get deployment,rs,pods -l app=shop --show-labels
rslab get rs -l app=shop -o custom-columns='NAME:.metadata.name,OWNER:.metadata.ownerReferences[0].name,COUNT:.spec.replicas'
```

Look for a name like shop-6d8b7c9f5 and Pods with another suffix. The Deployment adds a pod-template-hash label to distinguish versions. Leave that generated label alone.

In a second prepared terminal, watch `rslab get rs -l app=shop -w`. In the main terminal, change an environment variable inside the Pod template. NGINX ignores this variable, but Kubernetes sees the template change.

```bash
rslab set env deployment/shop RELEASE=v2
rslab rollout status deployment/shop --timeout=180s
rslab get rs -l app=shop
rslab rollout history deployment/shop
```

You should see a new ReplicaSet scaled to three and the old one scaled to zero. During a rolling update, **maxSurge** limits extra replicas and **maxUnavailable** limits unavailable replicas. For the default 25% values and three desired replicas, surge rounds up to one and unavailable rounds down to zero. The Deployment can start a fourth Pod before retiring an old one. Terminating Pods may still consume resources. If that fourth Pod cannot fit on your only node, the rollout can stall.

This quick Deployment has no application readiness probe. A successful rollout here tells you Kubernetes observed availability under that configuration. For a real API, define a meaningful readiness check as you did in section 3.

```bash
rslab rollout undo deployment/shop
rslab rollout status deployment/shop --timeout=180s
rslab get rs -l app=shop
rslab rollout history deployment/shop
```

The previous template becomes active again, typically by reusing the retained ReplicaSet. Rollback restores a Pod template. It cannot reverse a database migration. Scaling alone doesn't create a rollout revision. When a Deployment owns a ReplicaSet, scale or update the Deployment because its controller can overwrite direct changes to the child.

### Which object would you choose?

| Goal | Start with |
|---|---|
| See the mechanics of Pod replacement | Standalone ReplicaSet |
| Run a stateless booking API with rolling releases | Deployment |
| Provide a stable internal address for API clients | Service alongside the workload |
| Give each replica stable identity and dedicated persistent storage | StatefulSet with suitable volumes |
| Run a log collector on every eligible node | DaemonSet |
| Run a migration to completion | Job |
| Run a scheduled report | CronJob |

## 10. Debug by comparing counts

Start at the controller and work down to individual Pods. These commands work in either lab.

```bash
rslab get deploy,rs,pods -o wide
rslab get pods --show-labels
rslab get events --sort-by=.metadata.creationTimestamp
kubectl --context "$CTX" describe nodes
```

| What you see | First question | Where to look |
|---|---|---|
| Desired 3, current 0 | Was Pod creation rejected? | Describe the ReplicaSet. Check FailedCreate, quota, admission rules and events. |
| Current 3, ready 0, Pending | Can the scheduler place them? | Describe a Pod. Check FailedScheduling, requests, taints, node selectors and host ports. |
| ImagePullBackOff | Can the node obtain the exact image? | Read Pod events for the registry error. Check spelling, network and credentials. |
| CrashLoopBackOff | Why does the process exit? | Inspect previous container logs and last termination reason. Repeated restarts can happen within one Pod. |
| Running, 0/1 | Is the probe checking a working path and port? | Look for Unhealthy events. Check the actual HTTP response. |
| Ready 3, no Service traffic | Did the Service select the right Pods and port? | Compare labels, EndpointSlices, targetPort and the application's listening address. |
| More Pods than expected | Are they all active and owned by the same object? | Check deletion timestamps, owners, rollout surge and detached Pods. |
| Deleted Pod keeps returning | What controller owns it? | Follow ownerReferences up to the top-level workload, then change its desired count. |

During the web lab, choose the affected Pod from the list. Replace the sample name below with its actual name.

```bash
POD=web-xxxxx
rslab describe pod "$POD"
rslab logs "$POD" -c nginx --tail=30
rslab logs "$POD" -c nginx --previous --tail=30
rslab describe rs web
```

The previous log command only works when a previous container instance exists and its logs remain available. A Pod that never started may have only events.

### kind image troubleshooting

Docker's local image store and the kind node's image store are separate. If the host can pull the image but the node cannot, try the following with a Docker-backed kind cluster.

```bash
docker pull nginx:alpine
kind load docker-image nginx:alpine --name "$CLUSTER"
```

Use the kind cluster name here, not the kubectl context. Wait for the kubelet to retry, or delete one affected lab Pod and watch its replacement. A pull policy of Always can still require registry access.

## 11. Test yourself before reading the answers

1. You have one node and request five replicas. How many Pods can run, assuming sufficient resources and no placement constraints?
2. Your ReplicaSet reports 3/3/1 for desired, current and ready. How many extra Pods will it request solely because of readiness?
3. A Pod's restart count rises from 0 to 4, while its UID stays unchanged. Which component normally restarted the container?
4. You edit the image in a standalone ReplicaSet with three healthy Pods. How many immediately switch images?
5. You remove a required selector label from one Pod. Why might four Pods now be running?
6. A Deployment has two ReplicaSets, one at zero. What might that tell you?
7. Your API stores sessions only in process memory. Will adding replicas automatically make sessions available everywhere?

### Answer key

1. Five. A node can host many Pods. All five still share one failure domain.
2. Zero. Investigate the two unready Pods.
3. The kubelet. The same UID identifies the same Pod.
4. Zero. The new image is used when new Pods are created.
5. The detached Pod can keep running while the controller replaces the missing match.
6. A previous version may be retained for rollback. Inspect rollout history and owner references.
7. No. Choose an appropriate shared session store or a stateless session design.

### Final challenge

Build a standalone ReplicaSet named booking-api with two NGINX Pods. Use app=booking-api as the selector and release=blue as an extra Pod label. Expose it through a ClusterIP Service on port 8081 targeting container port 80. Change the template label to green, then scale to three. Predict the release labels before inspecting them.

**Check your result** with the following commands after applying your own manifests.

```bash
rslab get rs booking-api
rslab get pods -l app=booking-api -L release
rslab get svc booking-api
rslab get endpointslices -l kubernetes.io/service-name=booking-api
```

Assuming no unrelated replacements, you should see two blue Pods and one green Pod. A Service selecting only app=booking-api should include all three once ready. If its selector also requires release=green, only one qualifies.

## 12. Clean up

Stop any watches or port forwards. Check that the context and namespace printed below are the ones you created or selected for this lesson.

```bash
printf 'Context %s | Namespace %s\n' "$CTX" "$NS"
rslab get all
```

Only if this is your disposable lab namespace, delete it with the following command. This includes the Deployment, its children and any challenge resources in that namespace. Your kind cluster and local YAML files remain.

```bash
kubectl --context "$CTX" delete namespace "$NS"
```

## Official references

- [ReplicaSets](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/) covers adoption, scaling and deletion.
- [Pod lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/) explains Pod identity, restart behavior and conditions.
- [Liveness, readiness and startup probes](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/) explains what kubelet checks mean.
- [Services](https://kubernetes.io/docs/concepts/services-networking/service/) explains selectors and network endpoints.
- [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) explains rollout strategies, hashes and revision history.
- [kind quick start](https://kind.sigs.k8s.io/docs/user/quick-start/) covers cluster names and loading images.

**The habit to keep:** When a workload misbehaves, ask three separate questions. How many Pods exist? How many are ready to serve? Which controller owns them?
