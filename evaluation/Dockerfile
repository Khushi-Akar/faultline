FROM python:3.12-slim
WORKDIR /app
COPY evaluation/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY injector ./injector
COPY evaluation ./evaluation
ENTRYPOINT ["python", "-m", "injector.cli"]
