-- =============================================================================
-- Row-Level Security (RLS) for Project Data Isolation
-- Enable after application auth context is wired (SET app.current_user_id)
-- =============================================================================

-- Application must run per request:
--   SET LOCAL app.current_user_id = '<uuid>';
--   SET LOCAL app.is_system_admin = 'true' | 'false';

CREATE OR REPLACE FUNCTION current_user_id()
RETURNS UUID AS $$
  SELECT NULLIF(current_setting('app.current_user_id', TRUE), '')::UUID;
$$ LANGUAGE sql STABLE;

CREATE OR REPLACE FUNCTION is_system_admin()
RETURNS BOOLEAN AS $$
  SELECT COALESCE(current_setting('app.is_system_admin', TRUE), 'false') = 'true';
$$ LANGUAGE sql STABLE;

CREATE OR REPLACE FUNCTION user_has_project_access(p_project_id UUID)
RETURNS BOOLEAN AS $$
  SELECT
    is_system_admin()
    OR EXISTS (
      SELECT 1
      FROM user_project_roles upr
      WHERE upr.user_id = current_user_id()
        AND upr.project_id = p_project_id
        AND upr.is_active = TRUE
    );
$$ LANGUAGE sql STABLE SECURITY DEFINER;

-- Helper to enable RLS on project-scoped tables
CREATE OR REPLACE FUNCTION enable_project_rls(table_name TEXT)
RETURNS VOID AS $$
BEGIN
  EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', table_name);
  EXECUTE format('DROP POLICY IF EXISTS project_isolation ON %I', table_name);
  EXECUTE format(
    'CREATE POLICY project_isolation ON %I
     FOR ALL
     USING (user_has_project_access(project_id))
     WITH CHECK (user_has_project_access(project_id))',
    table_name
  );
END;
$$ LANGUAGE plpgsql;

-- Apply RLS to operational tables
SELECT enable_project_rls('wbs_nodes');
SELECT enable_project_rls('estimations');
SELECT enable_project_rls('execution_estimations');
SELECT enable_project_rls('material_requisitions');
SELECT enable_project_rls('manpower_requisitions');
SELECT enable_project_rls('inventory_balances');
SELECT enable_project_rls('inventory_transactions');
SELECT enable_project_rls('material_issues');
SELECT enable_project_rls('material_returns');
SELECT enable_project_rls('purchase_requests');
SELECT enable_project_rls('purchase_orders');
SELECT enable_project_rls('goods_receipt_notes');
SELECT enable_project_rls('bills');
SELECT enable_project_rls('payments');
SELECT enable_project_rls('execution_records');
SELECT enable_project_rls('variance_snapshots');
SELECT enable_project_rls('workflow_instances');
SELECT enable_project_rls('attachments');
SELECT enable_project_rls('audit_logs');

-- Projects: users see only assigned projects (admins see all)
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS projects_access ON projects;
CREATE POLICY projects_access ON projects
  FOR ALL
  USING (is_system_admin() OR user_has_project_access(id))
  WITH CHECK (is_system_admin() OR user_has_project_access(id));
