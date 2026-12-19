# Deployment

Everything runs on one Linux server with Docker: PostgreSQL, Redis, the API, the judge worker, and Caddy, which serves the site, proxies `/api` and gets the HTTPS certificate.

The worker starts sandbox containers through the host's Docker, so the server should run nothing else.

1. Point the domain's DNS at the server, install Docker and clone the repository.
2. Copy `.env.production.example` to `.env` and fill it in (`openssl rand -hex 32` for the secrets).
3. On your own machine, run `bash deploy/export_local.sh`. It packs the problems, tests and help into `deploy/out/`. Copy that folder to the server.
4. On the server, run `bash deploy/import_on_server.sh` to load the data and start everything.
5. Run `bash deploy/install_auto_deploy.sh` once to turn on automatic deploys.

## Automatic deploys

The server checks GitHub every minute, rebuilds when `main` has changed, and re-applies the statements or hints when their JSON changed. To see what it did:

```bash
journalctl -u yzu-auto-deploy
```

## Backups

Add `deploy/backup.sh` to cron for daily backups. Fill in `BACKUP_S3_*` in `.env` to also copy each one to a Cloudflare R2 bucket, so the backups survive losing the server. The script's header explains how to restore.
