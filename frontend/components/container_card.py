from urllib.parse import urlsplit, urlunsplit

import requests
import streamlit as st
from api.client import (
    clear_container_icon,
    fetch_icon_image,
    restart_container,
    set_container_hidden,
    set_web_path,
    set_web_port,
    start_container,
    stop_container,
    upload_container_icon,
)

DEFAULT_ICON = "default.svg"


def _build_container_url(browser_url, published_port, web_path="/"):
    browser = urlsplit(browser_url)
    hostname = browser.hostname
    if not browser.scheme or not hostname:
        raise ValueError("Browser URL must include a scheme and hostname")
    if ":" in hostname:
        hostname = f"[{hostname}]"
    path = "" if web_path == "/" else web_path
    return urlunsplit((browser.scheme, f"{hostname}:{published_port}", path, "", ""))


def render_container(container):
    published_port = container["published_port"]
    container_web_path = container.get("web_path", "/")
    url = (
        _build_container_url(st.context.url, published_port, container_web_path)
        if published_port
        else None
    )

    with st.container(border=True):
        icon_column, actions_column = st.columns([5, 1])

        with icon_column:
            _render_container_icon(container, url)

        with actions_column:
            _render_container_actions(container)


def _render_container_icon(container, url):
    name = container["name"]
    icon_name = container["icon"]
    icon_image = fetch_icon_image(icon_name)
    if icon_image is None and icon_name != DEFAULT_ICON:
        st.warning("Could not load this icon; showing the default instead.")
        icon_image = fetch_icon_image(DEFAULT_ICON)

    if icon_image is None:
        st.error("Could not load the default icon.")
    else:
        st.image(icon_image, width=64, link=url, alt=f"{name} icon")

    st.markdown(f"**{name}**")
    st.caption(container["status"])
    if container.get("web_port_source") == "ambiguous":
        st.warning("Choose a web port in the actions menu.")


def _render_container_actions(container):
    container_id = container["id"]
    with st.popover(
        "⋮",
        type="tertiary",
        help=f"Actions for {container['name']}",
        key=f"actions-{container_id}",
    ):
        if container["ports"]:
            st.caption(f"Ports: {', '.join(container['ports'])}")

        _render_web_settings(container)
        _render_visibility_action(container)
        _render_icon_actions(container_id, container["icon"])
        _render_container_state_actions(container)


def _render_web_settings(container):
    web_ports = container.get("web_ports", [])
    if not web_ports:
        return

    if container.get("web_port_source") == "ambiguous":
        st.caption("Multiple published TCP ports; choose the web interface.")
    _render_web_port_setting(container, web_ports)
    _render_web_path_setting(container)


def _render_web_port_setting(container, web_ports):
    container_id = container["id"]
    port_labels = {
        port["container_port"]: (
            f"{port['container_port']} → host:{port['published_port']}"
        )
        for port in web_ports
    }
    port_options = [None, *port_labels]
    selected_port = (
        container.get("web_port")
        if container.get("web_port_source") == "override"
        else None
    )
    selected_index = (
        port_options.index(selected_port) if selected_port in port_options else 0
    )
    chosen_port = st.selectbox(
        "Web interface",
        port_options,
        index=selected_index,
        format_func=lambda port: "Automatic" if port is None else port_labels[port],
        key=f"web-port-choice-{container_id}",
    )
    if st.button("Save web port", key=f"save-web-port-{container_id}"):
        try:
            set_web_port(container_id, chosen_port)
        except requests.RequestException as error:
            st.error(f"Could not save web port: {error}")
        else:
            st.success("Web port saved")
            st.rerun()


def _render_web_path_setting(container):
    container_id = container["id"]
    selected_web_path = st.text_input(
        "Web path",
        value=container.get("web_path", "/"),
        key=f"web-path-choice-{container_id}",
    )
    if st.button("Save web path", key=f"save-web-path-{container_id}"):
        try:
            set_web_path(container_id, selected_web_path)
        except requests.RequestException as error:
            st.error(f"Could not save web path: {error}")
        else:
            st.success("Web path saved")
            st.rerun()


def _render_visibility_action(container):
    container_id = container["id"]
    hidden = container.get("hidden", False)
    visibility_label = "Show on dashboard" if hidden else "Hide from dashboard"
    if not st.button(visibility_label, key=f"visibility-{container_id}"):
        return

    try:
        set_container_hidden(container_id, not hidden)
    except requests.RequestException as error:
        st.error(f"Could not update container visibility: {error}")
    else:
        message = (
            "Container shown on dashboard"
            if hidden
            else "Container hidden from dashboard"
        )
        st.success(message)
        st.rerun()


def _render_icon_actions(container_id, icon_name):
    # This filters the picker; the API still validates uploads.
    uploaded_icon = st.file_uploader(
        "Custom icon",
        type=["gif", "jpg", "jpeg", "png", "webp"],
        max_upload_size=2,
        key=f"custom-icon-upload-{container_id}",
    )
    if uploaded_icon is not None and st.button(
        "Upload icon", key=f"upload-icon-{container_id}"
    ):
        try:
            upload_container_icon(
                container_id,
                uploaded_icon.name,
                uploaded_icon.getvalue(),
            )
        except requests.RequestException as error:
            st.error(f"Could not upload custom icon: {error}")
        else:
            st.success("Custom icon saved")
            st.rerun()

    if icon_name.startswith("custom/") and st.button(
        "Use default icon", key=f"clear-icon-{container_id}"
    ):
        try:
            clear_container_icon(container_id)
        except requests.RequestException as error:
            st.error(f"Could not reset custom icon: {error}")
        else:
            st.success("Default icon restored")
            st.rerun()


def _render_container_state_actions(container):
    container_id = container["id"]
    status = container["status"]

    # Restart is for running containers; stopped containers have an explicit Start.
    if status == "running":
        actions = (
            ("Stop", stop_container, "stopped"),
            ("Restart", restart_container, "restarted"),
        )
    elif status in {"created", "exited"}:
        actions = (("Start", start_container, "started"),)
    else:
        return

    columns = st.columns(len(actions))
    for column, (label, operation, result) in zip(columns, actions):
        with column:
            clicked = st.button(label, key=f"{label.lower()}-{container_id}")
        if clicked:
            try:
                operation(container_id)
            except requests.RequestException as error:
                st.error(f"Could not {label.lower()} container: {error}")
            else:
                st.success(f"{container['name']} {result}")
                st.rerun()
            return
