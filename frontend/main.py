import requests
import streamlit as st

from api.client import (
    get_admin_auth_status,
    get_containers,
    setup_admin_password,
    verify_admin_password,
)
from components.container_card import render_container
from containers.grouping import group_containers

# Streamlit requires page configuration before any other UI calls.
st.set_page_config(page_title="Lab-Portal", page_icon="🏠", layout="wide")

st.title("🏠 Lab-Portal")


def _render_admin_setup():
    st.subheader("Set up administrator password")
    st.caption(
        "Find the one-time setup token in the API container logs. "
        "For published images, use `docker compose -f compose.prod.yml logs api`."
    )
    with st.form("admin_setup"):
        setup_token = st.text_input(
            "One-time setup token",
            type="password",
            key="admin_setup_token",
        )
        password = st.text_input(
            "New password",
            type="password",
            max_chars=1024,
            key="admin_setup_password",
        )
        password_confirmation = st.text_input(
            "Confirm new password",
            type="password",
            max_chars=1024,
            key="admin_setup_confirmation",
        )
        submitted = st.form_submit_button("Set password")

    if not submitted:
        return
    if password != password_confirmation:
        st.error("The passwords do not match.")
        return

    try:
        result = setup_admin_password(setup_token, password)
    except (requests.RequestException, RuntimeError) as error:
        st.error(f"Could not set the administrator password: {error}")
        return
    if "error" in result:
        st.error(result["error"])
        return

    st.session_state["dashboard_authenticated"] = True
    st.rerun()


def _render_admin_login():
    st.subheader("Administrator login")
    with st.form("admin_login"):
        password = st.text_input(
            "Password",
            type="password",
            max_chars=1024,
            key="admin_login_password",
        )
        submitted = st.form_submit_button("Log in")

    if not submitted:
        return

    try:
        authenticated = verify_admin_password(password)
    except (requests.RequestException, RuntimeError) as error:
        st.error(f"Could not log in: {error}")
        return
    if not authenticated:
        st.error("Invalid password.")
        return

    st.session_state["dashboard_authenticated"] = True
    st.rerun()


def _clear_auth_input_state():
    # Keep submitted credentials and setup tokens out of Streamlit session state.
    for key in (
        "admin_setup_token",
        "admin_setup_password",
        "admin_setup_confirmation",
        "admin_login_password",
    ):
        st.session_state.pop(key, None)


def require_dashboard_login():
    try:
        auth_status = get_admin_auth_status()
    except (requests.RequestException, RuntimeError) as error:
        st.error(f"Could not connect to API: {error}")
        st.stop()

    if not auth_status["configured"]:
        # A credential reset must also invalidate any existing dashboard session.
        st.session_state["dashboard_authenticated"] = False
        _render_admin_setup()
        st.stop()

    if st.session_state.get("dashboard_authenticated", False):
        _clear_auth_input_state()
        return

    _render_admin_login()
    st.stop()


require_dashboard_login()

if st.sidebar.button("Log out"):
    st.session_state["dashboard_authenticated"] = False
    st.rerun()


try:
    containers = get_containers()

except Exception as error:
    # Stop here because the dashboard cannot render container data without the API.
    st.error(f"Could not connect to API: {error}")

    st.stop()


search = st.text_input("Search containers")
matching_containers = [
    container for container in containers if search.lower() in container["name"].lower()
]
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
