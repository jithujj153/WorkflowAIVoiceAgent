import { useEffect, useState } from "react";

type Session = {
  stream: MediaStream;
  ctx: AudioContext;
  node: AudioWorkletNode;
};

type Handler = {
  send: (data: ArrayBuffer) => boolean;
  done: () => void;
};

export type VoiceStatus = "idle" | "opening" | "listening" | "error";

let session: Session | null = null;
let handler: Handler | null = null;
let opening: Promise<boolean> | null = null;
let status: VoiceStatus = "idle";
let detail = "";
let ended = false;
let level = 0;
const pending: ArrayBuffer[] = [];
const listeners = new Set<() => void>();

function publish() {
  listeners.forEach((listener) => listener());
}

export function voiceLevel(): number {
  return level;
}

export function useVoice(): { status: VoiceStatus; detail: string } {
  const [, setTick] = useState(0);
  useEffect(() => {
    const listener = () => setTick((value) => value + 1);
    listeners.add(listener);
    return () => {
      listeners.delete(listener);
    };
  }, []);
  return { status, detail };
}

export function attachVoice(send: (data: ArrayBuffer) => boolean, done: () => void) {
  handler = { send, done };
  const queued = pending.splice(0, pending.length);
  for (const chunk of queued) {
    if (!send(chunk)) pending.push(chunk);
  }
  if (ended) {
    ended = false;
    done();
  }
}

export function stopVoice() {
  ended = false;
  level = 0;
  pending.length = 0;
  handler = null;
  const current = session;
  session = null;
  status = "idle";
  detail = "";
  if (current) {
    current.stream.getTracks().forEach((track) => track.stop());
    void current.ctx.close();
  }
  publish();
}

export function startVoice(): Promise<boolean> {
  if (session) {
    status = "listening";
    ended = false;
    publish();
    return Promise.resolve(true);
  }
  if (opening) return opening;
  status = "opening";
  detail = "";
  ended = false;
  level = 0;
  publish();
  opening = openMicrophone().finally(() => {
    opening = null;
  });
  return opening;
}

async function openMicrophone(): Promise<boolean> {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, channelCount: 1 },
    });
    const ctx = new AudioContext();
    await ctx.resume();
    await ctx.audioWorklet.addModule(`/pcm-worklet.js?v=${Date.now()}`);
    const source = ctx.createMediaStreamSource(stream);
    const node = new AudioWorkletNode(ctx, "pakka-capture");
    const mute = ctx.createGain();
    mute.gain.value = 0;
    source.connect(node);
    node.connect(mute);
    mute.connect(ctx.destination);
    node.port.onmessage = (event: MessageEvent<ArrayBuffer | { type?: string; value?: number }>) => {
      if (!(event.data instanceof ArrayBuffer)) {
        if (event.data?.type === "level") {
          level = Number(event.data.value) || 0;
          return;
        }
        if (event.data?.type === "silence" && !ended) {
          ended = true;
          const finish = handler?.done;
          queueMicrotask(() => finish?.());
        }
        return;
      }
      if (handler?.send(event.data)) return;
      pending.push(event.data);
      if (pending.length > 400) pending.shift();
    };
    session = { stream, ctx, node };
    status = "listening";
    publish();
    return true;
  } catch {
    status = "error";
    detail = "The browser blocked the microphone. Allow the microphone for this site, then click New voice check again.";
    publish();
    return false;
  }
}
