# Phase 1 & Phase 2 Delivery Plan

**Project:** Construction Project ERP & Inventory Management System  
**Version:** 1.0  
**Aligned with:** SRS v2.0 · PostgreSQL Schema · Django API Spec v1.0  

---

## Executive Summary

| Phase | Duration (est.) | Goal |
|---|---|---|
| **Phase 1 — MVP** | 16–20 weeks | Core construction workflow: project → WBS → estimation → requisition → inventory → procurement → payments → reports |
| **Phase 2 — Field & Scale** | 10–14 weeks | Offline sync, advanced variance, notifications, mobile PWA polish, workflow config UI |

**Phase 1 success =** A project team can run the full material lifecycle digitally with approvals, accurate stock ledger, and basic dashboards — **online only**.

**Phase 2 success =** Field engineers and store staff can work offline at site; management gets variance analytics and configurable workflows.

---

## Phase Boundaries

### In Phase 1 (Must Have)

- Auth, RBAC, project isolation
- Master data (materials, units, vendors, store locations)
- WBS with approval workflow
- Estimation engine (excavation, formwork, rebar) + versioning
- Material requisitions (auto-generate + manual)
- Inventory balances, issues, returns, ledger
- Procurement (PR → quotation → PO)
- GRN, bills, advance payments
- Basic execution records
- Role-based dashboards + 6 core reports
- Audit logging

### Deferred to Phase 2 (Should Have)

- Offline sync (push/pull/conflicts)
- Manpower requisitions (full workflow)
- Execution estimation comparison engine
- Variance snapshots & productivity analytics
- Workflow definition admin UI
- Email/push notifications (in-app only in Phase 1)
- Barcode/QR scanning
- Async report export jobs
- 2FA
- Dark mode

### Future (Phase 3+)

- Multi-company tenancy
- Multi-currency
- AI forecasting
- BIM / IoT integrations
- Native mobile apps

---

## Team Assumption

| Role | Count | Phase 1 Focus |
|---|---|---|
| Backend (Django) | 2 | API, workflows, ledger logic |
| Frontend (Next.js) | 2 | Dashboards, forms, approval UI |
| QA | 1 | Test plans, UAT |
| DevOps | 0.5 | CI/CD, staging, backups |
| Product/BA | 0.5 | Backlog, UAT sign-off |

---

## Epic Overview

| Epic ID | Epic | Phase | Stories | Priority |
|---|---|---|---|---|
| E-01 | Platform & Auth | 1 | 8 | P0 |
| E-02 | Projects & RBAC | 1 | 6 | P0 |
| E-03 | Master Data | 1 | 7 | P0 |
| E-04 | WBS | 1 | 8 | P0 |
| E-05 | Estimations | 1 | 10 | P0 |
| E-06 | Requisitions | 1 | 7 | P0 |
| E-07 | Inventory & Store | 1 | 12 | P0 |
| E-08 | Procurement | 1 | 9 | P0 |
| E-09 | Finance (Payments & Bills) | 1 | 10 | P0 |
| E-10 | Execution Tracking | 1 | 5 | P1 |
| E-11 | Workflows & Approvals | 1 | 6 | P0 |
| E-12 | Dashboards & Reports | 1 | 8 | P1 |
| E-13 | Audit & Admin | 1 | 4 | P1 |
| E-14 | Offline Sync | 2 | 8 | P0 |
| E-15 | Execution Estimation & Variance | 2 | 7 | P1 |
| E-16 | Manpower Module | 2 | 5 | P2 |
| E-17 | Notifications & Alerts | 2 | 6 | P1 |
| E-18 | PWA & Mobile UX | 2 | 5 | P1 |
| E-19 | Workflow Configuration UI | 2 | 4 | P2 |

**Priority:** P0 = blocking MVP · P1 = important for go-live · P2 = nice-to-have within phase

---

# PHASE 1 — MVP BACKLOG

---

## E-01: Platform & Auth

### US-001: User login with JWT
**As a** user  
**I want to** log in with email and password  
**So that** I can access the system securely  

**Acceptance Criteria:**
- [ ] POST `/auth/login/` returns access + refresh tokens
- [ ] Invalid credentials return 401
- [ ] Token expires per configured TTL; refresh works via `/auth/refresh/`
- [ ] Last login timestamp updated
- [ ] Meets NFR-005, NFR-006

**Estimate:** 3 pts · **Sprint:** 1

---

### US-002: View my profile and project roles
**As a** user  
**I want to** see my profile and assigned projects/roles after login  
**So that** I know which projects I can access  

**Acceptance Criteria:**
- [ ] GET `/auth/me/` returns user info + `project_roles[]`
- [ ] Only active assignments shown
- [ ] Permissions list derived from role_permissions

**Estimate:** 2 pts · **Sprint:** 1

---

### US-003: Password reset
**As a** user  
**I want to** reset my forgotten password  
**So that** I can regain access  

**Acceptance Criteria:**
- [ ] Reset request sends email with time-limited token
- [ ] Confirm endpoint sets new password (hashed)
- [ ] Used tokens invalidated

