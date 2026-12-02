# Pipeline

Workflows live in `.github/workflows`. Dependabot updates are in `.github/dependabot.yml`.

## CI

`ci.yaml` runs one matrix leg per service.

| Service | Lint | Test |
| --- | --- | --- |
| api-gateway, auth, catalog, order, inventory, web-app | `tsc --noEmit` | npm workspace test |
| payment-service | Maven compile | Maven test |
| notification-service, analytics-service | `compileall` | pytest |

Node legs install the workspace from the repository root. Python legs install that service's `requirements.txt`.

CI also builds and starts the entire Compose stack, checks gateway/web health, and exercises registration, login, order ownership, successful checkout, captured payment, Kafka notifications, analytics, cancellation/refund, and declined-payment compensation. Helm lint/render and shell validation run in a separate job. These checks require no AWS credentials.

## Security

`security.yaml` runs four jobs:

- Gitleaks over the git history
- SonarQube when both `SONAR_TOKEN` and `SONAR_HOST_URL` are set, waiting for its quality gate; otherwise the summary explicitly reports that it did not run
- Trivy filesystem scan for vulnerabilities, misconfiguration, and secrets
- Checkov with `config/policies/checkov.yaml`, including the custom ECR scan check

## Build and push

`build-push.yaml` builds each service from the same Dockerfile and context as `compose.yml`.

| Service | Dockerfile | Context |
| --- | --- | --- |
| TypeScript services | `services/Dockerfile.typescript` | repository root, build-arg `SERVICE` |
| web-app | `services/web-app/Dockerfile` | repository root, build-arg `VITE_API_URL` when set |
| payment-service | `services/payment-service/Dockerfile` | `services/payment-service` |
| notification-service, analytics-service | service Dockerfile | repository root |

The job assumes `AWS_ECR_PUSH_ROLE_ARN` with GitHub OIDC. It scans the image with Trivy, writes an SPDX SBOM, and pushes the commit SHA. Immutable repositories keep an existing tag instead of overwriting it. Without the role secret it still builds every image, runs Trivy, and produces SBOM artifacts; only AWS login and publication are skipped. The job summary explicitly reports whether publication occurred.

## Terraform

`terraform.yaml` runs `terraform fmt -check`, `init -backend=false`, and `validate` for bootstrap, every module, and both environment roots.

On a pull request it plans dev and production with the OIDC plan role. The plan is skipped when `AWS_TERRAFORM_ROLE_ARN`, `TF_STATE_BUCKET`, or `TF_DOMAIN` is empty. The backend config sets `use_lockfile = true`.

## Deploy

`deploy.yaml` accepts `dev` or `production` and uses the matching GitHub environment. Configure required reviewers on the production environment in repository settings. It records a full 40-character commit SHA in `values-dev.yaml` or `values-production.yaml` on `dev`.

Development Argo CD tracks `dev`; production tracks `main`. For production, open a `dev` → `main` PR, wait for CI/security/Terraform checks, then merge. The workflow summary calls out this required promotion. A tag update pushed with `GITHUB_TOKEN` does not start other push workflows; the production PR is where checks must run.

The workflow validates tag syntax. The operator must first verify that all nine images exist with that SHA in the target ECR repositories; a green build without publication does not meet this requirement.

Trigger it with the image tag that the build workflow pushed, usually the commit SHA.
