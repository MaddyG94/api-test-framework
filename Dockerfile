FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .

# No ENTRYPOINT on purpose: Jenkins' docker agent needs to override the command.
# Run with:  docker run --rm -e TEST_ENV=qa -v $PWD/reports:/app/reports <image> pytest -m regression -n auto
CMD ["pytest", "-m", "smoke", "-n", "auto"]
