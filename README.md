# talent-scout-api

## Configuration

For local development, copy `.env.example` to `.env` in the repository root.
Fill in the blank settings privately. For deployment, inject the settings from
your secret manager. Never commit a populated environment file.

- Generate a unique JWT signing secret with `openssl rand -hex 32`. Changing
  it invalidates existing sessions. The API refuses to start with a missing
  or short signing secret.
- Set `DATABASE_URL` for the same database as the individual PostgreSQL
  settings. URL-encode the username and password in the connection string.
- Use a restricted Google API key and dedicated sender credentials.
- For local PostgreSQL, run
  `docker compose --env-file .env -f src/app/db/docker-compose.yml up -d`
  from the repository root. Changing the environment does not rotate an
  existing database user's password. Change it in PostgreSQL as well.

Replace any credentials previously committed before deploying this version.
