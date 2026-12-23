FROM python:3.12

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin appuser

WORKDIR /code

COPY --chown=appuser:appuser requirements.txt /code/
RUN pip install --timeout=60 --retries=2 --index-url=https://mirrors.aliyun.com/pypi/simple/ -r requirements.txt

COPY --chown=appuser:appuser . /code/
COPY --chown=appuser:appuser docker/entrypoint.sh /entrypoint.sh

RUN chmod +x /entrypoint.sh /code/docker/expire_unpaid_orders_loop.sh \
    && mkdir -p /code/staticfiles /code/media \
    && chown appuser:appuser /code/staticfiles /code/media

USER appuser

EXPOSE 8000

ENTRYPOINT ["/entrypoint.sh"]
CMD ["gunicorn", "--config", "/code/gunicorn.conf.py"]
