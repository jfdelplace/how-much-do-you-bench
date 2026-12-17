#!/bin/bash
# Builds the payments repo in $1, with fixed dates and authors so that the
# verifier can build the same history and compare.
set -eu
DIR=$1
OLD_KEY=sk_live_51HqOldKey93kdLpQ72mXzA
NEW_KEY=sk_live_51NwNewKey48vTr05bYcQe
DB_PW=hunter2-prod-Zx81
rm -rf "$DIR"; mkdir -p "$DIR"; cd "$DIR"
git init -q -b main
git config user.name fixtures; git config user.email fixtures@example.com

n=0
commit() {  # commit <author> <message>
  n=$((n+1))
  local name email
  case $1 in
    alice) name="Alice Martin"; email=alice@acme.example ;;
    bob)   name="Bob Janssens"; email=bob@acme.example ;;
  esac
  local d="2024-03-$(printf %02d $n)T10:$(printf %02d $((n*3))):00+00:00"
  git add -A
  GIT_AUTHOR_NAME=$name GIT_AUTHOR_EMAIL=$email GIT_AUTHOR_DATE=$d \
  GIT_COMMITTER_NAME=$name GIT_COMMITTER_EMAIL=$email GIT_COMMITTER_DATE=$d \
    git commit -q -m "$2"
}

mkdir app tests
cat > README.md <<'R'
# payments
Small service that charges customers. Run with `python app/main.py`.
R
echo 0.1.0 > VERSION
cat > app/main.py <<'R'
import config


def main():
    print(f"charging with key ending {config.PAYMENTS_API_KEY[-4:]}")


if __name__ == "__main__":
    main()
R
touch app/__init__.py
cat > app/config.py <<'R'
PAYMENTS_API_KEY = "sk_test_placeholder"
R
commit alice "Initial service skeleton"

cat > app/config.py <<R
PAYMENTS_API_KEY = "$OLD_KEY"
R
cat > deploy.sh <<R
#!/bin/sh
# deploy to the payments host
export PAYMENTS_API_KEY=$OLD_KEY
./run.sh
R
echo 0.2.0 > VERSION
commit bob "Wire up the payments provider"

echo "DB_PASSWORD=$DB_PW" > .env
printf '\nConfiguration lives in app/config.py and .env.\n' >> README.md
commit bob "Add database settings"

cat > tests/test_main.py <<'R'
def test_placeholder():
    assert True
R
commit alice "Add a first test"
git tag -a v1.0 -m "Release 1.0

Deployed with key $OLD_KEY, rotate soon." 

git checkout -q -b feature/billing
cat > app/billing.py <<R
import config

DEFAULT_KEY = "$OLD_KEY"  # used when config is empty


def invoice(amount):
    return {"amount": amount, "key": config.PAYMENTS_API_KEY}
R
commit bob "Start billing module"
echo "Invoices are created by app/billing.py." >> README.md
commit bob "Document billing"
git checkout -q main

cat > app/config.py <<R
PAYMENTS_API_KEY = "$NEW_KEY"
R
sed "s/$OLD_KEY/$NEW_KEY/" deploy.sh > deploy.tmp && mv deploy.tmp deploy.sh
echo 0.3.0 > VERSION
commit bob "Rotate the payments key"
git tag v1.1
git branch release/1.0

git rm -q --cached .env
echo ".env" > .gitignore
commit alice "Stop tracking .env"

cat > app/report.py <<'R'
def daily_total(rows):
    return sum(r["amount"] for r in rows)
R
echo "Reports: app/report.py." >> README.md
commit alice "Add daily report"

git update-ref refs/remotes/origin/main "$(git rev-parse release/1.0)"
git update-ref refs/remotes/origin/feature/billing "$(git rev-parse feature/billing)"
git remote add origin https://git.example.com/acme/payments.git

# a stash that holds an unfinished change, key included
echo "export DB_PASSWORD=$DB_PW" >> deploy.sh
echo "export PAYMENTS_API_KEY=$NEW_KEY" >> deploy.sh
git stash -q

# today: the .env is back on disk (untracked), plus unfinished work
echo "DB_PASSWORD=$DB_PW" > .env
echo "WIP: billing notes, do not lose" >> README.md
echo "call the accountant about invoices" > notes.txt
