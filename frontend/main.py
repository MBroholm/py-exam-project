import streamlit as st
from api.client import get_containers
from components.container_card import render_container

# Streamlit requires page configuration before any other UI calls.
st.set_page_config(page_title="Container Launcher", page_icon="🐳", layout="wide")

st.title("🐳 Container Launcher")

st.caption("Dashboard for local Docker containers")

try:
    containers = get_containers()

except Exception as error:
    # Stop here because the dashboard cannot render container data without the API.
    st.error(f"Could not connect to API: {error}")

    st.stop()


search = st.text_input("Search containers")

filtered_containers = []

for container in containers:
    if search.lower() in (container["name"].lower()):
        filtered_containers.append(container)

st.subheader(f"Containers ({len(filtered_containers)})")

NUM_COLUMNS = 4

for i in range(0, len(filtered_containers), NUM_COLUMNS):
    cols = st.columns(NUM_COLUMNS)

    for col, container in zip(cols, filtered_containers[i : i + NUM_COLUMNS]):
        with col:
            render_container(container)