**Estimate:** 3 pts · **Sprint:** 2

---

### US-004: System admin user management
**As a** system admin  
**I want to** create and deactivate users  
**So that** I can control system access  

**Acceptance Criteria:**
- [ ] CRUD on `/users/` (admin only)
- [ ] Deactivated users cannot login
- [ ] Action logged in audit_logs

**Estimate:** 5 pts · **Sprint:** 2

---

### US-005: Role and permission management
**As a** system admin  
**I want to** assign permissions to roles  
**So that** RBAC is enforced consistently  

**Acceptance Criteria:**
- [ ] GET `/roles/` lists seeded roles (PM, Estimator, etc.)
- [ ] PUT `/roles/{id}/permissions/` updates mapping
- [ ] API enforces permission checks server-side (SEC-012)

**Estimate:** 5 pts · **Sprint:** 2

---

### US-006: Session timeout
**As a** security officer  
**I want** inactive sessions to expire  
**So that** unattended devices are protected  

**Acceptance Criteria:**
- [ ] Configurable timeout (default 30 min)
- [ ] Expired token returns 401
- [ ] Meets NFR-009

**Estimate:** 2 pts · **Sprint:** 2

---

### US-007: API error handling standard
**As a** developer  
**I want** consistent error responses  
**So that** the frontend handles failures predictably  

**Acceptance Criteria:**
- [ ] All errors follow `{ error: { code, message, details } }` format
- [ ] Validation errors return 400 with field-level details
- [ ] Business rule violations return 422

**Estimate:** 3 pts · **Sprint:** 1

---

### US-008: Project context middleware
**As a** backend developer  
**I want** `X-Project-Id` validated on scoped endpoints  
**So that** cross-project access is blocked  

**Acceptance Criteria:**
- [ ] Missing header returns 400 on project-scoped routes
- [ ] User without project assignment returns 403
- [ ] Aligns with DB-005, FR-002

**Estimate:** 3 pts · **Sprint:** 1

---

## E-02: Projects & RBAC

### US-010: Create project
**As a** project manager  
**I want to** create a new construction project  
**So that** all work is organized project-wise  

**Acceptance Criteria:**
- [ ] FR-001: Multiple projects supported
- [ ] Required fields: code (unique), name
- [ ] Optional: location, client, dates, description
- [ ] Default status = `planned`
- [ ] Audit log on create (FR-005)

**Estimate:** 3 pts · **Sprint:** 2

---

### US-011: List and filter my projects
**As a** user  
**I want to** see only projects I'm assigned to  
**So that** I don't see unauthorized data  

**Acceptance Criteria:**
- [ ] FR-002: Data isolated by project
- [ ] System admin sees all projects
- [ ] Filter by status, search by name/code

**Estimate:** 3 pts · **Sprint:** 2

---

### US-012: Assign users to project with role
**As a** project manager  
**I want to** assign team members with roles  
**So that** they have correct access  

**Acceptance Criteria:**
- [ ] FR-003: Project-wise user assignment
- [ ] POST `/projects/{id}/members/` creates user_project_roles
- [ ] Same user can have one role per project (or multiple if configured)
- [ ] Assignment logged in audit

**Estimate:** 5 pts · **Sprint:** 3

---

### US-013: Update project details and status
**As a** project manager  
**I want to** update project information and lifecycle status  
**So that** the project record stays current  

**Acceptance Criteria:**
- [ ] PATCH project fields
- [ ] Status transitions: planned → active → on_hold → completed → closed
- [ ] Archive prevents new transactions but retains history

**Estimate:** 3 pts · **Sprint:** 3

---

### US-014: Project summary endpoint
**As a** project manager  
**I want** a quick project overview  
**So that** I see key counts at a glance  

**Acceptance Criteria:**
- [ ] GET `/projects/{id}/summary/` returns counts: pending approvals, open reqs, stock alerts
- [ ] Response time ≤ 3s (NFR-001)

**Estimate:** 5 pts · **Sprint:** 8

---

## E-03: Master Data

### US-020: Manage units of measure
**As an** admin officer  
**I want to** define units (m, m², m³, kg, bag)  
**So that** quantities are recorded consistently  

**Acceptance Criteria:**
- [ ] CRUD on `/master/units/`
- [ ] Unit code unique
- [ ] Deactivate instead of delete when referenced

**Estimate:** 3 pts · **Sprint:** 3

---

### US-021: Unit conversions
**As an** estimator  
**I want** unit conversions (bag → kg)  
**So that** calculations are accurate  

**Acceptance Criteria:**
- [ ] POST conversion with factor > 0
- [ ] Duplicate from/to pair rejected

**Estimate:** 3 pts · **Sprint:** 3

---

### US-022: Material catalog
**As a** store in-charge  
**I want** a material master list  
**So that** all modules use the same material definitions  

**Acceptance Criteria:**
- [ ] FR-010 equivalent: code, name, spec, category, default unit
- [ ] Optional barcode field
- [ ] Cannot delete referenced materials (FR-014)

