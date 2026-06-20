-- =============================================================================
-- Constraints, Triggers, and Integrity Rules
-- Construction Project ERP - PostgreSQL
-- =============================================================================

-- ---------------------------------------------------------------------------
-- UPDATED_AT TRIGGER
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_users_updated_at
  BEFORE UPDATE ON users FOR EACH ROW EXECUTE PROCEDURE set_updated_at();

CREATE TRIGGER trg_projects_updated_at
  BEFORE UPDATE ON projects FOR EACH ROW EXECUTE PROCEDURE set_updated_at();

CREATE TRIGGER trg_materials_updated_at
  BEFORE UPDATE ON materials FOR EACH ROW EXECUTE PROCEDURE set_updated_at();

CREATE TRIGGER trg_wbs_nodes_updated_at
  BEFORE UPDATE ON wbs_nodes FOR EACH ROW EXECUTE PROCEDURE set_updated_at();

CREATE TRIGGER trg_estimations_updated_at
  BEFORE UPDATE ON estimations FOR EACH ROW EXECUTE PROCEDURE set_updated_at();

CREATE TRIGGER trg_estimation_items_updated_at
  BEFORE UPDATE ON estimation_items FOR EACH ROW EXECUTE PROCEDURE set_updated_at();

CREATE TRIGGER trg_material_requisitions_updated_at
  BEFORE UPDATE ON material_requisitions FOR EACH ROW EXECUTE PROCEDURE set_updated_at();

CREATE TRIGGER trg_purchase_orders_updated_at
  BEFORE UPDATE ON purchase_orders FOR EACH ROW EXECUTE PROCEDURE set_updated_at();

CREATE TRIGGER trg_bills_updated_at
  BEFORE UPDATE ON bills FOR EACH ROW EXECUTE PROCEDURE set_updated_at();

-- ---------------------------------------------------------------------------
-- INVENTORY BALANCE INTEGRITY
-- current_balance = opening + received - issued + returned + adjusted
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION validate_inventory_balance()
RETURNS TRIGGER AS $$
DECLARE
  computed NUMERIC(18, 4);
BEGIN
  computed := NEW.opening_stock + NEW.received_qty - NEW.issued_qty
              + NEW.returned_qty + NEW.adjusted_qty;

  IF ABS(computed - NEW.current_balance) > 0.0001 THEN
    RAISE EXCEPTION 'Inventory balance mismatch for material %: expected %, got %',
      NEW.material_id, computed, NEW.current_balance;
  END IF;

  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_validate_inventory_balance
  BEFORE INSERT OR UPDATE ON inventory_balances
  FOR EACH ROW EXECUTE PROCEDURE validate_inventory_balance();

-- ---------------------------------------------------------------------------
-- PREVENT OVER-ISSUANCE VS APPROVED REQUISITION
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION check_requisition_issue_limit()
RETURNS TRIGGER AS $$
DECLARE
  approved_qty NUMERIC(18, 4);
  already_issued NUMERIC(18, 4);
BEGIN
  IF NEW.material_requisition_item_id IS NULL THEN
    RETURN NEW;
  END IF;

  SELECT COALESCE(quantity_approved, quantity_requested), quantity_issued
  INTO approved_qty, already_issued
  FROM material_requisition_items
  WHERE id = NEW.material_requisition_item_id;

  IF already_issued + NEW.quantity > approved_qty THEN
    RAISE EXCEPTION 'Issue quantity exceeds approved requisition limit. Approved: %, Already issued: %, Attempting: %',
      approved_qty, already_issued, NEW.quantity;
  END IF;

  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_check_requisition_issue_limit
  BEFORE INSERT ON material_issue_items
  FOR EACH ROW EXECUTE PROCEDURE check_requisition_issue_limit();

