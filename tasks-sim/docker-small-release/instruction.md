# The ledger image is huge

Our release image `ledger` is about 170MB and the registry bill is noticeable. It is
a small Python program. Make the image small, under 40MB in total, without changing
how it behaves: same entrypoint, same default command and other commands, same user,
environment, port and output.

- CI runs `bash /app/build.sh`, which leaves the image in `/out/image`. That has to
  stay so. Everything else in `/app` you may change, except what the program prints.
- The only base image available is `python:3.12-alpine`.

There is no Docker on this machine. `image build` takes a normal Dockerfile and
works like `docker build`, see `image --help` (`image inspect` shows layer sizes).
