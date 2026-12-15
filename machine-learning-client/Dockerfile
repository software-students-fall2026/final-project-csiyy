FROM python:3.12-slim

WORKDIR /app
RUN pip install --no-cache-dir pipenv
COPY Pipfile Pipfile.lock ./
RUN pipenv install --system --deploy
COPY image_loader.py ./

# Verify the initial service can import its image processing module.
CMD ["python", "-c", "import image_loader; print('ML image loader ready')"]
