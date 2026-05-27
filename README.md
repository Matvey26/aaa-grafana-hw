# aaa-grafana-hw

Курс ML System Design, домашняя работа по Grafana.

Self-contained monitoring stand with:

- FastAPI ML inference service exposing Prometheus metrics
- Locust load generator
- Prometheus
- Grafana with provisioned datasource, dashboard and alert rules

## Local run

```bash
docker compose up -d --build
```

Open:

- Grafana: http://localhost:3000, `admin` / `admin`
- ML service: http://localhost:8080/docs
- Locust: http://localhost:8089
- Prometheus: http://localhost:9090

The main dashboard is provisioned as `ML Service / Locust Overview`.

Dashboard includes:

- `ModelType` and `Gender` variables
- Rates, Timings, Probas and health groups
- RPM and error share gauges in the health group
- handler latency and model inference latency panels
- error share and p90 latency alert rules

## Deploy

On a server with Docker and Docker Compose:

```bash
docker compose up -d --build
```

Grafana is exposed on port `3000`.