**Estimate:** 5 pts · **Sprint:** 3

---

### US-023: Material categories (hierarchical)
**As an** admin  
**I want** categorized materials  
**So that** reports and filters are organized  

**Acceptance Criteria:**
- [ ] Parent/child categories supported
- [ ] Filter materials by category

**Estimate:** 3 pts · **Sprint:** 3

---

### US-024: Vendor master
**As a** purchase officer  
**I want** a supplier database  
**So that** I can create POs and track history  

**Acceptance Criteria:**
- [ ] FR-020: Supplier management
- [ ] Fields: code, name, phone, email, address, tax_id
- [ ] Vendor history endpoint shows PO count and spend

**Estimate:** 5 pts · **Sprint:** 4

---

### US-025: Store locations per project
**As a** store in-charge  
**I want** to define warehouses/stores per project  
**So that** stock is tracked by location  

**Acceptance Criteria:**
- [ ] CRUD on `/projects/{id}/store-locations/`
- [ ] Code unique within project

**Estimate:** 3 pts · **Sprint:** 4

---

### US-026: Worker and equipment types
**As an** estimator  
**I want** reference lists for manpower and equipment  
**So that** estimations include resource breakdown  

**Acceptance Criteria:**
- [ ] CRUD on worker-types and equipment-types
- [ ] Used in estimation item sub-resources

**Estimate:** 3 pts · **Sprint:** 4

---

## E-04: WBS

### US-030: Create WBS hierarchy
**As an** estimator  
**I want to** create nested work breakdown structures  
**So that** project work is organized hierarchically  

**Acceptance Criteria:**
- [ ] FR-006, FR-007: Unlimited nesting
- [ ] Create root and child nodes
- [ ] Fields: code, name, description, sequence
- [ ] Tree endpoint returns nested structure

**Estimate:** 8 pts · **Sprint:** 4

---

### US-031: Edit draft WBS nodes
**As an** estimator  
**I want to** edit WBS nodes in draft status  
**So that** I can refine structure before submission  

**Acceptance Criteria:**
- [ ] PATCH allowed when status = draft or revised
- [ ] PATCH blocked when approved (422 + hint to revise)

**Estimate:** 3 pts · **Sprint:** 4

---

### US-032: Submit WBS for approval
**As an** estimator  
**I want to** submit WBS for review  
**So that** it follows approval workflow  

**Acceptance Criteria:**
- [ ] FR-008: Workflow triggered on submit
- [ ] Status: draft → submitted → pending_review
- [ ] Workflow instance created
- [ ] Notification to Head Estimator (in-app)

**Estimate:** 5 pts · **Sprint:** 5

---

### US-033: Approve/reject WBS
**As a** head estimator / PM  
**I want to** approve or reject WBS submissions  
**So that** only validated structures are used  

**Acceptance Criteria:**
- [ ] FR-010: Approval records with comments
- [ ] Reject requires comment
- [ ] PM final approval sets status = approved
- [ ] Approved WBS locked from direct edit

**Estimate:** 5 pts · **Sprint:** 5

---

### US-034: WBS revision
**As an** estimator  
**I want to** create a new revision of approved WBS  
**So that** changes are tracked without losing history  

**Acceptance Criteria:**
- [ ] FR-009: Revision history maintained
- [ ] New version number incremented
- [ ] Previous version remains readable
- [ ] Snapshot stored in wbs_revisions

**Estimate:** 5 pts · **Sprint:** 5

---

### US-035: View WBS approval history
**As a** project manager  
**I want to** see approval history for a WBS node  
**So that** I have accountability  

**Acceptance Criteria:**
- [ ] GET `/wbs/nodes/{id}/approvals/` lists all actions
- [ ] Shows actor, action, timestamp, comments

**Estimate:** 2 pts · **Sprint:** 5

---

## E-05: Estimations

### US-040: Create estimation for WBS node
**As an** estimator  
**I want to** create a quantity estimation linked to WBS  
**So that** costs and resources are planned  

**Acceptance Criteria:**
- [ ] Link to approved or draft WBS (configurable)
- [ ] Version 1 created on first save
- [ ] Status = draft

**Estimate:** 5 pts · **Sprint:** 5

---

### US-041: Quantity calculation engine — excavation
**As an** estimator  
**I want** automatic volume calculation for excavation  
**So that** manual errors are reduced  

**Acceptance Criteria:**
- [ ] POST `/estimations/calculate/` with type=excavation
- [ ] Formula: length × width × depth × count
- [ ] Returns quantity + unit

**Estimate:** 3 pts · **Sprint:** 5

---

### US-042: Quantity calculation engine — formwork & rebar
**As an** estimator  
**I want** formwork area and rebar weight calculations  
**So that** steel and shuttering quantities are accurate  

**Acceptance Criteria:**
- [ ] Formwork: length × width × count → area
- [ ] Rebar: diameter, length, shape, qty → weight
- [ ] Results populate estimation item quantity

**Estimate:** 5 pts · **Sprint:** 6

---

