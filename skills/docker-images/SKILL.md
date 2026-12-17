---
name: docker-images
description: Use for Dockerfiles and container images - secrets in images, smaller/faster images, multi-stage builds, image build tools.
---
Secrets:
- Every layer is kept: `RUN rm secret` does not remove it; `ARG`/`ENV` values show in history. Use secrets only in a builder stage and `COPY --from=builder` just the outputs, or `RUN --mount=type=secret`.
- Generated files copied to the final stage must not embed the secret (configs, metadata). Verify: export/unpack the final image and `grep -r` for the secret value in all layers and history.

Small images:
- Multi-stage: build/compile/install in a builder, copy only the runtime artefacts (venv, wheel, binary) into a slim/alpine/distroless base.
- Final stage: never `COPY . .`. Copy explicitly only what runs (package dir, runtime data/templates/config the code opens - grep the code for open()/paths), or write a .dockerignore that excludes .git, tests, docs, samples, caches, `*-dev.txt`/dev requirements, build files. Then list the final image's files and remove anything not needed at run time.
- `pip install --no-cache-dir`, `apt-get install --no-install-recommends ... && rm -rf /var/lib/apt/lists/*` in the same RUN; no compilers, tests, docs, .git in the final stage; a `.dockerignore`.
- Python pattern: `FROM base AS build` -> (build deps only here) `pip install --no-cache-dir --prefix=/install -r requirements.txt` -> final `FROM base` -> `COPY --from=build /install /usr/local` + only the app code. Offline? look for a local wheelhouse (`--no-index --find-links DIR`). `ENV PYTHONDONTWRITEBYTECODE=1`; no `__pycache__`, apk/pip caches (`/var/cache/apk`, `/root/.cache`).
- Size counts every layer: delete temp files in the same RUN that made them. Build, check size and contents, fix: at most 2-3 builds.
- The image must still behave the same: same entrypoint/cmd, user, workdir, env, exposed ports, and the app runs. Compare the output of the old and new image, and their sizes.
