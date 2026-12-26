FROM python:3.13-slim
WORKDIR /srv
COPY pyproject.toml requirements.lock ./
COPY app ./app
RUN pip install --no-cache-dir -c requirements.lock .
COPY . .
RUN useradd --system app
USER app
EXPOSE 8000
CMD ["sh", "-c", "python -m app.db.bootstrap && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
