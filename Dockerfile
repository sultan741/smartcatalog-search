FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
COPY examples/catalog.json ./examples/catalog.json
RUN pip install --no-cache-dir '.[api]' && useradd --uid 10001 --create-home app
USER 10001
EXPOSE 8000
CMD ["smartcatalog", "examples/catalog.json", "--host", "0.0.0.0"]
