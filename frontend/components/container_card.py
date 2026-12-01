import streamlit as st
from api.client import restart_container


def render_container(container):

    with st.container(border=True):
        st.subheader(container["name"])

        st.write(f"Status: {container['status']}")

        st.write(f"Ports: {', '.join(container['ports'])}")

        if container["url"]:
            st.link_button("Open Application", container["url"])

        if st.button("Restart", key=f"restart-{container['id']}"):
            restart_container(container["id"])

            st.success(f"{container['name']} restarted")
