# Homelab Portal

Homelab Portal provides a dashboard for containers managed by the Docker host.

## Running with Docker Compose

`compose.yml` builds both services from the local source. For deployment using
the published GHCR images, use `compose.prod.yml`:

```bash
curl -fsSL https://raw.githubusercontent.com/MBroholm/py-exam-project/main/compose.prod.yml -o compose.prod.yml
docker compose -f compose.prod.yml pull
docker compose -f compose.prod.yml up -d
```

The deployment file defaults to the `latest` images. To run a published release
tag instead, set `IMAGE_TAG` for both commands, for example `IMAGE_TAG=v1.0.0`.
Log in to `ghcr.io` first if the packages are private.
The production file can be used without a repository checkout. Docker stores
custom icon data in the `icon-user-data` named volume; bundled defaults remain
in the image and are updated when the image is updated.

## Custom icons

Image-based defaults are mapped in `backend/data/default_icons.json`. Keys are
normalized Docker image names, and values are emoji or `file:<filename>` entries.
For local development with `compose.yml`, place a custom PNG, JPEG, GIF, SVG, or
WebP file in `backend/data/icons/` and map the container name to that filename
in `backend/data/custom_icons.json`, for example:

```json
{
  "jellyfin": "jellyfin.png"
}
```

In production, custom mappings and files live in the persistent
`/app/user-data/custom_icons.json` and `/app/user-data/icons/` paths inside the
API container. Copy the config and custom icon files into the running container
to store them in the named volume. Existing deployments using the old
`backend/data` bind mount must copy their custom config and referenced custom
icon files into these paths once.

The icon catalog and custom mapping are read on each lookup, so changes take
effect after the dashboard reruns without rebuilding or restarting the services.
