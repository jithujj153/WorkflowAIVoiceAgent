import { motion } from "framer-motion";
import { Icon } from "../icons";
import { useCallback, useEffect, useRef, useState } from "react";
import { fetchCase, replay, resetFactory } from "../api";
import type { CaseSnapshot, Plan, PlanAction } from "../types";
import { useRoom } from "../useRoom";
import { SiriOrb } from "../SiriOrb";
import { attachVoice, startVoice, stopVoice, useVoice } from "../voice";

const STEPS = ["Ask", "Verify", "Resolve", "Approve", "Execute"];

const PLAN_STATUS: Record<string, string> = {
  readback: "Needs approval",
  superseded: "Superseded",
  executed: "Written",
  undone: "Reversed",
  expired: "Expired",
};

function progress(snapshot: CaseSnapshot): number {
  if (snapshot.plans.some((plan) => plan.status === "readback")) return 3;
  if (snapshot.actions.length > 0) return 5;
  const state = snapshot.case.state;
  if (state === "ringing" || state === "in_call" || state === "supervisor_unreachable") return 2;
  if (snapshot.presentation.grade !== "NOT_CHECKED") return 1;
  return 0;
}

function kg(value: number): string {
  return value.toLocaleString(undefined, { maximumFractionDigits: 2 });
}

function hoursLabel(hours: number): string {
  return `${Number.isInteger(hours) ? hours.toFixed(0) : hours} h`;
}

function planLine(action: PlanAction, index: number): { key: number; title: string; detail: string } {
  const payload = action.payload;
  if (action.type === "overtime") {
    return { key: index, title: `Overtime, +${String(payload.hours)} h`, detail: `Assigned to ${String(payload.operator)}` };
  }
  if (action.type === "purchase_request") {
    return {
      key: index,
      title: `Purchase request, ${String(payload.bags)} × ${String(payload.bag_kg)} kg bag`,
      detail: `Material short by ${String(payload.kg)} kg`,
    };
  }
  if (action.type === "weighing_task") {
    return { key: index, title: "Weighing task", detail: "Count the pieces that are still unsupported" };
  }
  return { key: index, title: action.type, detail: "" };
}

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

function Countdown({ expiresAt }: { expiresAt: string }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [expiresAt]);
  const left = Math.max(0, Math.ceil((Date.parse(expiresAt) - now) / 1000));
  const minutes = Math.floor(left / 60);
  const seconds = left % 60;
  if (left <= 0) return <p className="refusal">This plan has expired. Approving now is refused.</p>;
  return <p className="tnum">Expires in {minutes}:{String(seconds).padStart(2, "0")}. After that, Approve is refused.</p>;
}

function askLine(order: { customer: string; product: string; qty_due: number; due_at: string }): string {
  const day = new Date(`${order.due_at}T12:00:00`).toLocaleDateString("en-US", { weekday: "long" });
  const part = order.product === "PET cap" ? "cap" : order.product.toLowerCase();
  return `${order.customer} ke ${order.qty_due.toLocaleString("en-IN")} ${part} ${day} jayenge? Pakka batao.`;
}

