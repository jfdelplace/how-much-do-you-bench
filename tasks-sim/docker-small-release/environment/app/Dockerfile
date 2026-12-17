FROM python:3.12-alpine
WORKDIR /srv
COPY . .
RUN pip install --no-cache-dir -r requirements.txt
RUN python tools/fetch_geodata.py /srv/.cache
RUN rm -rf /srv/.cache /srv/tests
RUN adduser -D -u 1000 app && mkdir -p /var/lib/ledger && chown app /var/lib/ledger
ENV LEDGER_CURRENCY=EUR PYTHONUNBUFFERED=1
EXPOSE 8080
USER app
ENTRYPOINT ["python", "-m", "ledger"]
CMD ["summary"]
