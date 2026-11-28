export type Role = "admin" | "engineer" | string;

export interface User {
  id: number;
  email: string;
  role: Role;
  created_at: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export type Risk = "low" | "medium" | "high" | string;

export interface Flag {
  name: string;
  enabled: boolean;
  value: unknown;
  feature_type: string;
  feature_id: number | null;
  featurestate_uuid: string | null;
  risk: Risk;
  description: string;
}

export interface InvestigationSummary {
  id: string;
  title: string;
  status: string;
  data_source: "live" | "synthetic" | string;
  project_name: string;
  environment_name: string;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
  minimal_set: string[];
  confidence: string | null;
  approval_status: string | null;
}

export interface Workspace {
  connected: boolean;
  data_source: "live" | "synthetic" | "unavailable";
  project: string;
  environment: string;
  flags: Flag[];
  document_hash: string | null;
  fetched_at: string | null;
  flagsmith_configured: boolean;
  demo_mode: boolean;
  llm_configured: boolean;
  message: string | null;
  recent_investigations: InvestigationSummary[];
}

export interface CheckoutResult {
  ok: boolean;
  error: string | null;
  subtotal: string;
  tax: string;
  shipping: string;
  total: string;
  steps: string[];
}

export interface Experiment {
  sequence: number;
  config: Record<string, boolean>;
  status: string;
  checkout: CheckoutResult | null;
  duration_ms: number;
  repeats: number;
  error: string | null;
  created_at: string;
}

export interface ScenarioIdentity {
  identifier: string;
  plan: string;
  country: string;
  currency: string;
  traits: Record<string, unknown>;
}

export interface ScenarioItem {
  sku: string;
  name: string;
  quantity: number;
  unit_price: string;
}

export interface Scenario {
  name: string;
  description: string;
  identity: ScenarioIdentity;
  cart: {
    subtotal: string;
    items: ScenarioItem[];
  };
}

export interface AgentStep {
  id: string;
  title: string;
  status: "pending" | "completed" | "failed" | string;
  detail: string;
}

export interface AgentPlan {
  agent: string;
  version: number;
  data_source: string;
  llm: {
    configured: boolean;
    used: boolean;
    provider: string;
    model: string | null;
    role: string;
  };
  interpretation: {
    summary: string;
    affected_flow: string;
    suspected_flags: string[];
    keywords: string[];
    source: string;
    confidence: string;
    model?: string;
    provider?: string;
  };
  suspected_flags: Array<{
    name: string;
    enabled: boolean | null;
    risk: Risk;
    risk_rationale: string;
  }>;
  scenario: Scenario;
  constraints: string[];
  steps: AgentStep[];
  outcome?: {
    minimal_set: string[];
    global_minimum: boolean;
    one_minimal: boolean;
    experiments_run: number;
    coverage: number;
    proposed_flag: string | null;
  };
}

export interface MinimisationResult {
  baseline_config: Record<string, boolean>;
  minimal_config: Record<string, boolean>;
  minimal_set: string[];
  one_minimal: boolean;
  global_minimum: boolean;
  exhaustive: boolean;
  search_space_size: number;
  experiments_run: number;
  unique_configs_tested: number;
  budget: number;
  coverage: number;
  duration_ms: number;
  ruled_out: string[];
  alternate_minimal_sets: string[][];
  limitations: string[];
  smaller_failing_set: string[] | null;
}

export interface SingleFlagEffect {
  flag: string;
  action: string;
  status: string;
  fixes_failure: boolean;
  checkout_error: string | null;
}

export interface ReportEvidence {
  baseline: Experiment | null;
  minimal: Experiment | null;
  single_flag_effects: SingleFlagEffect[];
  search: {
    experiments_run: number;
    unique_configs_tested: number;
    search_space_size: number;
    coverage: number;
    exhaustive: boolean;
    global_minimum: boolean;
    one_minimal: boolean;
    duration_ms: number;
  };
}

export interface Proposal {
  action: string;
  flag: string | null;
  environment: string;
  project: string;
  current_enabled?: boolean;
  proposed_enabled?: boolean;
  featurestate_id: number | null;
  featurestate_uuid: string | null;
  risk: Risk;
  risk_rationale: string;
  why_this_flag: string;
  expected_effect: string;
  rollback: string;
  scope: string;
  verification_plan?: string[];
  write_performed: boolean;
}

export interface Report {
  headline: string;
  summary: string;
  root_cause: string;
  confidence: string;
  narrative_source: string;
  llm: {
    configured: boolean;
    used: boolean;
    provider: string;
    model: string | null;
  };
  bug_report: string;
  scenario: Scenario;
  data_source: string;
  minimal_set: string[];
  ruled_out: string[];
  evidence: ReportEvidence;
  remediation: Proposal;
  limitations: string[];
  verified_by: string;
}

export interface Approval {
  id: number;
  status: string;
  proposal: Proposal;
  risk: Risk;
  rollback: string;
  decision_note: string | null;
  created_at: string;
  decided_at: string | null;
  applied_at: string | null;
  apply_result: {
    flag: string;
    enabled: boolean;
    featurestate_id: number;
    before_hash: string;
    after_hash: string;
    hash_changed: boolean;
    verified_fix: boolean;
    verification: Experiment;
    rollback: { performed: boolean; error: string | null };
  } | null;
}

export interface SnapshotMeta {
  project: { name: string };
  environment: { name: string };
  document_hash: string;
  fetched_at: string;
  flag_count: number;
  flags: Array<Omit<Flag, "risk" | "description">>;
}

export interface InvestigationDetail {
  id: string;
  title: string;
  bug_report: string;
  status: string;
  data_source: "live" | "synthetic" | string;
  project_name: string;
  environment_name: string;
  snapshot_hash: string | null;
  scenario: Scenario;
  agent_plan: AgentPlan;
  baseline: Experiment | null;
  result: MinimisationResult | null;
  report: Report | null;
  progress: {
    phase: string;
    message: string;
    percent: number;
    experiments_run?: number;
    minimal_set?: string[];
    data_source?: string;
  };
  error: string | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
  snapshot: SnapshotMeta | null;
  experiments: Experiment[];
  approval: Approval | null;
}

export interface ApprovalApplyResponse {
  status: string;
  message: string;
  apply_result: NonNullable<Approval["apply_result"]>;
}

export interface Health {
  status: string;
  app: string;
  environment: string;
  database: string;
  flagsmith_configured: boolean;
  demo_mode: boolean;
  llm_configured: boolean;
}
