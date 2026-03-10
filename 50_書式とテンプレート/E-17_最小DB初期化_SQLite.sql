CREATE TABLE IF NOT EXISTS org_units (
  org_unit_id TEXT PRIMARY KEY,
  parent_org_unit_id TEXT,
  org_unit_type TEXT NOT NULL,
  org_unit_name TEXT NOT NULL,
  status TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
  product_id TEXT PRIMARY KEY,
  org_unit_id TEXT NOT NULL,
  product_code TEXT NOT NULL,
  product_name TEXT NOT NULL,
  product_type TEXT NOT NULL,
  owner_human TEXT,
  status TEXT,
  started_at TEXT,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS actors (
  actor_id TEXT PRIMARY KEY,
  actor_type TEXT NOT NULL,
  actor_name TEXT NOT NULL,
  terminal_name TEXT,
  home_directory TEXT,
  active INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS role_assignments (
  assignment_id TEXT PRIMARY KEY,
  product_id TEXT NOT NULL,
  actor_id TEXT NOT NULL,
  role_code TEXT NOT NULL,
  authority_scope TEXT,
  reports_to_actor_id TEXT,
  active_from TEXT,
  active_to TEXT,
  status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS work_items (
  work_item_id TEXT PRIMARY KEY,
  product_id TEXT NOT NULL,
  thread_id TEXT,
  work_type TEXT NOT NULL,
  title TEXT NOT NULL,
  status TEXT NOT NULL,
  priority TEXT,
  owner_actor_id TEXT,
  blocker_code TEXT,
  due_at TEXT,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS packets (
  packet_id TEXT PRIMARY KEY,
  thread_id TEXT NOT NULL,
  parent_packet_id TEXT,
  from_actor_id TEXT NOT NULL,
  to_actor_id TEXT NOT NULL,
  packet_kind TEXT NOT NULL,
  packet_status TEXT NOT NULL,
  ack_required INTEGER NOT NULL DEFAULT 0,
  sent_at TEXT,
  ack_at TEXT,
  canonical_ref TEXT
);

CREATE TABLE IF NOT EXISTS artifacts (
  artifact_id TEXT PRIMARY KEY,
  product_id TEXT NOT NULL,
  artifact_kind TEXT NOT NULL,
  path TEXT NOT NULL,
  format TEXT,
  is_fixed INTEGER NOT NULL DEFAULT 0,
  is_canonical INTEGER NOT NULL DEFAULT 0,
  generated_by TEXT,
  as_of_utc TEXT
);

CREATE TABLE IF NOT EXISTS fact_snapshots (
  snapshot_id TEXT PRIMARY KEY,
  product_id TEXT NOT NULL,
  fact_scope TEXT NOT NULL,
  entity_key TEXT,
  observed_at TEXT NOT NULL,
  source_kind TEXT,
  source_ref TEXT,
  fact_json TEXT NOT NULL,
  quality_state TEXT
);

CREATE TABLE IF NOT EXISTS decisions (
  decision_id TEXT PRIMARY KEY,
  product_id TEXT NOT NULL,
  decision_scope TEXT NOT NULL,
  subject_key TEXT,
  decision_state TEXT NOT NULL,
  rationale TEXT,
  decided_by_actor_id TEXT,
  approved_by_human TEXT,
  decided_at TEXT NOT NULL,
  source_snapshot_ref TEXT
);

CREATE TABLE IF NOT EXISTS metric_snapshots (
  metric_id TEXT PRIMARY KEY,
  product_id TEXT NOT NULL,
  metric_scope TEXT NOT NULL,
  metric_date TEXT NOT NULL,
  metric_key TEXT NOT NULL,
  metric_value REAL,
  metric_unit TEXT,
  actor_id TEXT,
  source_ref TEXT
);

CREATE TABLE IF NOT EXISTS current_truth_contracts (
  contract_id TEXT PRIMARY KEY,
  product_id TEXT NOT NULL,
  scope TEXT NOT NULL,
  owner_axis TEXT,
  primary_source_kind TEXT,
  fields_json TEXT NOT NULL,
  go_rule_json TEXT,
  update_rule TEXT,
  active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS current_truth_snapshots (
  truth_id TEXT PRIMARY KEY,
  contract_id TEXT NOT NULL,
  product_id TEXT NOT NULL,
  generated_at TEXT NOT NULL,
  state_human TEXT NOT NULL,
  go_signal TEXT,
  missing TEXT,
  go_when TEXT,
  next_action TEXT,
  primary_source_ref TEXT,
  secondary_source_ref TEXT
);

CREATE INDEX IF NOT EXISTS idx_products_org_unit_id
  ON products(org_unit_id);

CREATE INDEX IF NOT EXISTS idx_role_assignments_product_actor
  ON role_assignments(product_id, actor_id);

CREATE INDEX IF NOT EXISTS idx_work_items_product_status
  ON work_items(product_id, status);

CREATE INDEX IF NOT EXISTS idx_packets_thread_status
  ON packets(thread_id, packet_status);

CREATE INDEX IF NOT EXISTS idx_fact_snapshots_product_scope
  ON fact_snapshots(product_id, fact_scope);

CREATE INDEX IF NOT EXISTS idx_metric_snapshots_product_scope_date
  ON metric_snapshots(product_id, metric_scope, metric_date);

CREATE INDEX IF NOT EXISTS idx_current_truth_snapshots_product_generated
  ON current_truth_snapshots(product_id, generated_at);
