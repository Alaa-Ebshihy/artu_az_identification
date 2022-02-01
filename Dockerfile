FROM python:3.6.9

WORKDIR /work

COPY requirements.txt .
RUN pip install --upgrade pip
RUN pip install -r requirements.txt

COPY app/identify_az_app.py .
COPY app_config/config.json /config/
RUN mkdir /data
RUN mkdir /data/tmp
COPY data/ /data/

COPY code /work/code
ENV PYTHONPATH "${PYTHONPATH}:/work/code"

RUN python -m nltk.downloader punkt
# RUN python -m spacy download en_core_web_lg

ENV FLASK_APP=/work/identify_az_app.py

ENTRYPOINT gunicorn --bind 0.0.0.0:8080 --timeout=200 identify_az_app:app
