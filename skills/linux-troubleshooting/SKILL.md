---
name: linux-troubleshooting
description: Use for Linux system/service problems - ssh access, systemd services, permissions, networking, containers/VMs, config files.
---
Work like on-call: reproduce, read the logs, fix the cause, reproduce again.
1. Reproduce the exact failure (`ssh -v -o BatchMode=yes user@host true`, `curl -v`, `systemctl status x`).
2. Logs: `journalctl -u x -n 50 --no-pager`, `/var/log/auth.log`, `/var/log/syslog`, the service's own log.
3. Check in order: process running and enabled; listening (`ss -ltnp`); config valid (`sshd -t`, `nginx -t`); firewall; DNS/hosts; disk full (`df -h`); clock.
4. SSH: there are usually 2-4 stacked faults; fixing the first one is not enough.
   - No systemd in containers: `mkdir -p /run/sshd; ssh-keygen -A; sshd -t` (fix every error), start `/usr/sbin/sshd` directly. With systemd on Debian 12/Ubuntu 22.10+, Port/ListenAddress may come from `ssh.socket` (`systemctl cat ssh.socket`, overrides in /etc/systemd/system/ssh.*.d/).
   - Effective config, not the file: `sshd -T -C user=U,host=localhost,addr=127.0.0.1 | grep -Ei 'port|listen|permitroot|passwordauth|pubkeyauth|allowusers|denyusers|allowgroups|authorizedkeysfile|usepam|strictmodes'`. Drop-ins in sshd_config.d are included first and the FIRST value wins: fix the drop-in.
   - Account: `getent passwd U` (shell not nologin/false), `passwd -S U` (not locked: `usermod -U`), /etc/nologin, hosts.deny, iptables. Keys: `~` not group/world-writable, `~/.ssh` 700, `authorized_keys` 600, all owned by U, the right public key inside.
   - "Proxmox"/pct/LXC: likely no real PVE; look at /etc/pve/lxc/*.conf, /etc/network/interfaces, any pct wrapper; work inside the guest.
   - Done only when a real login works for EVERY user/port/credential the task names: `ssh -o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -i KEY -p PORT U@localhost true` (password: sshpass). On failure read `ssh -vv` and `tail /var/log/auth.log` or `sshd -ddd -p 2223`, fix the next fault, re-test. Do not loosen other settings (PasswordAuthentication, PermitRootLogin, StrictModes).
5. Make the fix persistent (config files, enabled at boot), not only a running-process tweak, and keep other settings as they are. Verify with the same command as step 1.
