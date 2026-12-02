# UPS Ansible

Configures and updates APC Smart-UPS units that have an AP9641 Network
Management Card 3 (NMC3): accounts, DNS, NTP, time zone, UPS behaviour, config
backups, and firmware for both the network card and the UPS.

Written so someone who has never used Ansible or these cards can pick it up.
Read "Quick start" to use it, "New UPS from the box" to add a unit, and
"Troubleshooting" when something fails.

| | |
|---|---|
| Runs on | Linux or WSL (tested on Ubuntu 26.04), from `~/tools/ansible` |
| Vault password stored in | your password manager |
| Firmware drop folder | `C:\firmware-drop\UPS` |
| Built | November 2026, ansible-core 2.22, OpenSSH 10.2, NMC firmware 3.6.1.2 |

## Security rules (corporate network)

- Only `ansible-core` from PyPI plus `pexpect`. No Galaxy collections, no
  callback plugins, no telemetry. Nothing is sent anywhere except to the devices
  in `inventory/hosts.yml`.
- Strict SSH host key checking stays on. Never turn it off to "make it work".
- Passwords live only in `inventory/group_vars/all/vault.yml` (encrypted).
  Tasks that send a password use `no_log: true`.
- CEIP (Schneider usage reporting) is forced off by `configure.yml`.
- `backups/` and `firmware/` are git-ignored. Backups can contain secrets
  (SNMP communities etc.) and are chmod 600.

## Quick start

Every time, in a WSL terminal:

```bash
cd ~/tools/ansible
source .venv/bin/activate          # prompt now starts with (.venv)
```

Every command asks for the vault password (`--ask-vault-pass`). Useful extras:
`--check` = dry run (reads and compares, changes nothing), `--limit ups-03` =
one device only.

| Playbook | What it does | Changes devices? |
|---|---|---|
| `playbooks/onboard.yml` | New devices, one command: trust keys, accounts, configure, firmware, backup, report | yes |
| `playbooks/ping.yml` | Is each device reachable on its management port? | no |
| `playbooks/trust_host_keys.yml` | Scans all SSH host keys, shows fingerprints, asks once, trusts new ones | only this PC's known_hosts |
| `playbooks/info.yml` | Model, serials, MAC, firmware, alarms | no |
| `playbooks/backup.yml` | Copies each card's `config.ini` to `backups/` | no |
| `playbooks/accounts.yml` | Creates the `ansible` and `itadmin` accounts if missing | yes |
| `playbooks/configure.yml` | DNS, NTP, time zone, DST, UPS name, host name, location, contact, system message, low battery, shutdown behaviour, self-test schedule, login lockout, network services, SNMP traps, CEIP off | yes, only what differs |
| `playbooks/site.yml` | accounts + configure + backup in one go | yes |
| `playbooks/firmware.yml` | Card firmware then UPS firmware, to the newest version available | yes, reboots the card |
| `playbooks/report.yml` | CSV of all devices: models, serials, MAC, firmware, battery health (`reports/`, for an asset inventory) | no |

Example: `ansible-playbook playbooks/configure.yml --ask-vault-pass --check`

Every playbook is safe to run again: a second run reports `ok` instead of
`changed` when nothing needs doing.

## One-time setup on a new admin PC

1. Windows: install WSL with Ubuntu (`wsl --install` in an admin PowerShell).
2. In WSL:
   ```bash
   sudo apt install python3-venv openssh-client
   mkdir -p ~/tools && cd ~/tools
   # copy or clone this project here as ~/tools/ansible
   cd ansible
   python3 -m venv .venv
   source .venv/bin/activate
   pip install ansible-core pexpect
   ```
3. Create the vault from `inventory/group_vars/all/vault.yml.example` (see below). Test it:
   `ansible-vault view inventory/group_vars/all/vault.yml`
4. Trust the cards' SSH host keys: `ansible-playbook playbooks/trust_host_keys.yml --ask-vault-pass`
   (see "SSH host keys").
