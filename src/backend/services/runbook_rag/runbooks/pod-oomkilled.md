# Pods OOMKilled

## Symptoms

Pods restart with reason `OOMKilled` (exit code 137), often right after a deploy or a
traffic spike. `kubectl describe pod` shows `Last State: Terminated, Reason: OOMKilled`.

## Diagnose

1. Compare the container's memory limit with its real use:
   `kubectl top pod <pod> --containers` and the `container_memory_working_set_bytes` metric.
2. Check whether the new release changed caches, batch sizes or JVM/Node heap flags.
3. Look for a leak: working set that climbs steadily between restarts.

## Fix

- A release regression: roll back with `kubectl rollout undo deployment/<name>`.
- A limit that is simply too low: raise `resources.limits.memory` and set the request to
  the observed p95 so the scheduler places the pod sensibly.
- For JVM services, set `-XX:MaxRAMPercentage=75` so the heap respects the container limit.
