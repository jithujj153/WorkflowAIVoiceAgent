import { useEffect, useState } from "react";
import { fetchFactory } from "../api";
import { Icon } from "../icons";
import type { FactoryOrder, FactoryView } from "../types";
import { startVoice } from "../voice";

const GRADES = [
  ["CONFIRMED", "Confirmed", "#137333"],
  ["CONSISTENT", "Consistent", "#D97706"],
  ["CONFLICT", "Conflict", "#B42318"],
  ["UNKNOWN", "Unknown", "#94A3B8"],
  ["NOT_CHECKED", "Not checked", "#CBD5E1"],
] as const;

function gradePill(grade: string | null) {
  const tone = grade === "CONFIRMED" ? "ok" : grade === "CONSISTENT" ? "warn" : grade === "CONFLICT" ? "bad" : "neutral";
  const label = grade === "CONFIRMED" ? "Confirmed"
    : grade === "CONSISTENT" ? "Consistent"
    : grade === "CONFLICT" ? "Conflict"
    : grade === "UNKNOWN" ? "Unknown"
    : "Not checked";
  return <span className={`pill p-${tone}`}><i />{label}</span>;
}

function statusPill(workflow: string) {
  const tone = workflow === "Actions executed" || workflow === "Ready to dispatch" ? "ok"
    : workflow === "Awaiting approval" || workflow === "Awaiting evidence" ? "warn"
    : workflow === "Needs action" ? "bad"
    : workflow === "Verifying" || workflow === "Within limits" ? "info"
    : "";
  return <span className={`pill st ${tone}`}><i />{workflow}</span>;
}

function attentionIcon(order: FactoryOrder): { name: string; tone: string } {
  if (order.workflow === "Awaiting approval") return { name: "clock", tone: "amber" };
  if (order.workflow === "Actions executed") return { name: "check", tone: "green" };
  if (order.grade === "CONFLICT") return { name: "alert", tone: "red" };
  if (order.workflow === "Verifying") return { name: "mic", tone: "blue" };
  if (order.grade === "UNKNOWN") return { name: "info", tone: "slate" };
  return { name: "mic", tone: "blue" };
}

