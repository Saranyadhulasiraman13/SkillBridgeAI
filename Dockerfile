FROM python:3.11-slim

WORKDIR /app

COPY ["Docker Project/requirements.txt", "./requirements.txt"]

RUN pip install --no-cache-dir -r requirements.txt

COPY ["Docker Project/", "./"]

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
