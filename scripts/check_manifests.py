"""Static portfolio invariants; not a substitute for Kubernetes admission tests."""
from pathlib import Path
import yaml
root = Path(__file__).resolve().parents[1]
docs = [d for p in (root / "k8s").rglob("*.yaml") for d in yaml.safe_load_all(p.read_text()) if d]
sandbox = [d for d in docs if d["kind"] == "NetworkPolicy" and d["metadata"]["namespace"] == "ai-sandbox"]
assert sandbox and all(not d["spec"].get("egress") and not d["spec"].get("ingress") for d in sandbox)
deployment = next(d for d in docs if d["kind"] == "Deployment")
spec = deployment["spec"]["template"]["spec"]
assert spec["automountServiceAccountToken"] is False
container = spec["containers"][0]
assert container["securityContext"]["readOnlyRootFilesystem"]
assert container["securityContext"]["allowPrivilegeEscalation"] is False
assert "ALL" in container["securityContext"]["capabilities"]["drop"]
assert {"name": "MODE", "value": "demo"} in container["env"]
print(f"Static policy checks passed ({len(docs)} Kubernetes documents).")
