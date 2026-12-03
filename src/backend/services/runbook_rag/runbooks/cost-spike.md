# Unexpected cloud cost spike

## Symptoms

The daily cost anomaly alert fires: spend is above the forecast band for a service or account.

## Diagnose

1. Break the spike down by service, region and usage type in Cost Explorer (AWS),
   Billing reports (GCP) or Cost Management (Azure).
2. Common causes: NAT gateway data processing, cross-AZ traffic, forgotten GPU or large
   instances, log ingestion growth, and unattached EBS volumes or snapshots.
3. Match the start time with deploys and autoscaling events.

## Fix

- Stop or rightsize idle instances; delete unattached volumes after a final snapshot.
- Route S3 and DynamoDB traffic through VPC gateway endpoints to cut NAT charges.
- Add a budget alert on the account so the next spike pages someone the same day.
