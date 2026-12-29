# ==============================================================================
# ARTIFACT REGISTRY
# Private Docker repository for storing hardened gateway container images.
# Container Analysis scanning is optional and may incur charges.
# ==============================================================================

resource "google_artifact_registry_repository" "gateway_registry" {
  location      = var.artifact_registry_region
  repository_id = "${var.prefix}-registry"
  description   = "Private Docker registry for Guardrail Gateway images"
  format        = "DOCKER"

  cleanup_policies {
    id     = "keep-last-10-releases"
    action = "KEEP"
    most_recent_versions {
      keep_count = 10
    }
  }

  cleanup_policies {
    id     = "delete-untagged-after-14d"
    action = "DELETE"
    condition {
      tag_state  = "UNTAGGED"
      older_than = "1209600s" # 14 days
    }
  }
}

# Image pulls use the GKE node identity, not the workload identity.
# Grant repository-scoped roles to the actual node and CI identities separately.
