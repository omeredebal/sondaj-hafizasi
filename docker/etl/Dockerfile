FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    libxml2-dev \
    libxslt1-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY etl/pyproject.toml /app/etl/pyproject.toml
RUN pip install --no-cache-dir \
    "psycopg[binary]>=3.2" \
    "pyproj>=3.6" \
    "lxml>=5.2" \
    "pydantic>=2.7" \
    "requests>=2.32" \
    "oracledb>=2.3" \
    "python-tds>=1.15" \
    "pika>=1.3" \
    "pytest>=8.2"

COPY etl/ /app/etl/
COPY scripts/ /app/scripts/
COPY docker/geoserver/ /app/geoserver_bootstrap/

ENV PYTHONPATH=/app
ENTRYPOINT ["python"]
