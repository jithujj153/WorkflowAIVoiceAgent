import { useEffect, useState } from "react";
import { fetchAudit } from "../api";

interface AuditRow {
  id: string;
  actor: string;
  role: string;
  event: string;
  ref: string;
  at: string;
}

export function AuditPage({ token }: { token: string }) {
  const [rows, setRows] = useState<AuditRow[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchAudit(token).then((body) => setRows(body.audit)).catch((reason: Error) => setError(reason.message));
  }, [token]);

  if (error) return <p className="error">{error}</p>;
  if (!rows) return <p className="muted">Loading the audit log…</p>;

  return (
    <>
      <p className="kicker">Append-only</p>
      <h1>Audit log</h1>
      <section className="panel">
        <table>
          <thead><tr><th>When</th><th>Role</th><th>Event</th><th>Ref</th></tr></thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id}>
                <td data-label="When">{row.at}</td>
                <td data-label="Role">{row.role}</td>
                <td data-label="Event">{row.event}</td>
                <td data-label="Ref">{row.ref}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  );
}
