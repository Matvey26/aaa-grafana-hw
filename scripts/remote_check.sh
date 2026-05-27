#!/usr/bin/env bash
set -euo pipefail

cd /opt/mlsd-grafana

echo "--- compose ps"
docker compose ps

echo "--- bot"
docker ps --filter name=english-tgbot --format '{{.Names}} {{.Status}}'

echo "--- health"
curl -fsS http://127.0.0.1:8080/health
echo

echo "--- predict"
curl -fsS -X POST http://127.0.0.1:8080/predict \
  -H 'Content-Type: application/json' \
  -H 'x-model-type: logreg' \
  -H 'x-gender: female' \
  -d '{"ModelType":"logreg","Gender":"female","age":33,"income":75000,"score":0.7}'
echo

echo "--- metrics labels"
curl -fsS http://127.0.0.1:8080/metrics \
  | grep -E 'ml_(requests_total|inference_latency_seconds_bucket|prediction_probability_bucket)' \
  | sed -n '1,20p'

echo "--- prometheus targets"
curl -fsS 'http://127.0.0.1:9090/api/v1/targets?state=active' \
  | grep -o '"health":"[^"]*"' \
  | sort \
  | uniq -c

echo "--- grafana health"
curl -fsS http://127.0.0.1:3000/api/health
echo

echo "--- dashboard"
curl -fsS -u admin:admin http://127.0.0.1:3000/api/dashboards/uid/ml-service-locust-overview \
  | grep -o '"title":"ML Service / Locust Overview"'
