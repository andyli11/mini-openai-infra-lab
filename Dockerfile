# Use a lightweight official Python image as the base runtime.
# inherits a Debian-based Python runtime whose OS packages may currently include known vulnerabilities
FROM python:3.12-slim

# Run all following commands from /app inside the image.
WORKDIR /app

# PYTHONDONTWRITEBYTECODE=1 prevents Python from writing .pyc files, which are bytecode-compiled versions of Python source files. This can save disk space and reduce clutter in the container, especially since the container is often read-only and doesn't benefit from caching bytecode.
ENV PYTHONDONTWRITEBYTECODE=1
# PYTHONUNBUFFERED=1 forces Python to flush output immediately, which is important for logging in containerized environments. Without this, logs may be buffered and not appear in real-time, making debugging more difficult.
ENV PYTHONUNBUFFERED=1

# copy dependency metadata and the application package into the image.
COPY pyproject.toml ./
COPY service ./service

# install pip updates, then install this project and its runtime dependencies
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -e .

# port the FastAPI service listens on
EXPOSE 8000

# uvicorn is a lightning-fast ASGI server for Python web applications, ideal for FastAPI
CMD ["uvicorn", "service.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