### US-043: Estimation line items with resources
**As an** estimator  
**I want to** add materials, manpower, equipment to each item  
**So that** BOQ is complete  

**Acceptance Criteria:**
- [ ] FR-3.6: All resource types supported
- [ ] Auto-computed total_cost = quantity × rate
- [ ] Estimation total recalculates on item change

**Estimate:** 8 pts · **Sprint:** 6

---

### US-044: Attach drawings and photos to estimation
**As an** estimator  
**I want to** upload supporting documents  
**So that** estimations are verifiable  

**Acceptance Criteria:**
- [ ] FR-014, FR-015: Document and photo upload
- [ ] Multipart upload to attachments API
- [ ] List attachments on estimation detail

**Estimate:** 5 pts · **Sprint:** 6

---

### US-045: Estimation versioning
**As a** head estimator  
**I want** estimation versions preserved  
**So that** I can compare changes over time  

**Acceptance Criteria:**
- [ ] FR-011: Version increment on revise
- [ ] Previous versions read-only
- [ ] Change tracking in audit log (FR-013)

**Estimate:** 5 pts · **Sprint:** 6

---

### US-046: Submit and approve estimation
**As an** estimator / head estimator  
**I want** estimation approval workflow  
**So that** only verified estimates drive procurement  

**Acceptance Criteria:**
- [ ] Workflow: Estimator → Head Estimator → PM (if configured)
- [ ] Approved estimation locked
- [ ] Audit trail complete (FR-012)

**Estimate:** 5 pts · **Sprint:** 7

---

## E-06: Requisitions

### US-050: Auto-generate material requisitions from estimation
**As a** project engineer  
**I want** requisitions auto-created from approved estimation  
**So that** I don't re-enter material data  

**Acceptance Criteria:**
- [ ] FR-016: Auto-generate from approved estimation
- [ ] Material lines populated from estimation_item_materials
- [ ] Links to WBS and estimation maintained
- [ ] Duplicate open requisition blocked (FR-055)

**Estimate:** 8 pts · **Sprint:** 7

---

### US-051: Manual material requisition
**As a** project engineer  
**I want to** create ad-hoc material requisitions  
**So that** unplanned needs are captured  

**Acceptance Criteria:**
- [ ] Manual create with priority and required date
- [ ] Status workflow applies same as auto-generated

**Estimate:** 5 pts · **Sprint:** 7

---

### US-052: Requisition approval workflow
**As a** head estimator / PM / admin officer  
**I want to** approve material requisitions through chain  
**So that** material requests are controlled  

**Acceptance Criteria:**
- [ ] FR-017, FR-018: Status tracking + approval records
- [ ] Chain: PE → HE → PM → AO (configurable)
- [ ] FR-019: Priority levels filterable

**Estimate:** 5 pts · **Sprint:** 7

---

### US-053: Track requisition fulfillment status
**As a** project engineer  
**I want to** see issued vs requested quantities  
**So that** I know what's still pending  

**Acceptance Criteria:**
- [ ] Item shows quantity_requested, approved, issued, fulfilled
- [ ] Status: partially_fulfilled when applicable

**Estimate:** 3 pts · **Sprint:** 8

---

## E-07: Inventory & Store

### US-060: View real-time inventory balances
**As a** store in-charge  
**I want to** see current stock by material and location  
**So that** I know what's available  

**Acceptance Criteria:**
- [ ] FR-3.15: All inventory fields displayed
- [ ] Filter by store, material, category
- [ ] Low-stock endpoint flags below minimum (FR-065)

**Estimate:** 5 pts · **Sprint:** 8

---

### US-061: Set opening stock
**As a** store in-charge  
**I want to** enter opening stock for a project store  
**So that** inventory tracking starts correctly  

**Acceptance Criteria:**
- [ ] Creates inventory_balance record
- [ ] Posts opening inventory_transaction
- [ ] Ledger entry immutable

**Estimate:** 5 pts · **Sprint:** 8

---

### US-062: Material issue against requisition
**As a** store in-charge  
**I want to** issue materials against approved requisitions  
**So that** site gets materials with proper tracking  

**Acceptance Criteria:**
- [ ] FR-3.18: Issue workflow
- [ ] Links to requisition, WBS, estimation chain (FR-3.16)
- [ ] Stock decrements on confirm
- [ ] Issue log in audit (FR-3.17)

**Estimate:** 8 pts · **Sprint:** 9

---

### US-063: Block over-issuance
**As a** store in-charge  
**I want** the system to prevent issuing more than approved  
**So that** material misuse is prevented  

**Acceptance Criteria:**
- [ ] DI-002: Issue > approved qty returns 409
- [ ] Clear error message with limits shown
- [ ] AC-007 satisfied

**Estimate:** 3 pts · **Sprint:** 9

---

### US-064: Auto-route to purchase on stock shortage
**As a** store in-charge  
**I want** shortage to notify purchase officer  
**So that** procurement starts automatically  

**Acceptance Criteria:**
- [ ] FR-3.18: Unavailable stock triggers notification
- [ ] Optional auto-create purchase request
- [ ] Requisition item stays in backorder state

