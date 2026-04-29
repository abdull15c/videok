#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TLS_DIR="$ROOT_DIR/tls"

mkdir -p "$TLS_DIR"

openssl req -x509 -nodes -newkey rsa:4096 \
  -keyout "$TLS_DIR/tls.key" \
  -out "$TLS_DIR/tls.crt" \
  -sha256 \
  -days 365 \
  -subj "/C=US/ST=NA/L=NA/O=Vidom/OU=Platform/CN=localhost"

echo "Generated:"
echo "  $TLS_DIR/tls.crt"
echo "  $TLS_DIR/tls.key"
