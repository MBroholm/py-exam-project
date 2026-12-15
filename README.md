# Lab-Portal

Lab-Portal provides a dashboard for containers managed by the Docker host.

## Run locally

From the repository root, copy the example:

```bash
cp .env.example .env
```

Generate a random secret (for example with
`python -c "import secrets; print(secrets.token_urlsafe(32))"`) and set it as
`API_KEY` in `.env`. The same key is used by the frontend to authenticate its
requests to the backend; dashboard users sign in separately with the
administrator password. Do not commit `.env`.

Then build and start both services:

```bash
docker compose up --build -d
```

The API runs with Waitress as the production WSGI server and disables Flask's
debug/development server.

## Run published images

To try the published GHCR images without a repository checkout, download the
Compose file, generate a unique `API_KEY` in a `.env` beside it, then pull and
start the services. The key-generation command requires OpenSSL:

```bash
curl -fsSL https://raw.githubusercontent.com/MBroholm/py-exam-project/main/compose.prod.yml -o compose.prod.yml
(umask 077 && printf 'API_KEY=%s\n' "$(openssl rand -hex 32)" > .env)
docker compose -f compose.prod.yml pull
docker compose -f compose.prod.yml up -d
```

## First administrator login

At startup, the API generates a one-time setup token for a first-time install.
It is printed in the API logs:

```bash
docker compose up
# To find the token after services are running:
docker compose logs api
# For published images, use:
docker compose -f compose.prod.yml logs api
```

Enter the token on the dashboard setup screen and choose an administrator
password of at least 12 characters. The token is invalidated after setup. The
password is stored as an Argon2id hash in `.user-data/admin_auth.json`; the
one-time token is stored only as a hash until it is used.

If you lose the password, stop the services, remove only
`.user-data/admin_auth.json`, and start them again to create a new setup token.
For local Compose, use:

```bash
docker compose down
rm -- .user-data/admin_auth.json
docker compose up -d
```

For published images, use the same commands with `-f compose.prod.yml`. The
new token is printed when the API container starts.

The login protects dashboard access and limits login attempts to five per
minute within the Flask process, but does not encrypt network traffic. Use a
trusted LAN/VPN or an HTTPS reverse proxy when accessing the dashboard over a
network.

The Compose file defaults to the `latest` images. To run a published release
tag instead, set `IMAGE_TAG` for both commands, for example `IMAGE_TAG=v1.0.0`.
Log in to `ghcr.io` first if the packages are private. Custom icon data and
container link settings are stored in a `.user-data` directory beside the
Compose file. Bundled defaults stay in the image and update when the image is
updated.

Container links use the scheme and hostname you used to open the dashboard,
with each container's published host port. For example, opening the dashboard
at `http://nas:8501` makes a container published on port `8080` link to
`http://nas:8080`. The containers' published ports must be directly reachable
from the browser; reverse-proxy routes may require separate configuration.
Set a container's **Web path** in its actions menu to append a path such as
`/admin/`; the default `/` keeps the link at the container root. Paths are
stored in `.user-data/web_paths.json` by container name.

When a container publishes more than one TCP port, choose its web interface
from the container card's actions menu. The selection is saved in
`.user-data/web_ports.json` by container name and takes precedence over the
container label `io.github.mbroholm.py-exam-project.web-port`. Set that label
on the service in Compose to a container-side port and protocol such as
`8096/tcp` to declare a default:

```yaml
services:
  jellyfin:
    labels:
      io.github.mbroholm.py-exam-project.web-port: "8096/tcp"
```

Without an app selection or label, Lab-Portal automatically links only when
exactly one published TCP port is available; it does not guess among multiple
ports. Selecting **Automatic** clears the app selection and returns to that
label/automatic behavior.

The dashboard groups running containers with an ambiguous web port under
**Needs attention**, running containers with a usable web link under **Web
ready**, and stopped or other containers under **Exited** or **Other**.
Choose **Hide from dashboard** in a container's actions menu to remove it from
the default view. Expand the collapsed **Hidden** section to find and restore
hidden containers. These preferences are saved by container name in
`.user-data/hidden_containers.json`.

## Custom icons

Image-based defaults are mapped in `backend/data/default_icons.json`. Keys are
normalized Docker image names, and values are icon filenames. The
generic fallback icon is `backend/data/icons/default.svg`.
For either Compose setup, upload a PNG, JPEG, GIF, or WebP icon from a
container card's actions menu. Uploads are limited to 2 MiB and saved under
`.user-data/icons/`; use **Use default icon** in the same menu to remove an
uploaded override.

You can also configure an icon manually by placing a supported file in
`.user-data/icons/` and mapping its filename to a container name in
`.user-data/custom_icons.json`, for example:

```json
{
  "jellyfin": "jellyfin.png"
}
```

Both Compose setups persist custom icon files and mappings in `.user-data`.

The icon catalog and custom mapping are read on each lookup, so changes take
effect after the dashboard reruns without rebuilding or restarting the services.
