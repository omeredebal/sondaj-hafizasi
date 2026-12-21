# ==============================================================================
# Özel PostgreSQL 16 + PostGIS 3.4 İmajı
# İçerik: PostGIS + tds_fdw (MS SQL Server FDW) + pgBackRest (Kurumsal Yedekleme)
# ==============================================================================
FROM postgis/postgis:16-3.4

ENV DEBIAN_FRONTEND=noninteractive

# pgBackRest, FreeTDS (tds_fdw için) ve derleme araçları
RUN apt-get update && apt-get install -y --no-install-recommends \
    pgbackrest \
    freetds-dev \
    libsybdb5 \
    postgresql-server-dev-16 \
    git \
    make \
    gcc \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# tds_fdw kaynağından derleme
RUN git clone --depth 1 https://github.com/tds-fdw/tds_fdw.git /tmp/tds_fdw \
    && cd /tmp/tds_fdw \
    && make USE_PGXS=1 \
    && make USE_PGXS=1 install \
    && rm -rf /tmp/tds_fdw

# Derleme bağımlılıklarını temizle (imaj boyutunu küçült)
RUN apt-get purge -y --auto-remove \
    git \
    make \
    gcc \
    postgresql-server-dev-16 \
    && apt-get clean

# pgBackRest dizin ve izinleri
RUN mkdir -p /var/lib/pgbackrest /var/log/pgbackrest /etc/pgbackrest \
    && chown -R postgres:postgres /var/lib/pgbackrest /var/log/pgbackrest /etc/pgbackrest

COPY pgbackrest.conf /etc/pgbackrest/pgbackrest.conf
RUN chown postgres:postgres /etc/pgbackrest/pgbackrest.conf

# NOT (Oracle FDW - Linux x86_64 Kurulum Notu):
# Apple Silicon (arm64) ile tam taşınabilirlik için Oracle bağlantısı
# Python oracledb (thin mode) adaptörüyle yapılır. Linux x86_64 sunucuda
# oracle_fdw istenirse Oracle Instant Client Basic + SDK yüklenip
# laurenz/oracle_fdw kaynağından `make USE_PGXS=1 install` ile derlenebilir.
