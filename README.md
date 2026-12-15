# Final Project

An exercise to put to practice software development teamwork, subsystem communication, containers, deployment, and CI/CD pipelines. See [instructions](./instructions.md) for details.

## CI/CD setup

[Web App CI/CD](.github/workflows/web-app-ci.yml) checks `web-app/`. [ML Service CI/CD](.github/workflows/ml-service-ci.yml) checks `machine-learning-client/`. Each service needs a `Dockerfile`, a Python 3.12 `Pipfile` and `Pipfile.lock`, and a `tests/` directory. Add Black, Pylint, pytest, and coverage as development dependencies for each service.

Both workflows run on pull requests targeting `main` and on pushes to `main`. They always lint the workflow files. Once a service adds Python code, a Dockerfile, dependency files, or a tests directory, its full layout is required and the pipeline runs service lint, tests, the 80% coverage check, and the Docker build. Until then, the workflow summary reports those steps as skipped. Image publishing and deployment run only on pushes to `main` once enabled. Enabling releases on `main` also makes a missing service fail the workflow.

| GitHub Actions setting | Value |
| --- | --- |
| Variable `DOCKERHUB_USERNAME` | Docker Hub account that can push both images |
| Variables `DOCKERHUB_WEB_IMAGE` and `DOCKERHUB_ML_IMAGE` | Image repositories in `namespace/repository` form, without tags |
| Variables `DO_WEB_APP_ID` and `DO_ML_APP_ID` | IDs of the separate DigitalOcean App Platform apps for the web service and analysis worker |
| Secret `DOCKERHUB_TOKEN` | Docker Hub access token with permission to push |
| Secret `DIGITALOCEAN_ACCESS_TOKEN` | DigitalOcean access token with permission to deploy both apps |
| Variable `ENABLE_RELEASES` | Set to `true` once Docker Hub is configured |
| Variable `ENABLE_DEPLOYMENTS` | Set to `true` once both DigitalOcean apps are configured |

1. Create both Docker Hub repositories, configure the Docker Hub variables and token, and enable releases. The next successful push to `main` publishes both images with the commit SHA and `main` tags.
2. Create the DigitalOcean Apps from their respective Docker Hub images using the `main` tags. Configure the web image as a web service and the analysis image as a background worker. Give both apps access to the same MongoDB instance and configure registry access if the images are private.
3. Set the app IDs and DigitalOcean token, then enable deployments. Each successful push to `main` now publishes the image and waits for its app to redeploy.

## Run the web app tests

From `web-app/`, use Python 3.12 and Pipenv.

```sh
pipenv sync --dev
pipenv run playwright install chromium
pipenv run python -m pytest tests
```

On Linux, use `pipenv run playwright install --with-deps chromium` if Chromium's system dependencies are missing. The browser tests use a local Flask server with mocked MongoDB collections and analysis responses.
