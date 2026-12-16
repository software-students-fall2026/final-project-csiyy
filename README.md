
[![Web App CI/CD](https://github.com/software-students-fall2026/final-project-csiyy/actions/workflows/web-app-ci.yml/badge.svg?branch=main)](https://github.com/software-students-fall2026/final-project-csiyy/actions/workflows/web-app-ci.yml)

[![ML Service CI/CD](https://github.com/software-students-fall2026/final-project-csiyy/actions/workflows/ml-service-ci.yml/badge.svg?branch=main)](https://github.com/software-students-fall2026/final-project-csiyy/actions/workflows/ml-service-ci.yml)

# Plant Garden 🌱

# Description

We created Plant Garden, a web application that helps users better understand their plants and their care needs. Users can create a plant profile by entering information about their plant, including its species, watering schedule, sunlight exposure, fertilizer usage, and any health concerns.

Users can then submit a picture of their plant's leaves for analysis. Our machine learning client combines K-Means clustering with spatial image analysis to identify dominant leaf colors, additional discoloration, and patterns such as brown edges and black spots. The Care Guide displays the uploaded photograph, detected conditions, individual health status indicators, and corresponding plant care recommendations. Multiple conditions can be displayed simultaneously.

# Live Deployment

The app is deployed on DigitalOcean: https://starfish-app-x6p8t.ondigitalocean.app

# Team

- [Yasmine Ksiyer](https://github.com/yasminek27)
- [Sofia Matari](https://github.com/sofia-matari)
- [Yazid Alhamed](https://github.com/Dizay-53)
- [Coco Ke](https://github.com/LefeiKe)
- [Isha Zaheer](https://github.com/izz04)

# Containers

Our application consists of 3 main components:

- **Machine Learning Client**: A Python-based background service that uses Pillow, NumPy, and scikit-learn to process plant images through K-Means clustering, connected-component analysis, and spatial discoloration detection. It supports multiple-condition classification and uses PyMongo to retrieve pending analysis requests and store results in MongoDB.
- **Web App**: A Flask-based interface where users can create accounts, enter information about their plants, submit photos, and view plant health results and care recommendations.
- **MongoDB Database**: A database using MongoDB that stores uploaded plant photos, registered user accounts, analysis results, and plant care information.

The web application is served through Gunicorn using a threaded worker configuration to support concurrent requests for page assets, uploaded photographs, analysis results, and care recommendations.

## Docker Hub Images

- **Web App**: [dizay53/plant-garden-web](https://hub.docker.com/r/dizay53/plant-garden-web)
- **Machine Learning Client**: [dizay53/plant-garden-ml](https://hub.docker.com/r/dizay53/plant-garden-ml)
- **MongoDB**: [Official MongoDB Image](https://hub.docker.com/_/mongo)

# Prior to Configuration

**Make Sure**:

- [***Docker Desktop***](https://www.docker.com/products/docker-desktop/) is installed on your device.
- You have [***Git***](https://git-scm.com/install/) installed.
- You have a ***webcam*** or an existing photo of your plant.
- Docker Desktop is open and running.

Python and MongoDB do not need to be installed separately since they are included in the Docker containers.

# Instructions to Configure

1. Clone the repository.

```bash
git clone https://github.com/software-students-fall2026/final-project-csiyy.git
```

2. Move into the directory.

```bash
cd final-project-csiyy
```

3. Open Docker Desktop and make sure it is running.

4. Create a copy of the `.env.example` file in the root directory and rename it `.env`.

5. Generate a Flask secret key to securely manage user sessions and display registration success and error messages.

```bash
docker run --rm python:3.12-slim python -c "import secrets; print(secrets.token_hex(32))"
```

Copy the generated secret key into your `.env` file.

Your `.env` file should contain:

```env
SECRET_KEY=your-generated-secret-key
```

Do not commit your `.env` file or secret key to GitHub. Docker Compose will automatically read the secret key from the `.env` file and configure the MongoDB connection.

6. Compose the containers and build the application.

```bash
docker compose up --build -d
```

7. Make sure the containers are running.

```bash
docker compose ps
```

8. Populate the database with the leaf color descriptions and plant care recommendations.

```bash
docker compose exec web-app python -m seed.seed_leaf_colors
```

You should see the following message:

```text
Seeded 6 leaf colors into final-project.leaf_colors
```

9. Verify that the starter data has been imported successfully.

```bash
docker compose exec mongodb mongosh final-project --eval "db.leaf_colors.countDocuments()"
```

The expected output is `6`.

10. To create an account and start using the app, go to http://localhost:5001/login.

## Machine Learning Client

The machine learning client starts automatically when the application is launched using Docker Compose.

```bash
docker compose up --build -d
```

The client continuously checks MongoDB for pending analysis requests, processes uploaded plant photos, and stores the dominant leaf color, additional detected colors, discoloration patterns, and analysis status in the database.

To monitor the machine learning client, run:

```bash
docker compose logs -f machine-learning-client
```

When the service starts successfully, the following message appears:

```text
INFO:__main__:ML worker started
```

# Instructions for the Web App

1. Go to http://localhost:5001/login in your web browser.
2. If you are a new user, click **Create an account** and register with a username, email, and password.
3. Enter your login credentials and click **Log In**.
4. Once logged in, you will be directed to the garden page.
5. Enter your plant's name and species.
6. Select whether your plant is located indoors or outdoors.
7. Enter information about your plant's watering schedule, sunlight exposure, and fertilizer usage.
8. Select any health concerns you have noticed about your plant.
9. Click **Continue to Plant Scanner**.
10. Submit a picture of your plant's leaves for analysis.
11. A waiting screen will appear while the image is being analyzed.
12. Once the analysis is complete, the Care Guide displays the uploaded photograph, dominant leaf color, additional findings, individual health status indicators, and recommended care tips.

Sign in to upload, view, or delete a photo or view its analysis result. Only the uploading account can access the photo and result. Photos uploaded before ownership was recorded are inaccessible. The server accepts JPEG, PNG, and WebP images up to 10 MB and 20 megapixels.

# Machine Learning

Our machine learning client combines K-Means clustering with spatial image analysis to identify leaf colors and discoloration patterns.

## Image Preprocessing

The image loader supports JPEG, PNG, and WebP images. Images are converted to RGB and resized before analysis to reduce computational cost.

## Color Analysis

K-Means clustering identifies dominant colors in the photograph. The algorithm calculates the percentage of each recognized color and determines the dominant leaf color. Significant additional yellow or brown coloration may also be reported.

The following leaf colors are supported:

- Dark green
- Pale or light green
- Yellow
- Brown

## Spatial Pattern Detection

The algorithm uses pixel color masks and spatial analysis to identify two additional discoloration patterns:

- **Brown edges or tips:** Detected by examining brown coloration along estimated leaf boundaries and its contact with surrounding leaf tissue.
- **Black spots:** Detected using connected-component analysis, surrounding leaf tissue, aspect ratio, fill ratio, and circularity measurements to distinguish compact dark regions from elongated markings.

## Multiple-Condition Analysis

The application supports multiple findings within a single photograph. For example, a plant may have yellow leaves with black spots or green leaves with brown edges.

The Care Guide displays:

- The original uploaded photograph
- The dominant leaf color
- Additional detected colors and discoloration patterns
- Individual health status indicators
- Corresponding plant care recommendations

The ML worker continuously checks MongoDB for pending analysis requests, retrieves the corresponding photos, and stores the analysis results in the database.

## Limitations

Classification results are estimates based on visible colors and spatial patterns rather than diagnoses of specific plant diseases.

The current algorithm does not account for plant species or user-provided plant care information. It does not fully separate leaves from their surroundings, so lighting, shadows, complex backgrounds, overlapping leaves, and natural leaf coloration may affect accuracy. Both false-positive and false-negative results are possible.

For best results, photograph the plant's leaves in even lighting against a plain background. These limitations are also communicated to users through a disclaimer on the Care Guide page.

# Database

Our app uses **MongoDB 8.0** to store uploaded plant photos, registered user accounts, analysis results, and plant care information.

We have split our database into 4 collections:

| Collection | Purpose |
|---|---|
| `photos` | Stores uploaded plant photos and their metadata. |
| `users` | Stores registered usernames, emails, and securely hashed passwords. |
| `results` | Stores the dominant leaf color, additional colors, detected discoloration patterns, and analysis status. |
| `leaf_colors` | Stores leaf color descriptions, plant health information, and care recommendations. |

When a user uploads a photo, the image is stored in the `photos` collection and a pending analysis record is created in the `results` collection.

The analysis record can have one of three statuses: `pending`, `done`, or `failed`.

Completed analysis records include the following classification fields:

| Field | Purpose |
|---|---|
| `leaf_color` | Primary classification retained for backward compatibility. |
| `base_color` | Dominant leaf color identified through K-Means clustering. |
| `additional_colors` | Additional significant leaf colors. |
| `patterns` | Detected spatial discoloration patterns. |

The six existing leaf color reference records are reused to provide descriptions and recommendations for multiple detected conditions. No additional database seeding is required for this feature when the six reference records are already present.

MongoDB runs in its own Docker container using the official MongoDB image from Docker Hub. A Docker named volume called `mongo-data` provides persistent database storage.

## Starter Data

The `leaf_colors` collection contains the information needed to display plant health descriptions and care recommendations.

The starter data is located in `web-app/seed/leaf_colors.json` and is imported using the `seed_leaf_colors.py` script.

To import the starter data, run:

```bash
docker compose exec web-app python -m seed.seed_leaf_colors
```

The database contains the following leaf color categories:

| Leaf Color | Health Status |
|---|---|
| Dark green | Healthy |
| Pale green | Warning |
| Yellow | Warning |
| Brown | Critical |
| Brown edges or tips | Warning |
| Black spots | Critical |

Each entry contains a description of what the leaf color may indicate and recommended care tips.

All six leaf color categories are supported by the machine learning client.

# Environment Variables

| Variable | Value | Purpose |
|---|---|---|
| `MONGO_URI` | `mongodb://mongodb:27017/` | MongoDB connection address configured through Docker Compose. |
| `MONGO_DB` | `final-project` | Default name of the database. |
| `SECRET_KEY` | Randomly generated key | Secures Flask sessions and enables flash messages. |

An example configuration file called `.env.example` is provided in the root directory of the repository.

Each developer must create their own `.env` file and generate a secret key by following the configuration instructions above.

The actual `.env` file is excluded from version control through `.gitignore`.

Any private deployment credentials and required secret configuration instructions will be provided securely to the course administrators by the submission deadline.

# Workflows

We use separate CI/CD workflows to build and test the web application and machine learning client.

| Workflow | File | Purpose |
|---|---|---|
| Web App CI/CD | `web-app-ci.yml` | Builds and tests the Flask web application. |
| ML Service CI/CD | `ml-service-ci.yml` | Builds and tests the machine learning client. |
| Python Container Pipeline | `python-container-pipeline.yml` | Reusable workflow for formatting, linting, testing, code coverage, container builds, and deployment. |

The workflows use Black to check Python formatting, Pylint to check code quality, and pytest to run automated tests.

Both subsystems are required to maintain at least 80% test coverage.

On every push to `main`, each workflow also publishes its image to Docker Hub (tagged `main` and with the commit SHA) and deploys it to DigitalOcean App Platform.

# Testing

## Web App

To install the development dependencies:

```bash
docker compose exec web-app pipenv install --system --dev --deploy
```

To run the web application unit tests:

```bash
docker compose exec web-app python -m pytest -v --ignore=tests/test_page_flow.py
```

To check test coverage:

```bash
docker compose exec web-app coverage run --source=. --omit='tests/*' -m pytest --ignore=tests/test_page_flow.py
docker compose exec web-app coverage report --fail-under=80
```

To check Python formatting:

```bash
docker compose exec web-app black --check .
```

To check code quality:

```bash
docker compose exec -e PYTHONPATH=/app web-app pylint --recursive=y .
```

## Browser page-flow tests

From `web-app/`, use Python 3.12 and Pipenv:

```bash
pipenv sync --dev
pipenv run playwright install chromium
pipenv run python -m pytest tests/test_page_flow.py
```

On Linux, use `pipenv run playwright install --with-deps chromium` if Chromium requires system packages. These tests start Flask locally and use mocked MongoDB collections.

## Machine Learning Client

From the `machine-learning-client/` directory, install the dependencies:

```bash
pipenv sync --dev
```

To run the unit tests:

```bash
pipenv run python -m pytest tests
```

To check test coverage:

```bash
pipenv run coverage run --source=. --omit='tests/*' -m pytest tests
pipenv run coverage report --fail-under=80
```

To check Python formatting:

```bash
pipenv run black --check .
```

To check code quality:

```bash
pipenv run pylint --recursive=y .
```

# To Stop the App

To stop the running containers:

```bash
docker compose down
```

The data stored in MongoDB will remain available the next time the application is started.

To restart the application:

```bash
docker compose up --build -d
```
