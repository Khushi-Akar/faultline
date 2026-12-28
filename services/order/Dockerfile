FROM python:3.12-slim
WORKDIR /app
COPY order/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY common ./common
COPY order/app ./app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]