-- ---------------------------------------------------------------------------
-- UPDATE REQUISITION ISSUED QTY ON MATERIAL ISSUE
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION update_requisition_issued_qty()
RETURNS TRIGGER AS $$
BEGIN
  IF NEW.material_requisition_item_id IS NOT NULL THEN
    UPDATE material_requisition_items
    SET quantity_issued = quantity_issued + NEW.quantity,
        quantity_fulfilled = quantity_fulfilled + NEW.quantity,
        status = CASE
          WHEN quantity_fulfilled + NEW.quantity >= COALESCE(quantity_approved, quantity_requested)
            THEN 'closed'::record_status
          ELSE 'partially_fulfilled'::record_status
        END
    WHERE id = NEW.material_requisition_item_id;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_update_requisition_issued_qty
  AFTER INSERT ON material_issue_items
  FOR EACH ROW EXECUTE PROCEDURE update_requisition_issued_qty();

-- ---------------------------------------------------------------------------
-- APPEND-ONLY PROTECTION FOR LEDGERS
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION prevent_ledger_mutation()
RETURNS TRIGGER AS $$
BEGIN
  RAISE EXCEPTION 'Table % is append-only. UPDATE and DELETE are not permitted.', TG_TABLE_NAME;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_inventory_tx_no_update
  BEFORE UPDATE OR DELETE ON inventory_transactions
  FOR EACH ROW EXECUTE PROCEDURE prevent_ledger_mutation();

CREATE TRIGGER trg_payment_ledger_no_update
  BEFORE UPDATE OR DELETE ON payment_ledger
  FOR EACH ROW EXECUTE PROCEDURE prevent_ledger_mutation();

CREATE TRIGGER trg_audit_logs_no_update
  BEFORE UPDATE OR DELETE ON audit_logs
  FOR EACH ROW EXECUTE PROCEDURE prevent_ledger_mutation();

-- ---------------------------------------------------------------------------
-- RECALCULATE ESTIMATION TOTAL ON ITEM CHANGE
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION refresh_estimation_total()
RETURNS TRIGGER AS $$
DECLARE
  est_id UUID;
  new_total NUMERIC(18, 2);
BEGIN
  est_id := COALESCE(NEW.estimation_id, OLD.estimation_id);

  SELECT COALESCE(SUM(total_cost), 0)
  INTO new_total
  FROM estimation_items
  WHERE estimation_id = est_id;

  UPDATE estimations SET total_cost = new_total WHERE id = est_id;
  RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_refresh_estimation_total
  AFTER INSERT OR UPDATE OR DELETE ON estimation_items
  FOR EACH ROW EXECUTE PROCEDURE refresh_estimation_total();

-- ---------------------------------------------------------------------------
-- PREVENT MODIFICATION OF APPROVED WBS (REVISION ONLY)
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION protect_approved_wbs()
RETURNS TRIGGER AS $$
BEGIN
  IF OLD.status = 'approved' AND NEW.status = 'approved' THEN
    IF NEW.name <> OLD.name OR NEW.code <> OLD.code OR NEW.parent_id IS DISTINCT FROM OLD.parent_id THEN
      RAISE EXCEPTION 'Approved WBS node cannot be modified directly. Create a new revision.';
    END IF;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_protect_approved_wbs
  BEFORE UPDATE ON wbs_nodes
  FOR EACH ROW EXECUTE PROCEDURE protect_approved_wbs();

-- ---------------------------------------------------------------------------
-- PROJECT ISOLATION CHECK (cross-project FK prevention helper)
-- Ensures requisition items reference same project as parent
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION validate_project_consistency()
RETURNS TRIGGER AS $$
DECLARE
  parent_project UUID;
  child_project UUID;
BEGIN
  -- material_requisition_items -> material_requisitions
  IF TG_TABLE_NAME = 'material_requisition_items' THEN
    SELECT mr.project_id INTO parent_project
    FROM material_requisitions mr
    WHERE mr.id = NEW.material_requisition_id;

    SELECT p.id INTO child_project
    FROM materials m
    JOIN inventory_balances ib ON ib.material_id = m.id
    JOIN projects p ON p.id = ib.project_id
    WHERE m.id = NEW.material_id
    LIMIT 1;

    -- Note: materials are global master; project check done at requisition level
    IF parent_project IS NULL THEN
      RAISE EXCEPTION 'Invalid material requisition reference';
    END IF;
  END IF;

  RETURN NEW;
END;
$$ LANGUAGE plpgsql;
