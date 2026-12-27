FROM python:3.12-slim
WORKDIR /app
COPY src ./src
COPY sql ./sql
ENV PYTHONPATH=/app/src PYTHONUNBUFFERED=1
RUN useradd --create-home fleet && mkdir -p /data && chown fleet:fleet /data
USER fleet
EXPOSE 8000
# Seed synthetic demo data if the volume is empty, then serve the API.
CMD ["sh", "-c", "[ -f /data/fleet.db ] || python -m fleet --db /data/fleet.db seed; exec python -m fleet --db /data/fleet.db serve --host 0.0.0.0 --port 8000"]
