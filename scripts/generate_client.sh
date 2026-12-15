#!/usr/bin/env bash
# TypeScript types for the frontend, made from this API's OpenAPI schema,
# so the React app and the API cannot disagree about a field.
#
#   ./scripts/generate_client.sh ../web/src/api/schema.d.ts
set -euo pipefail

OUT="${1:-generated/api-schema.d.ts}"
cd "$(dirname "$0")/.."

ENVIRONMENT=test uv run python -c "import json, main; print(json.dumps(main.app.openapi()))" > openapi.json
mkdir -p "$(dirname "$OUT")"
npx --yes openapi-typescript openapi.json -o "$OUT"
echo "Wrote $OUT"
