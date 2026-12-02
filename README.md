# Container Launcher

Container Launcher provides a dashboard for containers managed by the Docker host.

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
