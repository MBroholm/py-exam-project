from app import create_app

# Keep app construction reusable while retaining a simple local entry point.
app = create_app()

if __name__ == "__main__":

    # The built-in server is for development; use a production WSGI server to deploy.
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )