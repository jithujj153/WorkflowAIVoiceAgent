// Downsamples the microphone to 16 kHz PCM16. Playback of model audio is 24 kHz.
// The worklet is loaded only after the owner turns the microphone on, and the
// gateway does not accept the frames until Gemini Live is connected.
class PakkaCapture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.ratio = sampleRate / 16000;
    this.carry = 0;
    this.held = 0;
    this.heard = false;
    this.quietSince = 0;
    this.sentSilence = false;
    this.voiced = 0;
    this.last = 0;
    this.openedAt = currentTime;
    this.lastLevel = 0;
  }

  process(inputs) {
    const channel = inputs[0] && inputs[0][0];
    if (!channel) return true;
    const samples = [];
    for (let index = 0; index < channel.length; index += 1) {
      this.carry += 1;
      this.held = channel[index];
      if (this.carry >= this.ratio) {
        this.carry -= this.ratio;
        const clamped = Math.max(-1, Math.min(1, this.held));
        samples.push(clamped < 0 ? clamped * 0x8000 : clamped * 0x7fff);
      }
    }
    if (samples.length) {
      const pcm = new Int16Array(samples);
      this.port.postMessage(pcm.buffer, [pcm.buffer]);
    }
    let energy = 0;
    for (let index = 0; index < channel.length; index += 1) energy += channel[index] * channel[index];
    const rms = Math.sqrt(energy / channel.length);
    const sinceOpen = currentTime - this.openedAt;
    const speaking = sinceOpen > 1.2 && rms > 0.045;
    if (this.last) this.voiced += speaking ? currentTime - this.last : 0;
    this.last = currentTime;
    if (currentTime - this.lastLevel > 0.08) {
      this.lastLevel = currentTime;
      this.port.postMessage({ type: "level", value: Math.min(1, rms * 6) });
    }
    if (speaking) {
      this.quietSince = 0;
      if (this.voiced > 0.7) this.heard = true;
    } else if (this.heard && !this.sentSilence && sinceOpen > 8) {
      if (!this.quietSince) this.quietSince = currentTime;
      if (currentTime - this.quietSince > 2.4) {
        this.sentSilence = true;
        this.port.postMessage({ type: "silence" });
      }
    }
    return true;
  }
}

registerProcessor("pakka-capture", PakkaCapture);
