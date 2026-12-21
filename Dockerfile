FROM python:3.12

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /code

COPY requirements.txt /code/
RUN pip install --timeout=60 --retries=2 --index-url=https://mirrors.aliyun.com/pypi/simple/ -r requirements.txt

COPY . /code/
COPY docker/entrypoint.sh /entrypoint.sh

RUN chmod +x /entrypoint.sh /code/docker/expire_unpaid_orders_loop.sh \
    && mkdir -p /code/staticfiles /code/media \
    && useradd --create-home --uid 10001 --shell /usr/sbin/nologin appuser \
    && chown -R appuser:appuser /code /entrypoint.sh

USER appuser

EXPOSE 8000

ENTRYPOINT ["/entrypoint.sh"]
CMD ["gunicorn", "--config", "/code/gunicorn.conf.py"]
