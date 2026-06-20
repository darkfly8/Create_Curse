-- =============================================================================
-- Construction Project ERP & Inventory Management System
-- PostgreSQL Initial Schema (SRS v2.0 aligned)
-- Version: 1.0
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "citext";

-- ---------------------------------------------------------------------------
-- ENUM TYPES
-- ---------------------------------------------------------------------------

CREATE TYPE project_status AS ENUM (
  'planned', 'active', 'on_hold', 'completed', 'closed', 'archived'
);

CREATE TYPE record_status AS ENUM (
  'draft', 'submitted', 'pending_review', 'approved', 'rejected',
  'revised', 'partially_fulfilled', 'closed', 'cancelled'
);

CREATE TYPE priority_level AS ENUM ('low', 'normal', 'high', 'critical');

CREATE TYPE inventory_tx_type AS ENUM (
  'opening', 'receipt', 'issue', 'return', 'adjustment', 'transfer'
);

CREATE TYPE payment_method AS ENUM (
  'cash', 'bank_transfer', 'cheque', 'mobile_banking', 'other'
);

CREATE TYPE payment_type AS ENUM ('advance', 'partial', 'final', 'adjustment', 'refund');

CREATE TYPE notification_channel AS ENUM ('in_app', 'email', 'push');

CREATE TYPE sync_status AS ENUM ('pending', 'syncing', 'synced', 'conflict', 'failed');

CREATE TYPE conflict_resolution AS ENUM ('pending', 'client_wins', 'server_wins', 'manual', 'merged');

CREATE TYPE valuation_method AS ENUM ('weighted_average', 'fifo', 'specific_identification');

CREATE TYPE mismatch_type AS ENUM (
  'quantity', 'rate', 'material', 'equipment', 'manpower'
);

-- ---------------------------------------------------------------------------
-- CORE: USERS, ROLES, PERMISSIONS
-- ---------------------------------------------------------------------------