5. `ansible-playbook playbooks/ping.yml --ask-vault-pass`, then `info.yml`.

If the vault file is lost, create a new one and reset the passwords on the cards:

```bash
ansible-vault create inventory/group_vars/all/vault.yml
# contents (single quotes keep special characters safe):
# vault_apc_password: '...'        # Super User "apc" on every card
# vault_ansible_password: '...'    # "ansible" account used by the playbooks
# vault_itadmin_password: '...'   # "itadmin" account people sign in with
# vault_snmp_trap_community: '...' # SNMP trap community string
```

`ansible-vault edit inventory/group_vars/all/vault.yml` changes it later.

## New UPS from the box

Order matters: each step needs the one before.

1. **Serial console (manual, card has no IP yet).** Connect the micro-USB cable
   (Schneider part 960-0603) to the card's console port. Device Manager > Ports
   shows the COM port. Open PuTTY on it: 9600 bps, 8 data bits, no parity,
   1 stop bit, no flow control. Press Enter until `User Name` appears.
2. Log in as `apc` / `apc`. The card makes you set a new Super User password:
   use the one in the vault (`vault_apc_password`).
3. Set the IP, note the SSH fingerprint, then reboot:
   ```
   tcpip -i <ip> -s 255.255.255.0 -g <gateway>
   ssh key -f      (copy the fingerprint it prints)
   reboot          (answer YES)
   ```
   No web login is needed: `onboard.yml` turns CEIP (Schneider usage
   reporting) off. If you do open the web page before running it, answer
   **No** to the CEIP question on first login.
