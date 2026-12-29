# Architecture review: governed AI on Google Cloud
## Scenario
An insurer wants employees to use an internal AI assistant for policy documentation and operational knowledge. Use synthetic documents and prompts in this portfolio. The architecture is not associated with any insurance company's systems, data or requirements.

## Design decisions and trade-offs
| Decision | Rationale | Remaining work |
|---|---|---|
| Private-node GKE Autopilot | Regional orchestration, standard Kubernetes API and reduced node management | Confirm authorized administrator access, enterprise Shared VPC, DNS, firewall and API reachability |
| Workload Identity | Avoid downloaded service account keys; scope permissions to intended workload | Separate node image-pull and CI identities; evaluate direct principal binding |
| Restricted namespace | Default-deny traffic and restricted Pod Security help reduce lateral movement | NetworkPolicy is additive, not a deny override; enforce via admission policy and test metadata reachability. Untrusted code requires a separate reviewed sandbox runtime/cluster |
| Application screening | Reject known injection patterns, redact recognized identifiers, use a server-owned system instruction | Model Armor and Sensitive Data Protection integrations, evaluations and human approvals; no claim of exhaustive detection |
| Local admission controls | Bound prompt size, request rate, concurrency and output tokens | Distributed budget/quotas keyed to authenticated tenant and app; billing export reconciliation |
| Immutable release | Test + scan container in CI | Publish scanned image by digest to Artifact Registry; sign/attest it and configure Binary Authorization policy. No automatic publisher is configured |
| Observability | Decision metadata + request ID + simple metrics, without raw prompt logging | Managed Service for Prometheus, Cloud Logging dashboard, alert routes, New Relic exporter and trace correlation |

## Migration and modernization roadmap (proposed)
1. Discover application inventory, data classification, dependencies, SLOs and support ownership.
2. Establish projects, environment separation, Shared VPC, organization policies, IAM groups and centralized log sinks. Map customer controls to evidence.
3. Pilot a stateless workload on GKE or Cloud Run using synthetic data. Choose Cloud Run for a simpler stateless deployment when cluster-level controls are unnecessary.
4. Integrate approved APIs and data providers. For asynchronous jobs choose Pub/Sub with idempotency and dead-letter handling; for transactional records consider Cloud SQL; for governed analytics consider BigQuery.
5. Add Harness release stages: test, Terraform plan/approval, build/scan, sign, promotion by digest, canary, SLO check and rollback. Configure New Relic/Cloud Monitoring dashboards and alerting.
6. Perform workload identity, egress, recovery, load and security tests before controlled production promotion.

## Deployment guardrails
The Terraform examples are reference infrastructure, not a turnkey enterprise landing zone; Terraform apply is billable and requires authorized project setup. Enable relevant Compute, GKE, IAM, Artifact Registry and optional Agent Platform APIs; review Terraform plan in an isolated project. Use a restricted authorized network CIDR and remote encrypted, access-controlled state. Enable Agent Platform IAM only for approved live usage. GKE nodes require a repository reader role assigned to the actual node identity. The CI publisher must be a separate scoped identity with federation, not a downloaded key.
The manifests use placeholder project/image values; replace them with the actual project, workload service account, and immutable image digest before applying. The demo Deployment has no external egress allowances and is ClusterIP-only. Port-forward for restricted development access. Do not apply the sandbox namespace as a claim of arbitrary-code isolation.
For live mode, configure approved DNS, GKE metadata server access and Gemini API egress according to the cluster dataplane; use a reviewed egress proxy or private Google API access and perimeter where appropriate. Inject gateway credentials via an approved Secret Manager integration. Configure corporate SSO/identity-aware authorization instead of relying on a shared key for multi-user production. Establish attestation policy, pod security admission and organization controls separately.

## SRE operating model (proposed, not measured)
- Initial service objectives: 99.9% monthly availability for approved requests; p95 gateway overhead under 200 ms excluding model latency. Validate with realistic load tests before adoption.
- Monitor request decisions, upstream failures, saturation, p95 end-to-end latency, policy blocks, and token usage. Metrics endpoint is local process data; add fleet aggregation and alerting.
- Incident response: isolate affected identity or workload, revoke access, stop live routing, preserve redacted audit metadata, investigate and validate recovery with synthetic tests.
- Rollback: deploy the last approved immutable image digest; run readiness/smoke checks, verify error rates and policy behavior; coordinate Terraform changes separately.
- Cost control: budget alerts notify but do not hard-cap cloud spend. Enforce a centralized request/token budget, reconcile billing export, set autoscaling bounds and alert on anomalous usage. Cloud resources must be intentionally destroyed or retained by policy; deletion protection requires an explicit change.

## Interview demo script
1. Show the architecture and explain the trust boundaries.
2. Submit a benign prompt; point to the explicit synthetic mode and request ID.
3. Submit a synthetic email; show redaction before provider dispatch.
4. Submit an instruction-override example; show the blocked decision and no model call.
5. Explain the per-process rate/concurrency limit, token cap and no silent fallback.
6. Show the deny-all namespace and restricted Deployment, then CI test/scan evidence.
7. Explain the gap from demo to a regulated production implementation: SSO, stronger detection, centralized budgets, private egress, testing and approvals.

## References
- [GKE Workload Identity Federation](https://cloud.google.com/kubernetes-engine/docs/concepts/workload-identity)
- [Kubernetes NetworkPolicy](https://kubernetes.io/docs/concepts/services-networking/network-policies/)
- [Gemini Enterprise Agent Platform announcement](https://cloud.google.com/blog/products/ai-machine-learning/introducing-gemini-enterprise-agent-platform)
- [Google Cloud product naming changes](https://docs.cloud.google.com/gemini/platform/name-changes)
- [Model Armor](https://cloud.google.com/security-command-center/docs/model-armor-overview)
- [Google Cloud architecture framework](https://cloud.google.com/architecture/framework)
