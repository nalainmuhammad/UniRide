# Deployment guide

Status: deployment files prepared; no service has been published. Docker is not
installed on the development machine, so a full container/PostgreSQL deployment
has not been executed here. Local services, builds, migrations, and mTLS have been
checked separately; see [`SUBJECT_DOCUMENTATION_INDEX.md`](file:///D:/UniRide_Project/docs/SUBJECT_DOCUMENTATION_INDEX.md), [`SE_Implementation_Guide.md`](file:///D:/UniRide_Project/docs/SE_Implementation_Guide.md), and [`CN_Implementation_Guide.md`](file:///D:/UniRide_Project/docs/CN_Implementation_Guide.md).

## Architecture and prerequisites

Use a Linux server with Docker Engine and Compose v2, a domain for HTTPS, and
persistent storage. Compose runs Nginx, Next.js, Django/ASGI, a private C# service,
PostgreSQL 16 and Redis. Only Nginx publishes host ports. Do not expose the
backend, database, Redis, or DSA ports to the internet. Start with 4 GB RAM for
this research dataset and monitor actual memory use during model training.

## Prepare configuration

From the repository root, install Python dependencies (or use the local setup):

```sh
python -m venv .venv
.venv/bin/python -m pip install -r backend_django/requirements.txt
.venv/bin/python scripts/configure.py
.venv/bin/python scripts/create_certificates.py
```

On Windows use `.venv\Scripts\python.exe`. The configuration script preserves
existing files. `.env` and `.local` contain private material and must stay out of
Git, public storage, and screenshots. Generate new secrets on the deployment host;
do not reuse demonstration credentials. `.env.example` documents all variables.

For a local Docker demonstration, open http://localhost:8080 or https://localhost
(self-signed certificate from `.local/certs/server.crt`). Keep `SECURE_SSL_REDIRECT=False`
when testing HTTP locally, and allow `http://localhost:8080` in `CORS_ALLOWED_ORIGINS`.

For a domain, set these values in `.env` (replace the example domain):

```dotenv
SITE_ADDRESS=transport.example.edu
HTTP_PORT=80
HTTPS_PORT=443
ALLOWED_HOSTS=transport.example.edu,localhost,127.0.0.1,backend
CORS_ALLOWED_ORIGINS=https://transport.example.edu
SECURE_SSL_REDIRECT=True
ENABLE_SIMULATOR=False
```

Point the domain's DNS to the server, allow inbound TCP 80/443, and mount a CA-issued
TLS certificate at `/etc/nginx/certs/server.crt` and `/etc/nginx/certs/server.key`.
Django runs with DEBUG=False in Compose and requires a strong SECRET_KEY, PostgreSQL,
and Redis. Proxy forwarding is trusted only because the backend has no host-published
port and is behind Nginx (`deploy/nginx.conf`). Public route/stop GET endpoints are
edge-cached in Nginx while private passenger records bypass cache.

## Private service certificates

Django and C# mutually verify the private CA and client/server certificates;
a separate internal API key is also required. The CA key is never mounted in a
container. Generated leaf certificates last 90 days; the CA lasts 365 days.
On a Linux deployment host, give only each container user read access to its key:

```sh
sudo chown 1654:1654 .local/certs/server.key
sudo chown 10001:10001 .local/certs/client.key
chmod 600 .local/certs/ca.key
sudo chmod 600 .local/certs/server.key .local/certs/client.key
chmod 644 .local/certs/ca.crt .local/certs/server.crt .local/certs/client.crt
```

The .NET base image's app UID is 1654; Django uses UID 10001. Adjust if those
image users change. On Docker Desktop, use the project's Windows file access
controls and confirm that both services can read their mounted keys.

For renewal, generate a new bundle with
`python scripts/create_certificates.py --output .local/certs-next`, verify its
names/expiry, back up the current private bundle, and replace all five mounted
files during a maintenance window. Apply ownership again and recreate backend
and dsa together. Do not delete an active key before its replacement is ready.
The script refuses to overwrite existing keys. Neither production private keys
nor the CA should be committed.

## Build and initialise

```sh
docker compose config --quiet
docker compose up -d --build
docker compose ps
docker compose logs --tail 80 backend dsa frontend gateway
```

The backend applies migrations and collects static files before starting. For
an empty real deployment, create the administrator interactively:

```sh
docker compose exec backend python manage.py createsuperuser
```

The custom user manager assigns the ADMIN application role. Sign in on the normal
website to manage the network. Public sign-up creates student accounts only.

For a demonstration deployment, load the synthetic dataset explicitly:

```sh
docker compose exec backend python manage.py seed_demo --students 3000 --month 2026-09 --output /data/synthetic
docker compose cp backend:/data/private/demo-credentials.json .local/deployed-demo-credentials.json
docker compose cp backend:/data/synthetic .local/deployed-dataset
```

The named volume retains these files. Only the three demo accounts have usable
passwords. Do not seed the demo cohort into a real student database. New databases
have only the generated cohort; this development database also has earlier samples.

Check `/health/`, log in as each role, create a reservation, cancel it, verify
waitlist promotion, scan a fresh pass, review the map, and export reports. Test
camera and driver location on an HTTPS phone/browser. Verify DSA results report
`fallbackUsed: false`; a working fallback alone does not prove the private service
is connected. `scripts/verify_mtls.py` tests the local certificate boundary.

## Backups, updates, and split hosting

Back up PostgreSQL before schema updates. To avoid binary redirection problems in
older PowerShell versions, dump inside the database container and copy the file:

```sh
docker compose exec db pg_dump -U uniride -d uniride -Fc -f /tmp/uniride.dump
docker compose cp db:/tmp/uniride.dump .local/uniride.dump
```

Store dated copies in protected backup storage and test restoration in a separate
database. Back up deployment secrets/certificates separately. `docker compose down`
keeps named volumes; **do not add `-v` when retaining data**. Model caches in Redis
are disposable, but PostgreSQL and the demo-output volume contain durable records.

Build updated images, review migrations, then use `docker compose up -d --build`.
Verify health and role workflows after each update. A rollback may need both the
previous image and its compatible database backup.

If using separate frontend/backend hosts, Next.js needs API_PROXY_TARGET at build
time and NEXT_PUBLIC_WS_URL pointing to the public `wss://` backend. Django needs
the exact frontend origin. The backend host must support long-lived ASGI/WebSocket
connections; C# needs a private service endpoint and mounted certificates. This
split-host option has not been tested. The supplied single-origin Compose setup is the documented deployment path.