**Estimate:** 5 pts · **Sprint:** 9

---

### US-065: Material return to store
**As a** store in-charge  
**I want to** record material returns from site  
**So that** stock balances are corrected  

**Acceptance Criteria:**
- [ ] Return linked to original issue (optional)
- [ ] Stock increments on confirm
- [ ] Ledger entry type = return

**Estimate:** 5 pts · **Sprint:** 9

---

### US-066: Inventory ledger (read-only)
**As an** auditor  
**I want to** view all stock movements  
**So that** I can trace every transaction  

**Acceptance Criteria:**
- [ ] FR-3.17: Store ledger
- [ ] GET only — no edit/delete
- [ ] Filter by date, material, type, WBS

**Estimate:** 3 pts · **Sprint:** 9

---

### US-067: Stock adjustment
**As a** store in-charge  
**I want to** post stock adjustments with reason  
**So that** physical count differences are recorded  

**Acceptance Criteria:**
- [ ] Adjustment requires remarks
- [ ] Posts ledger entry type = adjustment
- [ ] Audit logged

**Estimate:** 5 pts · **Sprint:** 10

---

## E-08: Procurement

### US-070: Create purchase request from shortage
**As a** purchase officer  
**I want to** create PR from stock shortage alerts  
**So that** procurement is timely  

**Acceptance Criteria:**
- [ ] FR-3.19: Receive shortage notification
- [ ] PR lines linked to requisition items
- [ ] Status = draft until submitted

**Estimate:** 5 pts · **Sprint:** 10

---

### US-071: Vendor quotation entry and comparison
**As a** purchase officer  
**I want to** record and compare vendor quotations  
**So that** I select the best price  

**Acceptance Criteria:**
- [ ] FR-023: Quotation comparison
- [ ] Multiple quotes per PR
- [ ] Compare endpoint shows side-by-side
- [ ] Select winning quote

**Estimate:** 8 pts · **Sprint:** 10

---

### US-072: Generate purchase order
**As a** purchase officer  
**I want to** create PO from selected quotation  
**So that** vendor receives official order  

**Acceptance Criteria:**
- [ ] FR-021: PO generation
- [ ] PO lines linked to PR and requisition items
- [ ] PO approval workflow before issue

**Estimate:** 8 pts · **Sprint:** 11

---

### US-073: PO approval and issue to vendor
**As a** project manager  
**I want to** approve PO before it goes to vendor  
**So that** spending is controlled  

**Acceptance Criteria:**
- [ ] FR-022: Procurement history tracked
- [ ] Approved PO status updated
- [ ] Vendor visible in PO detail

**Estimate:** 5 pts · **Sprint:** 11

---

### US-074: Money requisition for advance payment
**As a** purchase officer  
**I want to** raise money requisition against approved PO  
**So that** accounts can release advance  

**Acceptance Criteria:**
- [ ] FR-3.19 step 3–4: Money requisition flow
- [ ] Amount ≤ PO total
- [ ] Approval before payment

**Estimate:** 5 pts · **Sprint:** 11

---

## E-09: Finance (Payments & Bills)

### US-080: Record advance payment
**As a** project accountant  
**I want to** record advance payments against approved money requisition  
**So that** vendor payments are tracked  

**Acceptance Criteria:**
- [ ] FR-3.21, FR-3.22: Payment fields captured
- [ ] Posts to payment_ledger
- [ ] Cannot exceed approved amount (FR-083)

**Estimate:** 8 pts · **Sprint:** 12

---

### US-081: GRN — receive materials against PO
**As a** store in-charge  
**I want to** create GRN when materials arrive  
**So that** inventory is updated accurately  

**Acceptance Criteria:**
- [ ] FR-3.24, FR-3.25: Store verifies receipt
- [ ] GRN lines match PO lines
- [ ] Post-inventory updates balances and ledger

**Estimate:** 8 pts · **Sprint:** 12

---

### US-082: Bill entry with upload
**As a** purchase officer  
**I want to** enter vendor bills with copy upload  
**So that** verification can begin  

**Acceptance Criteria:**
- [ ] FR-3.24: All bill fields + upload
- [ ] Linked to PO and GRN
- [ ] Status = draft until submitted

**Estimate:** 5 pts · **Sprint:** 12

---

### US-083: Bill verification workflow
**As an** admin officer / PM / accountant  
**I want** multi-step bill verification  
**So that** payments are accurate  

**Acceptance Criteria:**
- [ ] FR-3.25: STO → AO → PM → ACC chain
- [ ] Bill totals reconciled against PO/GRN (FR-094)
- [ ] Final step triggers payment adjustment

**Estimate:** 8 pts · **Sprint:** 13

---

### US-084: Advance adjustment against bill
**As a** project accountant  
**I want to** adjust advance against verified bill  
**So that** vendor balance is correct  

**Acceptance Criteria:**
- [ ] FR-3.21 steps 4–5: Adjustment tracking
- [ ] Payment ledger updated
- [ ] Vendor payment history visible (FR-084)

