# Accounts-Generator

Accounts-Generator is an automated Steam and iCloud generator framework that uses request-based generation flows and integrates with an HCaptcha Enterprise captcha solver.

## What it does

- Automates Steam account generation using a request-based generator.
- Manages iCloud / Hide My Email generation workflows.
- Uses HCaptcha Enterprise solver integration for captcha solving.
- Stores application data in a local SQLite database.

## Public release notes

This repository has been cleaned for public distribution:

- Private database files and account credentials have been removed.
- API keys and cookie data have been replaced with placeholders.
- Absolute local paths have been replaced with repo-relative configuration.

## Setup

1. Clone the repository.
2. Install dependencies from `pyproject.toml`.
3. Provide required secrets via environment variables or `config.yaml` placeholders.

## Configuration

### Captcha solver

Update `config.yaml` with your own solver credentials:

```yaml
captcha_solver:
  active: onyx
  onyx:
    api_key: YOUR_ONYX_API_KEY
  mydisct:
    api_key: YOUR_MYDISCT_API_KEY
```

### Proxy credentials

If the generator uses proxy services, set the following environment variables for secure operation:

- `OXYLAB_USERNAME`
- `OXYLAB_PASSWORD`
- `SUBORBIT_USERNAME`
- `SUBORBIT_PASSWORD`
- `SUBORBIT_USERNAME_PREFIX`

## Important

This repository no longer includes any private accounts, cookies, or local database exports. You must provide your own credentials and run-time data.

## License

This repository is provided as-is for educational and automation purposes. Use responsibly and in accordance with service terms.
