FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py sonos_ctl.py jukebox_log.py ask_claude.py ./
COPY templates ./templates
COPY static ./static
ENV DATA_DIR=/data PORT=8185 \
    RES_OPTIONS="timeout:1 attempts:3"
VOLUME /data
# run with --network host so the app can find the Sonos speakers
CMD ["sh", "-c", "exec gunicorn -w 1 --threads 16 --timeout 60 -b 0.0.0.0:${PORT} app:app"]
