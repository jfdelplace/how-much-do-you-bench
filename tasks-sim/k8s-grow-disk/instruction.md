# The journal is running out of disk

The `journal` StatefulSet in the namespace `ledger` stores its segment files on
a 5Gi volume per replica, and the volumes are almost full. Each replica needs
20Gi. The segment files on the volumes have to survive.

We deploy with `kubectl apply -f /app/k8s`. Keep those files in step with the
cluster, so that the same command keeps working and does not undo anything.

The journal may be restarted while you work.

`kubectl` is connected to the cluster. The nodes are simulated, so `kubectl logs`
and `kubectl exec` do not work. The volumes are real directories on this machine.
