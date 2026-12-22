FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
COPY templates ./templates
COPY static ./static
ENV DATA_DIR=/data PORT=8185 \
    RES_OPTIONS="timeout:1 attempts:3"
VOLUME /data
HEALTHCHECK --interval=60s --timeout=8s --start-period=20s CMD python -c "import os,urllib.request as u; u.urlopen('http://127.0.0.1:'+os.environ.get('PORT','8185')+'/manifest.webmanifest', timeout=6)"
# run with --network host so the app can find the Sonos speakers
CMD ["sh", "-c", "exec gunicorn -w 1 --threads 16 --timeout 60 -b 0.0.0.0:${PORT} app:app"]
