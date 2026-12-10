FROM python:3.12-slim
RUN apt-get update \
    && apt-get install -y --no-install-recommends chromium chromium-driver fonts-liberation \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir selenium==4.38.0 pytest==8.4.2
WORKDIR /tests
COPY test_notes.py .
CMD ["sh", "-c", "pytest -v -p no:cacheprovider test_notes.py --junitxml=/reports/report.xml"]
