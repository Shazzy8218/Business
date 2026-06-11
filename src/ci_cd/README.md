# CI/CD Configuration

## GitHub Actions

Copy `github_actions_pipeline.yml` to `.github/workflows/pipeline.yml` in your repository root.

### Required Secrets

| Secret | Description |
|--------|-------------|
| `AWS_ACCESS_KEY_ID` | AWS IAM access key for staging |
| `AWS_SECRET_ACCESS_KEY` | AWS IAM secret key for staging |
| `S3_BUCKET` | S3 bucket for staging Lambda packages |
| `AWS_ACCESS_KEY_ID_PROD` | AWS IAM access key for production |
| `AWS_SECRET_ACCESS_KEY_PROD` | AWS IAM secret key for production |
| `S3_BUCKET_PROD` | S3 bucket for production Lambda packages |
| `DASHBOARD_SSH_HOST` | Host for dashboard deployment |
| `DASHBOARD_SSH_USER` | SSH user for dashboard deployment |
| `DASHBOARD_SSH_KEY` | SSH private key for dashboard deployment |

### Environments

The pipeline uses GitHub Environments (`staging` and `production`). Create these in your repository settings:
- Settings → Environments → Add "staging" and "production"
- Add environment-specific secrets

### Triggering

- **Push to `develop`** — Runs tests only
- **Push to `main`** — Runs tests + deploys staging
- **Tag `v*.*.*`** — Runs tests + deploys production