**Estimate:** 5 pts · **Sprint:** 13

---

## E-10: Execution Tracking (Phase 1 — Basic)

### US-090: Record execution progress
**As a** project engineer  
**I want to** record actual work done against WBS  
**So that** progress is tracked  

**Acceptance Criteria:**
- [ ] FR-3.26: Execution data + photos
- [ ] Link to WBS and material issue
- [ ] Work date, actual quantity recorded

**Estimate:** 5 pts · **Sprint:** 13

---

### US-091: Upload work completion photos
**As a** project engineer  
**I want to** attach photos as evidence  
**So that** completion is verifiable  

**Acceptance Criteria:**
- [ ] FR-027: Photo evidence upload
- [ ] Attached to execution_record entity

**Estimate:** 3 pts · **Sprint:** 13

---

## E-11: Workflows & Approvals

### US-100: Unified pending approvals inbox
**As any** approver  
**I want** one inbox for all pending approvals  
**So that** I don't miss actions  

**Acceptance Criteria:**
- [ ] GET `/workflows/pending/` filtered by my roles
- [ ] Shows entity type, project, submitter, date
- [ ] Click navigates to entity detail

**Estimate:** 5 pts · **Sprint:** 7

---

### US-101: Approve/reject with comments
**As an** approver  
**I want to** approve or reject with mandatory comments on reject  
**So that** decisions are documented  

**Acceptance Criteria:**
- [ ] WF-003, WF-004: Reject/revise with comments
- [ ] approval_actions record created
- [ ] Entity status updated
- [ ] Submitter notified (in-app)

**Estimate:** 5 pts · **Sprint:** 7

---

### US-102: Seed default workflow definitions
**As a** system admin  
**I want** pre-configured workflows for each module  
**So that** Phase 1 works out of the box  

**Acceptance Criteria:**
- [ ] 6 workflow definitions seeded (WBS, estimation, requisition, PO, bill, execution)
- [ ] Steps map to roles from SRS Section 6

**Estimate:** 5 pts · **Sprint:** 5

---

## E-12: Dashboards & Reports

### US-110: Role-based project dashboard
**As a** project manager  
**I want** a dashboard with key KPIs  
**So that** I monitor project health  

**Acceptance Criteria:**
- [ ] FR-3.28: Pending approvals, stock, purchases, budget, progress
- [ ] Widgets scoped to user role
- [ ] AC-015: Loads ≤ 3s

**Estimate:** 8 pts · **Sprint:** 14

---

### US-111: Inventory report export
**As a** store in-charge  
**I want to** export inventory report to Excel/PDF  
**So that** I can share with management  

**Acceptance Criteria:**
- [ ] FR-3.29, FR-3.30: Report + PDF/Excel/CSV export
- [ ] Includes generation timestamp

**Estimate:** 5 pts · **Sprint:** 14

---

### US-112: Material consumption report
**As a** project manager  
**I want** consumption by WBS report  
**So that** I see material usage patterns  

**Acceptance Criteria:**
- [ ] Filter by date range, WBS, material
- [ ] Shows issued vs consumed

**Estimate:** 5 pts · **Sprint:** 14

---

### US-113: Purchase and budget vs actual reports
**As** company management  
**I want** purchase spend and budget variance reports  
**So that** I control costs  

**Acceptance Criteria:**
- [ ] Purchase report by vendor, PO status
- [ ] Budget vs actual by WBS/project
- [ ] Export supported

**Estimate:** 8 pts · **Sprint:** 15

---

### US-114: Audit trail report
**As an** auditor  
**I want** searchable audit report  
**So that** I verify accountability  

**Acceptance Criteria:**
- [ ] FR-130–134: All required fields
- [ ] Filter by user, entity, date, project
- [ ] AC-012 satisfied

**Estimate:** 5 pts · **Sprint:** 15

---

## E-13: Audit & Admin

### US-120: Automatic audit logging
**As a** compliance officer  
**I want** all CRUD and approval actions logged  
**So that** there is full accountability  

**Acceptance Criteria:**
- [ ] Middleware/signal logs create, update, delete, approve, reject
- [ ] Captures user, timestamp, old/new values, IP
- [ ] Logs immutable

**Estimate:** 8 pts · **Sprint:** 3

---

### US-121: Audit log search API
**As a** project manager  
**I want to** search audit logs  
**So that** I can investigate issues  

**Acceptance Criteria:**
- [ ] GET `/audit-logs/` with filters
- [ ] Project-scoped for non-admins

**Estimate:** 3 pts · **Sprint:** 8

---

# PHASE 1 SPRINT PLAN (Suggested)

