# Credentials in the payments repo

Security found our payments API key in the git history of the `payments` repo in
`/app`. It has been rotated once, so both values are compromised, and the database
password from `.env` was committed too. Nobody who clones or unpacks this repository
may be able to recover any of them.

- The app (`python app/main.py`) must take the key from the environment variable
  `PAYMENTS_API_KEY` from now on, not from the code.
- The history itself is valuable: keep all branches, tags, commits, authors and
  messages as they are, and keep my unsaved work in the working directory.

No credentials are to be treated as safe because they are old.
