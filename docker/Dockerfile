FROM python:3.12.4-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ app/
COPY mltracker/ mltracker/
COPY run_server.py .

RUN mkdir -p artifacts

EXPOSE 8000

CMD ["python", "run_server.py"]