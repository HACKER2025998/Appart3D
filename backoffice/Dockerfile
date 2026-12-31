FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN DATA_DIR=/tmp python manage.py collectstatic --noinput
EXPOSE 8001
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn office.wsgi -b 0.0.0.0:8001 -w 2 --access-logfile -"]
