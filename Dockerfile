FROM mcr.microsoft.com/playwright/python:v1.42.0-jammy

WORKDIR /app

COPY requirements.txt .
# La versión de playwright debe coincidir con la imagen base
RUN pip install -r requirements.txt playwright==1.42.0

COPY . .

CMD ["python", "main.py"]