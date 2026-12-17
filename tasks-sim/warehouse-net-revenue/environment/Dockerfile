FROM hmdyb-task-base:1

RUN pip install --no-cache-dir duckdb==1.4.1 polars==1.35.1 pyarrow==22.0.0

WORKDIR /app
COPY report.sql run_report.sh /app/
COPY docs/ /app/docs/
COPY make_wh.py /tmp/
RUN python /tmp/make_wh.py /app/warehouse.duckdb \
 && rm /tmp/make_wh.py \
 && bash /app/run_report.sh

# A git repo, so a harness that takes its file list from git can find the files.
RUN cd /app \
 && printf '*.duckdb\nout/\n' > .gitignore \
 && git init -q \
 && git config user.email fixtures@example.com \
 && git config user.name fixtures \
 && git add -A \
 && git commit -qm "task fixtures"

ENTRYPOINT []
CMD ["sleep", "infinity"]
