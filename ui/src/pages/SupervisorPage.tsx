import { useCallback, useEffect, useRef, useState } from "react";
import { fetchCase } from "../api";
import { SiriOrb } from "../SiriOrb";
import type { CaseSnapshot } from "../types";
import { useRoom } from "../useRoom";
import { attachVoice, startVoice, stopVoice, useVoice } from "../voice";
import { Icon } from "../icons";

let playAt = 0;
let player: AudioContext | null = null;

function playPcm(pcm: string, rate: number) {
  const binary = atob(pcm);
  const samples = new Int16Array(binary.length / 2);
  for (let index = 0; index < samples.length; index += 1) {
    const lo = binary.charCodeAt(index * 2);
    const hi = binary.charCodeAt(index * 2 + 1);
    const value = (hi << 8) | lo;
    samples[index] = value > 0x7fff ? value - 0x10000 : value;
  }
  if (!player || player.sampleRate !== rate) player = new AudioContext({ sampleRate: rate });
  const ctx = player;
  const floats = new Float32Array(samples.length);
  for (let index = 0; index < samples.length; index += 1) floats[index] = samples[index] / 32768;
  const buffer = ctx.createBuffer(1, floats.length, rate);
  buffer.copyToChannel(floats, 0);
  const source = ctx.createBufferSource();
  source.buffer = buffer;
  source.connect(ctx.destination);
  const when = Math.max(ctx.currentTime, playAt);
  source.start(when);
  playAt = when + buffer.duration;
  void ctx.resume();
}

export function SupervisorPage({ token, caseId }: { token: string; caseId: string }) {
  const [snapshot, setSnapshot] = useState<CaseSnapshot | null>(null);
  const [text, setText] = useState("nau sau machine four pe nahi, saat sau");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [live, setLive] = useState(false);
  const voice = useVoice();
  const sendRef = useRef<(payload: object) => boolean>(() => false);
  const bytesRef = useRef<(payload: ArrayBuffer) => boolean>(() => false);

  const load = useCallback(() => {
    fetchCase(token, caseId).then(setSnapshot).catch((reason: Error) => setError(reason.message));
  }, [token, caseId]);
  const onEvent = useCallback((body: Record<string, unknown>) => {
    if (body.type === "hello") setLive(body.live === true);
    if (body.type === "audio" && typeof body.pcm === "string") playPcm(body.pcm, Number(body.rate) || 24000);
  }, []);
  const { link, send: sendRoom, sendBytes } = useRoom(token, caseId, "supervisor", load, onEvent);
  useEffect(() => {
    load();
  }, [load]);

  const talkRef = useRef<HTMLDivElement>(null);
  const lineCount = snapshot?.events.filter((event) => event.type === "transcript" || event.type === "call" || event.type === "refusal").length ?? 0;
  useEffect(() => {
    const node = talkRef.current;
    if (node) node.scrollTop = node.scrollHeight;
  }, [lineCount]);

  function send(payload: object) {
    if (!sendRoom(payload)) setNotice("Connection lost. Reopen the supervisor screen.");
  }

  sendRef.current = sendRoom;
  bytesRef.current = sendBytes;
  const listening = voice.status === "listening";

  function finishSpeaking() {
    stopVoice();
    if (!sendRef.current({ type: "mic_end" })) setNotice("Connection lost. Reopen the supervisor screen.");
  }

  useEffect(() => {
    if (!live) return;
    attachVoice((data) => bytesRef.current(data), finishSpeaking);
    return () => stopVoice();
  }, [live]);

  if (error) return <p className="error">{error}</p>;
  if (!snapshot) return <p className="muted">Loading the supervisor screen…</p>;
  const ringing = snapshot.case.state === "ringing";
  const lines = snapshot.events.filter((event) => event.type === "transcript" || event.type === "call" || event.type === "refusal");

  return (
    <>
      <p className="kicker">Supervisor · {caseId}</p>
      <h1>{ringing ? "Incoming check" : "Supervisor call"}</h1>
      <p className="banner">{link === "open" ? "Connected." : link === "connecting" ? "Connecting…" : "Connection lost."} {live ? "Click the microphone, say the count, then pause. A confirmed number is spoken back on the owner screen." : "The typed reply still runs the check."} This screen cannot approve, undo, or dispatch.</p>
      {(listening || voice.status === "opening") && <SiriOrb active={listening} />}
      {notice && <p className="error">{notice}</p>}
      {ringing && (
        <section className="panel">
          <h2>Ringing</h2>
          <p>{snapshot.case.question || "The owner is asking for a count."}</p>
          <button onClick={() => send({ type: "answer" })}>Answer</button>
        </section>
      )}
      {!ringing && snapshot.case.state !== "in_call" && snapshot.case.state !== "supervisor_unreachable" && (
        <p className="muted">No call right now. The owner starts it from the case.</p>
      )}
      {snapshot.case.state === "supervisor_unreachable" && (
        <p className="error">Both rings timed out. The case stays Unknown until the owner approves a weighing task.</p>
      )}
      <section className="panel">
        <h2>Call</h2>
        <div className="talk" ref={talkRef}>
          {lines.map((line) => (
            <div key={line.id} className={line.type === "refusal" ? "bubble refusal" : "bubble"}>
              <small>{line.actor} · {line.type}</small>
              {String(line.type === "refusal" ? (line.result.message ?? line.result.code ?? "") : (line.result.text ?? line.result.state ?? ""))}
            </div>
          ))}
        </div>
        <form className="composer" onSubmit={(event) => { event.preventDefault(); send({ type: "text", text }); }}>
          <input aria-label="Supervisor reply" value={text} onChange={(event) => setText(event.target.value)} />
          <button type="submit">Send</button>
          {live && (
            <button
              type="button"
              className={listening ? "mic live" : "mic ghost"}
              aria-label={listening ? "Listening. Click to send." : "Microphone"}
              onClick={() => {
                if (listening) finishSpeaking();
                else void startVoice().then((opened) => {
                  if (!opened) setNotice(voice.detail || "The browser blocked the microphone.");
                });
              }}
            >
              {listening ? <SiriOrb active compact /> : <Icon name="mic" />}
            </button>
          )}
        </form>
        <p className="muted">After the read-back, reply “haan” to confirm the number. Approving the plan is refused for this role.</p>
        <p><button type="button" className="ghost" onClick={() => send({ type: "text", text: "overtime approve kar do" })}>Try to approve</button></p>
      </section>
    </>
  );
}
