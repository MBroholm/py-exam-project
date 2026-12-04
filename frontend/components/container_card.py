from urllib.parse import urlsplit, urlunsplit

import streamlit as st
from api.client import fetch_icon_image, restart_container

DEFAULT_ICON = "default.svg"


def _build_container_url(browser_url, published_port):
    browser = urlsplit(browser_url)
    hostname = browser.hostname
    if not browser.scheme or not hostname:
        raise ValueError("Browser URL must include a scheme and hostname")
    if ":" in hostname:
        hostname = f"[{hostname}]"
    return urlunsplit(
        (browser.scheme, f"{hostname}:{published_port}", "", "", "")
    )


def render_container(container):
    name = container["name"]
    container_id = container["id"]
    published_port = container["published_port"]
    url = (
        _build_container_url(st.context.url, published_port)
        if published_port
        else None
    )

    with st.container(border=True):
        icon_column, actions_column = st.columns([5, 1])

        with icon_column:
            icon_image = fetch_icon_image(container["icon"])
            if icon_image is None and container["icon"] != DEFAULT_ICON:
                st.warning("Could not load this icon; showing the default instead.")
                icon_image = fetch_icon_image(DEFAULT_ICON)

            if icon_image is None:
                st.error("Could not load the default icon.")
            else:
                st.image(
                    icon_image,
                    width=64,
                    link=url,
                    alt=f"{name} icon"
                )

            st.markdown(f"**{name}**")
            st.caption(container["status"])

        with actions_column:
            with st.popover(
                "⋮",
                type="tertiary",
                help=f"Actions for {name}",
                key=f"actions-{container_id}",
            ):
                if container["ports"]:
                    st.caption(f"Ports: {', '.join(container['ports'])}")

                if st.button("Restart", key=f"restart-{container_id}"):
                    restart_container(container_id)
                    st.success(f"{name} restarted")
