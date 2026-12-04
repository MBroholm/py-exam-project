import streamlit as st
from api.client import fetch_icon_image, restart_container


def render_container(container):
    name = container["name"]
    container_id = container["id"]
    url = container["url"]

    with st.container(border=True):
        icon_column, actions_column = st.columns([5, 1])

        with icon_column:
            icon = container["icon"]
            if icon.startswith("file:"):
                icon_image = fetch_icon_image(icon)
                if icon_image is None:
                    st.warning("Could not load this icon; showing the default instead.")
                    icon = "📦"
                else:
                    st.image(
                        icon_image,
                        width=64,
                        link=url,
                        alt=f"{name} icon",
                    )

            if not icon.startswith("file:"):
                if url:
                    st.link_button(
                        icon,
                        url,
                        key=f"launch-{container_id}",
                        help=f"Open {name}",
                        type="tertiary",
                    )
                else:
                    st.markdown(f"### {icon}")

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

        st.markdown(f"**{name}**")
        st.caption(container["status"])
