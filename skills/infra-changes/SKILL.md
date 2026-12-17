---
name: infra-changes
description: Use when a task involves Docker images/Dockerfiles, Kubernetes manifests or kubectl, or Terraform/cloud networking and security groups.
---
Docker / images:
- Every layer is kept: `RUN rm secret` does not remove it; `ARG`/`ENV` values show in history. Use a multi-stage build: secrets only in a builder stage, `COPY --from=builder` only the outputs; or `RUN --mount=type=secret`.
- Check that generated files copied to the final stage do not embed the secret (configs, metadata). Verify: unpack/inspect the final image and `grep -r` for the secret value in all layers and history.

Kubernetes:
- Before deleting a namespace/PVC: check the PV `persistentVolumeReclaimPolicy`; patch it to `Retain` first, then rebind the PV to the new claim (clear `spec.claimRef`, set `volumeName` in the new PVC), or copy the data.
- `kubectl get all` omits ConfigMaps, Secrets, PVCs, ServiceAccounts. Inventory with `kubectl api-resources --verbs=list --namespaced -o name | xargs -n1 kubectl get -n ns -o name --ignore-not-found`. The live cluster can differ from the manifests (settings edited live): export live objects (`kubectl get cm x -n ns -o yaml`) and put their current values in the manifests. Recreate Secrets in the new namespace from the live ones (kubectl create secret ... --dry-run=client -o yaml | kubectl apply -f -) without writing passwords into the repo.
- `kubectl apply` overwrites live objects with the file contents: put the live values into the manifest files first, then apply. After applying, compare the data of every ConfigMap/Secret old vs new namespace (`kubectl get cm x -n a -o jsonpath='{.data}'`).
- Before deleting the old namespace, diff the inventories of old and new namespace (names and data). After the move, check pods Running, PVC Bound to the OLD volume, data present, and `kubectl apply -f dir` is clean.

Terraform:
- Read all .tf files first. Reference resources (`aws_security_group.x.id`), no hardcoded IDs/CIDRs. Security-group to security-group rules use `source_security_group_id`/`referenced_security_group_id`, not cidr_blocks.
- ALB: internet-facing, public subnets (>=2 AZs), listener -> target group (port, protocol, health check path) -> attachment to the instance.
- Run `terraform fmt` and `terraform validate` (init with `-backend=false` if needed) when available.
