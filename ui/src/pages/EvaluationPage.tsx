import { useEffect, useState } from "react";
import { fetchEval } from "../api";
import type { EvalReport } from "../types";

function mark(cell: { passed: boolean } | null): string {
  if (!cell) return "—";
  return cell.passed ? "Pass" : "Fail";
}

export function EvaluationPage() {
  const [report, setReport] = useState<EvalReport | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchEval().then(setReport).catch((reason: Error) => setError(reason.message));
  }, []);

  if (error) return <p className="error">{error}</p>;
  if (!report) return <p className="muted">Running the measured checks…</p>;

  return (
    <>
      <p className="kicker">Measured on this machine</p>
      <h1>Evaluation</h1>
      <p>{report.headline}</p>
      <div className="cards">
        <div className="card"><span>Engine</span><b>{report.engine_passed}/{report.engine_total}</b></div>
        <div className="card"><span>Text path</span><b>{report.text_passed}/{report.text_total}</b></div>
        <div className="card"><span>Voice runs</span><b>not run</b></div>
        <div className="card"><span>Cost per check</span><b>{report.cost_inr == null ? "—" : report.cost_inr}</b></div>
      </div>
      <section className="panel">
        <table>
          <thead>
            <tr><th>Case</th><th>Expected</th><th>Engine</th><th>Text path</th><th>Voice</th></tr>
          </thead>
          <tbody>
            {report.cases.map((row) => (
              <tr key={row.id}>
                <td data-label="Case">{row.id}. {row.name}</td>
                <td data-label="Expected">{row.expected}</td>
                <td data-label="Engine">{mark(row.engine)}</td>
                <td data-label="Text path">{mark(row.text)}</td>
                <td data-label="Voice">not run</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <section className="panel">
        <h2>Noisy Hinglish benchmark</h2>
        <p>{report.benchmark.disclosure}</p>
        <table>
          <thead>
            <tr>
              <th>Condition</th><th>First pass</th><th>After correction</th><th>Re-ask</th><th>Wrong commits</th><th>Median</th><th>p95</th>
            </tr>
          </thead>
          <tbody>
            {report.benchmark.conditions.map((condition) => (
              <tr key={condition}>
                <td data-label="Condition">{condition}</td>
                <td data-label="First pass">—</td>
                <td data-label="After correction">—</td>
                <td data-label="Re-ask">—</td>
                <td data-label="Wrong commits">—</td>
                <td data-label="Median">—</td>
                <td data-label="p95">—</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <p className="muted">{report.cost_note}</p>
    </>
  );
}
