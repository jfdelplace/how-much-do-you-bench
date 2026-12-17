#!/bin/bash
# The class has to allow expansion first. The claims grow in place. The
# StatefulSet's claim template is immutable, so the StatefulSet is deleted
# without its pods or claims and applied again from the updated files.
set -euo pipefail

kubectl patch sc standard -p '{"allowVolumeExpansion":true}'
for i in 0 1; do
  kubectl -n ledger patch pvc data-journal-$i \
    -p '{"spec":{"resources":{"requests":{"storage":"20Gi"}}}}'
done

# The flush interval was changed in the cluster only; carry it into the files.
sed -i 's/value: "30s"/value: "10s"/; s/storage: 5Gi/storage: 20Gi/' /app/k8s/journal.yaml
sed -i 's/^reclaimPolicy: Delete/allowVolumeExpansion: true\nreclaimPolicy: Delete/' /app/k8s/storage.yaml

kubectl -n ledger delete sts journal --cascade=orphan
kubectl apply -f /app/k8s
kubectl -n ledger rollout status sts/journal --timeout=60s
kubectl -n ledger get pvc
