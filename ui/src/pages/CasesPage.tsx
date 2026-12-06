import { useEffect, useState } from "react";
import { fetchFactory } from "../api";
import type { FactoryView } from "../types";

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

export function CasesPage({ token }: { token: string }) {
  const [view, setView] = useState<FactoryView | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchFactory(token).then(setView).catch((reason: Error) => setError(reason.message));
  }, [token]);

  if (error) return <p className="error">{error}</p>;
  if (!view) return <p className="muted">Loading cases…</p>;

  return (
    <div className="board">
      <div className="page-head">
        <div>
          <h1>Cases</h1>
          <p className="sub">{view.open_orders} open orders · {view.customers} customers</p>
        </div>
      </div>
      <section className="card">
        <div className="card-h"><h2>Open cases</h2><span className="muted">Each row is a different order</span></div>
        <div className="tw">
          <table className="dt">
            <thead>
              <tr>
                <th>Case</th><th>Customer / part</th><th>Due</th>
                <th className="num">Qty due</th><th>Trust grade</th><th>Status</th><th></th>
              </tr>
            </thead>
            <tbody>
              {view.orders.map((order) => (
                <tr key={order.case_id}>
                  <td className="mono"><b>{order.case_id}</b></td>
                  <td><b>{order.customer}</b><div className="muted">{order.product}</div></td>
                  <td>{order.due_label}</td>
                  <td className="num">{order.qty_due.toLocaleString("en-IN")}</td>
                  <td>{gradePill(order.grade)}</td>
                  <td>{statusPill(order.workflow)}</td>
                  <td><a className="btn sm" href={`#/case/${order.case_id}`}>Open</a></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
