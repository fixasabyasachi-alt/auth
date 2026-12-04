FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=7860 \
    HOST=0.0.0.0 \
    SESSION_COOKIE_SECURE=1 \
    SESSION_COOKIE_SAMESITE=Lax \
    PUBLIC_BASE_URL=https://www.eliteauth.online

RUN useradd -m -u 1000 user
WORKDIR /app

COPY --chown=user:user requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r /app/requirements.txt gunicorn>=21.2.0 discord.py>=2.3.2

COPY --chown=user:user . /app
RUN mkdir -p /app/data/uploads && chown -R user:user /app/data

USER user
EXPOSE 7860

CMD ["gunicorn", "--workers", "1", "--threads", "8", "--timeout", "120", "--bind", "0.0.0.0:7860", "app:app"]
