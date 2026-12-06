import { useEffect, useState } from "react";
import { fetchFactory, guestToken } from "./api";
import { Icon, Logo } from "./icons";
import { AuditPage } from "./pages/AuditPage";
import { CasePage } from "./pages/CasePage";
import { CasesPage } from "./pages/CasesPage";
import { CommandPage } from "./pages/CommandPage";
import { EvaluationPage } from "./pages/EvaluationPage";
import { IntroPage } from "./pages/IntroPage";
import { ProofPage } from "./pages/ProofPage";
import { SupervisorPage } from "./pages/SupervisorPage";
import type { FactoryView } from "./types";

function useHash(): string {
  const [hash, setHash] = useState(location.hash || "#/");
  useEffect(() => {
    const onChange = () => setHash(location.hash || "#/");
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  return hash;
}

function route(hash: string): { page: string; caseId: string } {
  const parts = hash.replace(/^#\/?/, "").split("/");
  if (parts[0] === "cases") return { page: "cases", caseId: "" };
  if (parts[0] === "case") return { page: "case", caseId: parts[1] || "GUP-4471" };
  if (parts[0] === "supervisor") return { page: "supervisor", caseId: parts[1] || "GUP-4471" };
  if (parts[0] === "evaluation" || parts[0] === "audit" || parts[0] === "proof") {
    return { page: parts[0], caseId: "" };
  }
  if (parts[0] === "command") return { page: "command", caseId: "" };
  if (!parts[0] || parts[0] === "intro") return { page: "intro", caseId: "" };
  return { page: "command", caseId: "" };
}

const CRUMBS: Record<string, string> = {
  command: "Command center",
  cases: "Cases",
  case: "Cases",
  supervisor: "Supervisor",
  evaluation: "Evaluation",
  audit: "Audit log",
  proof: "Proof",
};

export function App() {
  const hash = useHash();
  const { page, caseId } = route(hash);
  const [token, setToken] = useState("");
  const [error, setError] = useState("");
  const [factory, setFactory] = useState<FactoryView | null>(null);
  const [voiceOn, setVoiceOn] = useState(false);

  useEffect(() => {
    guestToken().then(setToken).catch((reason: Error) => setError(reason.message));
  }, []);

  useEffect(() => {
    if (!token) return;
    fetchFactory(token).then(setFactory).catch(() => undefined);
  }, [token, page]);

  useEffect(() => {
    fetch("/api/health", { cache: "no-store" })
      .then((response) => response.json())
      .then((body: { live?: { connected?: boolean } }) => setVoiceOn(Boolean(body.live?.connected)))
      .catch(() => undefined);
  }, []);

  const operations = [
    { href: "#/command", label: "Command center", icon: "grid", page: "command" },
    { href: "#/cases", label: "Cases", icon: "cases", page: "cases", count: factory?.open_orders },
    { href: "#/supervisor/GUP-4471", label: "Supervisor", icon: "phone", page: "supervisor" },
  ];
  const assurance = [
    { href: "#/evaluation", label: "Evaluation", icon: "flask", page: "evaluation" },
    { href: "#/audit", label: "Audit log", icon: "log", page: "audit" },
    { href: "#/proof", label: "Proof", icon: "shield", page: "proof" },
  ];
  const onSupervisor = page === "supervisor";
  if (page === "intro") return <IntroPage />;

  return (
    <div className="app">
      <aside className="side" aria-label="Primary">
        <a className="logo" href="#/" aria-label="Pakka intro"><Logo /></a>
        <div className="org">
          <span className="av">SP</span>
          <span>
            <b>{factory?.plant ?? "Sharma Polymers"}</b>
            <small>{factory?.plant_line ?? "Plant 1"}</small>
          </span>
        </div>
        <nav aria-label="Sections">
          <div className="navlabel">Operations</div>
          {operations.map((item) => (
            <a key={item.href} href={item.href} aria-current={page === item.page || (item.page === "cases" && page === "case") ? "page" : undefined}>
              <Icon name={item.icon} />
              {item.label}
              {item.count != null && <span className="count">{item.count}</span>}
            </a>
          ))}
          <div className="navlabel">Assurance</div>
          {assurance.map((item) => (
            <a key={item.href} href={item.href} aria-current={page === item.page ? "page" : undefined}>
              <Icon name={item.icon} />
              {item.label}
            </a>
          ))}
        </nav>
        <div className="me">
          <span className="av">{onSupervisor ? "RA" : "OW"}</span>
          <span>
            <b>{onSupervisor ? "Ramesh" : "Factory owner"}</b>
            <small>{onSupervisor ? "Supervisor role" : "Approver role"}</small>
          </span>
        </div>
      </aside>
      <div className="workspace">
        <header className="top">
          <div className="crumbs">
            <span>{factory?.plant ?? "Sharma Polymers"}</span>
            <Icon name="chev" />
            <b>{CRUMBS[page]}</b>
            {caseId && page !== "command" && (
              <>
                <Icon name="chev" />
                <b>{caseId}</b>
              </>
            )}
          </div>
          <span className="grow" />
          <span className="env"><Icon name="info" />{voiceOn ? "Guest session · microphone on" : "Guest session · live voice off"}</span>
        </header>
        <main className="main">
          {error && <p className="error">{error}</p>}
          {!token && !error && <p className="muted">Opening a guest session…</p>}
          {token && page === "command" && <CommandPage token={token} />}
          {token && page === "cases" && <CasesPage token={token} />}
          {token && page === "case" && <CasePage token={token} caseId={caseId} />}
          {token && page === "supervisor" && <SupervisorPage token={token} caseId={caseId} />}
          {token && page === "evaluation" && <EvaluationPage />}
          {token && page === "audit" && <AuditPage token={token} />}
          {token && page === "proof" && <ProofPage />}
        </main>
      </div>
    </div>
  );
}
