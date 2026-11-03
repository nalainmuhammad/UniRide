FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home --uid 10001 uniride
COPY --chown=uniride:uniride . .
RUN mkdir -p /app/staticfiles /app/media /data && chown -R uniride:uniride /app /data
USER uniride
EXPOSE 8000
CMD ["uvicorn", "uniride.asgi:application", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]

