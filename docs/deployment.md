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

A failed deploy is tried again every 10 minutes, 3 times in all. After that it waits for a new commit. To try the same commit again by hand, delete `.git/yzu-deploy-failed` on the server.

## Pages for search engines

The site is a React app, so each deploy also writes a plain HTML page for every problem, `robots.txt` and `sitemap.xml` into the web container. After starting a new web container by hand (`up -d --build`), run `bash deploy/prerender.sh`. Without it the site works, but Google sees empty pages.

## Sign in with Google

Optional. Without it the site only has usernames and passwords.

1. In the [Google Cloud console](https://console.cloud.google.com/auth/overview), create a project and set up its consent screen: audience External, the site's home page, `/privacy` and `/terms`. Publish the app, or only test users can sign in. The only scopes used are `openid` and `email`, which need no review by Google.
2. Create an OAuth client of type "Web application" with the redirect URI `https://yzujudge.com/auth/google` (and `http://localhost:5173/auth/google` for development).
3. Put its id and secret in `.env` as `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`, then run `docker compose -f docker-compose.prod.yml up -d --build`. The id is built into the pages, so a restart alone is not enough.

For local development, put both in `backend/.env` and the id in `frontend/.env.local` as `VITE_GOOGLE_CLIENT_ID`.

## Backups

Add `deploy/backup.sh` to cron for daily backups. Fill in `BACKUP_S3_*` in `.env` to also copy each one to a Cloudflare R2 bucket, so the backups survive losing the server. The script's header explains how to restore.
