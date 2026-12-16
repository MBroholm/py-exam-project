# Lab-Portal

Lab-Portal is a launcher-style dashboard for self-hosted applications running
in Docker. It provides quick access to their web interfaces and lets
administrators start, stop, and restart containers from one place.

![Lab-Portal dashboard showing application launchers, container status, search, and grouped containers](docs/interface_preview.png)

## Quick start for assessment

Lab-Portal is a Python application with a Streamlit dashboard, Flask API, and
Docker SDK integration. It brings links to self-hosted applications and common
container controls into one view. It manages existing containers on one Docker
host; it does not create containers or replace Docker Compose.

### Prerequisites

- Git and Docker Engine with Docker Compose v2 (`docker compose`).
- A running Docker daemon using Linux containers, with its socket available at
  `/var/run/docker.sock`. This is the socket mounted by the supplied Compose files.
- Permission to run Docker commands and an available host port **8501**.
- Internet access for the initial image and dependency downloads.

Python and uv are installed inside the images; no local Python installation is
needed for this quick start.

### Windows, macOS, and Linux setup

| Platform | Setup and terminal |
| --- | --- |
| Windows | Install and start Docker Desktop with the **WSL 2 backend** and **Linux containers**. Enable integration for your WSL distribution in **Settings → Resources → WSL Integration**. Install Git inside WSL and run all commands below in that WSL terminal. Prefer a checkout under your Linux home directory, such as `~/py-exam-project`. |
| macOS (Intel or Apple Silicon) | Install Docker Desktop for your processor, start it, and run the commands below in Terminal. Allow Docker access to the project folder if prompted. |
| Linux | Start Docker Engine, install the Compose plugin, and use a terminal whose user can run Docker commands. |

Before continuing, check that both commands succeed in your chosen terminal:

```bash
docker info
docker compose version
```

On Windows, `docker info` must report `OSType: linux`; Windows-container mode
is not supported. The supplied socket mount connects the API to the Linux
Docker Engine, including the engine inside Docker Desktop. Lab-Portal manages
containers in that engine, not native Windows processes or containers in a
separate Docker context.

The README commands use a POSIX shell (WSL on Windows, Terminal on macOS, or a
Linux shell), including credential recovery and test commands. Rootless or
remote Docker engines need an adapted socket/configuration. Docker Desktop
installations with policies that block Docker socket mounts also need their
administrator to permit this application.

**Validation status:** Linux tests and Compose configuration checks have been
run. Windows and macOS instructions have not been verified on physical machines
or Docker Desktop; use the feature walkthrough below to check your installation.

### Build and open the dashboard

```bash
git clone https://github.com/MBroholm/py-exam-project.git
cd py-exam-project
docker compose up --build -d
docker compose ps
docker compose logs api
```

If you already have the repository, run the Compose commands from its root.
Open **http://localhost:8501**. On a remote host, replace `localhost` with the
Docker host's reachable address. Allow the services a few seconds to start.
The API uses Waitress rather than Flask's development server.

In the API logs, find **One-time setup token**. Enter it on the setup screen,
choose and confirm a password of at least 12 characters, then select **Set
password**. Later visits use that password. See the recovery instructions below
if the token or password is lost.

### Check the main features

The dashboard shows containers on the Docker host. Lab-Portal's own two
containers are excluded, so a host with no other containers has an empty view.
For a disposable container to evaluate, run:

```bash
docker run -d --name lab-portal-example -p 8088:80 nginx:alpine
```

Choose a different host port if 8088 is occupied. Reload the dashboard after
creating the container or changing its state outside Lab-Portal.

1. Search for `lab-portal-example` under **Web ready**. Click its icon to open
   the Nginx page at http://localhost:8088 (or the Docker host's address).
2. Open the card's **⋮** menu. **Stop** and **Restart** appear side by side for
   running containers. Select **Stop**; the card moves into **Exited**.
3. Expand **Exited**, open the menu, and select **Start**. The card returns to
   **Web ready**. Try **Restart** while it is running.
4. Try **Hide from dashboard**, then restore it from **Hidden**. Optionally
   upload a custom icon and restore its default.
5. Log out and log back in to check password protection.

Created and exited containers offer **Start**. Paused, restarting, removing,
and dead containers have no lifecycle buttons. Successful actions refresh the
view; failures display an error. Stop and Restart may take several seconds.
These controls operate on real containers, so use the example for assessment.

Remove the example when finished:

```bash
docker rm -f lab-portal-example
```

### Stop or restart Lab-Portal

```bash
docker compose down
# Start it again; saved settings and the administrator password remain:
docker compose up -d
```

Settings persist in `.user-data/` beside the Compose file. Keep this directory
when rebuilding or updating; it is excluded from Git. Run
`docker compose up --build -d` after changing application source code.

## Run published images

