# Kubernetes manifest library

Start with [base](base) for an HTTP application. Copy individual files from [examples](examples) as needed. The examples include alternatives, namespace-wide restrictions, public endpoints and cluster-wide resources. **Never apply the whole directory recursively.**

## Run the starter

Run these commands from `k8s-templates`. Use a test cluster with Linux nodes and a fresh namespace. The starter creates a Namespace with restricted Pod Security enforcement, a ServiceAccount, a generated ConfigMap, a Deployment and a ClusterIP Service.

```sh
kubectl config current-context
kubectl kustomize overlays/dev
kubectl apply -k overlays/dev
kubectl -n demo-dev rollout status deployment/web --timeout=120s
kubectl -n demo-dev port-forward service/web 8080:80
```

Open [localhost:8080](http://localhost:8080) or run `curl http://localhost:8080` in another terminal. Expect “Hello from Kubernetes”. Stop forwarding with Ctrl+C.

| Directory | Namespace | Behavior |
| --- | --- | --- |
| [base](base) | demo | Two replicas with rolling updates |
| [overlays/dev](overlays/dev) | demo-dev | One replica |
| [overlays/scaled](overlays/scaled) | demo-scaled | CPU HPA with 2–8 replicas, disruption budget and preferred spreading across nodes. Requires resource metrics |

To remove the development starter, use `kubectl delete -k overlays/dev` **only if the entire demo-dev namespace is disposable**. Deleting the Namespace also removes unrelated resources inside it.

## Adapt it to a project

1. Copy `base/` and the desired overlay, preserving the relative path. Set the overlay's `namespace`. If your platform provides the namespace, remove `namespace.yaml` from the base resource list and target the existing namespace.
2. Edit [deployment.yaml](base/deployment.yaml). Replace the BusyBox image and remove its HTTP server command when using your image's entrypoint. Review the numeric user, writable paths, probes and CPU/memory settings. Keep the port named `http` or change the Service and probes together.
3. Edit `base/index.html` to change the demo page. Kustomize adds a content hash to the ConfigMap name and updates the Pod reference. For an app with its own content, remove the generator, volume and mount together.
4. Keep workload labels, selectors, service account references and autoscaling targets consistent when renaming `web`. The scaled overlay leaves replica management to the HPA.
5. Copy desired examples into the overlay and add their filenames under `resources`. For one-off tests, use `kubectl -n demo-dev apply -f examples/workloads/job.yaml` after the starter is ready. Check with `kubectl -n demo-dev logs job/smoke-test`.

## Choose optional manifests

Examples omit the namespace so you can select it with Kustomize or `kubectl -n`. Cluster-scoped resources affect the cluster regardless of that flag.

| Directory | What to use together |
| --- | --- |
| [workloads](examples/workloads) | Pair the StatefulSet with the headless Service and a default storage class. Each replica gets a PVC that can outlive the StatefulSet. DaemonSet and ReplicaSet are independent examples with init containers. The Job tests the starter Service. The CronJob runs daily at 02:00 UTC. |
| [configuration](examples/configuration) | Use the ConfigMap and dummy Secret with `workloads/pod.yaml`. The immutable ConfigMap is a separate versioning example. Keep real credentials out of Git. |
| [access](examples/access) | Apply the ServiceAccount, Role and RoleBinding together for Pod read access. The starter uses a separate account. Token automount is disabled. |
| [operations](examples/operations) | LimitRange supplies container defaults. ResourceQuota caps total namespace usage. Review both before applying to a shared namespace. |
| [storage](examples/storage) | Use `pvc.yaml` and `writer.yaml` with dynamic provisioning. For static storage use the cluster StorageClass and local PV with `local-pvc.yaml`, then change the writer's claim name to `local-data`. Prepare a writable directory on the selected node first. |
| [cluster](examples/cluster) | Review separately with the cluster administrator. The ClusterRoleBinding grants node read access to `demo/observer`. Adjust the subject namespace. The PriorityClass is used by `workloads/scheduled-pod.yaml`, which requires a node labeled `workload=batch`. The CRD defines the sample Report type. |
| [networking](examples/networking) | NodePort and LoadBalancer expose the starter and may incur costs. ExternalName provides a DNS alias. Pair the selectorless Service with the EndpointSlice after replacing the documentation IP. |
| [extensions](examples/extensions) | Gateway and HTTPRoute require Gateway API and an implementation. Certificate requires cert-manager and an existing ClusterIssuer. ServiceMonitor needs Prometheus Operator and an app serving metrics at `/metrics` (the starter does not). VolumeSnapshot needs snapshot support and the data PVC. Report requires the sample CRD and stores data only. |

For HTTPS, choose Ingress with an installed IngressClass or Gateway with HTTPRoute and an installed GatewayClass. Replace the example class and host, configure DNS, and supply the `web-tls` Secret in the same namespace. The optional Certificate can create it.

For network isolation, verify that your network plugin enforces NetworkPolicy. Adapt the DNS labels and gateway source namespace to your cluster. The allow policies permit the smoke test to resolve DNS and reach the web Pods on TCP 8080. Applying an allow policy alone can already isolate selected Pods. Test in a dedicated namespace before introducing `default-deny.yaml`, which blocks all unmatched ingress and egress there.

## Validate changes

With kubectl and Python in a virtual environment, run the offline checks after installing dependencies.

```sh
python3 -m pip install PyYAML kubernetes-validate
python3 validate.py 1.32.0
python3 validate.py 1.37.0
```

The script renders each variant, checks references and validates built-in schemas. Custom resources get basic YAML and metadata checks. To check admission and installed APIs, use `kubectl apply --dry-run=server -k overlays/dev` with an existing target namespace. For custom resources, run server dry-run on each selected file after installing its CRD.
