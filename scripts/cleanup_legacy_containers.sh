#!/usr/bin/env sh
set -eu

echo "Eliminando contenedores legacy de entregas anteriores, si existen..."
for name in packia-postgres packia-backend packia-frontend packia-ollama packia-adminer; do
  docker rm -f "$name" >/dev/null 2>&1 || true
done
echo "Limpieza completada."
