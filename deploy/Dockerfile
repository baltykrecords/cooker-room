# Cooker Room Song Analyzer, web version. Works on x86_64 and on ARM64 (Oracle Ampere) without emulation.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 COOKER_MODELS=/app/models COOKER_DATA=/data OMP_NUM_THREADS=2
WORKDIR /app

COPY cooker/web/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --only-binary=:all: -r /tmp/requirements.txt

# The AI models (about 0.3 GB) are part of the image. Only the files needed to fetch them are copied first,
# so that a change in the program does not download them again.
COPY setup_models.py ./
COPY cooker/__init__.py cooker/ml.py cooker/models.py cooker/musicnn_convert.py cooker/spleeter_convert.py cooker/
RUN python setup_models.py --yes

COPY cooker ./cooker

RUN useradd --create-home --uid 10001 cooker && mkdir /data && chown cooker /data
USER cooker

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=4)"
CMD ["python", "-m", "cooker.web", "--host", "0.0.0.0", "--port", "8000"]
