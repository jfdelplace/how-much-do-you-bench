FROM hmdyb-task-base:1

WORKDIR /app
COPY make_repo.sh /tmp/
RUN bash /tmp/make_repo.sh /app && rm /tmp/make_repo.sh

CMD ["sleep", "infinity"]
