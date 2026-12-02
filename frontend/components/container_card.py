import streamlit as st
from api.client import fetch_icon_image, restart_container


def render_container(container):

    with st.container(border=True):
        icon = container["icon"]
        # File-backed icons live with the API; emoji defaults need no fetch.
        if icon.startswith("file:"):
            icon_image = fetch_icon_image(icon)
            if icon_image is None:
                st.warning("Could not load this icon; showing the default instead.")
                st.subheader(f"📦 {container['name']}")
            else:
                st.image(icon_image, width=48)
                st.subheader(container["name"])
        else:
            st.subheader(f"{icon} {container['name']}")

        st.write(f"Status: {container['status']}")

        st.write(f"Ports: {', '.join(container['ports'])}")

        if container["url"]:
            st.link_button("Open Application", container["url"])

        if st.button("Restart", key=f"restart-{container['id']}"):
            restart_container(container["id"])

            st.success(f"{container['name']} restarted")