| Sprint | Weeks | Focus | Key Deliverables |
|---|---|---|---|
| **S1** | 1–2 | Foundation | Django project, auth, JWT, error handling, project middleware |
| **S2** | 3–4 | Users & Projects | User CRUD, roles, project create/list |
| **S3** | 5–6 | Master Data | Materials, units, vendors, stores, audit logging |
| **S4** | 7–8 | WBS | Hierarchy, tree view, draft edit |
| **S5** | 9–10 | WBS + Estimation start | WBS approval, estimation CRUD, calc engine |
| **S6** | 11–12 | Estimation | Line items, resources, attachments, versioning |
| **S7** | 13–14 | Estimation + Requisitions | Estimation approval, auto-requisition, approval inbox |
| **S8** | 15–16 | Inventory start | Balances, opening stock, requisition tracking |
| **S9** | 17–18 | Inventory | Issue, return, ledger, over-issuance block |
| **S10** | 19–20 | Procurement start | PR, quotations, comparison |
| **S11** | 21–22 | Procurement | PO, money requisition, approval |
| **S12** | 23–24 | Finance start | Payments, GRN |
| **S13** | 25–26 | Finance + Execution | Bill entry, verification, basic execution records |
| **S14** | 27–28 | Dashboards | Role dashboards, inventory/consumption reports |
| **S15** | 29–30 | UAT & Hardening | Remaining reports, bug fixes, performance, UAT |

**Phase 1 total:** ~30 weeks with parallel frontend work; **16–20 weeks** with aggressive overlap if frontend starts Sprint 3.

---

# PHASE 1 UAT CHECKLIST

Mapped to SRS Section 14 Acceptance Criteria:

| AC | Test Scenario | Owner |
|---|---|---|
| AC-001 | Create 2 projects; assign users; verify data isolation | PM |
| AC-002 | Create 4-level WBS; submit and approve | Estimator |
| AC-003 | Create estimation with calc engine; attach drawing; approve | Estimator |
| AC-004 | *(Phase 2)* Execution comparison | — |
| AC-005 | Auto-generate requisition; full approval chain | Engineer |
| AC-006 | GRN receipt updates stock; issue decrements | Store |
| AC-007 | Attempt over-issue; verify block | Store |
| AC-008 | Shortage → PR → PO → GRN → bill flow | Purchase |
| AC-009 | Advance payment → bill → adjustment reconciles | Accountant |
| AC-010 | *(Phase 2)* Variance reports | — |
| AC-011 | PM dashboard + PDF export works | PM |
| AC-012 | Audit log captures all test actions | Auditor |
| AC-013 | *(Phase 2)* Offline sync | — |
| AC-014 | *(Phase 2)* Conflict resolution | — |
| AC-015 | 50 concurrent API calls; p95 ≤ 3s | QA |

---

# PHASE 2 — BACKLOG

---

## E-14: Offline Sync

### US-200: Offline data cache for assigned project
**As a** field engineer  
**I want** project data cached locally  
**So that** I can work without internet  

**Acceptance Criteria:**
- [ ] NFR-013, NFR-016: Local cache for requisitions, issues, execution
- [ ] PWA service worker caches read API responses
- [ ] Cache invalidation on sync

**Estimate:** 13 pts · **Sprint:** P2-S1

---

### US-201: Queue offline writes
**As a** field engineer  
**I want** my offline actions queued  
**So that** nothing is lost when connectivity drops  

**Acceptance Criteria:**
- [ ] NFR-013: Create/edit requisitions, issues, execution offline
- [ ] Each transaction gets client_tx_uuid
- [ ] Queue visible in UI with pending count

**Estimate:** 8 pts · **Sprint:** P2-S1

---

### US-202: Auto-sync when online
**As a** field engineer  
**I want** automatic sync when connection returns  
**So that** I don't manually upload  

**Acceptance Criteria:**
- [ ] NFR-014: Auto-sync on reconnect
- [ ] Retry with exponential backoff
- [ ] Sync status: pending/synced/failed

**Estimate:** 8 pts · **Sprint:** P2-S2

---

### US-203: Conflict detection and resolution UI
**As a** store in-charge  
**I want to** resolve sync conflicts manually  
**So that** stock data stays accurate  

**Acceptance Criteria:**
- [ ] NFR-015: Conflict resolution mechanism
- [ ] Stock-impacting conflicts require manual resolution
- [ ] Both versions preserved in audit
- [ ] AC-013, AC-014 satisfied

**Estimate:** 13 pts · **Sprint:** P2-S2

---

### US-204: Offline attachment upload queue
**As a** project engineer  
**I want** photos queued for upload when offline  
**So that** evidence is not lost  

**Acceptance Criteria:**
- [ ] Photos stored in IndexedDB until synced
- [ ] Upload retries on reconnect

**Estimate:** 5 pts · **Sprint:** P2-S3

---

## E-15: Execution Estimation & Variance

### US-210: Create execution estimation
**As a** project engineer  
**I want to** create execution-level estimates per WBS  
**So that** site planning reflects actual approach  

**Acceptance Criteria:**
- [ ] FR-3.9: Select WBS hierarchy; add resources
- [ ] Links to baseline estimation

**Estimate:** 8 pts · **Sprint:** P2-S3

---

### US-211: Estimation comparison engine
**As a** head estimator  
**I want** automatic comparison of engineer vs estimator estimates  
**So that** mismatches are flagged early  

