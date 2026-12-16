import requests
import streamlit as st
from api.client import get_containers
from components.authentication import require_dashboard_login
from components.container_card import render_container
from containers.grouping import group_containers

# Streamlit requires page configuration before any other UI calls.
st.set_page_config(page_title="Lab-Portal", page_icon="🏠", layout="wide")

st.title("🏠 Lab-Portal")

require_dashboard_login()

if st.sidebar.button("Log out"):
    st.session_state["dashboard_authenticated"] = False
    st.rerun()


try:
    containers = get_containers()
except requests.exceptions.RequestException as error:
    # Stop here because the dashboard cannot render container data without the API.
    st.error(f"Could not connect to API: {error}")
    st.stop()


search = st.text_input("Search containers")
matching_containers = [
    container for container in containers if search.lower() in container["name"].lower()
]
if not containers:
    st.info(
        "No containers found. Start a container on this Docker host to see it here."
    )
elif not matching_containers:
    st.info("No containers match your search.")

visible_containers = [
    container for container in matching_containers if not container.get("hidden", False)
]
hidden_containers = [
    container for container in matching_containers if container.get("hidden", False)
]


def render_container_grid(containers_to_render):
    num_columns = 6
    for index in range(0, len(containers_to_render), num_columns):
        columns = st.columns(num_columns)
        for column, container in zip(
            columns,
            containers_to_render[index : index + num_columns],
        ):
            with column:
                render_container(container)


groups = group_containers(visible_containers)

if groups["needs_attention"]:
    with st.expander(
        f"Needs attention ({len(groups['needs_attention'])})",
        expanded=False,
    ):
        render_container_grid(groups["needs_attention"])

if groups["web_ready"]:
    st.subheader(f"Web ready ({len(groups['web_ready'])})")
    render_container_grid(groups["web_ready"])

if groups["exited"]:
    with st.expander(f"Exited ({len(groups['exited'])})", expanded=False):
        render_container_grid(groups["exited"])

if groups["other"]:
    with st.expander(f"Other ({len(groups['other'])})", expanded=False):
        render_container_grid(groups["other"])

if hidden_containers:
    with st.expander(f"Hidden ({len(hidden_containers)})", expanded=False):
        render_container_grid(hidden_containers)
