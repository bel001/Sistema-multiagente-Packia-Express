# syntax=docker/dockerfile:1

FROM node:20-alpine AS base
RUN apk add --no-cache libc6-compat
WORKDIR /app

# Dependencias de compilación. Se fuerzan devDependencies y los enlaces de binarios
# para que tsc/next estén disponibles incluso si el entorno del host usa NODE_ENV=production.
FROM base AS deps
ENV NODE_ENV=development
COPY package.json package-lock.json .npmrc ./
RUN npm ci --include=dev --bin-links=true \
    && test -f node_modules/typescript/bin/tsc \
    && test -f node_modules/next/dist/bin/next

FROM base AS builder
ENV NODE_ENV=production
ARG NEXT_PUBLIC_API_URL=http://localhost:8000
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL}
ENV NEXT_TELEMETRY_DISABLED=1
COPY --from=deps /app/node_modules ./node_modules
COPY . .
# Invocación directa de los binarios: no depende de node_modules/.bin.
RUN node node_modules/typescript/bin/tsc --noEmit \
    && node node_modules/next/dist/bin/next build

FROM node:20-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1
ENV HOSTNAME=0.0.0.0
ENV PORT=3000
RUN addgroup --system --gid 1001 nodejs \
    && adduser --system --uid 1001 nextjs
COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static
USER nextjs
EXPOSE 3000
CMD ["node", "server.js"]
