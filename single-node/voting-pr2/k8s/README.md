# Voting workload selectors

Set `metadata.namespace: voting-pr2` on every Deployment, StatefulSet, and Service. Use the same `app` value in the Pod template, its controller selector, and its Service selector.

| Workload | `spec.template.metadata.labels.app` | `spec.selector.matchLabels.app` | Service `spec.selector.app` |
| --- | --- | --- | --- |
| `db` StatefulSet | `db` | `db` | `db` |
| `redis` StatefulSet | `redis` | `redis` | `redis` |
| `vote` Deployment | `vote` | `vote` | `vote` |
| `result` Deployment | `result` | `result` | `result` |
| `worker` Deployment | `worker` | `worker` | No Service |

For example, use these fields in the `db` StatefulSet:

```yaml
metadata:
  name: db
  namespace: voting-pr2
spec:
  selector:
    matchLabels:
      app: db
  template:
    metadata:
      labels:
        app: db
```

Use the matching selector in Service `db`:

```yaml
metadata:
  name: db
  namespace: voting-pr2
spec:
  selector:
    app: db
```
