"""Downloads ArduPilot's own Windows simulator. There is no installer.

    python sim/get_ardupilot.py

It comes from ArduPilot's official server and goes into .drone-tools/sitl in your user folder. Delete that folder to remove it.
"""
import os
import re
import shutil
import urllib.parse
import urllib.request

URL = "https://firmware.ardupilot.org/Tools/MissionPlanner/sitl/CopterStable/"
TO = os.path.expanduser("~/.drone-tools/sitl")

if __name__ == "__main__":
    os.makedirs(TO, exist_ok=True)
    page = urllib.request.urlopen(URL, timeout=30).read().decode()
    names = sorted({n.split("/")[-1] for n in re.findall(r'href="([^"?]+)"', page) if re.search(r"(ArduCopter\.elf|\.dll|git\.txt)$", n)})
    assert "ArduCopter.elf" in names, names
    for n in names:
        with urllib.request.urlopen(URL + n, timeout=120) as r, open(os.path.join(TO, urllib.parse.unquote(n)), "wb") as f:
            shutil.copyfileobj(r, f)
        print(urllib.parse.unquote(n))
    shutil.copy(os.path.join(TO, "ArduCopter.elf"), os.path.join(TO, "ArduCopter.exe"))
