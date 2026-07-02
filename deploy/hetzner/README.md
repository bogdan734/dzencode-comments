# Hetzner single-VPS deployment

Recommended: **CX32** (2 vCPU / 8 GB / 80 GB NVMe), Falkenstein or Helsinki.

## Provision

```bash
# 1. Create the VPS via Hetzner Cloud CLI or web console
# 2. SSH in as root, add non-root user + SSH key
adduser deploy && usermod -aG sudo,docker deploy
apt update && apt install -y docker.io docker-compose-plugin caddy

# 3. Copy the repo
git clone https://github.com/<you>/dzencode-comments.git /opt/dzencode-comments
cd /opt/dzencode-comments
cp .env.example .env  # edit secrets

# 4. Bring the stack up
docker compose up -d --build
```

## Caddy (auto-HTTPS)

`/etc/caddy/Caddyfile`:

```
comments.your-domain.com {
    reverse_proxy /api/* localhost:8000
    reverse_proxy /ws/*  localhost:8000
    reverse_proxy /captcha/* localhost:8000
    reverse_proxy /media/* localhost:8000
    reverse_proxy /admin/* localhost:8000
    reverse_proxy localhost:8080
}
```

Reload: `sudo systemctl reload caddy`.

## Observability

Point Grafana Cloud (free tier) at `/metrics` and pipe container logs to Loki:

```bash
docker run -d --name promtail -v /var/log:/var/log grafana/promtail
```
