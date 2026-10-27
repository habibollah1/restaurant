FROM python:3.12

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /code

COPY requirements.txt /code/
RUN pip install --timeout=60 --retries=2 --index-url=https://mirrors.aliyun.com/pypi/simple/ -r requirements.txt

COPY . /code/
