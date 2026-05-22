#!/usr/bin/env bash
# Run this on a fresh Ubuntu 24.04 VPS as root.
# Usage: curl -sL <raw-url> | bash
# Or:    bash setup-server.sh
set -euo pipefail

REPO_URL="https://github.com/your-org/market-research.git"
APP_DIR="/opt/market-research"

echo "==> Updating system packages..."
apt-get update -qq && apt-get upgrade -y -qq

echo "==> Installing Docker..."
curl -fsSL https://get.docker.com | sh
systemctl enable docker
systemctl start docker

echo "==> Installing Docker Compose plugin..."
apt-get install -y -qq docker-compose-plugin

echo "==> Cloning repo to $APP_DIR..."
if [ -d "$APP_DIR" ]; then
  cd "$APP_DIR" && git pull
else
  git clone "$REPO_URL" "$APP_DIR"
fi
cd "$APP_DIR"

echo ""
echo "==> Setup complete. Next steps:"
echo ""
echo "  1. Copy your Cloudflare origin certs to the server:"
echo "       scp origin.pem origin.key root@<server-ip>:$APP_DIR/certs/"
echo ""
echo "  2. Create the production .env:"
echo "       cp .env.example .env && nano .env"
echo "     Set: POSTGRES_PASSWORD, ANTHROPIC_API_KEY, FRED_API_KEY"
echo ""
echo "  3. Run migrations and seed:"
echo "       cd $APP_DIR"
echo "       docker compose -f docker-compose.prod.yml up -d postgres"
echo "       sleep 5"
echo "       docker compose -f docker-compose.prod.yml run --rm api alembic upgrade head"
echo "       docker compose -f docker-compose.prod.yml run --rm api python scripts/seed.py"
echo ""
echo "  4. Start everything:"
echo "       docker compose -f docker-compose.prod.yml up -d"
echo ""
echo "  5. Verify:"
echo "       docker compose -f docker-compose.prod.yml ps"
echo "       curl -sk https://intel.example.com/api/layers | head -c 200"
