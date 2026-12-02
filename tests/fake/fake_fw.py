"""Fake NMC for firmware: state in fw_state.json."""
import sys, getpass, json, os
ST = os.path.join(os.path.dirname(__file__), "fw_state.json")
s = json.load(open(ST))
EXTRA = {
 "dns": "E000: Success\r\nPrimary DNS Server:\t\t192.0.2.53\r\nSecondary DNS Server:\t\t192.0.2.54\r\nDomain Name:\t\t\texample.com\r\nDomain Name IPv6:\t\texample.com\r\nSystem Name Sync: \t\tEnabled\r\n",
 "ntp": "E000: Success\r\nNTP status: Enabled\r\nPrimary NTP Server:\t\t0.pool.ntp.org\r\nSecondary NTP Server:\t\t1.pool.ntp.org\r\n",
 "date": "E000: Success\r\nTime Zone: -08:00\r\n",
 "detstatus -all": "E000: Success\r\nStatus of UPS: On Line, No Alarms Present\r\nRuntime Remaining: 1 hr 2 min 0 sec\r\nBattery State Of Charge: 100.0 %\r\nOutput Watts Percent: 10.4 %\r\nSelf-Test Result: Passed\r\nSelf-Test Date: 01/15/2026\r\n",
 "user -l": "E000: Success\r\napc  Super User\r\nansible  Administrator\r\n",
}
getpass.getpass("ansible@192.0.2.10's password: ")
print("\nType ? for command listing\n")
while True:
    sys.stdout.write("apc>"); sys.stdout.flush()
    cmd = sys.stdin.readline().strip()
    if cmd == "bye":
        json.dump(s, open(ST, "w")); print("\nConnection to 192.0.2.10 closed."); sys.exit(255)
    if cmd == "about":
        out = f"E000: Success\r\nHardware Factory\r\n---------------\r\nModel Number: \t\tAP9641\r\nSerial Number: \t\t5A0000T00000\r\nMAC Address: \t\t00 00 5E 00 53 01\r\n\r\nApplication Module\r\n---------------\r\nName: \t\t\tsu\r\nVersion: \t\tv{s.get('nmc','2.5.3.3')}\r\n\r\nAPC OS(AOS)\r\n---------------\r\nName: \t\t\taos\r\nVersion: \t\tv2.5.3.2\r\n"
    elif cmd == "upsabout":
        out = f"E000: Success\r\nModel: Smart-UPS 1500\r\nSKU: SMT1500RM2UC\r\nSerial Number: 5S0000T00000\r\nFirmware Revision: UPS {s['ver']} (ID1060) \r\n"
    elif cmd == "alarmcount":
        out = f"E000: Success\r\nAlarmCount: {s['alarms']}\r\n"
    elif cmd.startswith("upsfwupdate -install"):
        s["polls"] = 2; s["new"] = cmd.split("_")[-1].split(".enc")[0].replace("-", ".")
        out = "E000: Success\r\n"
    elif cmd == "upsfwupdate -status":
        if s.get("polls", 0) > 0:
            s["polls"] -= 1; out = "E000: Success\r\nStatus: 100k/257k (40%)\r\n"
            if s["polls"] == 0: s["ver"] = s["new"]
        else:
            out = "E000: Success\r\nStatus: No firmware update is in progress\r\n"
    elif cmd == "upsfwupdate -lastresult":
        out = "E000: Success\r\nLast result: Success\r\n"
    elif cmd in EXTRA:
        out = EXTRA[cmd]
    elif cmd.startswith("user -n") or cmd.startswith(("dns -p", "ntp -p", "date -z")):
        out = "E000: Success\r\n"
    else:
        out = "E101: Command Not Found\r\n"
    sys.stdout.write(out + "\r\n")