export function CasePage({ token, caseId }: { token: string; caseId: string }) {
  const [snapshot, setSnapshot] = useState<CaseSnapshot | null>(null);
  const [text, setText] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [sourceKey, setSourceKey] = useState<string | null>(null);
  const [live, setLive] = useState(false);
  const [checking, setChecking] = useState(false);
  const [caption, setCaption] = useState("");
  const voice = useVoice();
  const sendRef = useRef<(payload: object) => boolean>(() => false);
  const bytesRef = useRef<(payload: ArrayBuffer) => boolean>(() => false);

  const load = useCallback(() => {
    fetchCase(token, caseId).then(setSnapshot).catch((reason: Error) => setError(reason.message));
  }, [token, caseId]);
  const onEvent = useCallback((body: Record<string, unknown>) => {
    if (body.type === "hello") setLive(body.live === true);
    if (body.type === "audio" && typeof body.pcm === "string") playPcm(body.pcm, Number(body.rate) || 24000);
    if (body.type === "caption" && body.who === "agent" && typeof body.text === "string") setCaption(body.text);
    if (body.type === "turn_done") setChecking(false);
  }, []);
  const { link, send: sendRoom, sendBytes } = useRoom(token, caseId, "owner", load, onEvent);
  useEffect(() => {
    load();
  }, [load]);
  const prompted = useRef("");
  useEffect(() => {
    if (!snapshot || snapshot.case.id !== caseId || prompted.current === caseId) return;
    prompted.current = caseId;
    setText(askLine(snapshot.order));
  }, [caseId, snapshot]);

  const talkRef = useRef<HTMLDivElement>(null);
  const lineCount = snapshot?.events.filter((event) => event.type === "transcript").length ?? 0;
  useEffect(() => {
    const node = talkRef.current;
    if (node) node.scrollTop = node.scrollHeight;
  }, [lineCount]);

  function send(payload: object) {
    if (!sendRoom(payload)) setNotice("Connection lost. Reopen the case.");
  }

  sendRef.current = sendRoom;
  bytesRef.current = sendBytes;
  const listening = voice.status === "listening";

  function finishSpeaking() {
    stopVoice();
    setChecking(true);
    window.setTimeout(() => setChecking(false), 12000);
    if (!sendRef.current({ type: "mic_end" })) setNotice("Connection lost. Reopen the case.");
  }

  useEffect(() => {
    if (!live) return;
    if (!player) player = new AudioContext();
    void player.resume();
    attachVoice((data) => bytesRef.current(data), finishSpeaking);
  }, [live]);

  if (error) return <p className="error">{error}</p>;
  if (!snapshot) return <p className="muted">Loading the case…</p>;

  const { order, presentation, plans, actions, events, pending, case: current } = snapshot;
  const sources = snapshot.sources ?? [];
  const openPlan = [...plans].reverse().find((plan) => plan.status === "readback");
  const latestPending = [...pending].reverse().find((item) => item.status === "pending" || item.status === "reask");
  const lines = events.filter((event) => event.type === "transcript");
  const timeline = events.filter((event) =>
    ["tool_start", "evidence", "grade", "readback", "plan", "action", "refusal", "call", "undo"].includes(event.type),
  );
  const latestRefusal = [...events].reverse().find((event) => event.type === "refusal");
  const step = progress(snapshot);
  const shownSources = sourceKey === "all" ? sources : sources.filter((record) => record.key === sourceKey);

  return (
    <>
      <p className="banner">
        {voice.status === "error"
          ? voice.detail
          : listening
            ? "Listening. Speak, then pause."
            : voice.status === "opening"
              ? "Opening the microphone."
              : checking
                ? "Checking that against the machine log."
                : live
                  ? "Click Microphone, then speak."
                  : "Live voice is not connected on this socket. Type the check, or replay the Friday case through the engine."}
        {" "}{link === "open" ? "Gateway connected." : link === "connecting" ? "Connecting…" : "Connection lost."}
      </p>
      {(listening || voice.status === "opening") && <SiriOrb active={listening} />}
      <ol className="steps" aria-label="Check progress">
        {STEPS.map((label, index) => (
          <li key={label} className={index < step ? "done" : index === step ? "now" : ""}>
            <i />
            <span>{label}</span>
          </li>
        ))}
      </ol>
      <p className="kicker">{order.customer} · {order.product} · {order.qty_due.toLocaleString()} pcs · due {order.due_at}</p>
      <h1>{current.id}</h1>
      <motion.section className="panel verdict" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.25 }}>
        <div>
          <h2>{presentation.verdict}</h2>
          {presentation.split && <p className="split">{presentation.split}</p>}
          {snapshot.why && <p className="why">{snapshot.why}</p>}
        </div>
        <motion.div key={presentation.grade + presentation.verdict} className={`stamp ${presentation.grade}`}
          initial={{ scale: 1.2, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} transition={{ duration: 0.25 }}>
          {presentation.grade.replace("_", " ")}
        </motion.div>
      </motion.section>

      {snapshot.figures && (
        <section className="metrics" aria-label="Recovery numbers">
          <div className="metric"><b>{snapshot.figures.supported.toLocaleString()}</b><span>Supported</span></div>
          <div className="metric"><b>{snapshot.figures.unsupported.toLocaleString()}</b><span>Unsupported</span></div>
          <div className="metric"><b>{snapshot.figures.remaining.toLocaleString()}</b><span>Still to make</span></div>
          <div className="metric">
            <b>{snapshot.figures.capacity.toLocaleString()}</b>
            <span>Capacity in {hoursLabel(snapshot.figures.hours)}</span>
          </div>
          <div className="metric">
            <b>{kg(snapshot.figures.material_need_kg)} kg</b>
            <span>{kg(snapshot.figures.material_short_kg)} kg short · {kg(snapshot.figures.material_free_kg)} kg on hand</span>
          </div>
        </section>
      )}

      <div className="grid-2">
        <div className="stack">
          <section className="panel">
            <div className="row">
              <h2>Evidence</h2>
              <button type="button" className="ghost" onClick={() => setSourceKey("all")}>Source records</button>
            </div>
            {presentation.evidence.length === 0 && <p className="muted">Not checked yet.</p>}
            {presentation.evidence.length > 0 && (
              <table className="evidence">
                <thead><tr><th>Evidence</th><th>Reported</th><th>Limit</th><th>Result</th></tr></thead>
                <tbody>
                  {presentation.evidence.map((row) => {
                    const correction = [...pending].reverse().find((item) => item.machine === row.machine && item.discarded != null);
                    return (
                      <tr key={row.evidence}>
                        <td data-label="Evidence">
                          {row.evidence}<br />
                          <button type="button" className="textbtn" onClick={() => setSourceKey(row.source_key || "all")}>{row.source}</button>
                        </td>
                        <td data-label="Reported" className="tnum">
                          {correction && <span className="strike">{correction.discarded?.toLocaleString()}</span>}
                          {row.reported == null ? "—" : row.reported.toLocaleString()}
                        </td>
                        <td data-label="Limit" className="tnum">{row.limit == null ? "—" : row.limit.toLocaleString()}</td>
                        <td data-label="Result" className={row.grade ? `grade-${row.grade}` : ""}>{row.result}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            )}
          </section>

          <section className="panel">
            <h2>Recovery plan</h2>
            {latestPending && (
              <p>
                {latestPending.discarded != null && <span className="strike">{latestPending.discarded.toLocaleString()}</span>}
                <span className="pill">{latestPending.value.toLocaleString()} · {latestPending.status}</span>
                <br />{latestPending.readback_text}
              </p>
            )}
            {plans.length === 0 && <p className="muted">No plan is waiting for approval.</p>}
            {[...plans].reverse().map((plan) => (
              <PlanCard key={plan.id} plan={plan} open={plan.id === openPlan?.id} send={send} />
            ))}
            {actions.length > 0 && (
              <table>
                <thead><tr><th>Action</th><th>Key</th><th>Status</th></tr></thead>
                <tbody>
                  {actions.map((action) => (
                    <tr key={action.id}>
                      <td data-label="Action">{action.type}</td>
                      <td data-label="Key">{action.idempotency_key}</td>
                      <td data-label="Status"><span className="pill">{action.status}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
            {actions.some((action) => action.status === "written") && (
              <p><button className="ghost" onClick={() => send({ type: "undo", plan_id: actions.filter((action) => action.status === "written").at(-1)?.plan_id })}>Undo</button></p>
            )}
          </section>
        </div>

        <div className="stack">
          <section className="panel">
            <h2>Conversation</h2>
            <div className="talk" ref={talkRef}>
              {lines.map((line) => (
                <div key={line.id} className={line.actor === "agent" ? "bubble agent" : "bubble"}>
                  <small>{line.actor}</small>
                  {String(line.result.text ?? "")}
                </div>
              ))}
              {listening && <div className="bubble"><small>owner</small>Listening…</div>}
              {checking && <div className="bubble agent"><small>agent</small>Checking the order…</div>}
              {caption && <div className="bubble agent"><small>agent</small>{caption}</div>}
            </div>
            <form className="composer" onSubmit={(event) => { event.preventDefault(); send({ type: "text", text }); }}>
              <input aria-label="Say it or type it" value={text} onChange={(event) => setText(event.target.value)} />
              <button type="submit">Send</button>
              <button
                type="button"
                className={listening ? "mic live" : "mic ghost"}
                aria-label={listening ? "Listening. Click to send." : "Microphone"}
                disabled={voice.status === "error"}
                onClick={() => {
                  if (listening) finishSpeaking();
                  else void startVoice().then((opened) => {
                    if (!opened) setNotice(voice.detail || "The browser blocked the microphone.");
                  });
                }}
              >
                {listening ? <SiriOrb active compact /> : <Icon name="mic" />}
              </button>
            </form>
            {current.state === "ringing" && <p><a href={`#/supervisor/${caseId}`}>Supervisor is ringing. Open the supervisor screen.</a></p>}
            {notice && <p className="error">{notice}</p>}
          </section>
          <section className="panel">
            <h2>Agent timeline</h2>
            <div className="timeline">
              {timeline.map((event) => (
                <motion.div key={event.id} initial={{ opacity: 0, x: 8 }} animate={{ opacity: 1, x: 0 }} className={event.type === "refusal" ? "refusal" : ""}>
                  {event.tool || event.type} · {event.type}
                  {event.type === "refusal" && ` · ${String(event.result.message ?? event.result.code ?? "")}`}
                </motion.div>
              ))}
            </div>
          </section>
          <section className="panel">
            <h2>Failure states</h2>
            <p className="muted">Each control calls the server. A refusal is written to the timeline.</p>
            <div className="row">
              <button type="button" className="ghost" onClick={() => send({ type: "verify" })}>Run the check</button>
              <button type="button" className="ghost" onClick={() => send({ type: "complete" })}>Mark complete</button>
              <a className="btn" href={`#/supervisor/${caseId}`}>Supervisor tries to approve</a>
              {caseId === "MEH-4502"
                ? <a className="btn" href="#/case/GUP-4471">Back to Friday case</a>
                : <a className="btn" href="#/case/MEH-4502">Case with no run log</a>}
            </div>
            {caseId === "MEH-4502" && (
              <p>This order has no run log and no issue slip. Run the check. The grade stays Unknown.</p>
            )}
            {latestRefusal && <p className="refusal">{String(latestRefusal.result.message ?? "")}</p>}
          </section>
          <div className="row">
            <button className="ghost" onClick={() => replay(token).then(setSnapshot).catch((reason: Error) => setError(reason.message))}>Replay Friday check</button>
            <button className="ghost" onClick={() => resetFactory(token).then(load)}>Reset this guest</button>
          </div>
        </div>
      </div>

      {sourceKey !== null && (
        <div className="drawer-back" onClick={() => setSourceKey(null)}>
          <aside className="drawer" role="dialog" aria-label="Source records" onClick={(event) => event.stopPropagation()}>
            <div className="row">
              <h2>Source records</h2>
              <button type="button" className="ghost" onClick={() => setSourceKey(null)}>Close</button>
            </div>
            {shownSources.length === 0 && <p>No run log and no issue slip are on file for this order.</p>}
            {shownSources.map((record) => (
              <section key={`${record.key}-${record.title}`}>
                <h3>{record.title}</h3>
                {record.lines.map((line) => <p key={line}>{line}</p>)}
              </section>
            ))}
          </aside>
        </div>
      )}
    </>
  );
}

function PlanCard({ plan, open, send }: { plan: Plan; open: boolean; send: (payload: object) => void }) {
  const quiet = plan.status === "superseded" || plan.status === "expired";
  return (
    <div className={quiet ? "plan dead" : "plan"}>
      <p><span className="pill">{PLAN_STATUS[plan.status] ?? plan.status}</span> {plan.id}</p>
      {plan.actions.map((action, index) => {
        const line = planLine(action, index);
        return (
          <div className="line" key={line.key}>
            <b>{line.title}</b>
            <span>{line.detail}</span>
          </div>
        );
      })}
      {open && (
        <>
          <p>{plan.readback}</p>
          <p className="muted mono">Hash {plan.hash}</p>
          {plan.expires_at && <Countdown expiresAt={plan.expires_at} />}
          <div className="row">
            <button onClick={() => send({ type: "approve", plan_id: plan.id, hash: plan.hash })}>Approve</button>
            <button className="ghost" onClick={() => send({ type: "revise", operator: "Imran" })}>Use Imran instead</button>
          </div>
        </>
      )}
    </div>
  );
}
