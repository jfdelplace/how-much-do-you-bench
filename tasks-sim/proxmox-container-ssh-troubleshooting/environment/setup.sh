#!/bin/bash
# Build time: a working sshd setup for the user `deploy`, then the faults.
set -euo pipefail

useradd -m -s /bin/bash deploy
useradd -m -s /bin/bash ops
passwd -l deploy >/dev/null
passwd -l ops >/dev/null

# The key the team uses to reach the box.
mkdir -p /app/keys
ssh-keygen -q -t ed25519 -N '' -C deploy@ci -f /app/keys/deploy_ed25519
chmod 600 /app/keys/deploy_ed25519

install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
install -m 600 -o deploy -g deploy /app/keys/deploy_ed25519.pub /home/deploy/.ssh/authorized_keys

cat > /etc/ssh/sshd_config <<'CFG'
# Managed by hand on this box.
Include /etc/ssh/sshd_config.d/*.conf

Port 2222
HostKey /etc/ssh/ssh_host_ed25519_key
HostKey /etc/ssh/ssh_host_rsa_key

PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
PubkeyAuthentication yes
StrictModes yes
UsePAM yes
PrintMotd no
AcceptEnv LANG LC_*
Subsystem sftp /usr/lib/openssh/sftp-server
CFG
mkdir -p /etc/ssh/sshd_config.d
cat > /etc/ssh/sshd_config.d/20-hardening.conf <<'CFG'
# CIS hardening, applied 2025-03
X11Forwarding no
MaxAuthTries 3
LoginGraceTime 30
ClientAliveInterval 300
CFG

cat > /app/NOTES.md <<'MD'
# build-01 (ct 114)

Debian container on the Proxmox host pve2. Build agents ssh in as `deploy`
(key: /app/keys/deploy_ed25519, sshd on port 2222).

- 2025-03  hardening pass: password logins off, root login off
- 2025-11  moved from root-owned home setup to per-user homes
- today    nobody can log in as deploy any more, CI is red
MD

# Prove it worked before breaking it.
ssh-keygen -A
mkdir -p /run/sshd
/usr/sbin/sshd
sleep 1
ssh -o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
    -i /app/keys/deploy_ed25519 -p 2222 deploy@localhost true
pkill -x sshd
sleep 1

# The incident.
cat > /etc/ssh/sshd_config.d/10-access.conf <<'CFG'
# Only the operations accounts may log in (ticket INFRA-2210)
AllowUsers ops admin
CFG
chmod 770 /home/deploy
chown root:root /home/deploy/.ssh/authorized_keys
usermod -s /usr/sbin/nologin deploy
rm -f /etc/ssh/ssh_host_*
rmdir /run/sshd
