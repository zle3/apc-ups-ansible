"""Fake NMC scp: download copies card.ini; upload merges keys into card.ini."""
import getpass, os, sys, re
CARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "card.ini")
src, dst = sys.argv[-2], sys.argv[-1]
getpass.getpass("ansible@192.0.2.10's password: ")
if src.endswith(".nmc3"):
    import json, os
    ST = os.path.join(os.path.dirname(__file__), "fw_state.json"); s = json.load(open(ST))
    s["nmc"] = os.path.basename(src).split("_")[-1][:-5].replace("-", "."); json.dump(s, open(ST, "w"))
    open(os.path.join(os.path.dirname(__file__), "reboot"), "w").close()
    print("fw   100%   9MB"); sys.exit(1)
if ":" in src:                      # download
    open(dst, "w").write(open(CARD).read())
else:                               # upload: apply key=value per section
    card = open(CARD).read().splitlines()
    section = None
    for line in open(src).read().splitlines():
        m = re.match(r"\[(.+)\]", line)
        if m: section = m.group(1); continue
        if "=" not in line: continue
        k, v = line.split("=", 1)
        cur = None
        for i, c in enumerate(card):
            m2 = re.match(r"\[(.+)\]", c)
            if m2: cur = m2.group(1)
            elif cur == section and c.startswith(k + "="):
                card[i] = k + "=" + v
    open(CARD, "w").write("\n".join(card) + "\n")
print("config.ini   100%   64KB  50.9KB/s   00:01")
sys.exit(1)                          # real card exits 1 after success
