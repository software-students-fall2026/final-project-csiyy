FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir pipenv
COPY Pipfile Pipfile.lock ./
RUN pipenv install --system --deploy
COPY image_loader.py analysis.py leaf_patterns.py worker.py ./


CMD ["python", "worker.py"]
