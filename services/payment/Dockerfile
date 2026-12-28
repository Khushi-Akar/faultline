FROM python:3.12-slim
WORKDIR /app
COPY payment/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY common ./common
COPY payment/app ./app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]