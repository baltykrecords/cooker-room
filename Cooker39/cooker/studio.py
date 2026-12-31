"""Read only Cooker test clock messages from the local Studio log on Windows."""
import json
import math
from pathlib import Path
import time


# Run once in the Server command bar during a local Play session.
COMMAND = " ".join(line.strip() for line in """
do
 local run=game:GetService("RunService")
 assert(run:IsStudio() and run:IsRunning() and run:IsServer(),"Use Play > Server")
 local state=game.ReplicatedStorage.CookerRoom.State
 local http=game:GetService("HttpService")
 local id=http:GenerateGUID(false)
 shared.CookerTestClock=id
 local function send()
  local m=http:JSONDecode(state:GetAttribute("Music") or "{}")
  local t=m.playing and workspace:GetServerTimeNow()-m.start or m.at or 0
  print("COOKER_CLOCK_37 "..http:JSONEncode({stamp=DateTime.now().UnixTimestampMillis,
    at=t,playing=m.playing==true,loaded=m.loaded==true,name=m.name or "",duration=m.duration or 0}))
 end
 local c=state:GetAttributeChangedSignal("Music"):Connect(function()
   if shared.CookerTestClock==id then send() end
 end)
 task.spawn(function()
   while shared.CookerTestClock==id and state.Parent do
     send()
     task.wait(2)
   end
   c:Disconnect()
 end)
end
""".splitlines())


def decode(line, now):
    marker = b"[FLog::CreatorOutput] COOKER_CLOCK_37 "
    if marker not in line or len(line) > 2048:
        return None
    try:
        m = json.loads(line.split(marker, 1)[1])
        if not isinstance(m, dict) or not isinstance(m["name"], str):
            return None
        if not all(type(m[k]) is bool for k in ("playing", "loaded")):
            return None
        if not all(type(m[k]) in (int, float) and math.isfinite(m[k])
                   for k in ("stamp", "at", "duration")):
            return None
        if not -.2 <= now-m["stamp"]/1000 < 5 or not 0 <= m["duration"] <= 900:
            return None
        if -.5 <= m["at"] <= m["duration"]+2:
            return m
    except (ValueError, KeyError, OverflowError, RecursionError):
        pass


class Clock:
    def __init__(self, directory=None):
        self.directory = directory or Path.home() / "AppData/Local/Roblox/logs"
        self.files = {}
        self.next_scan = 0
        self.latest = None

    def close(self):
        for handle, _ in self.files.values():
            handle.close()
        self.files.clear()
        self.latest = None
        self.next_scan = 0

    def scan(self):
        self.next_scan = time.monotonic() + 2
        paths = sorted(self.directory.glob("*_Studio_*_last.log"),
                       key=lambda p:p.stat().st_mtime, reverse=True)[:3]
        for p in list(self.files):
            if p not in paths:
                self.files.pop(p)[0].close()
        for p in paths:
            if p not in self.files:
                handle = p.open("rb", buffering=0)
                self.files[p] = (handle, b"")
                handle.seek(max(0, p.stat().st_size-16384))

    def read(self):
        now = time.time()
        try:
            if time.monotonic() >= self.next_scan:
                self.scan()
            for path, (handle, partial) in self.files.items():
                chunk = handle.read(65536)
                if not chunk:
                    continue
                lines = (partial+chunk).split(b"\n")
                self.files[path] = (handle, lines.pop()[-2048:])
                for line in lines:
                    m = decode(line, now)
                    if m and (not self.latest or m["stamp"] >= self.latest["stamp"]):
                        self.latest = m
        except OSError:
            self.close()
        if self.latest and -.2 <= now-self.latest["stamp"]/1000 < 5:
            return self.latest


def target(m, track, offset, now):
    if not m:
        return "Waiting for Studio", False, 0
    if not m["loaded"]:
        return "Load preset in Studio", False, 0
    expected = track["name"].encode("utf-8")[:48].decode("utf-8", "ignore")
    if (m["name"].rstrip("\ufffd") != expected or
            abs(m["duration"]*1000-min(track["duration_ms"], 900000)) > 250):
        return "Wrong preset", False, 0
    ms = m["at"]*1000
    if m["playing"]:
        ms += now*1000-m["stamp"]+offset
        if ms < m["duration"]*1000:
            return "Playing", True, ms
        return "End", False, 0
    return ("Paused" if ms else "Ready"), False, max(0, ms)
