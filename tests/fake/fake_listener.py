"""Port 18022 'SSH'. When file 'reboot' appears: close 5 s, reopen."""
import socket, time, os
FLAG = os.path.join(os.path.dirname(__file__), "reboot")
def up():
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("127.0.0.1", 18022)); s.listen(); s.settimeout(0.5); return s
s = up(); end = time.time() + 600
while time.time() < end:
    try: c, _ = s.accept(); c.close()
    except socket.timeout: pass
    if os.path.exists(FLAG):
        os.remove(FLAG); s.close(); time.sleep(5); s = up()
