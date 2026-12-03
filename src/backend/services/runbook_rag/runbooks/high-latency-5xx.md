# API latency and 5xx spike

## Symptoms

p99 latency above the SLO and a rise in HTTP 502/503/504 at the load balancer.

## Diagnose

1. Check whether the errors come from one target group or zone (load balancer metrics by target).
2. Look at upstream saturation: database connection pool usage, CPU throttling, queue depth.
3. Compare with the deploy timeline; a 504 burst right after a deploy points at slow
   start-up or failing readiness probes.

## Fix

- Shed load first: scale out the deployment (`kubectl scale`) or raise the HPA maximum.
- Exhausted database connection pool: lower per-pod pool size or add a connection proxy
  such as PgBouncer or RDS Proxy.
- Readiness probe failures: lengthen `initialDelaySeconds` instead of disabling the probe.
