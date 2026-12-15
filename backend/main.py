from app import create_app

# Keep app construction reusable while retaining a simple local entry point.
app = create_app()
