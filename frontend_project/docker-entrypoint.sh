#!/bin/sh
set -eu

API_URL="${VITE_API_URL:-}"
TEMPLATE_CONF="/etc/nginx/conf.d/default.conf.template"
TARGET_CONF="/etc/nginx/conf.d/default.conf"
CONFIG_JS="/usr/share/nginx/html/config.js"

if [ -n "$API_URL" ]; then
    case "$API_URL" in
        */) ;;
        *) API_URL="${API_URL}/" ;;
    esac

    API_ORIGIN=$(printf '%s' "$API_URL" | sed -E 's|^(https?://[^/]+).*|\1|')
    ESCAPED_API_URL=$(printf '%s' "$API_URL" | sed 's/\\/\\\\/g; s/"/\\"/g')
    printf 'window.__APP_CONFIG__ = {"VITE_API_URL":"%s"};\n' "$ESCAPED_API_URL" > "$CONFIG_JS"

    if [ -n "$API_ORIGIN" ] && [ "$API_ORIGIN" != "https://api.adsoproject.dev" ]; then
        sed "s|https://api\.adsoproject\.dev|${API_ORIGIN}|g" "$TEMPLATE_CONF" > "$TARGET_CONF"
    else
        cp "$TEMPLATE_CONF" "$TARGET_CONF"
    fi
else
    printf 'window.__APP_CONFIG__ = {};\n' > "$CONFIG_JS"
    cp "$TEMPLATE_CONF" "$TARGET_CONF"
fi

exec "$@"
