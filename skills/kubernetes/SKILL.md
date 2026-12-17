---
name: kubernetes
description: Use for Kubernetes - kubectl, manifests, moving resources between namespaces, volumes/PVCs, resizing disks, Deployments/StatefulSets.
---
Golden rule, before ANY `kubectl apply`: run `kubectl diff -f DIR` (or `-f file`). Every difference you did not make is a change someone made live in the cluster (env values, replicas, ConfigMap data): copy those live values into the manifest files first, so apply does not undo them. Run `kubectl diff -f DIR` again at the end: it must show nothing.

Kubernetes - moving or changing resources, in this order:
1. Inventory the source namespace (`kubectl get all` omits ConfigMaps, Secrets, PVCs): `kubectl api-resources --verbs=list --namespaced -o name | xargs -n1 kubectl get -n SRC -o name --ignore-not-found | grep -v -e event -e kube-root-ca`.
2. The live cluster wins over the files: for every ConfigMap/Deployment/Service in the manifests, compare live vs file (`kubectl get cm X -n SRC -o jsonpath='{.data}'` vs the yaml). Edit the manifest files to hold the LIVE values. Objects that exist only live (e.g. Secrets) are copied with kubectl (`kubectl get secret X -n SRC -o json | jq '.metadata={name:.metadata.name,namespace:"DST"}' | kubectl apply -f -`), never written into the repo with passwords.
3. Storage: `kubectl patch pv PV -p '{"spec":{"persistentVolumeReclaimPolicy":"Retain"}}'` BEFORE deleting any PVC or namespace. Then delete the old claim, clear `spec.claimRef` on the PV, and give the new PVC `volumeName: PV`.
4. Change the namespace in the files, `kubectl apply -f DIR`. Check pods Running, PVC Bound to the OLD PV, files still on the volume.
5. Diff old vs new namespace: same object names, same ConfigMap data. Only then delete the old namespace, and run `kubectl apply -f DIR` once more: it must report unchanged.

Kubernetes - growing a volume:
1. `kubectl get pvc,pv,sc -o wide`. If the StorageClass has `allowVolumeExpansion: true`, patch the PVC `spec.resources.requests.storage` up (never down) and wait for the PV/PVC capacity to change; some drivers need the pod restarted.
2. If expansion is not allowed: you may enable it on the StorageClass (`kubectl patch sc X -p '{"allowVolumeExpansion":true}'`), or create a new bigger PVC, copy the data with a one-off pod/Job mounting both, then point the workload at it. Set the old PV to Retain first.
3. StatefulSet `volumeClaimTemplates` are immutable: patch each PVC, then `kubectl delete sts X --cascade=orphan` and re-apply the manifest with the new size so pods are not killed.
4. Update the manifests in the repo to the new size, and check data is still there and pods are Running/Ready.
