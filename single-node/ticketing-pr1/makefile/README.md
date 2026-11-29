# Ticketing project Makefile

This directory contains convenience targets for the `ticketing-pr1` project. Run
Make from this directory or pass the Makefile path from the project root; paths
are resolved relative to the Makefile.

```bash
cd single-node/ticketing-pr1/makefile
make help
```

To run it from the project root instead:

```bash
make -f makefile/Makefile help
```

## Common targets

| Target | What it does |
| --- | --- |
| `up` | Build and start the app with Docker Compose |
| `down` | Stop Compose services and keep the database volume |
| `destroy` | Stop services and remove the database volume and its data |
| `build`, `rebuild` | Build images, with or without the build cache |
| `ps`, `logs` | Inspect Compose services and follow logs |
| `backend-test` | Run backend pytest tests (requires pytest in the active Python environment) |
| `k8s-apply` | Apply project Kubernetes manifests |
| `k8s-status`, `k8s-delete` | Inspect or remove resources in the `ticketing` namespace |

Override the Kubernetes namespace with `NAMESPACE`, for example:

```bash
make k8s-status NAMESPACE=ticketing
```

Before `k8s-apply`, create the Secrets described in
[`../k8s/k8s.md`](../k8s/k8s.md). The target does not create or manage secret
values. Kubernetes targets require a configured `kubectl` context. Compose
targets require Docker Compose.
