# ==============================================================================
# Özel PostgreSQL 16 + PostGIS 3 + tds_fdw + pgBackRest İmajı (Multi-Arch: arm64 & amd64)
# Resmi postgres:16-bookworm tabanı üzerine PGDG paketleri ile hızlı, temiz kurulum
# ==============================================================================
FROM postgres:16-bookworm

ENV DEBIAN_FRONTEND=noninteractive

# PostGIS 3, pgBackRest ve (varsa PGDG paketinden) tds_fdw kurulumu
RUN apt-get update && apt-get install -y --no-install-recommends \
    postgresql-16-postgis-3 \
    postgresql-16-postgis-3-scripts \
    pgbackrest \
    ca-certificates \
    && (apt-get install -y --no-install-recommends postgresql-16-tds-fdw || ( \
        apt-get install -y --no-install-recommends freetds-dev libsybdb5 postgresql-server-dev-16 git make gcc \
        && git clone --depth 1 https://github.com/tds-fdw/tds_fdw.git /tmp/tds_fdw \
        && make -C /tmp/tds_fdw USE_PGXS=1 install \
        && rm -rf /tmp/tds_fdw \
        && apt-get purge -y --auto-remove git make gcc postgresql-server-dev-16 \
    )) \
    && rm -rf /var/lib/apt/lists/*

# pgBackRest dizin ve izinleri
RUN mkdir -p /var/lib/pgbackrest /var/log/pgbackrest /etc/pgbackrest \
    && chown -R postgres:postgres /var/lib/pgbackrest /var/log/pgbackrest /etc/pgbackrest

COPY pgbackrest.conf /etc/pgbackrest/pgbackrest.conf
RUN chown postgres:postgres /etc/pgbackrest/pgbackrest.conf
