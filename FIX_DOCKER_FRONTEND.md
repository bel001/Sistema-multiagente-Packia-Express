# Corrección definitiva del build Docker

## Errores corregidos

```text
sh: tsc: not found
TypeError: Cannot read properties of null (reading useContext)
Error occurred prerendering page /cliente/reclamos
Conflict: container name /packia-postgres is already in use
```

## Causas

1. TypeScript no quedaba disponible en la etapa de compilación.
2. `next build` se ejecutaba con `NODE_ENV=development`; la compilación optimizada debe ejecutarse en modo `production`.
3. `docker-compose.yml` fijaba nombres globales (`packia-postgres`, etc.), que chocaban con contenedores de entregas anteriores.

## Cambios aplicados

- `npm ci --include=dev --bin-links=true`.
- Ejecución directa de TypeScript y Next.js desde `node_modules`.
- `ENV NODE_ENV=production` en la etapa `builder`.
- Eliminación de todos los `container_name` fijos.
- Nombre de proyecto Compose: `packia-enterprise`.
- Script opcional `scripts/cleanup_legacy_containers.sh` para limpiar contenedores antiguos.
- Registro público npm y lockfile reproducible.

## Ejecución

```bash
cp .env.example .env
./scripts/cleanup_legacy_containers.sh
docker compose down -v --remove-orphans
docker compose build --no-cache
docker compose up -d
docker compose ps
python3 scripts/smoke_test.py
```

No es necesario ejecutar el script de limpieza en usos posteriores, salvo que vuelvas a levantar una entrega antigua con nombres fijos.
