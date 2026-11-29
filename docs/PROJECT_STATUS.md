# Project status — 29 November 2026

## Work already merged

Cursor PR #3 removed the previous operations layer; PR #4 added the EKS platform. PR #2 promoted the result to main on 27 November 2026. The main and dev file trees matched at the start of this review.

The project contains nine commerce services, local Compose backing services, EKS Terraform, Helm, Argo CD, External Secrets, Karpenter, Prometheus/Grafana configuration, security workflows, and deployment/runbook documentation.

The 27 November CI, Security, and Terraform workflow runs passed on main and dev. However, the image workflow skipped all nine builds, scans, SBOMs and pushes because its AWS role was unset. The agent explicitly reported that AWS plan/apply had not run. SonarQube and authenticated Terraform plans are conditional and must be checked at step level.

## Completion work in this review

- Build/scan/SBOM every image even without AWS; explicitly distinguish publication.
- Add a full Compose integration check covering checkout, refunds, failed-payment compensation, ownership, notifications and analytics.
- Run Helm and shell validation in CI.
- Supply the required state bucket ARN in the Terraform plan workflow.
- Record immutable dev image tags through a dedicated values file.
- Default production Argo CD to main and document dev-to-main release promotion.
- Create the data namespace before the dev database secret.
- Patch runtime image vulnerabilities exposed by the newly enabled scans: remove unused npm/Yarn, update Nginx/FastAPI, and apply distro security updates.
- Report missing SonarQube credentials explicitly; wait for its quality gate when configured.
- Restore payment-service Kafka auto-configuration after the Spring Boot 4 upgrade and add a database-backed application startup regression test. The first full-stack run exposed this runtime failure despite the earlier passing unit tests.

## Remaining account-specific work

No AWS resources are created by these changes. Before calling cloud deployment complete:

1. Configure and verify AWS roles, state bucket and KMS access; run a real plan from a runner that can reach the cluster API.
2. Review infrastructure cost and plan, then provision the chosen environment.
3. Delegate its DNS zone, provide data endpoints and Secrets Manager values, and publish all nine images to its ECR prefix.
4. Record the published SHA, sync Argo CD, and verify healthy pods, public checkout/refund/decline, and asynchronous consumers.
5. Verify metrics/alerts and scaling in the cluster. Karpenter scales nodes; HPA also needs a working metrics API. Public blackbox probing requires its exporter/probe configuration.
6. Configure production required reviewers and verify SonarQube credentials and quality gate if required.

The managed production databases, Redis and Kafka are external prerequisites, described in ADR 0002; Terraform does not provision them. Application schema synchronization and simulated payments remain demo limitations. Local uncommitted work could not be inspected because this session's terminal was unavailable.
