# Despliegue gratuito de PackIA Express

## Opción A: todo en un solo Blueprint de Render

Usa `render.yaml`. Crea frontend, backend y PostgreSQL con una sola operación.

**Advertencia:** la base PostgreSQL gratuita de Render expira 30 días después de su creación. Esta opción es ideal para una exposición cercana.

1. Sube esta carpeta completa a GitHub.
2. En Render: `New` → `Blueprint`.
3. Conecta el repositorio.
4. Verifica que el Blueprint Path sea `render.yaml`.
5. Presiona `Deploy Blueprint`.
6. Espera a que terminen los tres recursos.
7. Abre:
   - Web: `https://packia-web-rodrigo-upao.onrender.com`
   - API: `https://packia-api-rodrigo-upao.onrender.com`
   - Swagger: `https://packia-api-rodrigo-upao.onrender.com/docs`

Si Render informa que alguno de los nombres ya existe, reemplaza en `render.yaml` todas las apariciones de:

- `packia-web-rodrigo-upao`
- `packia-api-rodrigo-upao`

Usa nombres únicos y conserva la correspondencia entre URLs y nombres.

## Opción B: gratis sin vencimiento de 30 días para la base

1. Crea una base Free en Neon.
2. Copia su cadena `postgresql://...?...sslmode=require`.
3. En Render crea un Blueprint y especifica `render-neon.yaml` como Blueprint Path.
4. Cuando Render pida `DATABASE_URL`, pega la cadena de Neon.
5. Despliega el Blueprint.

## Chatbot

La nube usa `LLM_PROVIDER=rules`: no necesita API de IA ni genera cobros. Para usar una API externa, añade sus variables únicamente al servicio backend en Render.

## Antes de exponer

Los servicios web gratuitos de Render se suspenden tras inactividad. Abre la web y `/health` unos minutos antes de la presentación.
