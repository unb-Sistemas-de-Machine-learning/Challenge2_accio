FROM node:24-slim AS site
WORKDIR /app
COPY src/app/package.json src/app/package-lock.json ./
RUN npm ci
COPY src/app ./
RUN EXPO_PUBLIC_API_URL=/api CI=1 npx expo export --platform web --output-dir /site

FROM caddy:2-alpine
COPY src/infra/Caddyfile /etc/caddy/Caddyfile
COPY --from=site /site /srv