To try the published GHCR images without a repository checkout, download the
Compose file, then pull and start the services:

```bash
curl -fsSL https://raw.githubusercontent.com/MBroholm/py-exam-project/main/compose.prod.yml -o compose.prod.yml
docker compose -f compose.prod.yml pull
docker compose -f compose.prod.yml up -d
```

The publishing workflow builds both images for `linux/amd64` (Intel/AMD) and
`linux/arm64` (including Apple Silicon). Docker selects the matching variant
automatically, so no `platform:` override is needed. This takes effect for tags
published by the updated workflow; older tags may contain only AMD64 images.
Until that workflow has successfully published a tag, Apple Silicon users can
build from the repository using the quick start above.

The API port is not published on the host; the frontend reaches it over the
Compose network. Keep the API on that private network if adapting the Compose
configuration.

## First administrator login

At startup, the API generates a one-time setup token for a first-time install.
It is printed in the API logs:

```bash
# To find the token after services are running:
docker compose logs api
# For published images, use:
docker compose -f compose.prod.yml logs api
```

Enter the token on the dashboard setup screen and choose an administrator
password of at least 12 characters. The token is invalidated after setup. The
password is stored as an Argon2id hash in `.user-data/admin_auth.json`; the
one-time token is stored only as a hash until it is used.

If you lose the password, or lose the setup token before completing setup,
stop the services, remove only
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

The published-image Compose file defaults to the `latest` images. To run a published release
tag instead, set `IMAGE_TAG` for both commands, for example `IMAGE_TAG=v1.0.0`.
Both published images are public; no `ghcr.io` login is required. Custom icon data and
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

## Architecture and tests

- `frontend/main.py` renders the dashboard and enforces login in Streamlit.
  `frontend/api/client.py` calls the API; card actions live in
  `frontend/components/container_card.py`.
- `backend/app/routes/` exposes Flask endpoints; `backend/app/services/`
  contains Docker operations, authentication, and settings persistence.
- `backend/data/` contains bundled icons and defaults. `.user-data/` contains
  installation-specific settings, uploaded icons, and the password hash.
- `.github/workflows/ci.yml` runs both unittest suites and publishes AMD64 and ARM64 images
  after successful checks. The exam brief is in `docs/project-brief.md`.

To run tests outside Docker, install Python 3.13 and uv, start Docker, then run
these commands from the repository root:

```bash
(cd backend && uv sync --frozen && uv run python -m unittest discover -s tests -v)
(cd frontend && uv sync --frozen && uv run python -m unittest discover -s tests -v)
```

Backend imports initialize the Docker client, so the daemon must be reachable
by the current user even though container operations in the tests are mocked.
Tests do not start or stop real containers. Frontend tests may print Streamlit
warnings about running without a script context; check the unittest result.

## Deployment boundary and troubleshooting

The API has no per-request authentication for container operations. The supplied
Compose files keep it off host ports; dashboard login is enforced by Streamlit.
Do not publish the API port or expose it through a public reverse proxy. Access
to the Docker socket grants powerful control over the host, so deploy on a
trusted host and grant dashboard access only to trusted administrators. This
application is intended for a trusted LAN/VPN deployment, with HTTPS added for
network access as described above, and one API process using the local settings
directory.

| Symptom | What to check |
| --- | --- |
| Dashboard does not open | Run `docker compose ps` and `docker compose logs frontend api`; verify Docker is running and port 8501 is free. |
| Port 8501 is already allocated | Change the frontend mapping to, for example, `"8502:8501"`, run `docker compose up -d`, and open port 8502. |
| API cannot connect to Docker | Check `/var/run/docker.sock` exists and is accessible to the API container. The standard configuration assumes a local Linux Docker socket. |
| Empty dashboard | Lab-Portal hides its own containers. Create the example above, clear the search field, and check collapsed groups. |
| Setup token is missing | Check `docker compose logs api`. If the container was recreated before setup and its original logs are lost, follow the credential reset instructions. |
| Too many login attempts | Wait at least 60 seconds before retrying; the limit is shared by the API process. |
| A container link fails | Confirm its published port is reachable from your browser and choose the correct web port/path in the actions menu. |
| Action reports an error | Check `docker compose logs api`, reload the dashboard, and check the container with `docker inspect <name>`. Docker may have changed its state before a request timed out. |

For the published-image setup, add `-f compose.prod.yml` to each Compose
command. Container state changes made elsewhere appear on the next dashboard
rerun or browser reload; there is no background polling.

The image publishing setup follows Docker's
[multi-platform GitHub Actions guide](https://docs.docker.com/build/ci/github-actions/multi-platform/).
Docker Desktop setup references: [Windows WSL integration](https://docs.docker.com/desktop/features/wsl/)
and [Desktop connection FAQ](https://docs.docker.com/desktop/troubleshoot-and-support/faqs/general/).
