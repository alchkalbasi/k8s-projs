"""Run offline with kubectl, PyYAML and kubernetes-validate."""
from pathlib import Path
import subprocess
import sys

import kubernetes_validate
import yaml

root = Path(__file__).resolve().parent
version = sys.argv[1] if len(sys.argv) > 1 else "1.32.0"


def check(resource, source):
    try:
        kubernetes_validate.validate(resource, version, strict=True)
    except Exception:
        print(f"Failed in {source} ({resource['kind']})", file=sys.stderr)
        raise


for directory, namespace, replicas in [
    ("base", "demo", 2),
    ("overlays/dev", "demo-dev", 1),
    ("overlays/scaled", "demo-scaled", None),
]:
    rendered = subprocess.check_output(["kubectl", "kustomize", str(root / directory)])
    docs = list(yaml.safe_load_all(rendered))
    by_kind = {doc["kind"]: doc for doc in docs}
    for doc in docs:
        check(doc, directory)
        if doc["kind"] != "Namespace":
            assert doc["metadata"]["namespace"] == namespace
    assert by_kind["Namespace"]["metadata"]["name"] == namespace
    deployment = by_kind["Deployment"]["spec"]
    pod = deployment["template"]["spec"]
    service = by_kind["Service"]["spec"]
    assert service["selector"] == deployment["template"]["metadata"]["labels"]
    assert service["ports"][0]["targetPort"] == pod["containers"][0]["ports"][0]["name"]
    assert pod["serviceAccountName"] == by_kind["ServiceAccount"]["metadata"]["name"]
    assert pod["volumes"][0]["configMap"]["name"] == by_kind["ConfigMap"]["metadata"]["name"]
    assert deployment.get("replicas") == replicas
    if replicas is None:
        assert by_kind["HorizontalPodAutoscaler"]["spec"]["scaleTargetRef"]["name"] == by_kind["Deployment"]["metadata"]["name"]
        assert by_kind["PodDisruptionBudget"]["spec"]["selector"] == deployment["selector"]
    print(f"{directory} passed ({len(docs)} resources)")

examples = sorted((root / "examples").glob("*/*.yaml"))
custom = 0
for path in examples:
    resource = yaml.safe_load(path.read_text())
    if path.parent.name == "extensions":
        assert resource["apiVersion"] and resource["kind"] and resource["metadata"]["name"]
        custom += 1
    else:
        check(resource, path)
print(f"{len(examples) - custom} built-in examples passed. {custom} custom resources parsed only.")
