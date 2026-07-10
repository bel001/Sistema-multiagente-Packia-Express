# Ejecución y despliegue

## 1. Entorno local con Docker

La versión 4.0 agrega `automation_runs`, `human_reviews` y `delivery_attempts`. Para evitar una base antigua sin esas tablas:

```bash
cp .env.example .env

# Ejecutar una vez únicamente si quedaron contenedores con nombres fijos
# de una entrega anterior:
./scripts/cleanup_legacy_containers.sh

docker compose down -v --remove-orphans
docker compose build --no-cache
docker compose up -d
docker compose ps
python3 scripts/smoke_test.py
```

Servicios:

- Web: `http://localhost:3000`
- API: `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`
- Readiness: `http://localhost:8000/ready`

Perfiles opcionales:

```bash
docker compose --profile tools up -d   # Adminer
docker compose --profile ai up -d      # Ollama local
```

## 2. Validación sin Docker

```bash
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
pytest -q

cd ../frontend
npm ci --include=dev
NODE_ENV=production npm run build
```

## 3. Despliegue separado

### Frontend

Configurar:

```env
NEXT_PUBLIC_API_URL=https://api.tu-dominio.com
```

### Backend

```env
APP_MODE=production
LLM_PROVIDER=mock
DATABASE_URL=postgresql://...
JWT_SECRET=...
FRONTEND_URL=https://tu-dominio.com
BACKEND_URL=https://api.tu-dominio.com
CORS_ALLOW_ORIGINS=https://tu-dominio.com
OSRM_BASE_URL=https://router.project-osrm.org
```

### Base de datos

Usar PostgreSQL administrado o propio. Para un entorno productivo con evolución continua, incorporar Alembic y backups automáticos. La creación automática de tablas y seeds está orientada al entorno académico/local.

## 4. Prevención de costos inesperados

- Mantener `LLM_PROVIDER=mock`.
- Ollama se activa solo de forma opcional.
- No agregar claves de proveedores comerciales.
- Revisar límites vigentes del proveedor antes de desplegar.
- Configurar presupuestos y alertas cuando estén disponibles.

## 5. Diagnóstico de errores corregidos

- El frontend se compila con `NODE_ENV=production`; usar `development` durante `next build` puede provocar inconsistencias de prerenderizado.
- El archivo Compose no fija `container_name`, por lo que varias copias del proyecto no colisionan por nombre.
- Si un contenedor antiguo sigue ocupando los puertos 3000, 8000 o 5432, ejecutar `./scripts/cleanup_legacy_containers.sh` o detenerlo manualmente.
