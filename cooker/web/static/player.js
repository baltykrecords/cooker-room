// Audio playback in the browser (cooker/ui/player.py). Falls back to a silent clock when there is no sound to play.

export class Player {
  constructor(duration) {
    this.duration = duration;
    this.audio = new Audio();
    this.audio.preservesPitch = false; // the desktop player changes pitch with speed, too
    this.url = null;
    this.speed = 1;
    this.volume = 1;
    try {
      const saved = parseFloat(localStorage.getItem("cooker.volume"));
      if (saved >= 0 && saved <= 1) this.volume = saved;
    } catch { /* not essential */ }
    this.setVolume(this.volume);
    this.loop = null;
    this.silent = true;
    this.silentPlaying = false;
    this.pos = 0;
    this.clock = 0;
    this.audio.addEventListener("error", () => { if (this.url) this.silence(); });
    this.audio.addEventListener("ended", () => { this.audio.currentTime = 0; });
  }

  // a File the browser holds, or the address of the server's copy
  load(source) {
    this.stop();
    if (this.url?.startsWith("blob:")) URL.revokeObjectURL(this.url);
    this.url = typeof source === "string" ? source : URL.createObjectURL(source);
    this.silent = false;
    this.audio.src = this.url;
    this.audio.playbackRate = this.speed;
  }

  silence() {
    const was = this.playing, at = this.pos;
    this.silent = true;
    this.url = null;
    this.pos = at;
    this.silentPlaying = was;
    this.clock = performance.now();
  }

  get playing() { return this.silent ? this.silentPlaying : !this.audio.paused; }

  play() {
    if (!this.duration() || this.playing) return;
    if (this.silent) {
      this.silentPlaying = true;
      this.clock = performance.now();
    } else this.audio.play().catch(() => this.silence());
  }

  pause() {
    this.positionMs();
    this.silentPlaying = false;
    this.audio.pause();
  }

  stop() {
    this.silentPlaying = false;
    this.audio.pause();
    this.pos = 0;
    if (!this.silent) this.audio.currentTime = 0;
  }

  seek(ms) {
    if (!this.duration()) return;
    this.pos = Math.max(0, Math.min(ms, this.duration() - 1));
    this.clock = performance.now();
    if (!this.silent) this.audio.currentTime = this.pos / 1000;
  }

  setVolume(volume) {
    this.volume = volume;
    this.audio.volume = volume ** 2; // squared: the ear hears loudness that way
    try { localStorage.setItem("cooker.volume", volume); } catch { /* not essential */ }
  }

  setSpeed(speed) {
    this.positionMs();
    this.speed = speed;
    this.audio.playbackRate = speed;
  }

  positionMs() {
    if (!this.silent) this.pos = this.audio.currentTime * 1000;
    else if (this.silentPlaying) {
      const now = performance.now();
      this.pos += (now - this.clock) * this.speed;
      this.clock = now;
      if (this.pos >= this.duration() - 1) {
        this.silentPlaying = false;
        this.pos = 0;
      }
    }
    return Math.trunc(this.pos);
  }

  // called every frame: go back to the start of the loop
  follow() {
    if (!this.loop || !this.playing) return;
    const [a, b] = this.loop;
    const t = this.positionMs();
    if (b > a && t >= b) this.seek(a + ((t - b) % (b - a)));
  }
}
