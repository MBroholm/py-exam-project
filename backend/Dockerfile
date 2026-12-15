FROM python:3.13-slim

WORKDIR /app

RUN pip install uv
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-install-project

COPY . .
RUN uv sync --frozen

EXPOSE 5000

CMD ["uv", "run", "waitress-serve", "--host=0.0.0.0", "--port=5000", "main:app"]
