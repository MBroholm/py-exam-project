# Container Launcher

Container Launcher provides a dashboard for containers managed by the Docker host.

## Custom icons

Built-in icons are selected from the container image name; Jellyfin uses the included
`jellyfin.svg`. To override one, place a PNG, JPEG, GIF, SVG, or WebP file in
`backend/data/icons/` and add a container-name to filename entry in
`backend/data/icons.json`, for example:

```json
{
  "jellyfin": "jellyfin.png"
}
```

The Compose stack mounts `backend/data` into the API container so custom icons and
their configuration persist across rebuilds.