4. **Inventory:** add the UPS to `inventory/hosts.yml` under `apc_nmc3`, with
   `ansible_host` (its IP), `ups_name` (name shown on the card, e.g.
   `APC UPS Rack A Top`), `device_location` (room and position, e.g.
   `Rack A, 1st UPS from top`) and `ssh_fingerprint` (from step 3, pasted as
   printed; MD5 or SHA256, colons/spaces/case don't matter). Example:
   ```yaml
   ups-05:
     ansible_host: 192.0.2.14
     ups_name: APC UPS Rack D
     device_location: Rack D
     ssh_fingerprint: "aa:bb:cc:..."
   ```
5. **Everything else, one command** (several new units at once: list them all).
   Open Ubuntu (WSL) and run:
   ```bash
   cd ~/tools/ansible
   source .venv/bin/activate          # prompt now starts with (.venv)
   ansible-playbook playbooks/onboard.yml --ask-vault-pass --limit <name>[,<name>...]
   ```
   It checks each card's SSH key against `ssh_fingerprint` (no question when
   they match, stops the card when they don't), then creates accounts, applies settings, updates firmware, takes a
   backup and writes `reports/devices_<date>.csv` with serial numbers and MAC
   addresses for an asset inventory. A card that fails a step drops out with the reason;
   the others carry on. Already-done steps are skipped, so it is safe to re-run.

What the setup checklist sets, and where:

| Checklist item | Value | Set in |
|---|---|---|
| Accounts | `apc` Super User, `itadmin` Administrator ("Admin Account Backup", 15 min timeout, serial remote auth override on) | `accounts.yml`, `group_vars/all/site.yml` |
| DNS | 192.0.2.53 (DC1), 192.0.2.54 (DC2), domain example.com (also used as the IPv6 domain: the card cannot leave it empty), host name / system name sync on | `group_vars/all/site.yml` |
| NTP | 0.pool.ntp.org, 1.pool.ntp.org | `group_vars/all/site.yml` |
| Time zone | -08:00, US daylight saving | `group_vars/all/site.yml` |
| Low battery duration | 7 minutes | `group_vars/ups/vars.yml` |
| On-battery shutdown | restart when power returns | `group_vars/ups/vars.yml` |
| UPS name | per unit | `inventory/hosts.yml` |
| Host name / system name | inventory name, e.g. `ups-01` | `inventory/hosts.yml` |
| Location | room and position, per unit | `inventory/hosts.yml` (`device_location`) |
| Contact | IT team (not set while empty) | `group_vars/all/site.yml` (`site_contact`) |
| System message | legal banner (`site_system_message`), then `Battery installed <date>. Config updated <date>`: battery date read from the UPS; the second date moves only when a run changes a setting | `roles/apc_nmc/tasks/ini_settings.yml` |
| Self-test | at start-up and every 14 days | `roles/apc_nmc/defaults/main.yml` |
| Login lockout | 10 failed attempts | `group_vars/all/site.yml` |
| Network services | only HTTPS (TLS 1.2+) and SSH/SCP on; HTTP, FTP, Telnet, SNMPv1/v3 queries, Modbus TCP, BACnet, EtherNet/IP off. Re-applied every run | `roles/apc_nmc/defaults/main.yml` |
| SNMP traps | receiver 1 = 192.0.2.162, SNMPv1, community in the vault (the card has no v2c traps; v1 uses the same community) | `group_vars/all/site.yml`, `vault.yml` |
| CEIP | off | `roles/apc_nmc/defaults/main.yml` |

## SSH host keys

Each card has its own SSH key. The playbooks refuse to connect to a card whose
key is not already trusted, so a fake device cannot steal passwords.

`playbooks/trust_host_keys.yml` (also the first step of `onboard.yml`) scans
every card and decides per card:

- **`ssh_fingerprint` set in `hosts.yml`:** compared automatically. Match =
  trusted without a question; mismatch = that card is stopped. Record it at the
  serial console during setup (`ssh key -f`): the cable is a channel nobody can
  tamper with, so this is the proper check and costs no extra work.
- **No `ssh_fingerprint`** (cards set up before this existed): all of them are
  listed with their fingerprints and you are asked once. Either compare with
  each web UI (Configuration > Network > Console > SSH Host Key), or accept
  them if the management network is trusted. Accepting without checking is
  "trust on first use": a risk only at that first moment; after that any key
  change is caught.

`--check` only lists; `-e trust_new_keys=yes` skips the question. A card whose
trusted key has changed is stopped with a warning and never replaced
automatically.

APC cards offer a single ECDSA key and return nothing when asked for several
key types in one scan, so the playbook asks for each type separately. By hand:

```bash
ssh-keyscan -t ecdsa <ip> | ssh-keygen -l -E md5 -f -
```

If ssh ever says `REMOTE HOST IDENTIFICATION HAS CHANGED`, stop. It is expected
only when the card was replaced or reset. Check the fingerprint in the web UI
first, then remove the old key with `ssh-keygen -R <ip>` and accept the new one.

## Firmware

Drop the downloads from se.com in `C:\firmware-drop\UPS` as they are (the zip, or a
loose `.nmc3` / `.enc`). `firmware.yml` unpacks them into `firmware/apc/` first.
The drop folder is `firmware_source_dir` in `group_vars/all/site.yml`; it is only read.
- Card: the zip holds a self-extracting `apc_hw21_su_<ver>.exe`; the `.nmc3`
  inside it is used (Schneider FA156047). Nothing is executed.
  Download: se.com AP9641 product page > Documents & Downloads > Software/Firmware,
  "NMC3 Smart-UPS (SU)" (not "SUCAN", which is for Smart-UPS Ultra).
- UPS: `<series><ID>UPS_<ver>.enc`, e.g. `SMT1060UPS_02-0.enc` for ID 1060
  (`upsabout` shows the ID; Schneider FAQ000242942 lists the file per ID).

How to spot a card that needs updating: after login, its web UI shows this banner.

![Web UI banner on an NMC that is not on the latest firmware](docs/images/nmc-firmware-not-latest.png)

> **This is not the latest available firmware**
> The latest NMC firmware has been independently certified to the IEC 62443-4-2
> cybersecurity standard. Your device may include a 1-year subscription. To
> activate your included subscription, download the Secure NMC System Tool.
> Learn more at apc.com/secure-nmc.

`firmware.yml` updates the card without the Secure NMC System (SNS) Tool, so you
can dismiss the banner. To list every card's version without logging in to each
one: `ansible-playbook playbooks/firmware.yml --ask-vault-pass --check`.

Each device goes to the newest version in the folder. Older files can stay.
A device with no matching file is skipped with a message. If Schneider requires
a step upgrade, list the in-between version as a waypoint in
`group_vars/apc_nmc3/vars.yml` and put its file in the folder too:

```yaml
nmc_firmware_waypoints: ["2.5.4.4"]
ups_firmware_waypoints: {"1001": ["02.9"]}
```

A waypoint is installed only when it lies between the device's version and
the newest one. `--check` shows the plan, e.g. `2.5.3.3 -> 2.5.4.4 -> 3.6.1.2`.

What happens during an update:
- One device at a time. The first failure stops the run.
- Card: upload (about 20 s), the card installs and reboots (5–10 min), the
  playbook waits and checks the new version. The UPS keeps powering its load.
  Never pull the card or cut power while it reboots.
- UPS: refused if the UPS has active alarms. Output stays on (SMT models allow
  this). If the card asks a question, the playbook stops and shows it; follow
  FAQ000242942 by hand for that unit.

**Knowing when updates come out:** subscribe to Schneider Security Notifications
(https://www.se.com/ww/en/work/support/cybersecurity/security-notifications.jsp).
New card firmware nearly always comes with a security advisory. Then download,
drop in `C:\firmware-drop\UPS`, run `firmware.yml --check`, then `firmware.yml`.
Also worth a monthly calendar reminder.

## Accounts and passwords

| Account | Used by | Role |
|---|---|---|
| `apc` | break-glass only, and `accounts.yml` | Super User |
| `ansible` | these playbooks | Administrator |
| `itadmin` | people signing in | Administrator |

If one card's `apc` password differs from the vault, `accounts.yml` says so for
that card (one attempt only, so no lockout) and the other cards carry on. Give
that card its own password:

```bash
ansible-vault create inventory/host_vars/<name>/vault.yml
# nmc_superuser_password: '...'
```

`accounts.yml` only creates missing accounts. It does **not** change the
password of an existing one. To rotate a password: change it on each card
(web UI: Configuration > Security > Local Users), then update the vault with
`ansible-vault edit`. Change the vault and the cards together: ssh is set to one
password attempt, so a wrong vault password fails fast instead of locking the
account.

Lost `apc` password on a card: follow "Recovering from a Lost Password" in the
NMC3 User Guide (se.com). It needs physical access to the card.

## Backups and restore

`backup.yml` saves `backups/<device>_<date>.ini` on this PC only. Copy them
somewhere safe if this PC matters (they contain secrets: keep them private).
Run it before and after changes.

To restore a card from a backup, upload it as `config.ini`; the card applies
it within about 15 seconds and logs any errors in its event log:

```bash
scp -O backups/<device>_<date>.ini ansible@<ip>:config.ini
```

The card ends a successful scp with exit code 1; "100%" in the output means it worked.

## Layout

```
ansible.cfg                    project settings (inventory path, roles path, host key checking)
inventory/
  hosts.yml                    devices, grouped by type (ups) and platform (apc_nmc3)
  group_vars/
    all/site.yml               site-wide: DNS, NTP, time zone, standard accounts, paths
    all/vault.yml              encrypted passwords (ansible-vault)
    ups/vars.yml               what every UPS should do (low battery, restart on power)
    apc_nmc3/vars.yml          APC NMC3 choices: Super User, firmware folder, waypoints
roles/
  apc_nmc/                     everything about talking to an APC NMC3 card
    defaults/main.yml          fixed platform details (CLI quirks, config.ini mapping)
    tasks/<job>.yml            info, backup, accounts, network_time, ini_settings,
                               firmware_nmc, firmware_ups (+ *_step.yml)
  firmware_plan/               vendor-neutral: unpack downloads, pick newest, add waypoints
playbooks/                     what you run; one play per platform
docs/images/                   screenshots used in this README
firmware/apc/                  firmware unpacked from C:\firmware-drop\UPS (git-ignored)
backups/                       config backups (git-ignored)
reports/                       CSV reports (git-ignored)
```

Where a setting goes:
- Same for every device at the site: `group_vars/all/site.yml`.
- Same for every device of one type (all UPSes): `group_vars/<type>/`.
- About one platform (how it is managed): `group_vars/<platform>/`, or for fixed
  details `roles/<platform>/defaults/main.yml`.
- One device only: next to it in `hosts.yml` (like `ups_name`).

Adding devices:
- Same platform, e.g. another AP9641 UPS: add it under `apc_nmc3` in `hosts.yml`.
- Same platform, a model that needs other settings: make a child group under
  `apc_nmc3` (e.g. `apc_nmc3_srt`) with its own `group_vars/apc_nmc3_srt/`.
- New kind of device (PDU, switch...): add a type group and a platform group in
  `hosts.yml`, a role `roles/<platform>/` with the same task names, and one play
  per playbook for it.

## Troubleshooting

| You see | Meaning / fix |
|---|---|
| `Attempting to decrypt but no vault secrets found` | Add `--ask-vault-pass`. |
| `Decryption failed` | Wrong vault password. |
| `Host key verification failed` | Card's key not trusted yet: see "SSH host keys". |
| `REMOTE HOST IDENTIFICATION HAS CHANGED` | Stop and check the fingerprint in the web UI before accepting. |
| `Permission denied` in the session output | Password in the vault does not match the card. |
| `censored: ... no_log: true` and nothing else | A password task failed. Most tasks print the session output in the next task; if not, run `info.yml` on that device to see what the card says. |
| `E1xx:` codes in the output | The card rejected a command. The text after the code says why. |
| `rc: 255` | Normal: the card always ends SSH sessions that way. Success is judged by "Connection to ... closed." |
| scp `rc: 1` | Normal for this card. Success is judged by "100%". |
| `connection is not using a post-quantum key exchange algorithm` | Information from OpenSSH 10 on this PC. Harmless. |
| `No module named 'pexpect'` / `ansible-playbook: command not found` | Run `source .venv/bin/activate`. |
| Firmware: `No matching firmware file ... skipping` | No file for that device in `C:\firmware-drop\UPS`, or it is already current. |

## How it works (for whoever changes the code)

- The cards have no Python, so normal Ansible modules cannot run on them. Every
  task runs on this PC (`delegate_to: localhost`) and drives the card's SSH CLI
  with `ansible.builtin.expect`, which types commands at each `apc>` prompt.
- `network_cli` (the usual way for switches) needs a "cliconf" plugin for the
  device. None exists for APC NMC.
- Ansible does not template dictionary keys, so the prompt is written literally
  as `"apc>"` in each task's `responses:`.
- Settings with no CLI command (UPS name, low battery, shutdown behaviour, DST,
  CEIP) go through `config.ini`: download, compare, upload a file with only the
  changed keys (the card leaves other settings alone), download again to verify.
- Pattern everywhere: read current state, compare with the wanted state, change
  only what differs, verify. That is why runs are repeatable and `--check` works.
- `scp -O` forces the classic SCP protocol: OpenSSH 9+ uses SFTP by default,
  which the card does not offer.
- Schneider references: AP9641 CLI User Guide (commands), FA156047 (card
  firmware), FAQ000242942 (UPS firmware via CLI), release notes 990-6322X
  (3.6.1.2, inside the firmware zip).
