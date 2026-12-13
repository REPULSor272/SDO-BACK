FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /opt/sandbox


COPY libs.txt make_manifest.py ./
RUN if grep -qvE '^\s*(#|$)' libs.txt; then pip install --no-cache-dir -r libs.txt; fi \
    && python make_manifest.py libs.txt /opt/sandbox/libs.json

COPY sandbox.py child.py ./


RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin sandbox
USER sandbox

ENTRYPOINT ["python", "-I", "/opt/sandbox/sandbox.py"]
