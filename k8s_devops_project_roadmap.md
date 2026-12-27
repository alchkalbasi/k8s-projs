# Grow one kind cluster into a hireable portfolio

The best way to move past a single-node kind cluster is to build **one portfolio application and keep extending it through 17 projects in three tiers**. The beginner tier (5 projects) covers core objects, storage, multi-node scheduling, Gateway API routing, batch jobs and Helm. The intermediate tier (6 projects) adds CI/CD with supply-chain scanning, Argo CD GitOps, observability with SLOs, autoscaling, secrets and zero-trust networking, and stateful disaster recovery. The advanced tier (6 projects) covers building clusters from scratch, a Terraform-managed cloud cluster, a Go operator, security hardening, a service mesh with progressive delivery, and an internal developer platform. All but one project run free on a laptop. Employers mostly ask for this combination: Kubernetes appears in **56% of DevOps postings**, and the most common pairings are **CI/CD + Kubernetes (45.6%) and Kubernetes + Terraform (39.2%)**. Helm, Argo CD, Prometheus and GitOps are the "differentiators" that cluster in the highest-paying roles ([InterviewStack.io](https://interviewstack.io/blog/devops-engineer-skills-companies-want-2026)). Timing also matters. 2026 broke several default tutorial choices: **ingress-nginx was retired in March 2026**, Helm 4 replaced Helm 3, Promtail reached end of life, and Bitnami's free images moved. A portfolio built on current tools signals currency that older tutorial clones cannot. The rest of this report gives each project's goal, what to build, what you learn, kind-specific tips and an example resume bullet. It then maps the projects to certifications and covers how to present them.

## Six 2026 changes make older tutorials actively misleading

Check these before starting, because most blog posts from 2020–2024 assume the old defaults.

| Change | What happened | What to do instead |
|---|---|---|
| **ingress-nginx retired** | Best-effort maintenance ended in March 2026. There will be no further releases, bug fixes or security patches, although existing installs keep running ([Kubernetes Blog](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/)). The Steering and Security Response Committees called it critical infrastructure for "about half of cloud native environments" ([Kubernetes Blog, Jan 2026](https://www.kubernetes.io/blog/2026/01/29/ingress-nginx-statement/)). | Make **Gateway API** (GatewayClass, Gateway, HTTPRoute) your main routing skill. Learn the Ingress *resource* as a concept: only the controller project was retired, not the API. Ingress2Gateway 1.0 handles conversions. |
| **Helm 4** | Released Nov 12, 2025, the first major version in six years. It adds server-side apply, kstatus-based waiting, a WebAssembly plugin system and reproducible chart archives. **Helm 3 security fixes end Nov 11, 2026** ([Helm blog](https://helm.sh/blog/helm-4-released)). | Use Helm 4 everywhere and mention it by version on your resume. |
| **Promtail → Grafana Alloy** | Promtail reached end of life by March 2026. Alloy is the replacement and has a `alloy convert` migration path ([Grafana Alloy docs](https://grafana.com/docs/alloy/v1.21/set-up/migrate/from-promtail/)). | Ship logs to Loki with Alloy. |
| **Bitnami images** | The free `bitnami/*` images were split into `bitnamisecure` (commercial) and `bitnamilegacy` (unmaintained), and were removed around Sept 29, 2025. Charts that still reference them can fail to deploy ([Rory McCune](https://raesene.github.io/blog/2025/08/21/bitnami-deprecation)). | Use upstream or operator images such as CloudNativePG for Postgres, and write your own charts. |
| **kind v0.33 / Kubernetes 1.37** | kind's stable release is **v0.33.0** ([kind Quick Start](https://kind.sigs.k8s.io/docs/user/quick-start/)). Its default node image is Kubernetes 1.37.0, and earlier releases moved to containerd 2.x and dropped cgroup v1 ([kind releases](https://github.com/kubernetes-sigs/kind/releases)). Upstream, 1.37.1 is the latest patch and 1.34 reached end of life on 2026-10-27 ([kubernetes.io/releases](https://kubernetes.io/releases/)). | Pin kind and the node image by `@sha256` digest in every repo, as kind recommends ([kind Configuration](https://kind.sigs.k8s.io/docs/user/configuration/)). |
| **cloud-provider-kind** | kind's documentation now uses cloud-provider-kind, a host process that gives `type: LoadBalancer` Services real IPs. Since v0.9.0 it supports Ingress and Gateway API natively, so "no third-party ingress controllers are required by default" ([kind Ingress](https://kind.sigs.k8s.io/docs/user/ingress/)). It describes itself as "still in very alpha state" ([cloud-provider-kind](https://github.com/kubernetes-sigs/cloud-provider-kind)). | Replace the old `extraPortMappings` + `ingress-ready` label + ingress-nginx pattern. |

**Gateway API version.** The research notes disagree, so pin carefully. One note found **v1.5.0** as the latest release. That is the version that promoted ListenerSet, the HTTPRoute CORS filter and TLSRoute v1 to Standard, moved ReferenceGrant to v1, and added a `safe-upgrades` policy that blocks downgrades below 1.5 ([newreleases.io](https://newreleases.io/project/github/kubernetes-sigs/gateway-api/release/v1.5.0)). A separate check of the primary GitHub releases page listed **v1.6.2 (Sept 3, year inferred as 2026)** as the newest ([gateway-api releases](https://github.com/kubernetes-sigs/gateway-api/releases)). The more likely reading is that v1.6.x is the current patch line and v1.5 is the release where today's headline features reached GA. Check the releases page on the day you install, install Standard-channel CRDs unless you need experimental features, and write the exact version in your README. Also note that the notes could not confirm which Gateway API version cloud-provider-kind conforms to. If you install CRDs yourself, make sure they don't conflict with the version it bundles.

## Beginner tier: five projects take you from one node to a packaged app

Start with your current single-node cluster and **one repo, `k8s-portfolio`, with a folder per project**. The app you write in Project 1 and the voting app from Project 2 become the workload that every later project operates, secures and observes.

| # | Project | Core concepts |
|---|---|---|
| 1 | Hello Kubernetes | Pods, Deployments, Services, ConfigMaps, probes, rollouts |
| 2 | Stateful multi-tier app | StatefulSets, PV/PVC, Secrets, Service DNS, init containers |
| 3 | Multi-node cluster + Gateway API | Scheduling, affinity, drain/PDB, LoadBalancer, NetworkPolicy |
| 4 | Batch jobs + local registry | Jobs, CronJobs, RBAC basics, image workflow, CI |
| 5 | Helm 4 chart + Kustomize overlays | Templating, values, releases, environments |

### Project 1 — Containerize your own API and run it on kind

**Goal:** prove you can take code you wrote all the way to a self-healing Deployment. **Build:** a small Go, Python or Node HTTP API with `/healthz`, `/readyz` and `/version` endpoints and a multi-stage Dockerfile. Tag it with a version such as `myapp:0.1.0`, never `:latest`. Then `kind load docker-image` it and hand-write a 3-replica Deployment, a ClusterIP Service and a ConfigMap. Consume the ConfigMap both as environment variables and as a mounted file. Roll out 0.2.0, run `kubectl rollout undo`, scale up and down, and delete a pod to watch the ReplicaSet replace it. Add a Makefile (`make cluster / deploy / clean`). **Learn:** Pod → ReplicaSet → Deployment ownership, labels and selectors, rolling-update mechanics, liveness and readiness probes, requests and limits, Namespaces, and the `kubectl describe/logs/exec/events` debugging loop. Record an experiment log of what breaks when you remove the readiness probe. **kind tip:** Kubernetes defaults `imagePullPolicy` to `Always` for `:latest` or untagged images, so a loaded image can be silently ignored. Use explicit tags or `IfNotPresent`, and check what the node actually has with `docker exec -it kind-control-plane crictl images` ([kind Quick Start](https://kind.sigs.k8s.io/docs/user/quick-start/)). If `kind load` fails under Docker's containerd image store, run `docker image save` and then `kind load image-archive` ([kind Known Issues](https://kind.sigs.k8s.io/docs/user/known-issues/)). **Resume bullet:** "Containerized a Go REST API (multi-stage build, 18 MB image) and deployed it to Kubernetes with health probes, resource limits and zero-downtime rolling updates with rollback."

### Project 2 — Harden a multi-tier voting app with real persistence

**Goal:** run a stateful, multi-service system and show you can improve a weak baseline. **Build:** the Docker example-voting-app has a Python vote front-end, Redis as a queue, a .NET worker, Postgres, and a Node result app. It already ships manifests in `k8s-specifications/` that expose NodePorts 31000/31001 ([example-voting-app](https://github.com/dockersamples/example-voting-app)). Deploy it as-is, then refactor it:

- move it into its own namespace;
- convert Postgres to a StatefulSet with a `volumeClaimTemplate`;
- move credentials into a Secret;
- add probes, requests and limits to every container;
- add an init container that waits for the database.

Delete the Postgres pod and prove the votes survive. Then break things on purpose (a wrong Secret key, a memory limit low enough to cause OOMKilled) and write up how you diagnosed each one. The repo itself says it is a teaching example rather than a production-grade design, and Apache-2.0 licensed, which is exactly why a before-and-after hardening table makes a good story. For a variant, write your own three-tier todo app to show you can containerize from scratch. **Learn:** Service DNS between tiers, StatefulSet versus Deployment, PV/PVC/StorageClass with dynamic provisioning, Secrets, and QoS classes. **kind tip:** the default StorageClass `standard` uses `rancher.io/local-path` with `WaitForFirstConsumer` binding and `reclaimPolicy: Delete` ([kind source](https://raw.githubusercontent.com/kubernetes-sigs/kind/main/pkg/build/nodeimage/const_storage.go)). Volumes live inside a node container, are pinned to that node and vanish with the cluster. List that as a limitation in your README. **Resume bullet:** "Refactored a 5-service polyglot app (Python, .NET, Node, Redis, Postgres) for Kubernetes: StatefulSet persistence, Secrets, probes and limits on 100% of containers; documented 4 failure-injection investigations."

### Project 3 — Go multi-node and route traffic with Gateway API

**Goal:** leave the single node behind and learn scheduling and modern north-south traffic. **Build:** a kind config with one control plane and two workers (`nodes: [{role: control-plane},{role: worker},{role: worker}]`) ([kind Quick Start](https://kind.sigs.k8s.io/docs/user/quick-start/)). Run cloud-provider-kind on the host and route `/vote` and `/result` through a single Gateway and HTTPRoute. Spread replicas across workers with topologySpreadConstraints or anti-affinity, add a PodDisruptionBudget, then `cordon` and `drain` a worker and watch pods reschedule. Finish with a default-deny NetworkPolicy plus explicit allows for frontend → API → database. kind has enforced NetworkPolicy with its default kindnet CNI since v0.24.0 ([kind releases](https://github.com/kubernetes-sigs/kind/releases)). For an extra timely artifact, write an Ingress for the same routes, convert it with ingress2gateway, and compare the output. **Learn:** taints, tolerations, node labels (added via `kubeadmConfigPatches`), affinity, drain semantics, the Service types ClusterIP/NodePort/LoadBalancer, the Gateway API role model, and NetworkPolicy. **kind tip:** cloud-provider-kind needs `sudo` on macOS and WSL2. Its `--gateway-channel` flag selects the standard or experimental channel. On macOS and Windows it maps ports to localhost, and Service ports cannot be changed after creation ([cloud-provider-kind](https://github.com/kubernetes-sigs/cloud-provider-kind)). Multi-node clusters often fail with "too many open files" until you raise `fs.inotify.max_user_watches` and `max_user_instances`. If a VPN clashes with Docker subnets, change `default-address-pools` ([kind Known Issues](https://kind.sigs.k8s.io/docs/user/known-issues/)). **Resume bullet:** "Migrated a multi-service app's traffic routing from Ingress to Gateway API (HTTPRoute) after the ingress-nginx retirement; enforced default-deny NetworkPolicies and validated zero-downtime node drains with PDBs."

### Project 4 — Automate batch work and a real image pipeline

**Goal:** handle non-service workloads and stop side-loading images. **Build:** recreate the cluster with kind's official `kind-with-registry.sh`. It runs a `registry:3` container on `127.0.0.1:5001`, patches containerd to use `config_path`, writes `hosts.toml` on every node, and publishes a `local-registry-hosting` ConfigMap ([kind Local Registry](https://kind.sigs.k8s.io/docs/user/local-registry/)). Push images there instead of using `kind load`. Add a one-off Job for database migrations or seeding, and a CronJob that runs `pg_dump` against Project 2's Postgres onto a PVC, with a restore runbook. Give the Job a ServiceAccount and a minimal Role that only lets it read a ConfigMap. Add a GitHub Actions workflow that builds the image, creates a kind cluster and runs a smoke test. **Learn:** Job `completions/parallelism/backoffLimit`, CronJob `concurrencyPolicy` and history limits, ServiceAccounts, Roles and RoleBindings, and registry mechanics. **kind tip:** Pod specs reference `localhost:5001`, but code *running inside* pods must use `kind-registry:5000`, because `localhost` means something different inside a node ([kind Local Registry](https://kind.sigs.k8s.io/docs/user/local-registry/)). **Resume bullet:** "Automated Postgres backups with a Kubernetes CronJob and least-privilege RBAC; built a CI pipeline that tests every commit on an ephemeral kind cluster with a local OCI registry."

### Project 5 — Package everything as a Helm 4 chart

**Goal:** turn hand-written YAML into a reusable, versioned release. **Build:** a chart for the portfolio app with values for replicas, image tags, resources and route hostnames, plus `values-dev.yaml` and `values-prod-like.yaml`. Practice the release lifecycle with `helm install/upgrade/rollback/history`, debug with `helm template` and `helm lint`, and generate chart docs with helm-docs. Add a small Kustomize `base/` + `overlays/` variant so you can explain when each tool fits. Install one third-party chart (kube-prometheus-stack is a good preview of Project 8) and check that it doesn't pull `bitnami/*` images. **Learn:** Go templating, values precedence, chart dependencies, release namespaces, and Helm 4's server-side apply and kstatus waiting ([Helm blog](https://helm.sh/blog/helm-4-released)). **Resume bullet:** "Authored a Helm 4 chart with environment-specific values and Kustomize overlays for a 5-service app; added chart linting and docs generation to CI."

**Optional bridge:** add metrics-server and an HPA on the Project 1 API under load from k6 or hey. Community practice says metrics-server on kind usually needs `--kubelet-insecure-tls`, but this was not verified against official docs.

## Intermediate tier: six projects mirror what "innovator" organizations run

The goal of this tier is to make the portfolio app look like a real team's platform. That choice is backed by data. The CNCF's 2025 Annual Survey (628 respondents, published January 2026) found **82% of container users running Kubernetes in production**. It also found **Argo in production at 52%** of organizations, Prometheus at 77%, and OpenTelemetry at 49% with another 26% evaluating it ([CNCF Survey Report PDF](https://www.linuxfoundation.org/hubfs/Research%20Reports/CNCF_Annual_Survey_Report_1.15.26.pdf?hsLang=en)). GitOps is concentrated among mature organizations: 58% of "innovators" use it extensively, versus 23% of "adopters" ([CNCF announcement](https://www.cncf.io/announcements/2026/01/20/kubernetes-established-as-the-de-facto-operating-system-for-ai-as-production-use-hits-82-in-2025-cncf-annual-cloud-native-survey/)). Plan your RAM before starting. The research estimated that a full stack (monitoring, Loki, Tempo, Argo CD, Cilium, CNPG) on kind needs roughly 16 GB; that figure is unverified. Use separate clusters per project, or trim components, if your machine is smaller.

### Project 6 — CI/CD with supply-chain security and ephemeral kind tests

**Goal:** show shift-left security and automated verification on every PR. **Build:** a GitHub Actions pipeline with these stages:

- lint and unit tests;
- a Buildx image build with caching;
- a Trivy image scan that fails on HIGH or CRITICAL findings, plus a Trivy config scan of the manifests;
- an SBOM generated with Syft or Trivy;
- keyless Cosign signing and a push to GHCR;
- a kind cluster created in CI (for example with `helm/kind-action`), the Helm chart deployed, and integration tests run against it;
- on merge, an image-tag bump committed to a GitOps config repo.

**Learn:** pipeline design, SBOMs and signing, ephemeral test environments, and splitting the app repo from the config repo. **Resume bullet:** "Built a GitHub Actions pipeline that builds, scans (Trivy), signs (Cosign keyless) and integration-tests every PR on an ephemeral kind cluster, blocking N critical CVEs before merge."

### Project 7 — GitOps platform with Argo CD

**Goal:** make Git the only way anything changes in the cluster. **Build:** install Argo CD with Helm and create an app-of-apps root Application that bootstraps the platform add-ons (cert-manager, the Gateway implementation, monitoring, External Secrets). Add an ApplicationSet that stamps out dev, staging and prod as namespaces or as separate kind clusters. Configure sync waves, automated sync with self-heal and prune, AppProjects with RBAC, and image-update automation. Record a drift demo: `kubectl edit` a Deployment and watch Argo CD revert it. Argo CD is on the 3.x line (3.6.x at research time). Version 3.6 added built-in health checks for CloudNativePG, cert-manager and Velero, and made rollback a separate RBAC permission. It also renamed `SyncWindow` to `InlineSyncWindow`, so older examples will break ([newreleases.io Argo CD v3.6.0](https://newreleases.io/project/github/argoproj/argo-cd/release/v3.6.0)). If Argo CD manages itself, enable the `ServerSideApply=true` sync option before upgrading, to avoid a client-side-apply migration bug that hit 3.3.0 and 3.3.1 ([newreleases.io v3.3.2](https://newreleases.io/project/github/argoproj/argo-cd/release/v3.3.2)). For a comparison ADR, try Flux on a branch. Flux 2.8 (Feb 2026) defaults HelmReleases to Helm 4 server-side apply and removed the v1beta2 APIs ([Flux 2.8 blog](https://fluxcd.io/blog/2026/02/flux-v2.8.0/)). **Learn:** declarative delivery, repo structure, environment promotion, and reconciliation versus imperative change. **Resume bullet:** "Designed an Argo CD 3.x GitOps platform (app-of-apps + ApplicationSets) managing 3 environments and 10+ platform components with self-healing drift correction and automated image promotion."

### Project 8 — Metrics, logs and traces tied to SLOs

**Goal:** prove you can tell whether the app is healthy, not just running. **Build:** kube-prometheus-stack with a custom ServiceMonitor for RED metrics (rate, errors, duration) from your API, Loki with **Alloy** as the log collector, and the OpenTelemetry Collector or Operator sending traces to Tempo. Link the three signals in Grafana with exemplars and trace-to-logs. Define SLOs, for example 99.5% availability and a p95 latency target, with multi-window burn-rate alerts generated by Sloth or Pyrra. Keep dashboards as code in Git. **Learn:** PromQL, LogQL, instrumentation, alert design and error budgets. SLO/SLI skills carry a **$160,000 US median base salary** in one 2026 posting dataset ([InterviewStack.io](https://interviewstack.io/blog/devops-engineer-skills-companies-want-2026)). **Resume bullet:** "Implemented full-signal observability (Prometheus, Loki/Alloy, OpenTelemetry/Tempo) with SLO burn-rate alerting; cut simulated MTTR in game-day drills from X to Y minutes."

### Project 9 — Autoscaling under real load

**Goal:** make the app scale for the right reason and quantify the result. **Build:** add an HPA on CPU, then on requests per second through Prometheus Adapter. Add KEDA ScaledObjects for the voting app's Redis-queue worker, including scale-to-zero. Run VPA in recommendation ("Off") mode to right-size requests, and document why VPA Auto must not fight an HPA on the same CPU metric. Load-test with k6 and graph replicas against load in Grafana. To show you are current, demonstrate **in-place pod resize, GA since Kubernetes 1.35** ([Kubernetes Blog](https://kubernetes.io/blog/2025/12/19/kubernetes-v1-35-in-place-pod-resize-ga/)), and HPA scale-to-zero, beta in 1.37 ([v1.37 release blog](https://kubernetes.io/blog/2026/08/26/kubernetes-v1-37-release/)). **Learn:** scaling policies, stabilization windows, event-driven scaling and cost awareness. **Resume bullet:** "Tuned HPA and KEDA autoscaling (queue-length triggers, scale-to-zero) and applied VPA recommendations to cut requested CPU by X% under k6 load."

### Project 10 — Secrets management and zero-trust networking

**Goal:** remove plaintext secrets and implicit trust. **Build (secrets):** compare three patterns side by side, each with an ADR:

- Sealed Secrets;
- SOPS with age;
- External Secrets Operator pulling from Vault or OpenBao in dev mode, using Kubernetes auth.

Show rotation reaching pods. **Build (network):** recreate kind with `networking.disableDefaultCNI: true` and install Cilium. The Cilium docs show v1.20.4. Nodes stay NotReady until Cilium is up. Install with `helm install cilium cilium/cilium --version 1.20.4 -n kube-system --set image.pullPolicy=IfNotPresent --set ipam.mode=kubernetes`, then validate with `cilium connectivity test` ([Cilium kind docs](https://docs.cilium.io/en/stable/installation/kind/)). Layer on default-deny policies observed in Hubble, a Gateway API implementation (Envoy Gateway, NGINX Gateway Fabric or Cilium's own), and cert-manager issuing TLS from a local CA ClusterIssuer. **Learn:** threat modeling, least privilege, PKI automation, and L3/L4/L7 policy. **kind tip:** kind lists custom CNIs as a "power-user" feature with limited support ([kind Configuration](https://kind.sigs.k8s.io/docs/user/configuration/)), so pin versions and document the bootstrap order. **Resume bullet:** "Hardened a cluster with default-deny Cilium NetworkPolicies, Gateway API + cert-manager TLS and Vault-backed External Secrets; documented a migration path off retired ingress-nginx."

### Project 11 — Operate Postgres with CloudNativePG and prove disaster recovery

**Goal:** replace Project 2's hand-rolled StatefulSet with an operator, then survive losing the whole cluster. **Build:**

- a 3-instance CloudNativePG cluster with synchronous replication;
- scheduled base backups and WAL archiving to in-cluster S3-compatible storage;
- a point-in-time-recovery drill and a primary-failover test;
- Velero backing up namespaces and PVs to the same store;
- a full DR runbook: delete the kind cluster, recreate it, restore, and measure RTO and RPO.

Argo CD 3.6's native CNPG and Velero health checks make this project fit neatly into Project 7. One caution: the research flagged MinIO community-edition licensing and distribution changes as unverified, so check its status, or consider alternatives such as SeaweedFS or Garage, before choosing a store. **Learn:** operators and CRDs, backup versus snapshot, RTO/RPO thinking. PostgreSQL appears alongside Kubernetes in about 16% of postings ([MisuJob](https://misujob.com/reports/kubernetes/2026-06/)). **Resume bullet:** "Operated HA PostgreSQL via CloudNativePG with PITR; validated full-cluster DR with Velero, achieving an RTO of X min and an RPO under Y s in drills."

## Advanced tier: six projects prove depth beyond YAML

These projects move from "can use Kubernetes" to "can run, extend and productize it." The version and status facts below are sourced. The project designs themselves are synthesis, and some tool details (Kubebuilder, Kyverno, Falco, Backstage, vCluster and Cluster API versions) were not verified for 2026, so check current docs before you start.

### Project 12 — Build a cluster the hard way, then run a kubeadm HA cluster

**Goal:** understand what kind hides. **Build:** Phase A is Kubernetes the Hard Way. It uses four machines (jumpbox, server, two nodes), Kubernetes v1.32.x, containerd v2.1.x and etcd v3.6.x across 13 labs covering the CA/TLS, kubeconfigs, encryption config and pod routes ([KTHW](https://github.com/kelseyhightower/kubernetes-the-hard-way)). Run it on Vagrant, Multipass or Lima VMs. Phase B is a kubeadm cluster with three control-plane nodes behind kube-vip or HAProxy + keepalived, two workers and Cilium, automated with Ansible. Day-2 work includes:

- scripted `etcdctl snapshot save/restore` and a "lost a control-plane node" drill;
- certificate rotation;
- encryption at rest and audit logging;
- a rolling minor upgrade.

Because KTHW pins 1.32, a hand-upgrade toward 1.35+ is a strong extension. **Learn:** PKI bootstrapping, etcd quorum, version skew policy, and CKA-level troubleshooting. **Cost:** $0. The research estimates about 16 GB of RAM for five small VMs. **kind tip:** keep kind for fast iteration and use VMs only here, because kind's HA mode (now Envoy-fronted since v0.32) doesn't exercise real node failure. **Resume bullet:** "Built a 3-control-plane kubeadm cluster with automated etcd backup/restore (RTO ~X min) and performed a zero-downtime minor-version upgrade."

### Project 13 — Production-grade cloud cluster with Terraform/OpenTofu and GitOps

**Goal:** hit the AWS and Terraform co-requirements that appear in so many postings: Terraform shows up in about 50% of DevOps postings, AWS in 54% ([InterviewStack.io](https://interviewstack.io/blog/devops-engineer-skills-companies-want-2026)). **Build:**

- OpenTofu or Terraform modules for a VPC and EKS (or GKE/AKS), with remote state and CI plan/apply;
- EKS Pod Identity or IRSA for keyless pod-to-AWS access;
- Karpenter NodePools mixing spot and on-demand with consolidation, compared in an ADR against **EKS Auto Mode** ([AWS best practices](https://docs.aws.amazon.com/eks/latest/best-practices/automode.html), [re:Post comparison](https://www.repost.aws/articles/ARpmjGWmwWQuiGg3_NOnfLDg/eks-automode-vs-karpenter));
- an Argo CD app-of-apps bootstrapping External Secrets, cert-manager, ExternalDNS, Gateway API and monitoring, reusing Project 7;
- OpenCost for cost visibility.

**Cost discipline:** this is the only project that costs money. Develop the modules against kind or LocalStack first. Run the cloud environment in short bursts and destroy it at the end of every session; a scheduled CI "nuke" job is a good backstop. Prefer spot nodes, a single NAT gateway (or VPC endpoints instead), and set billing budgets and alerts before the first `apply`. Check current control-plane and free-tier pricing yourself, because the research could not verify cloud prices. **Resume bullet:** "Provisioned EKS via OpenTofu with Pod Identity and Karpenter spot consolidation (cut node cost X%), fully GitOps-bootstrapped with Argo CD."

### Project 14 — Write a Kubernetes operator in Go

**Goal:** show software-engineering depth, which platform teams value. **Build:** a Kubebuilder operator for a meaningful CRD. Examples are a `PreviewEnvironment` that provisions a namespace, RBAC, quotas, NetworkPolicy and a CNPG database, or a `ScheduledScaler` that uses in-place resize. Include status conditions, finalizers, owner references, CEL validation or webhooks, envtest unit tests, e2e tests on kind in CI, metrics and leader election, and release it with signed images and a Helm chart. **Learn:** controller-runtime, level-triggered idempotent reconciliation, API versioning. CRDs and operators are now in both the CKA and CKAD curricula ([LF CKA](https://training.linuxfoundation.org/certification/certified-kubernetes-administrator-cka/)). **Cost:** $0. **Resume bullet:** "Authored a Go operator (CRD + webhooks) that provisions isolated preview environments in under 60 s; 80%+ envtest coverage, e2e-tested on kind in CI."

### Project 15 — Security-harden the cluster and enforce the supply chain

**Goal:** turn Project 6's signatures into enforcement, and add runtime defense. **Build:**

- Pod Security Admission `restricted` on app namespaces;
- an RBAC audit;
- Kyverno, Gatekeeper or native ValidatingAdmissionPolicy rules that require signed images, block `:latest` and enforce limits;
- SLSA provenance in CI and admission-time signature verification;
- Falco with Falcosidekick alerts;
- user namespaces, GA in 1.36 ([v1.36 release blog](https://kubernetes.io/blog/2026/04/22/kubernetes-v1-36-release/));
- a before-and-after kube-bench CIS report.

**kind tip:** Falco needs an eBPF-capable kernel, so run it on a Linux VM rather than Docker Desktop on a Mac. **Resume bullet:** "Enforced end-to-end supply-chain security (SBOM, keyless Cosign, SLSA provenance, admission verification) plus Falco runtime alerts; raised CIS benchmark pass rate from X% to Y%."

### Project 16 — Service mesh and SLO-gated progressive delivery

**Goal:** zero-trust east-west traffic and deployments that roll themselves back. **Build:** Istio ambient mode (ztunnel plus waypoints) with strict mTLS and L7 AuthorizationPolicy, Gateway API for north-south traffic, and an Argo Rollouts canary whose analysis queries Project 8's SLOs. Then ship a deliberately bad release and capture the automatic rollback. Istio is the stronger 2026 choice. In March 2026 ambient multicluster and the Gateway API Inference Extension reached beta ([CNCF](https://www.cncf.io/announcements/2026/03/25/istio-brings-future-ready-service-mesh-to-the-ai-era-with-new-ambient-multicluster-gateway-api-inference-extension-and-more/)). Linkerd's open-source project now publishes only edge releases. Its stable builds come from Buoyant Enterprise for Linkerd, which is free for individuals and companies under 50 employees ([Buoyant](https://www.buoyant.io/articles/how-linkerd-licensing-actually-works-apache-2-0-edge-releases-and-what-bel-pays-for)). Explain that nuance in your README if you use Linkerd. **Cost:** $0; ambient multicluster across two kind clusters is a stretch goal. **Resume bullet:** "Implemented zero-trust mTLS with Istio ambient and automated canaries with SLO-based rollback; a bad release was reverted in under N minutes without human action."

### Project 17 — Capstone: internal developer platform, with multi-cluster as a stretch

**Goal:** package everything above as a self-service product. **Build:**

- a Backstage catalog and a Software Template "golden path" that scaffolds a repo, CI and an Argo CD Application;
- Crossplane v2 namespaced composite resources exposing "app + Postgres + bucket" APIs ([Crossplane v2](https://docs.crossplane.io/v2.2/whats-new/));
- vCluster tenants with Kyverno guardrails;
- a measured "time to first deploy" for a new service.

For the fleet stretch, use Cluster API with the Docker provider to create a management cluster and two workload clusters. Add ApplicationSet cluster generators, Cilium Cluster Mesh, a Velero cross-cluster restore, and scheduled Chaos Mesh or Litmus GameDays. An optional AI-serving extension (KServe or vLLM with the Gateway API Inference Extension, CPU-only if you have no GPU) targets a real trend: **66% of organizations hosting GenAI models use Kubernetes for inference** ([CNCF](https://www.cncf.io/announcements/2026/01/20/kubernetes-established-as-the-de-facto-operating-system-for-ai-as-production-use-hits-82-in-2025-cncf-annual-cloud-native-survey/)). **Cost:** mostly $0, but plan on a machine with plenty of RAM; the research estimate is about 32 GB for the multi-cluster stretch. **Resume bullet:** "Built an internal developer platform (Backstage golden path → Crossplane-provisioned infra → Argo CD) taking a new service from template to production in under 10 minutes."

## Certifications follow the projects, not the other way around

All CNCF exams are valid for two years and include one retake. **CKA, CKAD and CKS cost $445 each**, are two-hour hands-on command-line exams on **Kubernetes v1.37**, and include two killer.sh simulator sessions. KCNA costs $250 and is a 90-minute multiple-choice exam ([LF CKA](https://training.linuxfoundation.org/certification/certified-kubernetes-administrator-cka/), [LF KCNA](https://training.linuxfoundation.org/certification/kubernetes-cloud-native-associate/)). The 2025 CKA refresh added Helm, Kustomize, Gateway API, CRDs/operators and CNI/CSI/CRI. Ignore third-party guides that still cite 1.29/1.30-era weights. The official page puts **troubleshooting at 30%** of the CKA. Your break/fix logs are direct exam preparation.

| Cert | Format and focus | Projects that prepare you | When |
|---|---|---|---|
| **KCNA** | MCQ: Fundamentals 44%, Orchestration 28%, App Delivery 16%, Architecture 12% | 1–3 | Optional, after the beginner tier, if you want an early credential |
| **CKAD** | Hands-on: config/security 25%, design 20%, deployment (Helm, Kustomize, canary) 20%, networking 20%, observability 15% ([LF CKAD](https://training.linuxfoundation.org/certification/certified-kubernetes-application-developer-ckad/)) | 1–5, 9, 16 | After the beginner tier |
| **CKA** | Hands-on: troubleshooting 30%, architecture/install (kubeadm, HA, Helm, CRDs) 25%, networking (Gateway API) 20%, workloads 15%, storage 10% | 2–5, 10, 11, 12 | After Project 12; the highest-value single cert for DevOps |
| **CKS** | Hands-on, **requires CKA**: supply chain 20%, microservice vulnerabilities 20%, runtime security 20%, cluster setup/hardening 15% each, system hardening 10% ([LF CKS](https://training.linuxfoundation.org/certification/certified-kubernetes-security-specialist/)) | 6, 10, 15, 16 | After Project 15 |

CKA and CKAD overlap heavily, so taking them back to back is efficient. Exam environments move to each new Kubernetes minor release within about 4–8 weeks, so practice on the current version. Prices were raised 10% in February 2025 ([Linux Foundation](https://www.linuxfoundation.org/ja-jp/news/new-certification-pricing-takes-effect-feb-4)), which means older guides quote outdated prices. Sales around Cyber Monday and KubeCon are common, so check for one before buying. Collecting all five core certs (adding KCSA) earns Kubestronaut status ([CNCF](https://www.cncf.io/blog/2026/10/27/over-500-golden-kubestronauts-the-evolving-standard-for-cloud-native-mastery/)). The research found no data on how much employers weigh certs against projects. Treat certs as a complement that gets past filters, and treat the portfolio as the evidence.

## Present three deep repos, not seventeen shallow ones

Recruiter and practitioner sources agree on one point: depth beats volume. "Your GitHub doesn't need 100 stars. It needs 3-4 projects that look like you built them for a real reason," and hiring managers spend about 30 seconds on a profile ([DevOpsBoys](https://devopsboys.com/blog/devops-engineer-github-profile-tips-2026)). A recruiting firm adds that a portfolio "doesn't need to be elaborate." Its recommended set is a Terraform-managed cluster with documented design decisions, a CI/CD pipeline with rollback and monitoring hooks, and a postmortem of a simulated incident ([Artech](https://www.artech.com/blog/devops-roles-2026-skills-resume-portfolio/)). This is advice from individual blogs and firms, not survey data, but it maps cleanly onto this roadmap. Pin three to six repos, for example:

- the evolving app plus its Helm chart (Projects 1–5);
- the GitOps platform repo with observability and DR (Projects 7, 8, 11);
- a specialty repo: the operator (Project 14), the Terraform/EKS stack (Project 13), or the IDP (Project 17).

Archive the rest or fold them into the main repo.

Each README should cover:

- the problem solved;
- an architecture diagram (Mermaid renders natively on GitHub; ASCII is fine);
- pinned prerequisites (kind v0.33.0, a digest-pinned 1.37 node image, Helm 4, the Gateway API version);
- a copy-paste quick start (`make up`);
- ADRs explaining choices such as Argo CD versus Flux or Sealed Secrets versus ESO;
- a "what broke and how I fixed it" log or postmortem;
- known limitations, such as local-path volumes being node-bound;
- cleanup and cost notes.

On the resume, use exact tool names, because AI screeners score generic labels like "cloud infrastructure" lower ([Artech](https://www.artech.com/blog/devops-roles-2026-skills-resume-portfolio/)). Follow the pattern *verb + exact tools + scope + honest lab metric*, and label the entries as personal or lab projects. Good lab metrics include CVEs blocked, deploy time, MTTR in drills, RTO/RPO, CPU requests saved and monthly cloud cost.

The mistakes sources cite most often are:

- forks with no commits of your own;
- pinned "learning-X" or tutorial-clone repos;
- repos with no description or README;
- vague commit messages like "fix";
- bullets without measurable outcomes;
- AI-generated resume text that sounds like every other candidate ([DevOpsBoys](https://devopsboys.com/blog/devops-engineer-github-profile-tips-2026); [Artech](https://www.artech.com/blog/devops-roles-2026-skills-resume-portfolio/)).

Kubernetes reviewers will also spot hard-coded secrets, `:latest` tags, missing probes or limits, and in 2026 especially, ingress-nginx, Promtail or `bitnami/*` images. Any of these signals a copied tutorial rather than considered engineering.

## Conclusion

The single biggest lever in this roadmap is continuity. Seventeen disconnected tutorials read as coursework. One application that gains persistence, routing, a chart, a pipeline, GitOps, SLOs, DR and finally a self-service platform reads as a system you have operated, and every resume bullet then points to evidence in the same repo. The 2026 tooling churn is an opportunity rather than a burden. The ingress-nginx → Gateway API migration in particular is a real problem that roughly half of production environments faced this year, and a written migration ADR is a talking point most candidates won't have.

Two practical caveats. First, kind and its ecosystem move fast: cloud-provider-kind is self-described alpha, the Gateway API version you find will differ from what any guide says, and kind has shipped breaking changes in nearly every recent release. Version pinning and a dated "tested with" table are therefore part of the deliverable, not decoration. Second, the evidence on what hiring managers value comes from vendor job boards and practitioner blogs, not rigorous surveys. Treat the specific percentages as directional, and let the job descriptions you are actually targeting decide which advanced project you build first.
