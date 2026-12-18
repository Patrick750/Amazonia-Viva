FROM node:22-slim AS builder

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

ARG VITE_API_URL=https://apiamazoniaviva.workingdevs.tech/
ARG VITE_CORPORATE_LEGAL_NAME="Amazonia Viva"
ARG VITE_CORPORATE_NIT=""
ARG VITE_CORPORATE_RNT=""
ARG VITE_SUPPORT_EMAIL=""
ARG VITE_PRIVACY_EMAIL=""
ARG VITE_SUPPORT_PHONE=""
ARG VITE_CORPORATE_CITY="Leticia, Amazonas - Colombia"
ARG VITE_SOCIAL_INSTAGRAM=""
ARG VITE_SOCIAL_FACEBOOK=""
ARG VITE_SOCIAL_YOUTUBE=""

ENV VITE_API_URL=$VITE_API_URL \
    VITE_CORPORATE_LEGAL_NAME=$VITE_CORPORATE_LEGAL_NAME \
    VITE_CORPORATE_NIT=$VITE_CORPORATE_NIT \
    VITE_CORPORATE_RNT=$VITE_CORPORATE_RNT \
    VITE_SUPPORT_EMAIL=$VITE_SUPPORT_EMAIL \
    VITE_PRIVACY_EMAIL=$VITE_PRIVACY_EMAIL \
    VITE_SUPPORT_PHONE=$VITE_SUPPORT_PHONE \
    VITE_CORPORATE_CITY=$VITE_CORPORATE_CITY \
    VITE_SOCIAL_INSTAGRAM=$VITE_SOCIAL_INSTAGRAM \
    VITE_SOCIAL_FACEBOOK=$VITE_SOCIAL_FACEBOOK \
    VITE_SOCIAL_YOUTUBE=$VITE_SOCIAL_YOUTUBE

COPY . .
RUN npm run build

FROM nginx:alpine

RUN apk add --no-cache libcap \
    && setcap 'cap_net_bind_service=+ep' /usr/sbin/nginx \
    && sed -i '/^user /d' /etc/nginx/nginx.conf \
    && sed -i 's|/var/run/nginx.pid|/tmp/nginx.pid|g; s|/run/nginx.pid|/tmp/nginx.pid|g' /etc/nginx/nginx.conf \
    && chown -R nginx:nginx /var/cache/nginx /var/log/nginx /etc/nginx/conf.d /usr/share/nginx/html

COPY --from=builder --chown=nginx:nginx /app/dist /usr/share/nginx/html
COPY --chown=nginx:nginx nginx.conf /etc/nginx/conf.d/default.conf.template
COPY --chown=nginx:nginx docker-entrypoint.sh /docker-entrypoint.sh
RUN chmod +x /docker-entrypoint.sh

USER nginx

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 CMD wget -q -O /dev/null http://127.0.0.1:80/healthz || exit 1

ENTRYPOINT ["/docker-entrypoint.sh"]
CMD ["nginx", "-g", "daemon off;"]
