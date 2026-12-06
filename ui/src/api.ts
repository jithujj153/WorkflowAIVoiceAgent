import type { CaseSnapshot, EvalReport, FactoryView, Proof } from "./types";

let guestPromise: Promise<string> | null = null;

export function guestToken(): Promise<string> {
  const saved = sessionStorage.getItem("pakka-token");
  if (saved) return Promise.resolve(saved);
  if (!guestPromise) {
    guestPromise = fetch("/api/guest", { method: "POST" })
      .then(async (response) => {
        if (!response.ok) throw new Error("Could not open a guest session");
        const body = (await response.json()) as { token: string };
        sessionStorage.setItem("pakka-token", body.token);
        return body.token;
      })
      .catch((error: Error) => {
        guestPromise = null;
        throw error;
      });
  }
  return guestPromise;
}

async function getJson<T>(path: string, token: string): Promise<T> {
  const response = await fetch(`${path}?token=${encodeURIComponent(token)}`, { cache: "no-store" });
  if (!response.ok) throw new Error(`${path} failed`);
  return response.json() as Promise<T>;
}

export const fetchFactory = (token: string) => getJson<FactoryView>("/api/factory", token);
export const fetchCase = (token: string, caseId: string) => getJson<CaseSnapshot>(`/api/cases/${caseId}`, token);
export const fetchAudit = (token: string) => getJson<{ audit: { id: string; actor: string; role: string; event: string; ref: string; at: string }[] }>("/api/audit", token);
export const fetchEval = () => fetch("/api/eval", { cache: "no-store" }).then((response) => response.json() as Promise<EvalReport>);
export const fetchProof = () => fetch("/api/proof", { cache: "no-store" }).then((response) => response.json() as Promise<Proof>);

export async function resetFactory(token: string): Promise<void> {
  const response = await fetch(`/api/reset?token=${encodeURIComponent(token)}`, { method: "POST" });
  if (!response.ok) throw new Error("Reset failed");
}

export async function replay(token: string): Promise<CaseSnapshot> {
  const response = await fetch(`/api/replay?token=${encodeURIComponent(token)}`, { method: "POST" });
  if (!response.ok) throw new Error("Replay failed");
  const body = (await response.json()) as { case: CaseSnapshot };
  return body.case;
}

export function openSocket(token: string, caseId: string, role: "owner" | "supervisor"): WebSocket {
  const protocol = location.protocol === "https:" ? "wss" : "ws";
  return new WebSocket(`${protocol}://${location.host}/ws/${caseId}/${role}?token=${encodeURIComponent(token)}`);
}