**Acceptance Criteria:**
- [ ] FR-3.10: Quantity, rate, material, equipment, manpower mismatches
- [ ] Mismatch alerts list with resolve action
- [ ] AC-004 satisfied

**Estimate:** 8 pts · **Sprint:** P2-S4

---

### US-212: Variance and wastage analytics
**As a** project manager  
**I want** variance and wastage reports  
**So that** I control cost overruns  

**Acceptance Criteria:**
- [ ] FR-024–026: Estimated vs actual, wastage, productivity
- [ ] variance_snapshots generated periodically
- [ ] AC-010 satisfied

**Estimate:** 8 pts · **Sprint:** P2-S4

---

## E-16: Manpower Module

### US-220: Manpower requisition workflow
**As a** project engineer  
**I want to** request manpower by worker type  
**So that** site staffing is planned  

**Acceptance Criteria:**
- [ ] FR-3.13: All manpower fields
- [ ] Approval workflow same pattern as material reqs

**Estimate:** 8 pts · **Sprint:** P2-S5

---

## E-17: Notifications & Alerts

### US-230: Email notifications
**As a** approver  
**I want** email alerts for pending approvals  
**So that** I'm notified when away from system  

**Acceptance Criteria:**
- [ ] Section 7: Email for approvals, stock, budget alerts
- [ ] User preferences control channels

**Estimate:** 5 pts · **Sprint:** P2-S5

---

### US-231: Stock and budget alert notifications
**As a** project manager  
**I want** alerts when stock is low or budget exceeded  
**So that** I act proactively  

**Acceptance Criteria:**
- [ ] Celery periodic task checks thresholds
- [ ] In-app + email notification

**Estimate:** 5 pts · **Sprint:** P2-S5

---

## E-18: PWA & Mobile UX

### US-240: Installable PWA
**As a** site user  
**I want to** install the app on my phone  
**So that** it feels like a native app  

**Acceptance Criteria:**
- [ ] NFR-018: Mobile compatible
- [ ] manifest.json, service worker, install prompt

**Estimate:** 5 pts · **Sprint:** P2-S6

---

### US-241: Mobile-optimized issue and requisition forms
**As a** store in-charge  
**I want** simplified mobile forms  
**So that** I can issue materials on site quickly  

**Acceptance Criteria:**
- [ ] NFR-017: Responsive UI
- [ ] ≤ 5 taps to complete issue from dashboard

**Estimate:** 8 pts · **Sprint:** P2-S6

---

### US-242: Dark mode
**As a** user  
**I want** dark/light theme toggle  
**So that** I can use the app comfortably at night  

**Acceptance Criteria:**
- [ ] NFR-019: Dark/light mode
- [ ] Preference persisted

**Estimate:** 3 pts · **Sprint:** P2-S6

---

## E-19: Workflow Configuration UI

### US-250: Admin UI for workflow steps
**As a** system admin  
**I want to** configure approval chains per project  
**So that** workflows match org structure  

**Acceptance Criteria:**
- [ ] WF-001: Dynamic approval chains
- [ ] Add/remove/reorder steps
- [ ] Assign role per step

**Estimate:** 8 pts · **Sprint:** P2-S7

---

# PHASE 2 SPRINT PLAN

| Sprint | Focus |
|---|---|
| P2-S1 | Offline cache + write queue |
| P2-S2 | Sync engine + conflict resolution |
| P2-S3 | Offline photos + execution estimation |
| P2-S4 | Comparison engine + variance reports |
| P2-S5 | Manpower reqs + email notifications |
| P2-S6 | PWA install + mobile UX + dark mode |
| P2-S7 | Workflow config UI + UAT |

**Phase 2 total:** ~14 weeks

---

# STORY POINT SUMMARY

| Phase | Stories | Points (approx.) |
|---|---|---|
| Phase 1 | 55 | ~280 |
| Phase 2 | 20 | ~120 |
| **Total** | **75** | **~400** |

At ~25 pts/sprint (5-person team), Phase 1 ≈ **11 sprints (~22 weeks)** with frontend/backend parallelization.

---

# DEFINITION OF DONE (Global)

- [ ] Code reviewed and merged to `main`
- [ ] Unit tests for business logic (≥80% on services)
- [ ] API documented in drf-spectacular / OpenAPI
- [ ] Permission checks tested
- [ ] Audit log verified for write operations
- [ ] QA sign-off on acceptance criteria
- [ ] No P0/P1 bugs open
- [ ] Deployed to staging

---

# RISKS & MITIGATIONS

| Risk | Impact | Mitigation |
|---|---|---|
| Workflow complexity delays Phase 1 | High | Seed fixed workflows; config UI in Phase 2 |
| Inventory ledger bugs | High | Extensive integration tests; DB triggers as safety net |
| Scope creep (manpower, offline in P1) | Medium | Strict phase boundaries in this doc |
| Slow reports on large datasets | Medium | Pagination, indexes, async export in Phase 2 |
| Field connectivity assumptions | Medium | Phase 2 offline; Phase 1 online-only UAT |

---

*End of Delivery Plan v1.0*
