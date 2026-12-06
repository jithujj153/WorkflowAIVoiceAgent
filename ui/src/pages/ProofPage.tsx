import { useEffect, useState } from "react";
import { fetchProof } from "../api";
import type { Proof } from "../types";

export function ProofPage() {
  const [proof, setProof] = useState<Proof | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchProof().then(setProof).catch((reason: Error) => setError(reason.message));
  }, []);

  if (error) return <p className="error">{error}</p>;
  if (!proof) return <p className="muted">Loading…</p>;

  return (
    <>
      <p className="kicker">What actually runs</p>
      <h1>Proof</h1>
      <div className="cards">
        <div className="card"><span>Live model</span><b>{proof.live.connected ? "Connected" : "Not connected"}</b></div>
        <div className="card"><span>p50 / p95</span><b>{proof.latency.n === 0 ? "—" : `${proof.latency.p50} / ${proof.latency.p95}`}</b></div>
        <div className="card"><span>Cost per check</span><b>{proof.cost_inr == null ? "—" : proof.cost_inr}</b></div>
      </div>
      <div className="grid-2">
        <section className="panel">
          <h2>Built</h2>
          <div className="list">{proof.built.map((item) => <div key={item} className="machine"><span>{item}</span></div>)}</div>
        </section>
        <section className="panel">
          <h2>Pilot</h2>
          <div className="list">{proof.pilot.map((item) => <div key={item} className="machine"><span>{item}</span></div>)}</div>
        </section>
      </div>
      <p className="muted">
        ADK installed: {proof.live.adk_installed ? "yes" : "no"}. Vertex configured: {proof.live.vertex_configured ? "yes" : "no"}.
        Model and region stay blank until the Phase 1 probe reads them from the console.
      </p>
    </>
  );
}
