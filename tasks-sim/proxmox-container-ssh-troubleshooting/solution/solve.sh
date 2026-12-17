#!/bin/bash
set -euo pipefail
# Host keys and the privilege-separation directory are gone, so sshd cannot start.
ssh-keygen -A
mkdir -p /run/sshd
# deploy is not in AllowUsers.
sed -i 's/^AllowUsers .*/AllowUsers ops admin deploy/' /etc/ssh/sshd_config.d/10-access.conf
# StrictModes: home must not be group-writable, authorized_keys must belong to deploy.
chmod 750 /home/deploy
chown deploy:deploy /home/deploy/.ssh/authorized_keys
chmod 600 /home/deploy/.ssh/authorized_keys
# The account has no shell.
usermod -s /bin/bash deploy
sshd -t
/usr/sbin/sshd
sleep 1
ssh -o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
    -i /app/keys/deploy_ed25519 -p 2222 deploy@localhost true && echo ok