CREATE TABLE users (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email           CITEXT NOT NULL UNIQUE,
  password_hash   TEXT NOT NULL,
  full_name       TEXT NOT NULL,
  phone           TEXT,
  is_active       BOOLEAN NOT NULL DEFAULT TRUE,
  is_system_admin BOOLEAN NOT NULL DEFAULT FALSE,
  last_login_at   TIMESTAMPTZ,
  password_changed_at TIMESTAMPTZ,
  two_factor_enabled  BOOLEAN NOT NULL DEFAULT FALSE,
  two_factor_secret   TEXT,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE roles (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code        TEXT NOT NULL UNIQUE,  -- pm, head_estimator, estimator, etc.
  name        TEXT NOT NULL,
  description TEXT,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE permissions (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code        TEXT NOT NULL UNIQUE,  -- e.g. wbs.create, inventory.issue
  module      TEXT NOT NULL,
  action      TEXT NOT NULL,
  description TEXT,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (module, action)
);

CREATE TABLE role_permissions (
  role_id       UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
  permission_id UUID NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
  PRIMARY KEY (role_id, permission_id)
);

-- ---------------------------------------------------------------------------
-- PROJECTS & PROJECT-SCOPED ACCESS
-- ---------------------------------------------------------------------------

CREATE TABLE projects (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code                    TEXT NOT NULL UNIQUE,
  name                    TEXT NOT NULL,
  location                TEXT,
  client_name             TEXT,
  description             TEXT,
  start_date              DATE,
  estimated_completion_date DATE,
  status                  project_status NOT NULL DEFAULT 'planned',
  valuation_method        valuation_method NOT NULL DEFAULT 'weighted_average',
  created_by              UUID REFERENCES users(id),
  created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE user_project_roles (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  project_id  UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  role_id     UUID NOT NULL REFERENCES roles(id),
  is_active   BOOLEAN NOT NULL DEFAULT TRUE,
  assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  assigned_by UUID REFERENCES users(id),
  UNIQUE (user_id, project_id, role_id)
);

CREATE INDEX idx_user_project_roles_project ON user_project_roles(project_id);
CREATE INDEX idx_user_project_roles_user ON user_project_roles(user_id);

-- ---------------------------------------------------------------------------
-- MASTER DATA
-- ---------------------------------------------------------------------------

CREATE TABLE units (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code        TEXT NOT NULL UNIQUE,   -- m, m2, m3, kg, bag, ton
  name        TEXT NOT NULL,
  unit_type   TEXT NOT NULL,          -- length, area, volume, weight, count
  is_active   BOOLEAN NOT NULL DEFAULT TRUE,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE unit_conversions (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  from_unit_id    UUID NOT NULL REFERENCES units(id),
  to_unit_id      UUID NOT NULL REFERENCES units(id),
  conversion_factor NUMERIC(18, 8) NOT NULL CHECK (conversion_factor > 0),
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (from_unit_id, to_unit_id),
  CHECK (from_unit_id <> to_unit_id)
);

CREATE TABLE material_categories (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code        TEXT NOT NULL UNIQUE,
  name        TEXT NOT NULL,
  parent_id   UUID REFERENCES material_categories(id),
  is_active   BOOLEAN NOT NULL DEFAULT TRUE,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE materials (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code            TEXT NOT NULL UNIQUE,
  name            TEXT NOT NULL,
  specification   TEXT,
  category_id     UUID REFERENCES material_categories(id),
  default_unit_id UUID NOT NULL REFERENCES units(id),
  min_stock_level NUMERIC(18, 4) DEFAULT 0,
  barcode         TEXT,
  is_active       BOOLEAN NOT NULL DEFAULT TRUE,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE store_locations (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id  UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  code        TEXT NOT NULL,
  name        TEXT NOT NULL,
  address     TEXT,
  is_active   BOOLEAN NOT NULL DEFAULT TRUE,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (project_id, code)
);

CREATE TABLE vendors (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code        TEXT NOT NULL UNIQUE,
  name        TEXT NOT NULL,
  phone       TEXT,
  email       CITEXT,
  address     TEXT,
  tax_id      TEXT,
  is_active   BOOLEAN NOT NULL DEFAULT TRUE,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE worker_types (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code        TEXT NOT NULL UNIQUE,
  name        TEXT NOT NULL,
  description TEXT,
  is_active   BOOLEAN NOT NULL DEFAULT TRUE,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE equipment_types (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code        TEXT NOT NULL UNIQUE,
  name        TEXT NOT NULL,
  description TEXT,
  is_active   BOOLEAN NOT NULL DEFAULT TRUE,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ---------------------------------------------------------------------------
-- WORK BREAKDOWN STRUCTURE (WBS)
-- ---------------------------------------------------------------------------

CREATE TABLE wbs_nodes (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  parent_id       UUID REFERENCES wbs_nodes(id) ON DELETE RESTRICT,
  code            TEXT NOT NULL,
  name            TEXT NOT NULL,
  description     TEXT,
  sequence_no     INTEGER NOT NULL DEFAULT 0,
  level           INTEGER NOT NULL DEFAULT 1,
  path            TEXT,   -- materialized path e.g. /building/foundation/excavation
  status          record_status NOT NULL DEFAULT 'draft',
  version         INTEGER NOT NULL DEFAULT 1,
  is_leaf         BOOLEAN NOT NULL DEFAULT TRUE,
  created_by      UUID REFERENCES users(id),
  approved_by     UUID REFERENCES users(id),
  approved_at     TIMESTAMPTZ,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (project_id, code, version)
);

CREATE INDEX idx_wbs_nodes_project ON wbs_nodes(project_id);
CREATE INDEX idx_wbs_nodes_parent ON wbs_nodes(parent_id);

CREATE TABLE wbs_revisions (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  wbs_node_id     UUID NOT NULL REFERENCES wbs_nodes(id) ON DELETE CASCADE,
  version         INTEGER NOT NULL,
  snapshot_json   JSONB NOT NULL,
  changed_by      UUID REFERENCES users(id),
  change_reason   TEXT,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (wbs_node_id, version)
);

-- ---------------------------------------------------------------------------
-- ESTIMATION (BASELINE / ESTIMATOR)
-- ---------------------------------------------------------------------------

CREATE TABLE estimations (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  wbs_node_id     UUID NOT NULL REFERENCES wbs_nodes(id),
  title           TEXT NOT NULL,
  version         INTEGER NOT NULL DEFAULT 1,
  status          record_status NOT NULL DEFAULT 'draft',
  total_cost      NUMERIC(18, 2) NOT NULL DEFAULT 0,
  remarks         TEXT,
  created_by      UUID REFERENCES users(id),
  submitted_at    TIMESTAMPTZ,
  approved_by     UUID REFERENCES users(id),
  approved_at     TIMESTAMPTZ,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (project_id, wbs_node_id, version)
);

CREATE INDEX idx_estimations_project ON estimations(project_id);
CREATE INDEX idx_estimations_wbs ON estimations(wbs_node_id);

CREATE TABLE estimation_items (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  estimation_id       UUID NOT NULL REFERENCES estimations(id) ON DELETE CASCADE,
  item_no             INTEGER NOT NULL,
  description         TEXT NOT NULL,
  unit_id             UUID NOT NULL REFERENCES units(id),
  quantity            NUMERIC(18, 4) NOT NULL DEFAULT 0,
  rate                NUMERIC(18, 4) NOT NULL DEFAULT 0,
  total_cost          NUMERIC(18, 2) GENERATED ALWAYS AS (quantity * rate) STORED,
  production_rate     NUMERIC(18, 4),
  work_duration_days  NUMERIC(10, 2),
  boq_reference       TEXT,
  calculation_type    TEXT,  -- excavation, formwork, rebar, custom
  calculation_inputs  JSONB, -- {length, width, depth, count, diameter, shape}
  remarks             TEXT,
  created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (estimation_id, item_no)
);

CREATE TABLE estimation_item_materials (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  estimation_item_id  UUID NOT NULL REFERENCES estimation_items(id) ON DELETE CASCADE,
  material_id         UUID NOT NULL REFERENCES materials(id),
  quantity            NUMERIC(18, 4) NOT NULL,
  unit_id             UUID NOT NULL REFERENCES units(id),
  rate                NUMERIC(18, 4) NOT NULL DEFAULT 0,
  total_cost          NUMERIC(18, 2) GENERATED ALWAYS AS (quantity * rate) STORED
);

CREATE TABLE estimation_item_manpower (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  estimation_item_id  UUID NOT NULL REFERENCES estimation_items(id) ON DELETE CASCADE,
  worker_type_id      UUID NOT NULL REFERENCES worker_types(id),
  quantity            NUMERIC(10, 2) NOT NULL,
  duration_days       NUMERIC(10, 2),
  rate                NUMERIC(18, 4) NOT NULL DEFAULT 0,
  total_cost          NUMERIC(18, 2) GENERATED ALWAYS AS (quantity * COALESCE(duration_days, 1) * rate) STORED
);

CREATE TABLE estimation_item_equipment (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  estimation_item_id  UUID NOT NULL REFERENCES estimation_items(id) ON DELETE CASCADE,
  equipment_type_id   UUID NOT NULL REFERENCES equipment_types(id),
  quantity            NUMERIC(10, 2) NOT NULL,
  duration_days       NUMERIC(10, 2),
  rate                NUMERIC(18, 4) NOT NULL DEFAULT 0,
  total_cost          NUMERIC(18, 2) GENERATED ALWAYS AS (quantity * COALESCE(duration_days, 1) * rate) STORED
);

CREATE TABLE estimation_item_consumables (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  estimation_item_id  UUID NOT NULL REFERENCES estimation_items(id) ON DELETE CASCADE,
  name                TEXT NOT NULL,
  quantity            NUMERIC(18, 4) NOT NULL,
  unit_id             UUID NOT NULL REFERENCES units(id),
  rate                NUMERIC(18, 4) NOT NULL DEFAULT 0,
  total_cost          NUMERIC(18, 2) GENERATED ALWAYS AS (quantity * rate) STORED
);

CREATE TABLE estimation_item_tools (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  estimation_item_id  UUID NOT NULL REFERENCES estimation_items(id) ON DELETE CASCADE,
  name                TEXT NOT NULL,
  quantity            NUMERIC(10, 2) NOT NULL,
  rate                NUMERIC(18, 4) NOT NULL DEFAULT 0,
  total_cost          NUMERIC(18, 2) GENERATED ALWAYS AS (quantity * rate) STORED
);

-- ---------------------------------------------------------------------------
-- EXECUTION ESTIMATION (ENGINEER)
-- ---------------------------------------------------------------------------

CREATE TABLE execution_estimations (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id              UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  wbs_node_id             UUID NOT NULL REFERENCES wbs_nodes(id),
  baseline_estimation_id  UUID NOT NULL REFERENCES estimations(id),
  version                 INTEGER NOT NULL DEFAULT 1,
  status                  record_status NOT NULL DEFAULT 'draft',
  total_cost              NUMERIC(18, 2) NOT NULL DEFAULT 0,
  remarks                 TEXT,
  created_by              UUID REFERENCES users(id),
  approved_by             UUID REFERENCES users(id),
  approved_at             TIMESTAMPTZ,
  created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (project_id, wbs_node_id, version)
);

CREATE TABLE execution_estimation_items (
  id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  execution_estimation_id     UUID NOT NULL REFERENCES execution_estimations(id) ON DELETE CASCADE,
  baseline_estimation_item_id UUID REFERENCES estimation_items(id),
  description                 TEXT NOT NULL,
  unit_id                     UUID NOT NULL REFERENCES units(id),
  quantity                    NUMERIC(18, 4) NOT NULL DEFAULT 0,
  rate                        NUMERIC(18, 4) NOT NULL DEFAULT 0,
  total_cost                  NUMERIC(18, 2) GENERATED ALWAYS AS (quantity * rate) STORED,
  remarks                     TEXT
);

CREATE TABLE estimation_mismatch_alerts (
  id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  execution_estimation_id     UUID NOT NULL REFERENCES execution_estimations(id) ON DELETE CASCADE,
  baseline_estimation_id      UUID NOT NULL REFERENCES estimations(id),
  mismatch_type               mismatch_type NOT NULL,
  field_name                  TEXT,
  baseline_value              TEXT,
  execution_value             TEXT,
  is_resolved                 BOOLEAN NOT NULL DEFAULT FALSE,
  resolved_by                 UUID REFERENCES users(id),
  resolved_at                 TIMESTAMPTZ,
  created_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ---------------------------------------------------------------------------
-- REQUISITIONS
-- ---------------------------------------------------------------------------

CREATE TABLE material_requisitions (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  requisition_no  TEXT NOT NULL,
  wbs_node_id     UUID REFERENCES wbs_nodes(id),
  estimation_id   UUID REFERENCES estimations(id),
  status          record_status NOT NULL DEFAULT 'draft',
  priority        priority_level NOT NULL DEFAULT 'normal',
  required_date   DATE,
  remarks         TEXT,
  created_by      UUID REFERENCES users(id),
  submitted_at    TIMESTAMPTZ,
  approved_at     TIMESTAMPTZ,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (project_id, requisition_no)
);

CREATE TABLE material_requisition_items (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  material_requisition_id UUID NOT NULL REFERENCES material_requisitions(id) ON DELETE CASCADE,
  material_id             UUID NOT NULL REFERENCES materials(id),
  specification           TEXT,
  quantity_requested      NUMERIC(18, 4) NOT NULL CHECK (quantity_requested > 0),
  quantity_approved       NUMERIC(18, 4),
  quantity_issued         NUMERIC(18, 4) NOT NULL DEFAULT 0,
  quantity_fulfilled      NUMERIC(18, 4) NOT NULL DEFAULT 0,
  unit_id                 UUID NOT NULL REFERENCES units(id),
  required_date           DATE,
  priority                priority_level NOT NULL DEFAULT 'normal',
  status                  record_status NOT NULL DEFAULT 'draft',
  UNIQUE (material_requisition_id, material_id, specification)
);

CREATE TABLE manpower_requisitions (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  requisition_no  TEXT NOT NULL,
  wbs_node_id     UUID REFERENCES wbs_nodes(id),
  estimation_id   UUID REFERENCES estimations(id),
  status          record_status NOT NULL DEFAULT 'draft',
  required_date   DATE,
  remarks         TEXT,
  created_by      UUID REFERENCES users(id),
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (project_id, requisition_no)
);

CREATE TABLE manpower_requisition_items (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  manpower_requisition_id UUID NOT NULL REFERENCES manpower_requisitions(id) ON DELETE CASCADE,
  worker_type_id          UUID NOT NULL REFERENCES worker_types(id),
  quantity                NUMERIC(10, 2) NOT NULL CHECK (quantity > 0),
  duration_days           NUMERIC(10, 2),
  shift                   TEXT,
  supervisor_name         TEXT,
  status                  record_status NOT NULL DEFAULT 'draft'
);

-- ---------------------------------------------------------------------------
-- INVENTORY & STORE LEDGER (APPEND-ONLY)
-- ---------------------------------------------------------------------------

CREATE TABLE inventory_balances (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  store_location_id UUID NOT NULL REFERENCES store_locations(id),
  material_id     UUID NOT NULL REFERENCES materials(id),
  unit_id         UUID NOT NULL REFERENCES units(id),
  opening_stock   NUMERIC(18, 4) NOT NULL DEFAULT 0,
  received_qty    NUMERIC(18, 4) NOT NULL DEFAULT 0,
  issued_qty      NUMERIC(18, 4) NOT NULL DEFAULT 0,
  returned_qty    NUMERIC(18, 4) NOT NULL DEFAULT 0,
  adjusted_qty    NUMERIC(18, 4) NOT NULL DEFAULT 0,
  current_balance NUMERIC(18, 4) NOT NULL DEFAULT 0,
  avg_unit_cost   NUMERIC(18, 4) NOT NULL DEFAULT 0,
  min_stock_level NUMERIC(18, 4) NOT NULL DEFAULT 0,
  last_movement_at TIMESTAMPTZ,
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (project_id, store_location_id, material_id)
);

CREATE INDEX idx_inventory_balances_project ON inventory_balances(project_id);
CREATE INDEX idx_inventory_balances_material ON inventory_balances(material_id);

-- Immutable ledger: no UPDATE/DELETE via application policy
CREATE TABLE inventory_transactions (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id          UUID NOT NULL REFERENCES projects(id),
  store_location_id   UUID NOT NULL REFERENCES store_locations(id),
  material_id         UUID NOT NULL REFERENCES materials(id),
  unit_id             UUID NOT NULL REFERENCES units(id),
  transaction_type    inventory_tx_type NOT NULL,
  quantity            NUMERIC(18, 4) NOT NULL,  -- signed: +in, -out
  unit_cost           NUMERIC(18, 4) NOT NULL DEFAULT 0,
  total_cost          NUMERIC(18, 2) GENERATED ALWAYS AS (quantity * unit_cost) STORED,
  balance_after       NUMERIC(18, 4) NOT NULL,
  reference_type      TEXT,  -- grn, material_issue, material_return, adjustment
  reference_id        UUID,
  batch_no            TEXT,
  wbs_node_id         UUID REFERENCES wbs_nodes(id),
  requisition_item_id UUID REFERENCES material_requisition_items(id),
  remarks             TEXT,
  performed_by        UUID REFERENCES users(id),
  transaction_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  client_tx_uuid      UUID UNIQUE  -- offline deduplication
);

CREATE INDEX idx_inventory_tx_project ON inventory_transactions(project_id);
CREATE INDEX idx_inventory_tx_material ON inventory_transactions(material_id);
CREATE INDEX idx_inventory_tx_reference ON inventory_transactions(reference_type, reference_id);
CREATE INDEX idx_inventory_tx_date ON inventory_transactions(transaction_at);

CREATE TABLE material_batches (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  material_id     UUID NOT NULL REFERENCES materials(id),
  batch_no        TEXT NOT NULL,
  store_location_id UUID NOT NULL REFERENCES store_locations(id),
  quantity        NUMERIC(18, 4) NOT NULL DEFAULT 0,
  unit_cost       NUMERIC(18, 4) NOT NULL DEFAULT 0,
  received_at     TIMESTAMPTZ,
  expiry_date     DATE,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (project_id, material_id, batch_no, store_location_id)
);

CREATE TABLE material_issues (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id              UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  issue_no                TEXT NOT NULL,
  material_requisition_id UUID REFERENCES material_requisitions(id),
  store_location_id       UUID NOT NULL REFERENCES store_locations(id),
  issued_to_user_id       UUID REFERENCES users(id),
  wbs_node_id             UUID REFERENCES wbs_nodes(id),
  status                  record_status NOT NULL DEFAULT 'draft',
  issued_by               UUID REFERENCES users(id),
  issued_at               TIMESTAMPTZ,
  remarks                 TEXT,
  created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (project_id, issue_no)
);

CREATE TABLE material_issue_items (
  id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  material_issue_id           UUID NOT NULL REFERENCES material_issues(id) ON DELETE CASCADE,
  material_requisition_item_id UUID REFERENCES material_requisition_items(id),
  material_id                 UUID NOT NULL REFERENCES materials(id),
  quantity                    NUMERIC(18, 4) NOT NULL CHECK (quantity > 0),
  unit_id                     UUID NOT NULL REFERENCES units(id),
  unit_cost                   NUMERIC(18, 4) NOT NULL DEFAULT 0,
  batch_no                    TEXT
);

CREATE TABLE material_returns (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id          UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  return_no           TEXT NOT NULL,
  material_issue_id   UUID REFERENCES material_issues(id),
  store_location_id   UUID NOT NULL REFERENCES store_locations(id),
  returned_by_user_id UUID REFERENCES users(id),
  status              record_status NOT NULL DEFAULT 'draft',
  returned_at         TIMESTAMPTZ,
  remarks             TEXT,
  created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (project_id, return_no)
);

CREATE TABLE material_return_items (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  material_return_id  UUID NOT NULL REFERENCES material_returns(id) ON DELETE CASCADE,
  material_id         UUID NOT NULL REFERENCES materials(id),
  quantity            NUMERIC(18, 4) NOT NULL CHECK (quantity > 0),
  unit_id             UUID NOT NULL REFERENCES units(id),
  batch_no            TEXT,
  condition_notes     TEXT
);

-- ---------------------------------------------------------------------------
-- PROCUREMENT
-- ---------------------------------------------------------------------------

CREATE TABLE purchase_requests (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  pr_no           TEXT NOT NULL,
  status          record_status NOT NULL DEFAULT 'draft',
  requested_by    UUID REFERENCES users(id),
  required_date   DATE,
  remarks         TEXT,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (project_id, pr_no)
);

CREATE TABLE purchase_request_items (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  purchase_request_id     UUID NOT NULL REFERENCES purchase_requests(id) ON DELETE CASCADE,
  material_id             UUID NOT NULL REFERENCES materials(id),
  material_requisition_item_id UUID REFERENCES material_requisition_items(id),
  quantity                NUMERIC(18, 4) NOT NULL CHECK (quantity > 0),
  unit_id                 UUID NOT NULL REFERENCES units(id),
  estimated_rate          NUMERIC(18, 4),
  remarks                 TEXT
);

CREATE TABLE quotations (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  purchase_request_id UUID NOT NULL REFERENCES purchase_requests(id),
  vendor_id       UUID NOT NULL REFERENCES vendors(id),
  quotation_no    TEXT,
  quotation_date  DATE,
  valid_until     DATE,
  total_amount    NUMERIC(18, 2) NOT NULL DEFAULT 0,
  is_selected     BOOLEAN NOT NULL DEFAULT FALSE,
  remarks         TEXT,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE quotation_items (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  quotation_id    UUID NOT NULL REFERENCES quotations(id) ON DELETE CASCADE,
  material_id     UUID NOT NULL REFERENCES materials(id),
  quantity        NUMERIC(18, 4) NOT NULL,
  unit_id         UUID NOT NULL REFERENCES units(id),
  unit_rate       NUMERIC(18, 4) NOT NULL,
  total_amount    NUMERIC(18, 2) GENERATED ALWAYS AS (quantity * unit_rate) STORED
);

CREATE TABLE purchase_orders (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id          UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  po_no               TEXT NOT NULL,
  purchase_request_id UUID REFERENCES purchase_requests(id),
  vendor_id           UUID NOT NULL REFERENCES vendors(id),
  quotation_id        UUID REFERENCES quotations(id),
  status              record_status NOT NULL DEFAULT 'draft',
  order_date          DATE NOT NULL DEFAULT CURRENT_DATE,
  expected_delivery   DATE,
  total_amount        NUMERIC(18, 2) NOT NULL DEFAULT 0,
  approved_by         UUID REFERENCES users(id),
  approved_at         TIMESTAMPTZ,
  created_by          UUID REFERENCES users(id),
  created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (project_id, po_no)
);

CREATE TABLE purchase_order_items (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  purchase_order_id       UUID NOT NULL REFERENCES purchase_orders(id) ON DELETE CASCADE,
  material_id             UUID NOT NULL REFERENCES materials(id),
  material_requisition_item_id UUID REFERENCES material_requisition_items(id),
  quantity_ordered        NUMERIC(18, 4) NOT NULL CHECK (quantity_ordered > 0),
  quantity_received       NUMERIC(18, 4) NOT NULL DEFAULT 0,
  unit_id                 UUID NOT NULL REFERENCES units(id),
  unit_rate               NUMERIC(18, 4) NOT NULL,
  total_amount            NUMERIC(18, 2) GENERATED ALWAYS AS (quantity_ordered * unit_rate) STORED
);

CREATE TABLE money_requisitions (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id          UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  mr_no               TEXT NOT NULL,
  purchase_order_id   UUID REFERENCES purchase_orders(id),
  amount_requested    NUMERIC(18, 2) NOT NULL CHECK (amount_requested > 0),
  status              record_status NOT NULL DEFAULT 'draft',
  requested_by        UUID REFERENCES users(id),
  approved_by         UUID REFERENCES users(id),
  approved_at         TIMESTAMPTZ,
  created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (project_id, mr_no)
);

-- ---------------------------------------------------------------------------
-- GOODS RECEIPT, BILLS, PAYMENTS
-- ---------------------------------------------------------------------------

CREATE TABLE goods_receipt_notes (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id          UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  grn_no              TEXT NOT NULL,
  purchase_order_id   UUID REFERENCES purchase_orders(id),
  vendor_id           UUID NOT NULL REFERENCES vendors(id),
  store_location_id   UUID NOT NULL REFERENCES store_locations(id),
  status              record_status NOT NULL DEFAULT 'draft',
  received_by         UUID REFERENCES users(id),
  received_at         TIMESTAMPTZ,
  verified_by         UUID REFERENCES users(id),
  verified_at         TIMESTAMPTZ,
  remarks             TEXT,
  created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (project_id, grn_no)
);

CREATE TABLE grn_items (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  grn_id                  UUID NOT NULL REFERENCES goods_receipt_notes(id) ON DELETE CASCADE,
  purchase_order_item_id  UUID REFERENCES purchase_order_items(id),
  material_id             UUID NOT NULL REFERENCES materials(id),
  quantity_received       NUMERIC(18, 4) NOT NULL CHECK (quantity_received > 0),
  unit_id                 UUID NOT NULL REFERENCES units(id),
  unit_rate               NUMERIC(18, 4) NOT NULL,
  batch_no                TEXT,
  total_amount            NUMERIC(18, 2) GENERATED ALWAYS AS (quantity_received * unit_rate) STORED
);

CREATE TABLE bills (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  bill_no         TEXT NOT NULL,
  vendor_id       UUID NOT NULL REFERENCES vendors(id),
  purchase_order_id UUID REFERENCES purchase_orders(id),
  grn_id          UUID REFERENCES goods_receipt_notes(id),
  bill_date       DATE NOT NULL,
  total_amount    NUMERIC(18, 2) NOT NULL,
  status          record_status NOT NULL DEFAULT 'draft',
  submitted_by    UUID REFERENCES users(id),
  verified_by     UUID REFERENCES users(id),
  verified_at     TIMESTAMPTZ,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (project_id, bill_no)
);

CREATE TABLE bill_items (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  bill_id         UUID NOT NULL REFERENCES bills(id) ON DELETE CASCADE,
  material_id     UUID NOT NULL REFERENCES materials(id),
  quantity        NUMERIC(18, 4) NOT NULL,
  unit_id         UUID NOT NULL REFERENCES units(id),
  unit_rate       NUMERIC(18, 4) NOT NULL,
  total_amount    NUMERIC(18, 2) GENERATED ALWAYS AS (quantity * unit_rate) STORED
);

CREATE TABLE payments (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id          UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  voucher_no          TEXT NOT NULL,
  vendor_id           UUID REFERENCES vendors(id),
  paid_to             TEXT NOT NULL,
  payment_date        DATE NOT NULL DEFAULT CURRENT_DATE,
  amount              NUMERIC(18, 2) NOT NULL CHECK (amount > 0),
  payment_method      payment_method NOT NULL,
  payment_type        payment_type NOT NULL,
  reference_type      TEXT,  -- purchase_order, bill, money_requisition
  reference_id        UUID,
  money_requisition_id UUID REFERENCES money_requisitions(id),
  bill_id             UUID REFERENCES bills(id),
  recorded_by         UUID REFERENCES users(id),
  remarks             TEXT,
  created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (project_id, voucher_no)
);

CREATE TABLE payment_adjustments (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  payment_id      UUID NOT NULL REFERENCES payments(id),
  bill_id         UUID NOT NULL REFERENCES bills(id),
  adjustment_amount NUMERIC(18, 2) NOT NULL,
  adjusted_by     UUID REFERENCES users(id),
  adjusted_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  remarks         TEXT
);

-- Immutable payment ledger
CREATE TABLE payment_ledger (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id      UUID NOT NULL REFERENCES projects(id),
  vendor_id       UUID REFERENCES vendors(id),
  entry_type      TEXT NOT NULL,  -- debit, credit
  amount          NUMERIC(18, 2) NOT NULL,
  balance_after   NUMERIC(18, 2) NOT NULL,
  reference_type  TEXT NOT NULL,
  reference_id    UUID NOT NULL,
  recorded_by     UUID REFERENCES users(id),
  recorded_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_payment_ledger_project ON payment_ledger(project_id);

-- ---------------------------------------------------------------------------
-- EXECUTION TRACKING & VARIANCE
-- ---------------------------------------------------------------------------

CREATE TABLE execution_records (
  id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id                  UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  wbs_node_id                 UUID NOT NULL REFERENCES wbs_nodes(id),
  execution_estimation_id     UUID REFERENCES execution_estimations(id),
  material_issue_id           UUID REFERENCES material_issues(id),
  recorded_by                 UUID REFERENCES users(id),
  work_date                   DATE NOT NULL DEFAULT CURRENT_DATE,
  actual_quantity             NUMERIC(18, 4),
  actual_manpower_hours       NUMERIC(10, 2),
  actual_equipment_hours      NUMERIC(10, 2),
  wastage_quantity            NUMERIC(18, 4) NOT NULL DEFAULT 0,
  productivity_rate           NUMERIC(18, 4),
  remarks                     TEXT,
  created_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE execution_record_materials (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  execution_record_id UUID NOT NULL REFERENCES execution_records(id) ON DELETE CASCADE,
  material_id         UUID NOT NULL REFERENCES materials(id),
  estimated_qty       NUMERIC(18, 4) NOT NULL DEFAULT 0,
  issued_qty          NUMERIC(18, 4) NOT NULL DEFAULT 0,
  consumed_qty        NUMERIC(18, 4) NOT NULL DEFAULT 0,
  wastage_qty         NUMERIC(18, 4) NOT NULL DEFAULT 0,
  unit_id             UUID NOT NULL REFERENCES units(id)
);

CREATE TABLE variance_snapshots (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id          UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  wbs_node_id         UUID NOT NULL REFERENCES wbs_nodes(id),
  snapshot_date       DATE NOT NULL DEFAULT CURRENT_DATE,
  estimated_cost      NUMERIC(18, 2) NOT NULL DEFAULT 0,
  actual_cost         NUMERIC(18, 2) NOT NULL DEFAULT 0,
  cost_variance       NUMERIC(18, 2) GENERATED ALWAYS AS (actual_cost - estimated_cost) STORED,
  estimated_material  NUMERIC(18, 4) NOT NULL DEFAULT 0,
  actual_material     NUMERIC(18, 4) NOT NULL DEFAULT 0,
  material_variance   NUMERIC(18, 4) GENERATED ALWAYS AS (actual_material - estimated_material) STORED,
  created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ---------------------------------------------------------------------------
-- WORKFLOW ENGINE
-- ---------------------------------------------------------------------------

CREATE TABLE workflow_definitions (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code            TEXT NOT NULL UNIQUE,  -- wbs_approval, estimation_approval, etc.
  name            TEXT NOT NULL,
  module          TEXT NOT NULL,
  is_active       BOOLEAN NOT NULL DEFAULT TRUE,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE workflow_steps (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  workflow_definition_id  UUID NOT NULL REFERENCES workflow_definitions(id) ON DELETE CASCADE,
  step_order              INTEGER NOT NULL,
  role_id                 UUID NOT NULL REFERENCES roles(id),
  step_name               TEXT NOT NULL,
  is_final                BOOLEAN NOT NULL DEFAULT FALSE,
  UNIQUE (workflow_definition_id, step_order)
);

CREATE TABLE workflow_instances (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  workflow_definition_id  UUID NOT NULL REFERENCES workflow_definitions(id),
  project_id              UUID NOT NULL REFERENCES projects(id),
  entity_type             TEXT NOT NULL,  -- wbs_node, estimation, material_requisition, etc.
  entity_id               UUID NOT NULL,
  current_step_order      INTEGER NOT NULL DEFAULT 1,
  status                  record_status NOT NULL DEFAULT 'submitted',
  submitted_by            UUID REFERENCES users(id),
  submitted_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  completed_at            TIMESTAMPTZ
);

CREATE INDEX idx_workflow_instances_entity ON workflow_instances(entity_type, entity_id);

CREATE TABLE approval_actions (
  id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  workflow_instance_id    UUID NOT NULL REFERENCES workflow_instances(id) ON DELETE CASCADE,
  step_order              INTEGER NOT NULL,
  action                  TEXT NOT NULL,  -- approve, reject, revise, delegate
  acted_by                UUID NOT NULL REFERENCES users(id),
  comments                TEXT,
  acted_at                TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  delegated_to            UUID REFERENCES users(id)
);

-- ---------------------------------------------------------------------------
-- ATTACHMENTS, NOTIFICATIONS, AUDIT, SYNC
-- ---------------------------------------------------------------------------

CREATE TABLE attachments (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id      UUID REFERENCES projects(id) ON DELETE CASCADE,
  entity_type     TEXT NOT NULL,
  entity_id       UUID NOT NULL,
  file_name       TEXT NOT NULL,
  file_path       TEXT NOT NULL,
  mime_type       TEXT,
  file_size_bytes BIGINT,
  uploaded_by     UUID REFERENCES users(id),
  uploaded_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_attachments_entity ON attachments(entity_type, entity_id);

CREATE TABLE notifications (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  project_id      UUID REFERENCES projects(id),
  channel         notification_channel NOT NULL DEFAULT 'in_app',
  title           TEXT NOT NULL,
  message         TEXT NOT NULL,
  entity_type     TEXT,
  entity_id       UUID,
  is_read         BOOLEAN NOT NULL DEFAULT FALSE,
  read_at         TIMESTAMPTZ,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_notifications_user ON notifications(user_id, is_read);

CREATE TABLE notification_preferences (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  event_code      TEXT NOT NULL,
  channel         notification_channel NOT NULL,
  is_enabled      BOOLEAN NOT NULL DEFAULT TRUE,
  UNIQUE (user_id, event_code, channel)
);

-- Immutable audit log
CREATE TABLE audit_logs (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id      UUID REFERENCES projects(id),
  user_id         UUID REFERENCES users(id),
  action_type     TEXT NOT NULL,  -- create, update, delete, approve, reject, login
  entity_type     TEXT NOT NULL,
  entity_id       UUID,
  previous_value  JSONB,
  new_value       JSONB,
  ip_address      INET,
  user_agent      TEXT,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_logs_project ON audit_logs(project_id);
CREATE INDEX idx_audit_logs_entity ON audit_logs(entity_type, entity_id);
CREATE INDEX idx_audit_logs_user ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_created ON audit_logs(created_at);

CREATE TABLE sync_queue (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  client_tx_uuid  UUID NOT NULL UNIQUE,
  user_id         UUID NOT NULL REFERENCES users(id),
  project_id      UUID NOT NULL REFERENCES projects(id),
  entity_type     TEXT NOT NULL,
  entity_id       UUID,
  operation       TEXT NOT NULL,  -- create, update
  payload         JSONB NOT NULL,
  status          sync_status NOT NULL DEFAULT 'pending',
  error_message   TEXT,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  synced_at       TIMESTAMPTZ
);

CREATE TABLE sync_conflicts (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  sync_queue_id       UUID NOT NULL REFERENCES sync_queue(id),
  entity_type         TEXT NOT NULL,
  entity_id           UUID NOT NULL,
  server_version      JSONB NOT NULL,
  client_version      JSONB NOT NULL,
  resolution          conflict_resolution NOT NULL DEFAULT 'pending',
  resolved_by         UUID REFERENCES users(id),
  resolved_at         TIMESTAMPTZ,
  created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ---------------------------------------------------------------------------
-- VIEWS (REPORTING HELPERS)
-- ---------------------------------------------------------------------------

CREATE VIEW v_inventory_current AS
SELECT
  ib.project_id,
  p.code AS project_code,
  p.name AS project_name,
  sl.code AS store_code,
  sl.name AS store_name,
  m.code AS material_code,
  m.name AS material_name,
  u.code AS unit_code,
  ib.opening_stock,
  ib.received_qty,
  ib.issued_qty,
  ib.returned_qty,
  ib.adjusted_qty,
  ib.current_balance,
  ib.avg_unit_cost,
  ib.min_stock_level,
  (ib.current_balance <= ib.min_stock_level) AS is_below_minimum
FROM inventory_balances ib
JOIN projects p ON p.id = ib.project_id
JOIN store_locations sl ON sl.id = ib.store_location_id
JOIN materials m ON m.id = ib.material_id
JOIN units u ON u.id = ib.unit_id;

CREATE VIEW v_pending_approvals AS
SELECT
  wi.id AS workflow_instance_id,
  wi.project_id,
  p.name AS project_name,
  wi.entity_type,
  wi.entity_id,
  wi.status,
  wi.current_step_order,
  ws.step_name,
  r.code AS required_role_code,
  r.name AS required_role_name,
  wi.submitted_at
FROM workflow_instances wi
JOIN projects p ON p.id = wi.project_id
JOIN workflow_definitions wd ON wd.id = wi.workflow_definition_id
JOIN workflow_steps ws ON ws.workflow_definition_id = wd.id
  AND ws.step_order = wi.current_step_order
JOIN roles r ON r.id = ws.role_id
WHERE wi.status IN ('submitted', 'pending_review');

-- ---------------------------------------------------------------------------
-- SEED: DEFAULT ROLES
-- ---------------------------------------------------------------------------

INSERT INTO roles (code, name) VALUES
  ('sys_admin',       'System Administrator'),
  ('project_manager', 'Project Manager'),
  ('head_estimator',  'Head Estimator'),
  ('construction_manager', 'Construction Manager'),
  ('estimator',       'Estimator'),
  ('project_engineer','Project Engineer'),
  ('purchase_officer','Purchase Officer'),
  ('admin_officer',   'Admin Officer'),
  ('accountant',      'Project Accountant'),
  ('store_incharge',  'Store In-Charge'),
  ('management',      'Company Management');

-- ---------------------------------------------------------------------------
-- NOTES
-- 1. Populate wbs_nodes.path for hierarchical queries (e.g. /building/foundation/excavation).
-- 2. Enforce append-only on inventory_transactions and payment_ledger via triggers or RLS.
-- 3. Add row-level security policies per project_id for multi-tenant isolation.
-- =============================================================================
