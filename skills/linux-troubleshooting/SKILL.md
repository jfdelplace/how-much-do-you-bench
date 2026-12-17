---
name: linux-troubleshooting
description: Use for Linux system/service problems - ssh access, systemd services, permissions, networking, containers/VMs, config files.
---
Work like on-call: reproduce, read the logs, fix the cause, reproduce again.
1. Reproduce the exact failure (`ssh -v -o BatchMode=yes user@host true`, `curl -v`, `systemctl status x`).
2. Logs: `journalctl -u x -n 50 --no-pager`, `/var/log/auth.log`, `/var/log/syslog`, the service's own log.
3. Check in order: process running and enabled; listening (`ss -ltnp`); config valid (`sshd -t`, `nginx -t`); firewall; DNS/hosts; disk full (`df -h`); clock.
4. SSH specifics: host keys exist (`ssh-keygen -A`); `/run/sshd` exists; `PubkeyAuthentication yes`, `AuthorizedKeysFile`, `PermitRootLogin` match the need; owner and modes `~` not group-writable, `~/.ssh` 700, `authorized_keys` 600 owned by the user; the right key is in authorized_keys; the user's shell exists and the account is not locked.
5. Make the fix persistent (config files, enabled at boot), not only a running-process tweak, and keep other settings as they are. Verify with the same command as step 1.
