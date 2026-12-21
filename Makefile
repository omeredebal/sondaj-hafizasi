# ==============================================================================
# Sondaj Hafızası — Tek Komutluk Yönetim Dosyası (Makefile)
# ==============================================================================

.PHONY: help up up-federation up-realtime up-all down reset ps logs \
        etl geoserver-init federation-init test benchmark backup replay

help:
	@echo "Kullanılabilir hedefler:"
	@echo "  make up              - Faz 1 & 2 servislerini (PostGIS, GeoServer, API, Web) başlatır"
	@echo "  make up-federation   - Oracle + MS SQL Server federasyon profilini ekler"
	@echo "  make up-realtime     - Faz 3 (RabbitMQ + Realtime Worker) profilini ekler"
	@echo "  make up-all          - Tüm profilleri birlikte başlatır"
	@echo "  make etl             - Sentetik TR + örnek Volve verisini üretir ve PostGIS'e yükler"
	@echo "  make geoserver-init  - GeoServer workspace, katman ve SLD stillerini REST ile yayınlar"
	@echo "  make federation-init - MSSQL seed ve tds_fdw bağlantısını etkinleştirir"
	@echo "  make test            - Python birim, Minimum Eğrilik ve DDR doğrulama testlerini çalıştırır"
	@echo "  make benchmark       - 500k olayla 3B GiST indeks EXPLAIN ANALYZE benchmarkını çalıştırır"
	@echo "  make backup          - pgBackRest stanza oluşturur ve tam yedek alır"
	@echo "  make replay          - (Faz 3) Gerçek zamanlı kuyu verisini RabbitMQ'ya oynatır"
	@echo "  make down / reset    - Servisleri durdurur (reset tüm veri hacimlerini siler)"

up:
	@test -f .env || cp .env.example .env
	docker compose up -d --build

up-federation:
	@test -f .env || cp .env.example .env
	docker compose --profile federation up -d --build

up-realtime:
	@test -f .env || cp .env.example .env
	docker compose --profile realtime up -d --build

up-all:
	@test -f .env || cp .env.example .env
	docker compose --profile federation --profile realtime up -d --build

down:
	docker compose --profile federation --profile realtime down

reset:
	docker compose --profile federation --profile realtime down -v

ps:
	docker compose --profile federation --profile realtime ps

logs:
	docker compose logs -f --tail=100

etl:
	docker compose --profile etl run --rm etl scripts/generate_turkey_synthetic.py
	docker compose --profile etl run --rm etl -m etl.src.loader

geoserver-init:
	docker compose --profile etl run --rm etl geoserver_bootstrap/bootstrap_geoserver.py

federation-init:
	docker compose --profile etl run --rm -e MSSQL_HOST=mssql etl scripts/seed_mssql.py
	docker exec -i sondaj-postgis psql -U postgres -d sondaj_db -f /opt/sondaj-sql/006_federation_fdw.sql
	docker compose --profile etl run --rm etl -c "from etl.src.adapters.oracle_master import sync_oracle_well_master; print('Oracle synced:', sync_oracle_well_master())"

test:
	docker compose --profile etl run --rm etl -m pytest etl/tests -v

benchmark:
	docker compose --profile etl run --rm etl scripts/run_benchmarks.py

backup:
	docker exec -u postgres sondaj-postgis pgbackrest --stanza=sondaj_cluster --no-online stanza-create || \
	docker exec -u postgres sondaj-postgis pgbackrest --stanza=sondaj_cluster stanza-create
	docker exec -u postgres sondaj-postgis pgbackrest --stanza=sondaj_cluster --archive-check=n --type=full backup
	docker exec -u postgres sondaj-postgis pgbackrest --stanza=sondaj_cluster info

replay:
	docker compose --profile etl run --rm etl scripts/volve_replayer.py