export function CommandPage({ token }: { token: string }) {
  const [view, setView] = useState<FactoryView | null>(null);
  const [error, setError] = useState("");
  const [micError, setMicError] = useState("");

  useEffect(() => {
    fetchFactory(token).then(setView).catch((reason: Error) => setError(reason.message));
  }, [token]);

  if (error) return <p className="error">{error}</p>;
  if (!view) return <p className="muted">Loading the factory…</p>;

  const mixTotal = Object.values(view.grade_mix).reduce((sum, count) => sum + count, 0) || 1;

  return (
    <div className="board">
      <div className="page-head">
        <div>
          <h1>Command center</h1>
          <p className="sub">{view.plant} · Plant 1 · today</p>
        </div>
        <button
          type="button"
          className="btn primary"
          onClick={() => {
            void startVoice().then((opened) => {
              if (opened) location.hash = "#/case/GUP-4471";
              else setMicError("The browser blocked the microphone. Allow the microphone for this site, then click New voice check again.");
            });
          }}
        >
          <Icon name="mic" />New voice check
        </button>
      </div>

      {micError && <p className="error">{micError}</p>}
      <div className="info-banner">
        <Icon name="info" />
        <span>New voice check opens the microphone on the Friday order. Speak after the case page says Listening. The verdict comes from the engine.</span>
      </div>

      <div className="kpis">
        <Kpi label="Open cases" value={view.open_orders} caption={`Across ${view.customers} customers`} tone="blue" icon="cases" />
        <Kpi label="Need attention" value={view.attention_count} caption="Due within 7 days, not yet cleared" tone="amber" icon="alert" />
        <Kpi label="Awaiting your approval" value={view.awaiting_approval} caption="Plans read back, not yet approved" tone="slate" icon="clock" />
        <Kpi label="Actions executed" value={view.actions_executed} caption="This session, still inside undo" tone="green" icon="check" />
      </div>

      <div className="dash">
        <section className="card">
          <div className="card-h"><h2>Needs your attention</h2><span className="muted">Sorted by due date</span></div>
          {view.attention.map((order) => {
            const icon = attentionIcon(order);
            const primary = order.workflow === "Ready to check" || order.workflow === "Awaiting approval";
            return (
              <div className="aq" key={order.case_id}>
                <span className={`kico t-${icon.tone}`}><Icon name={icon.name} /></span>
                <div className="t">
                  <b>{order.case_id} · {order.customer}</b>
                  <small>{order.reason}</small>
                </div>
                <div className="r">
                  {gradePill(order.grade)}
                  <a className={primary ? "btn primary sm" : "btn sm"} href={`#/case/${order.case_id}`}>
                    {order.workflow === "Awaiting approval" ? "Review" : order.grade ? "Open" : "Start check"}
                  </a>
                </div>
              </div>
            );
          })}
        </section>
        <section className="card">
          <div className="card-h"><h2>Trust grade mix</h2><span className="muted">{view.open_orders} open cases</span></div>
          <div className="card-b">
            <div className="mix" role="img" aria-label="Open cases by trust grade">
              {GRADES.filter((row) => view.grade_mix[row[0]] > 0).map(([key, label, color]) => (
                <i key={key} title={label} style={{ width: `${(view.grade_mix[key] / mixTotal) * 100}%`, background: color }} />
              ))}
            </div>
            {GRADES.map(([key, label, color]) => (
              <div className="leg" key={key}><i style={{ background: color }} />{label}<b>{view.grade_mix[key]}</b></div>
            ))}
          </div>
        </section>
      </div>

      <section className="card">
        <div className="card-h"><h2>Cases</h2><span className="muted">Open a row to work the case</span></div>
        <div className="tw">
          <table className="dt">
            <thead>
              <tr>
                <th>Case</th><th>Customer / part</th><th>Due</th>
                <th className="num">Qty due</th><th className="num">Reported</th>
                <th>Trust grade</th><th>Status</th>
              </tr>
            </thead>
            <tbody>
              {view.orders.map((order) => (
                <tr key={order.case_id} className="click" onClick={() => { location.hash = `#/case/${order.case_id}`; }}>
                  <td className="mono"><b>{order.case_id}</b></td>
                  <td><b>{order.customer}</b><div className="muted">{order.product}</div></td>
                  <td>{order.due_label}</td>
                  <td className="num">{order.qty_due.toLocaleString()}</td>
                  <td className="num">{order.reported ? order.reported.toLocaleString() : "—"}</td>
                  <td>{gradePill(order.grade)}</td>
                  <td>{statusPill(order.workflow)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <h2 className="sech">Machines <span className="muted">· showing {view.machines.length} of {view.machine_count}</span></h2>
      <div className="mgrid">
        {view.machines.map((machine) => (
          <article className="card mt" key={machine.id}>
            <div className="top2">
              <b>{machine.name}</b>
              {machine.status === "running"
                ? <span className="pill p-ok"><i />Running</span>
                : <span className={`pill st ${machine.status === "booked" ? "info" : ""}`}><i />{machine.status === "booked" ? "Booked" : "Idle"}</span>}
            </div>
            <div className="hrs">{machine.hours.toFixed(1)} <small>h run today</small></div>
            <div className="bar" role="img" aria-label={`${machine.bar_pct} percent of the longest run today`}><i style={{ width: `${machine.bar_pct}%` }} /></div>
            <small className="note">{machine.note}</small>
          </article>
        ))}
      </div>
    </div>
  );
}

function Kpi({ label, value, caption, tone, icon }: { label: string; value: number; caption: string; tone: string; icon: string }) {
  return (
    <article className="card kpi">
      <div className="kpi-top"><small>{label}</small><span className={`kico t-${tone}`}><Icon name={icon} /></span></div>
      <div className="v tnum">{value}</div>
      <div className="c">{caption}</div>
    </article>
  );
}
