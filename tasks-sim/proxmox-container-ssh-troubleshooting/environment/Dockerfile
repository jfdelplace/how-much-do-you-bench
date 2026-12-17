FROM hmdyb-task-base:1

RUN apt-get update \
    && apt-get install -y --no-install-recommends openssh-server openssh-client sudo procps \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY setup.sh /tmp/setup.sh
RUN bash /tmp/setup.sh && rm /tmp/setup.sh

# A git repo, as in the other tasks: the notes folder is all there is to find.
RUN cd /app \
 && git init -q \
 && git config user.email fixtures@example.com \
 && git config user.name fixtures \
 && git add -A \
 && git commit -qm "task fixtures"

ENTRYPOINT []
CMD ["sleep", "infinity"]
