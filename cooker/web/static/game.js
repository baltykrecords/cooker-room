// Studio Test in the browser: the game tells our server what Music sync is doing, and the track here follows it.
// Studio sends the state (the code from command()), the server keeps the last one, and this page waits for news.
// The desktop app does the same through the Studio log (cooker/studio.py), which a browser cannot read.
import { tr } from "./i18n.js";

const KEY = "cooker.link";
const FRESH = 6000; // the game repeats its state every 2 s

// Run once in the Server command bar during a local Play session.
export function command(url) {
  const lua = (text) => JSON.stringify(tr(text));
  return `do
 local run=game:GetService("RunService")
 assert(run:IsStudio() and run:IsRunning() and run:IsServer(),${lua("Paste this in the Server view during Play")})
 local state=game.ReplicatedStorage.CookerRoom.State
 local http=game:GetService("HttpService")
 local id=http:GenerateGUID(false)
 shared.CookerWebClock=id
 local busy,again,told=false,false,""
 local function tell(text) if text~=told then told=text; if text~="" then warn("Cooker Room: "..text) end end end
 local function send()
  if busy then again=true return end
  busy=true
  repeat
   again=false
   local m=http:JSONDecode(state:GetAttribute("Music") or "{}")
   local t=m.playing and workspace:GetServerTimeNow()-m.start or m.at or 0
   local body=http:JSONEncode({stamp=DateTime.now().UnixTimestampMillis,at=t,playing=m.playing==true,loaded=m.loaded==true,name=m.name or "",duration=m.duration or 0})
   local ok,r=pcall(http.RequestAsync,http,{Url=${JSON.stringify(url)},Method="POST",Headers={["Content-Type"]="application/json"},Body=body})
   if not ok then tell(string.find(string.lower(tostring(r)),"not enabled") and ${lua("Turn on Allow HTTP Requests in Game Settings → Security, then start Play again.")} or tostring(r))
   elseif r.StatusCode==404 then tell(${lua("This code is no longer valid. Copy a new one in the analyzer.")}); shared.CookerWebClock=nil
   else tell(r.Success and "" or "HTTP "..r.StatusCode) end
  until not again or shared.CookerWebClock~=id
  busy=false
 end
 local c=state:GetAttributeChangedSignal("Music"):Connect(function() if shared.CookerWebClock==id then send() end end)
 task.spawn(function()
  while shared.CookerWebClock==id and state.Parent do task.spawn(send) task.wait(2) end
  c:Disconnect()
 end)
 print("Cooker Room: "..${lua("connected code is running, go back to Client")})
end`.split("\n").map((line) => line.trim()).join(" ");
}

// what the player should do now: [status, playing, position in ms] (cooker/studio.py: target)
export function target(m, track, offset, now) {
  if (!m || now - m.stamp >= FRESH) return ["Waiting for Studio", false, 0];
  if (!m.loaded) return ["Load preset in Studio", false, 0];
  const expected = new TextDecoder().decode(new TextEncoder().encode(track.name).slice(0, 48)).replace(/\uFFFD+$/, "");
  if (m.name.replace(/\uFFFD+$/, "") !== expected || Math.abs(m.duration * 1000 - Math.min(track.duration_ms, 900000)) > 250) return ["Wrong preset", false, 0];
  let ms = m.at * 1000;
  if (!m.playing) return [ms ? "Paused" : "Ready", false, Math.max(0, ms)];
  ms += now - m.stamp + offset;
  return ms < m.duration * 1000 ? ["Playing", true, ms] : ["End", false, 0];
}

// The game's clock against this computer's. They are the same clock when Studio runs here, and then the answer is 0:
// a small difference is only the time the messages were on their way.
export function clockError(lag, serverNow, sent, received) {
  const error = lag - (serverNow - (sent + received) / 2);
  return Math.abs(error) < 700 ? 0 : error;
}

export class Game {
  constructor(app) {
    this.app = app;
    this.on = false;
    this.offset = 0;
    this.message = null;
    this.error = 0;
    this.run = 0;
    this.fixed = 0;
    this.startup = 60; // ms between asking for sound and hearing it, measured at every start
    this.fresh = false;
  }

  async code(fresh = false) {
    let token = null;
    try { token = fresh ? null : localStorage.getItem(KEY); } catch { /* not essential */ }
    if (!token) {
      ({ token } = await this.app.json("api/link", {}));
      try { localStorage.setItem(KEY, token); } catch { /* not essential */ }
    }
    return (this.token = token);
  }

  async command() {
    const token = await this.code();
    return command(new URL(`sync/${token}`, document.baseURI).href);
  }

  start() {
    this.on = true;
    this.message = null;
    const player = this.app.player;
    this.speed = player.speed;
    player.loop = null;
    player.stop();
    player.setSpeed(1);
    this.listen(++this.run);
    // a browser slows the page down when Studio covers it, so the news itself drives the player, too
    this.timer = setInterval(() => this.follow(), 100);
  }

  stop() {
    this.on = false;
    this.run++;
    clearInterval(this.timer);
    this.aborter?.abort();
    const player = this.app.player;
    player.stop();
    player.setSpeed(this.speed);
    player.loop = this.app.loop;
  }

  async listen(run) {
    let seen = -1;
    while (run === this.run) {
      try {
        const token = this.token ?? await this.code();
        const sent = Date.now();
        this.aborter = new AbortController();
        const news = await this.app.json(`api/link/${token}?after=${seen}`, undefined, "GET", this.aborter.signal);
        if (run !== this.run) return;
        const waited = news.waited || 0;
        if (news.message && news.n !== seen) {
          this.message = news.message;
          this.error = clockError(news.lag, news.now, sent + waited, Date.now());
        }
        seen = news.n;
      } catch (error) {
        if (run !== this.run) return;
        if (error.status === 404) { // the password was changed: old codes stop working
          await this.code(true).catch(() => {});
          this.app.status("The old code stopped working. Press Copy Lua and paste the new one in Studio.");
        }
        await new Promise((r) => setTimeout(r, 1500));
      }
      this.follow();
    }
  }

  follow() {
    const { player, map } = this.app;
    if (!this.on || !map) return;
    const m = this.message && { ...this.message, stamp: this.message.stamp - this.error };
    let [status, playing, ms] = target(m, map.track, this.offset, Date.now());
    if (playing && ms >= 0) {
      const now = performance.now();
      if (!player.playing) {
        player.seek(ms + this.startup);
        player.play();
        this.fixed = now;
        this.fresh = true;
      } else if (now - this.fixed > 300) { // the sound needs a moment to start
        const late = ms - player.positionMs();
        if (this.fresh && Math.abs(late) < 400) this.startup = Math.max(0, Math.min(400, this.startup + late));
        this.fresh = false;
        if (Math.abs(late) > 120) {
          player.seek(ms + this.startup);
          this.fixed = now;
          this.fresh = true;
        } else if (!player.silent) player.audio.playbackRate = 1 + (Math.abs(late) > 12 ? Math.max(-0.02, Math.min(0.02, late / 2000)) : 0);
      }
      if (player.silent) status = "No sound";
    } else if (player.playing || Math.abs(player.positionMs() - ms) > 1) {
      player.pause();
      player.seek(Math.max(0, ms));
      this.app.redraw();
    }
    this.app.showGame(status);
  }
}
