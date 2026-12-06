export type GradeName = "CONFLICT" | "UNKNOWN" | "CONFIRMED" | "CONSISTENT" | "NOT_CHECKED";

export interface EvidenceRow {
  evidence: string;
  source: string;
  detail: string;
  result: string;
  grade: string | null;
  machine?: string | null;
  source_key?: string | null;
  reported?: number | null;
  limit?: number | null;
}

export interface Figures {
  supported: number;
  unsupported: number;
  remaining: number;
  capacity: number;
  hours: number;
  material_need_kg: number;
  material_free_kg: number;
  material_short_kg: number;
}

export interface SourceRecord {
  key: string;
  title: string;
  lines: string[];
}

export interface Presentation {
  verdict: string;
  split: string | null;
  grade: GradeName;
  speech: string | null;
  evidence: EvidenceRow[];
}

export interface PlanAction {
  type: string;
  payload: Record<string, unknown>;
}

export interface Plan {
  id: string;
  status: string;
  hash: string;
  readback: string;
  verdict: string;
  expires_at: string;
  actions: PlanAction[];
}

export interface ActionRow {
  id: string;
  plan_id: string;
  type: string;
  payload: Record<string, unknown>;
  status: string;
  idempotency_key: string;
  undo_until: string;
}

export interface PendingNumber {
  id: string;
  value: number;
  discarded: number | null;
  status: string;
  readback_text: string;
  machine: string;
  estimate: boolean;
}

export interface TraceEvent {
  id: string;
  type: string;
  actor: string;
  tool: string;
  result: Record<string, unknown>;
  at: string;
}

export interface CaseSnapshot {
  case: { id: string; state: string; order_id: string; question?: string };
  order: { id: string; customer: string; product: string; qty_due: number; due_at: string };
  plans: Plan[];
  actions: ActionRow[];
  events: TraceEvent[];
  pending: PendingNumber[];
  presentation: Presentation;
  why?: string;
  figures?: Figures | null;
  sources?: SourceRecord[];
}

export interface FactoryOrder {
  id: string;
  case_id: string;
  customer: string;
  product: string;
  qty_due: number;
  due_at: string;
  due_label: string;
  status: string;
  grade: string | null;
  reported: number;
  workflow: string;
  reason: string;
}

export interface FactoryMachine {
  id: string;
  name: string;
  status: string;
  booked_case: string | null;
  hours: number;
  bar_pct: number;
  note: string;
}

export interface FactoryView {
  plant: string;
  plant_line: string;
  machine_count: number;
  running: number;
  open_orders: number;
  customers: number;
  attention_count: number;
  awaiting_approval: number;
  actions_executed: number;
  grade_mix: Record<"CONFIRMED" | "CONSISTENT" | "CONFLICT" | "UNKNOWN" | "NOT_CHECKED", number>;
  attention: FactoryOrder[];
  machines: FactoryMachine[];
  orders: FactoryOrder[];
}

export interface EvalReport {
  headline: string;
  engine_passed: number;
  engine_total: number;
  text_passed: number;
  text_total: number;
  voice: string;
  cost_inr: number | null;
  cost_note: string;
  cases: {
    id: number;
    name: string;
    expected: string;
    engine: { passed: boolean; observed: unknown; detail: string } | null;
    text: { passed: boolean; observed: unknown; detail: string } | null;
    voice: string;
  }[];
  benchmark: { recorded: boolean; disclosure: string; conditions: string[] };
}

export interface Proof {
  live: { connected: boolean; adk_installed: boolean; vertex_configured: boolean; model: string; region: string };
  built: string[];
  pilot: string[];
  cost_inr: number | null;
  latency: { p50: number | null; p95: number | null; n: number };
}
