# Fake card

Lets you run every playbook without a real UPS. The scripts in `fake/` stand in
for `ssh` and `scp` to an AP9641 card:

- `fake_fw.py` answers `about`, `upsabout`, `alarmcount`, `dns`, `ntp`, `date`,
  `user -l`, `upsfwupdate ...` like the real CLI, ends sessions with exit 255,
  and keeps its state (firmware versions) in `fw_state.json`.
- `fake_scp.py` serves and merges `card.ini`, prints `100%`, exits 1 (like the card).
  Uploading a `.nmc3` "installs" it and triggers a fake reboot.
- `fake_listener.py` listens on port 18022 and drops for 5 s after an upload,
  so the playbook's "wait for the reboot" steps have something to see.

```bash
source .venv/bin/activate
echo '{"ver":"02.0","alarms":0}' > tests/fake/fw_state.json   # UPS on 02.0, card on 2.5.3.3
python3 tests/fake/fake_listener.py &                          # only needed for firmware.yml

ansible-playbook -i tests/inventory/hosts.yml -e @tests/fake.yml playbooks/info.yml
ansible-playbook -i tests/inventory/hosts.yml -e @tests/fake.yml playbooks/site.yml

# firmware: put dummy files in tests/drop/ first, e.g.
echo x > tests/drop/apc_hw21_su_3-6-1-2.nmc3
echo x > tests/drop/SMT1060UPS_02-1.enc
ansible-playbook -i tests/inventory/hosts.yml -e @tests/fake.yml playbooks/firmware.yml
```

No vault password is needed: `tests/fake.yml` supplies fake ones.
