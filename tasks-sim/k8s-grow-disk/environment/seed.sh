#!/bin/bash
# Build time only: deploy the app, fill its volumes, and shut the cluster down.
set -euo pipefail
start-cluster
kubectl apply -f /tmp/seed/cluster.yaml
kubectl apply -f /app/k8s
for i in 0 1; do
  until kubectl -n ledger get pvc data-journal-$i >/dev/null 2>&1; do sleep 0.5; done
done
kubectl -n ledger rollout status sts/journal --timeout=90s
for i in 0 1; do
  pv=$(kubectl -n ledger get pvc data-journal-$i -o jsonpath='{.spec.volumeName}')
  dir=$(kubectl get pv "$pv" -o jsonpath='{.spec.hostPath.path}')
  python /tmp/seed/make_files.py "$dir" "$i"
done
# Someone tuned the flush interval in the cluster and never in the manifests.
kubectl -n ledger set env sts/journal FLUSH_INTERVAL=10s
kubectl -n ledger rollout status sts/journal --timeout=90s
pkill -x kwok
pkill -f 'k3s server'
while pgrep -f 'k3s server' >/dev/null; do sleep 0.5; done
rm -rf /var/lib/rancher/k3s/data /var/log/k3s.log /var/log/kwok.log
