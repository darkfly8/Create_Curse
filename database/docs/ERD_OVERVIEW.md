# Database Schema Overview — Construction Project ERP

PostgreSQL schema aligned with **SRS v2.0**.

## Files

| File | Purpose |
|---|---|
| `schema/001_initial_schema.sql` | Tables, enums, indexes, views, seed roles |
| `schema/002_constraints_and_triggers.sql` | Integrity rules, ledger protection, business triggers |
| `schema/003_row_level_security.sql` | Project-wise data isolation via RLS |

## Entity Relationship (High Level)

```
users ──┬── user_project_roles ── projects
        │
roles ──┴── role_permissions ── permissions

projects ──┬── wbs_nodes (self-ref hierarchy)
           ├── estimations ── estimation_items ── [materials|manpower|equipment|...]
           ├── execution_estimations ── mismatch_alerts
           ├── material_requisitions ── material_requisition_items
           ├── manpower_requisitions ── manpower_requisition_items
           ├── inventory_balances
           ├── inventory_transactions (ledger)
           ├── material_issues ── material_issue_items
           ├── purchase_requests ── quotations ── purchase_orders
           ├── goods_receipt_notes ── grn_items
           ├── bills ── bill_items
           ├── payments ── payment_adjustments
           ├── execution_records ── variance_snapshots
           └── workflow_instances ── approval_actions

materials, units, vendors, worker_types, equipment_types (master data)
attachments, notifications, audit_logs, sync_queue, sync_conflicts (cross-cutting)
```

## Module → Table Mapping

| SRS Module | Primary Tables |
|---|---|
| Project Management | `projects`, `user_project_roles` |
| Master Data | `materials`, `units`, `vendors`, `store_locations`, `worker_types`, `equipment_types` |
| WBS | `wbs_nodes`, `wbs_revisions` |
| Estimation | `estimations`, `estimation_items`, `estimation_item_*` |
| Execution Estimation | `execution_estimations`, `execution_estimation_items`, `estimation_mismatch_alerts` |
| Requisitions | `material_requisitions`, `manpower_requisitions` |
| Inventory | `inventory_balances`, `inventory_transactions`, `material_issues`, `material_returns`, `material_batches` |
| Procurement | `purchase_requests`, `quotations`, `purchase_orders`, `money_requisitions` |
| Accounts | `payments`, `payment_adjustments`, `payment_ledger` |
| Bill Verification | `bills`, `goods_receipt_notes`, `grn_items` |
| Execution Tracking | `execution_records`, `variance_snapshots` |
| Workflow | `workflow_definitions`, `workflow_steps`, `workflow_instances`, `approval_actions` |
| Audit & Sync | `audit_logs`, `sync_queue`, `sync_conflicts` |

## Key Design Decisions

1. **Project isolation** — Every operational table includes `project_id`. RLS enforces access.
2. **Append-only ledgers** — `inventory_transactions`, `payment_ledger`, `audit_logs` block UPDATE/DELETE.
3. **Versioning** — WBS and estimations use `version` columns; history in `wbs_revisions`.
4. **Traceability chain** — `estimation → requisition → issue → execution → variance`, linked by FKs.
5. **Offline sync** — `sync_queue.client_tx_uuid` deduplicates; `sync_conflicts` handles manual resolution.
6. **Generated columns** — Line totals (`quantity * rate`) computed at DB level for consistency.

## Apply Order

```bash
psql -U postgres -d construction_erp -f schema/001_initial_schema.sql
psql -U postgres -d construction_erp -f schema/002_constraints_and_triggers.sql
psql -U postgres -d construction_erp -f schema/003_row_level_security.sql
```
