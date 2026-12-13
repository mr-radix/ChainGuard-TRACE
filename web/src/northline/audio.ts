// Optional, user-gesture-gated Web Audio winter ambient generator.
// Off by default; never blocks loading; stores nothing.

export class NorthlineAudioController {
  private ctx: AudioContext | null = null;
  private gain: GainNode | null = null;
  private active = false;

  isActive(): boolean {
    return this.active;
  }

  toggle(): boolean {
    if (this.active) {
      this.stop();
      return false;
    }
    this.start();
    return true;
  }

  private start() {
    if (typeof window === "undefined") return;
    const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!AudioCtx) return;

    if (!this.ctx) {
      this.ctx = new AudioCtx();
      this.gain = this.ctx.createGain();
      this.gain.gain.value = 0.04;
      this.gain.connect(this.ctx.destination);

      // Subtle low-frequency graphite drone (two detuned sine oscillators)
      const osc1 = this.ctx.createOscillator();
      const osc2 = this.ctx.createOscillator();
      osc1.type = "sine";
      osc2.type = "sine";
      osc1.frequency.value = 110;
      osc2.frequency.value = 164.81;

      const filter = this.ctx.createBiquadFilter();
      filter.type = "lowpass";
      filter.frequency.value = 260;

      osc1.connect(filter);
      osc2.connect(filter);
      filter.connect(this.gain);
      osc1.start();
      osc2.start();
    }

    if (this.ctx.state === "suspended") {
      void this.ctx.resume();
    }
    if (this.gain) {
      this.gain.gain.setTargetAtTime(0.035, this.ctx.currentTime, 0.25);
    }
    this.active = true;
  }

  stop() {
    if (this.ctx && this.gain) {
      this.gain.gain.setTargetAtTime(0.0, this.ctx.currentTime, 0.15);
    }
    this.active = false;
  }

  dispose() {
    if (this.ctx) {
      void this.ctx.close();
      this.ctx = null;
      this.gain = null;
    }
    this.active = false;
  }
}
