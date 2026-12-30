FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY arbo_arch/ arbo_arch/
COPY README.md pyproject.toml ./
RUN pip install --no-cache-dir '.[mcp]' && pip check
USER 1000:1000
CMD ["python","-m","uvicorn","arbo_arch.remote:app","--host","0.0.0.0","--port","8080","--no-access-log","--log-level","critical","--no-proxy-headers","--limit-concurrency","14","--timeout-keep-alive","5"]
