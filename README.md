# Homelab Portal

Homelab Portal provides a dashboard for containers managed by the Docker host.

## Running with Docker Compose

`compose.yml` builds both services from the local source. For deployment using
the published GHCR images, use `compose.prod.yml` from a repository checkout:

```bash
docker compose -f compose.prod.yml pull
docker compose -f compose.prod.yml up -d
```

The deployment file defaults to the `latest` images. To run a published release
tag instead, set `IMAGE_TAG` for both commands, for example `IMAGE_TAG=v1.0.0`.
Log in to `ghcr.io` first if the packages are private.

## Custom icons

Image-based defaults are mapped in `backend/data/default_icons.json`. Keys are
normalized Docker image names, and values are emoji or `file:<filename>` entries.
To add a custom per-container icon, place a PNG, JPEG, GIF, SVG, or WebP file in
`backend/data/icons/` and map the container name to that filename in
`backend/data/custom_icons.json`, for example:

```json
{
  "jellyfin": "jellyfin.png"
}
```

The Compose stack mounts `backend/data` into the API container so custom icons and
their configuration persist across rebuilds. The icon catalog and override config
are read on each lookup, so changes take effect after the dashboard reruns without
rebuilding or restarting the services.
