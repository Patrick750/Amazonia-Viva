#!/bin/sh
set -eu

API_URL="${VITE_API_URL:-}"
TEMPLATE_CONF="/etc/nginx/conf.d/default.conf.template"
TARGET_CONF="/etc/nginx/conf.d/default.conf"
CONFIG_JS="/usr/share/nginx/html/config.js"

# Si VITE_API_URL no está definida en .env, deducirla del primer dominio real en ALLOWED_HOSTS
if [ -z "$API_URL" ] && [ -n "${ALLOWED_HOSTS:-}" ]; then
    API_HOST=$(printf '%s' "$ALLOWED_HOSTS" | tr ',' '\n' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//' | grep -vE '^(localhost|127\.0\.0\.1|\*|\.|$)' | head -n 1 || true)
    if [ -n "$API_HOST" ]; then
        API_URL="https://${API_HOST}/"
    fi
fi

if [ -n "$API_URL" ]; then
    case "$API_URL" in
        */) ;;
        *) API_URL="${API_URL}/" ;;
    esac

    API_ORIGIN=$(printf '%s' "$API_URL" | sed -E 's|^(https?://[^/]+).*|\1|')
    ESCAPED_API_URL=$(printf '%s' "$API_URL" | sed 's/\\/\\\\/g; s/"/\\"/g')
    printf 'window.__APP_CONFIG__ = {"VITE_API_URL":"%s"};\n' "$ESCAPED_API_URL" > "$CONFIG_JS"

    if [ -n "$API_ORIGIN" ] && [ "$API_ORIGIN" != "https://apiamazoniaviva.workingdevs.tech" ]; then
        sed "s|https://apiamazoniaviva\.workingdevs\.tech|${API_ORIGIN}|g" "$TEMPLATE_CONF" > "$TARGET_CONF"
    else
        cp "$TEMPLATE_CONF" "$TARGET_CONF"
    fi
else
    printf 'window.__APP_CONFIG__ = {};\n' > "$CONFIG_JS"
    cp "$TEMPLATE_CONF" "$TARGET_CONF"
fi

exec "$@"
