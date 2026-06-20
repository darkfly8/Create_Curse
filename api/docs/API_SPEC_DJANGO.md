# Django REST API Specification

**Project:** Construction Project ERP & Inventory Management System  
**Version:** 1.0  
**Stack:** Django 5.x + Django REST Framework 3.15+ + PostgreSQL  
**Base URL:** `/api/v1/`  
**Auth:** JWT (SimpleJWT) with refresh tokens; session auth optional for admin  

Aligned with SRS v2.0 and `database/schema/001_initial_schema.sql`.

---

## Table of Contents

1. [Conventions](#1-conventions)
2. [Django Project Structure](#2-django-project-structure)
3. [Authentication & Users](#3-authentication--users)
4. [Projects & Access Control](#4-projects--access-control)
5. [Master Data](#5-master-data)
6. [WBS](#6-wbs)
7. [Estimations](#7-estimations)
8. [Execution Estimations](#8-execution-estimations)
9. [Requisitions](#9-requisitions)
10. [Inventory & Store](#10-inventory--store)
11. [Procurement](#11-procurement)
12. [Accounts & Payments](#12-accounts--payments)
13. [Bills & GRN Verification](#13-bills--grn-verification)
14. [Execution Tracking & Variance](#14-execution-tracking--variance)
15. [Workflows & Approvals](#15-workflows--approvals)
16. [Attachments](#16-attachments)
17. [Notifications](#17-notifications)
18. [Dashboards & Reports](#18-dashboards--reports)
19. [Audit Logs](#19-audit-logs)
20. [Offline Sync](#20-offline-sync)
21. [Permissions Matrix](#21-permissions-matrix)
22. [Error Codes](#22-error-codes)

---

## 1. Conventions

### 1.1 Request Headers

```http
Authorization: Bearer <access_token>
Content-Type: application/json
X-Project-Id: <uuid>          # Required for project-scoped endpoints
Accept: application/json
```

### 1.2 Response Envelope (List)

```json
{
  "count": 120,
  "next": "/api/v1/projects/?page=2",
  "previous": null,
  "results": []
}
```

### 1.3 Response Envelope (Detail / Action)

```json
{
  "data": {},
  "meta": {
    "request_id": "uuid",
    "timestamp": "2026-05-27T10:00:00Z"
  }
}
```

> **Implementation note:** DRF default pagination returns `count/next/previous/results`. Wrap in `data` only if using a custom renderer; otherwise follow native DRF pagination.

### 1.4 Common Query Parameters

| Param | Type | Description |
|---|---|---|
| `page` | int | Page number (default 1) |
| `page_size` | int | Items per page (default 25, max 100) |
| `search` | string | Full-text search where supported |
| `ordering` | string | e.g. `-created_at`, `name` |
| `status` | string | Filter by `record_status` |
| `created_after` | datetime | ISO 8601 filter |
| `created_before` | datetime | ISO 8601 filter |

### 1.5 ID Format

All primary keys are **UUID v4** strings.

### 1.6 Status Enum (`record_status`)

`draft` | `submitted` | `pending_review` | `approved` | `rejected` | `revised` | `partially_fulfilled` | `closed` | `cancelled`

### 1.7 Permission Classes (DRF)

| Class | Description |
|---|---|
| `IsAuthenticated` | Valid JWT required |
| `IsSystemAdmin` | `user.is_system_admin == True` |
| `HasProjectAccess` | User assigned to `X-Project-Id` |
| `HasProjectPermission` | Role permission check for action |
| `IsRecordOwnerOrApprover` | Draft edit by creator; approve by workflow role |

---

## 2. Django Project Structure

```
construction_erp/
├── config/
│   ├── settings/
│   ├── urls.py
│   └── wsgi.py
├── apps/
│   ├── accounts/          # users, roles, permissions, auth
│   ├── projects/          # projects, user_project_roles
│   ├── masterdata/        # materials, units, vendors, locations
│   ├── wbs/
│   ├── estimations/
│   ├── execution/
│   ├── requisitions/
│   ├── inventory/
│   ├── procurement/
│   ├── finance/           # payments, bills, ledger
│   ├── workflows/
│   ├── reporting/
│   ├── notifications/
│   ├── attachments/
│   ├── audit/
│   └── sync/
└── common/
    ├── permissions.py
    ├── mixins.py
    ├── pagination.py
    └── exceptions.py
```

### Recommended DRF Packages

- `djangorestframework`
- `djangorestframework-simplejwt`
- `django-filter`
- `drf-spectacular` (OpenAPI docs)
- `django-cors-headers`
- `celery` + `redis` (async reports, email, sync)

---

## 3. Authentication & Users

### 3.1 Auth Endpoints

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| POST | `/auth/login/` | Obtain access + refresh token | Public |
| POST | `/auth/refresh/` | Refresh access token | Public |
| POST | `/auth/logout/` | Blacklist refresh token | Authenticated |
| POST | `/auth/password/reset/request/` | Send reset email | Public |
| POST | `/auth/password/reset/confirm/` | Confirm reset | Public |
| POST | `/auth/password/change/` | Change password | Authenticated |
| GET | `/auth/me/` | Current user profile + project roles | Authenticated |

#### POST `/auth/login/`

**Request:**
```json
{
  "email": "estimator@company.com",
  "password": "secret"
}
```

**Response 200:**
```json
{
  "access": "<jwt>",
  "refresh": "<jwt>",
  "user": {
    "id": "uuid",
    "email": "estimator@company.com",
    "full_name": "John Estimator",
    "is_system_admin": false,
    "project_roles": [
      {
        "project_id": "uuid",
        "project_code": "PRJ-001",
        "role_code": "estimator"
      }
    ]
  }
}
```

#### GET `/auth/me/`

**Response 200:**
```json
{
  "id": "uuid",
  "email": "estimator@company.com",
  "full_name": "John Estimator",
  "phone": "+8801...",
  "is_active": true,
  "is_system_admin": false,
  "two_factor_enabled": false,
  "permissions": ["wbs.create", "estimation.create"],
  "project_roles": []
}
```

### 3.2 User Management (System Admin)

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/users/` | List users | `users.read` |
| POST | `/users/` | Create user | `users.create` |
| GET | `/users/{id}/` | User detail | `users.read` |
| PATCH | `/users/{id}/` | Update user | `users.update` |
| POST | `/users/{id}/deactivate/` | Deactivate | `users.update` |
| POST | `/users/{id}/activate/` | Activate | `users.update` |

**User Create Request:**
```json
{
  "email": "engineer@company.com",
  "full_name": "Site Engineer",
  "phone": "+8801...",
  "password": "TempPass123!",
  "is_system_admin": false
}
```

### 3.3 Roles & Permissions

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/roles/` | List roles | Authenticated |
| GET | `/roles/{id}/` | Role detail with permissions | Authenticated |
| GET | `/permissions/` | List all permissions | `users.read` |
| PUT | `/roles/{id}/permissions/` | Set role permissions | `users.update` |

---

## 4. Projects & Access Control

### 4.1 Projects

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/projects/` | List accessible projects | Authenticated |
| POST | `/projects/` | Create project | `projects.create` |
| GET | `/projects/{id}/` | Project detail | `projects.read` |
| PATCH | `/projects/{id}/` | Update project | `projects.update` |
| POST | `/projects/{id}/archive/` | Archive project | `projects.update` |
| GET | `/projects/{id}/summary/` | Dashboard summary | `projects.read` |

**Project Create Request:**
```json
{
  "code": "PRJ-001",
  "name": "Head Office Building",
  "location": "Dhaka",
  "client_name": "ABC Ltd",
  "description": "G+10 commercial building",
  "start_date": "2026-06-01",
  "estimated_completion_date": "2027-12-31",
  "status": "planned",
  "valuation_method": "weighted_average"
}
```

**Project Response:**
```json
{
  "id": "uuid",
  "code": "PRJ-001",
  "name": "Head Office Building",
  "location": "Dhaka",
  "client_name": "ABC Ltd",
  "description": "...",
  "start_date": "2026-06-01",
  "estimated_completion_date": "2027-12-31",
  "status": "active",
  "valuation_method": "weighted_average",
  "created_by": "uuid",
  "created_at": "2026-05-27T10:00:00Z",
  "updated_at": "2026-05-27T10:00:00Z"
}
```

### 4.2 Project User Assignment

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/projects/{project_id}/members/` | List project members | `projects.read` |
| POST | `/projects/{project_id}/members/` | Assign user + role | `projects.update` |
| PATCH | `/projects/{project_id}/members/{id}/` | Update assignment | `projects.update` |
| DELETE | `/projects/{project_id}/members/{id}/` | Remove assignment | `projects.update` |

**Assign Member Request:**
```json
{
  "user_id": "uuid",
  "role_id": "uuid",
  "is_active": true
}
```

---

## 5. Master Data

All master data endpoints require authentication. Project-scoped master (`store_locations`) requires `X-Project-Id`.

### 5.1 Units

| Method | Endpoint | Permission |
|---|---|---|
| GET | `/master/units/` | Authenticated |
| POST | `/master/units/` | `masterdata.create` |
| GET | `/master/units/{id}/` | Authenticated |
| PATCH | `/master/units/{id}/` | `masterdata.update` |

### 5.2 Unit Conversions

| Method | Endpoint | Permission |
|---|---|---|
| GET | `/master/unit-conversions/` | Authenticated |
| POST | `/master/unit-conversions/` | `masterdata.create` |

### 5.3 Material Categories

| Method | Endpoint | Permission |
|---|---|---|
| GET | `/master/material-categories/` | Authenticated |
| POST | `/master/material-categories/` | `masterdata.create` |
| GET | `/master/material-categories/{id}/` | Authenticated |
| PATCH | `/master/material-categories/{id}/` | `masterdata.update` |

### 5.4 Materials

| Method | Endpoint | Permission |
|---|---|---|
| GET | `/master/materials/` | Authenticated |
| POST | `/master/materials/` | `masterdata.create` |
| GET | `/master/materials/{id}/` | Authenticated |
| PATCH | `/master/materials/{id}/` | `masterdata.update` |
| POST | `/master/materials/{id}/deactivate/` | `masterdata.update` |

**Material Request:**
```json
{
  "code": "MAT-CEM-001",
  "name": "Portland Cement",
  "specification": "OPC 53 Grade",
  "category_id": "uuid",
  "default_unit_id": "uuid",
  "min_stock_level": 100,
  "barcode": "8901234567890"
}
```

### 5.5 Store Locations (Project-Scoped)

| Method | Endpoint | Permission |
|---|---|---|
| GET | `/projects/{project_id}/store-locations/` | `projects.read` |
| POST | `/projects/{project_id}/store-locations/` | `masterdata.create` |
| PATCH | `/projects/{project_id}/store-locations/{id}/` | `masterdata.update` |

### 5.6 Vendors

| Method | Endpoint | Permission |
|---|---|---|
| GET | `/master/vendors/` | Authenticated |
| POST | `/master/vendors/` | `masterdata.create` |
| GET | `/master/vendors/{id}/` | Authenticated |
| PATCH | `/master/vendors/{id}/` | `masterdata.update` |
| GET | `/master/vendors/{id}/history/` | `procurement.read` |

### 5.7 Worker Types & Equipment Types

| Method | Endpoint | Permission |
|---|---|---|
| GET/POST | `/master/worker-types/` | `masterdata.*` |
| GET/POST | `/master/equipment-types/` | `masterdata.*` |

---

## 6. WBS

Base path: `/projects/{project_id}/wbs/`

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/nodes/` | List WBS (tree or flat) | `wbs.read` |
| POST | `/nodes/` | Create WBS node | `wbs.create` |
| GET | `/nodes/{id}/` | Node detail | `wbs.read` |
| PATCH | `/nodes/{id}/` | Update draft node | `wbs.update` |
| DELETE | `/nodes/{id}/` | Delete draft leaf node | `wbs.delete` |
| GET | `/nodes/{id}/children/` | Direct children | `wbs.read` |
| GET | `/nodes/tree/` | Full hierarchy tree | `wbs.read` |
| POST | `/nodes/{id}/submit/` | Submit for approval | `wbs.update` |
| POST | `/nodes/{id}/revise/` | Create new revision | `wbs.update` |
| GET | `/nodes/{id}/revisions/` | Revision history | `wbs.read` |
| GET | `/nodes/{id}/approvals/` | Approval history | `wbs.read` |

**Query params for list:** `parent_id`, `status`, `level`, `is_leaf`, `search`

**Create WBS Node:**
```json
{
  "parent_id": "uuid-or-null",
  "code": "BLD-FDN",
  "name": "Foundation",
  "description": "Building foundation works",
  "sequence_no": 1
}
```

**Tree Response (nested):**
```json
{
  "id": "uuid",
  "code": "BLD",
  "name": "Building Work",
  "status": "approved",
  "version": 2,
  "children": [
    {
      "id": "uuid",
      "code": "BLD-FDN",
      "name": "Foundation",
      "children": []
    }
  ]
}
```

**Business rules:**
- PATCH blocked when `status == approved` (use `/revise/`)
- Submit creates `workflow_instance` for WBS approval chain

---

## 7. Estimations

Base path: `/projects/{project_id}/estimations/`

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/` | List estimations | `estimation.read` |
| POST | `/` | Create estimation | `estimation.create` |
| GET | `/{id}/` | Estimation detail | `estimation.read` |
| PATCH | `/{id}/` | Update draft | `estimation.update` |
| POST | `/{id}/submit/` | Submit for approval | `estimation.update` |
| POST | `/{id}/revise/` | New version | `estimation.update` |
| GET | `/{id}/items/` | List line items | `estimation.read` |
| POST | `/{id}/items/` | Add line item | `estimation.create` |
| PATCH | `/{id}/items/{item_id}/` | Update item | `estimation.update` |
| DELETE | `/{id}/items/{item_id}/` | Delete item | `estimation.delete` |
| POST | `/calculate/` | Run quantity engine | `estimation.create` |
| GET | `/{id}/attachments/` | List attachments | `estimation.read` |

**Filters:** `wbs_node_id`, `status`, `version`

**Create Estimation:**
```json
{
  "wbs_node_id": "uuid",
  "title": "Foundation Estimation v1",
  "remarks": "Based on drawing A-101"
}
```

**Create Estimation Item:**
```json
{
  "item_no": 1,
  "description": "Excavation for footing",
  "unit_id": "uuid",
  "quantity": 125.5,
  "rate": 450.0,
  "production_rate": 25.0,
  "work_duration_days": 5,
  "boq_reference": "BOQ-001-A",
  "calculation_type": "excavation",
  "calculation_inputs": {
    "length": 10,
    "width": 5,
    "depth": 2.5,
    "count": 1
  },
  "materials": [
    { "material_id": "uuid", "quantity": 10, "unit_id": "uuid", "rate": 100 }
  ],
  "manpower": [
    { "worker_type_id": "uuid", "quantity": 4, "duration_days": 5, "rate": 800 }
  ],
  "equipment": [],
  "consumables": [],
  "tools": []
}
```

#### POST `/calculate/` — Quantity Engine

**Request:**
```json
{
  "calculation_type": "excavation",
  "inputs": {
    "length": 10,
    "width": 5,
    "depth": 2.5,
    "count": 2,
    "unit_id": "uuid"
  }
}
```

**Response:**
```json
{
  "calculation_type": "excavation",
  "quantity": 250.0,
  "unit_id": "uuid",
  "formula": "length * width * depth * count"
}
```

Supported `calculation_type`: `excavation`, `formwork`, `rebar`, `custom`

---

## 8. Execution Estimations

Base path: `/projects/{project_id}/execution-estimations/`

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/` | List | `execution.read` |
| POST | `/` | Create | `execution.create` |
| GET | `/{id}/` | Detail | `execution.read` |
| PATCH | `/{id}/` | Update draft | `execution.update` |
| POST | `/{id}/submit/` | Submit | `execution.update` |
| GET | `/{id}/items/` | Line items | `execution.read` |
| POST | `/{id}/items/` | Add item | `execution.create` |
| POST | `/{id}/compare/` | Run comparison vs baseline | `execution.read` |
| GET | `/{id}/mismatches/` | List mismatch alerts | `execution.read` |
| PATCH | `/{id}/mismatches/{alert_id}/resolve/` | Resolve alert | `execution.update` |

**Create Request:**
```json
{
  "wbs_node_id": "uuid",
  "baseline_estimation_id": "uuid",
  "remarks": "Site-adjusted quantities"
}
```

**Compare Response:**
```json
{
  "execution_estimation_id": "uuid",
  "baseline_estimation_id": "uuid",
  "mismatches": [
    {
      "mismatch_type": "quantity",
      "field_name": "cement",
      "baseline_value": "100",
      "execution_value": "120"
    }
  ],
  "total_mismatches": 3
}
```

---

## 9. Requisitions

### 9.1 Material Requisitions

Base path: `/projects/{project_id}/material-requisitions/`

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/` | List | `requisition.read` |
| POST | `/` | Create manual | `requisition.create` |
| GET | `/{id}/` | Detail | `requisition.read` |
| PATCH | `/{id}/` | Update draft | `requisition.update` |
| POST | `/{id}/submit/` | Submit | `requisition.update` |
| POST | `/generate-from-estimation/` | Auto-generate | `requisition.create` |
| GET | `/{id}/items/` | Items | `requisition.read` |
| POST | `/{id}/items/` | Add item | `requisition.create` |
| PATCH | `/{id}/items/{item_id}/` | Update item | `requisition.update` |

**Auto-generate Request:**
```json
{
  "estimation_id": "uuid",
  "required_date": "2026-06-15",
  "priority": "high"
}
```

**Material Requisition Item:**
```json
{
  "material_id": "uuid",
  "specification": "OPC 53",
  "quantity_requested": 500,
  "unit_id": "uuid",
  "required_date": "2026-06-15",
  "priority": "high"
}
```

### 9.2 Manpower Requisitions

Base path: `/projects/{project_id}/manpower-requisitions/`

Same CRUD + submit pattern as material requisitions.

**Item:**
```json
{
  "worker_type_id": "uuid",
  "quantity": 10,
  "duration_days": 30,
  "shift": "day",
  "supervisor_name": "Karim Uddin"
}
```

---

## 10. Inventory & Store

Base path: `/projects/{project_id}/inventory/`

### 10.1 Stock Balances

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/balances/` | Current stock | `inventory.read` |
| GET | `/balances/{id}/` | Balance detail | `inventory.read` |
| GET | `/balances/low-stock/` | Below minimum | `inventory.read` |
| POST | `/balances/opening-stock/` | Set opening stock | `inventory.create` |
| POST | `/balances/adjust/` | Stock adjustment | `inventory.update` |

**Filters:** `store_location_id`, `material_id`, `category_id`, `below_minimum`

**Balance Response:**
```json
{
  "id": "uuid",
  "store_location_id": "uuid",
  "material_id": "uuid",
  "material_name": "Portland Cement",
  "unit_code": "bag",
  "opening_stock": 100,
  "received_qty": 500,
  "issued_qty": 350,
  "returned_qty": 10,
  "adjusted_qty": 0,
  "current_balance": 260,
  "avg_unit_cost": 550.0,
  "min_stock_level": 100,
  "is_below_minimum": false
}
```

### 10.2 Inventory Ledger (Read-Only)

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/transactions/` | Ledger entries | `inventory.read` |
| GET | `/transactions/{id}/` | Entry detail | `inventory.read` |

**Filters:** `material_id`, `store_location_id`, `transaction_type`, `date_from`, `date_to`, `wbs_node_id`

### 10.3 Material Issues

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/issues/` | List issues | `inventory.read` |
| POST | `/issues/` | Create issue | `inventory.issue` |
| GET | `/issues/{id}/` | Detail | `inventory.read` |
| POST | `/issues/{id}/confirm/` | Confirm & post ledger | `inventory.issue` |
| POST | `/issues/{id}/cancel/` | Cancel draft | `inventory.issue` |

**Create Issue:**
```json
{
  "issue_no": "MI-2026-001",
  "material_requisition_id": "uuid",
  "store_location_id": "uuid",
  "issued_to_user_id": "uuid",
  "wbs_node_id": "uuid",
  "items": [
    {
      "material_requisition_item_id": "uuid",
      "material_id": "uuid",
      "quantity": 50,
      "unit_id": "uuid",
      "batch_no": "BATCH-001"
    }
  ],
  "client_tx_uuid": "uuid-for-offline-dedup"
}
```

**Business rules:**
- Issue quantity cannot exceed approved requisition balance (DB trigger)
- On confirm: update `inventory_balances`, append `inventory_transactions`
- If insufficient stock: return `409` with `shortage_items[]`; optionally auto-create PR

### 10.4 Material Returns

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/returns/` | List | `inventory.read` |
| POST | `/returns/` | Create return | `inventory.issue` |
| POST | `/returns/{id}/confirm/` | Confirm & post ledger | `inventory.issue` |

### 10.5 Batches

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/batches/` | List batches | `inventory.read` |
| GET | `/batches/{id}/` | Batch detail | `inventory.read` |

---

## 11. Procurement

Base path: `/projects/{project_id}/procurement/`

### 11.1 Purchase Requests

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/purchase-requests/` | List | `procurement.read` |
| POST | `/purchase-requests/` | Create (manual or from shortage) | `procurement.create` |
| GET | `/purchase-requests/{id}/` | Detail | `procurement.read` |
| PATCH | `/purchase-requests/{id}/` | Update draft | `procurement.update` |
| POST | `/purchase-requests/{id}/submit/` | Submit | `procurement.update` |
| POST | `/purchase-requests/from-shortage/` | Create from stock alert | `procurement.create` |

### 11.2 Quotations

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/purchase-requests/{pr_id}/quotations/` | List | `procurement.read` |
| POST | `/purchase-requests/{pr_id}/quotations/` | Add quotation | `procurement.create` |
| POST | `/quotations/{id}/select/` | Select winning quote | `procurement.update` |
| GET | `/quotations/compare/` | Side-by-side comparison | `procurement.read` |

**Query:** `?purchase_request_id=uuid`

### 11.3 Purchase Orders

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/purchase-orders/` | List | `procurement.read` |
| POST | `/purchase-orders/` | Create from selected quote | `procurement.create` |
| GET | `/purchase-orders/{id}/` | Detail | `procurement.read` |
| PATCH | `/purchase-orders/{id}/` | Update draft | `procurement.update` |
| POST | `/purchase-orders/{id}/submit/` | Submit for approval | `procurement.update` |
| POST | `/purchase-orders/{id}/issue/` | Mark issued to vendor | `procurement.update` |
| GET | `/purchase-orders/{id}/items/` | PO lines | `procurement.read` |

**Create PO:**
```json
{
  "po_no": "PO-2026-001",
  "purchase_request_id": "uuid",
  "vendor_id": "uuid",
  "quotation_id": "uuid",
  "order_date": "2026-06-01",
  "expected_delivery": "2026-06-10",
  "items": [
    {
      "material_id": "uuid",
      "material_requisition_item_id": "uuid",
      "quantity_ordered": 500,
      "unit_id": "uuid",
      "unit_rate": 550
    }
  ]
}
```

### 11.4 Money Requisitions

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/money-requisitions/` | List | `procurement.read` |
| POST | `/money-requisitions/` | Create from PO | `procurement.create` |
| POST | `/money-requisitions/{id}/submit/` | Submit for approval | `procurement.update` |

---

## 12. Accounts & Payments

Base path: `/projects/{project_id}/finance/`

### 12.1 Payments

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/payments/` | List | `finance.read` |
| POST | `/payments/` | Record payment | `finance.create` |
| GET | `/payments/{id}/` | Detail | `finance.read` |
| GET | `/payments/ledger/` | Payment ledger (read-only) | `finance.read` |

**Create Payment:**
```json
{
  "voucher_no": "PV-2026-001",
  "vendor_id": "uuid",
  "paid_to": "ABC Suppliers Ltd",
  "payment_date": "2026-06-05",
  "amount": 275000.0,
  "payment_method": "bank_transfer",
  "payment_type": "advance",
  "money_requisition_id": "uuid",
  "remarks": "Advance for cement PO"
}
```

### 12.2 Payment Adjustments

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| POST | `/payments/{id}/adjust/` | Adjust against bill | `finance.update` |

**Request:**
```json
{
  "bill_id": "uuid",
  "adjustment_amount": 250000.0,
  "remarks": "Adjusted against Bill #B-001"
}
```

---

## 13. Bills & GRN Verification

Base path: `/projects/{project_id}/finance/`

### 13.1 Goods Receipt Notes (GRN)

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/grns/` | List | `inventory.read` |
| POST | `/grns/` | Create GRN | `inventory.create` |
| GET | `/grns/{id}/` | Detail | `inventory.read` |
| POST | `/grns/{id}/verify/` | Store verification | `inventory.update` |
| POST | `/grns/{id}/post-inventory/` | Post to inventory ledger | `inventory.update` |

**Create GRN:**
```json
{
  "grn_no": "GRN-2026-001",
  "purchase_order_id": "uuid",
  "vendor_id": "uuid",
  "store_location_id": "uuid",
  "items": [
    {
      "purchase_order_item_id": "uuid",
      "material_id": "uuid",
      "quantity_received": 500,
      "unit_id": "uuid",
      "unit_rate": 550,
      "batch_no": "BATCH-001"
    }
  ]
}
```

### 13.2 Bills

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/bills/` | List | `finance.read` |
| POST | `/bills/` | Create bill entry | `finance.create` |
| GET | `/bills/{id}/` | Detail | `finance.read` |
| PATCH | `/bills/{id}/` | Update draft | `finance.update` |
| POST | `/bills/{id}/submit/` | Submit for verification | `finance.update` |
| POST | `/bills/{id}/verify/` | Admin/PM verification step | `finance.approve` |

**Create Bill:**
```json
{
  "bill_no": "BILL-VENDOR-001",
  "vendor_id": "uuid",
  "purchase_order_id": "uuid",
  "grn_id": "uuid",
  "bill_date": "2026-06-12",
  "items": [
    {
      "material_id": "uuid",
      "quantity": 500,
      "unit_id": "uuid",
      "unit_rate": 550
    }
  ]
}
```

---

## 14. Execution Tracking & Variance

Base path: `/projects/{project_id}/execution/`

### 14.1 Execution Records

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/records/` | List | `execution.read` |
| POST | `/records/` | Create record | `execution.create` |
| GET | `/records/{id}/` | Detail | `execution.read` |
| PATCH | `/records/{id}/` | Update | `execution.update` |
| POST | `/records/{id}/photos/` | Upload completion photos | `execution.create` |

**Create Execution Record:**
```json
{
  "wbs_node_id": "uuid",
  "execution_estimation_id": "uuid",
  "material_issue_id": "uuid",
  "work_date": "2026-06-20",
  "actual_quantity": 120.0,
  "actual_manpower_hours": 80,
  "actual_equipment_hours": 16,
  "wastage_quantity": 2.5,
  "materials": [
    {
      "material_id": "uuid",
      "estimated_qty": 100,
      "issued_qty": 105,
      "consumed_qty": 102,
      "wastage_qty": 3,
      "unit_id": "uuid"
    }
  ],
  "remarks": "Completed footing pour"
}
```

### 14.2 Variance

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/variance/` | Variance snapshots | `execution.read` |
| GET | `/variance/summary/` | Aggregated variance by WBS | `execution.read` |
| POST | `/variance/recalculate/` | Trigger recalculation | `execution.update` |

**Variance Summary Response:**
```json
{
  "project_id": "uuid",
  "wbs_node_id": "uuid",
  "estimated_cost": 500000,
  "actual_cost": 535000,
  "cost_variance": 35000,
  "estimated_material": 1000,
  "actual_material": 1050,
  "material_variance": 50
}
```

---

## 15. Workflows & Approvals

Base path: `/api/v1/workflows/`

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/definitions/` | List workflow definitions | Authenticated |
| GET | `/definitions/{code}/` | Definition + steps | Authenticated |
| GET | `/instances/` | List workflow instances | Authenticated |
| GET | `/instances/{id}/` | Instance detail | Authenticated |
| GET | `/pending/` | My pending approvals | Authenticated |
| POST | `/instances/{id}/approve/` | Approve current step | Approver role |
| POST | `/instances/{id}/reject/` | Reject | Approver role |
| POST | `/instances/{id}/revise/` | Request revision | Approver role |
| POST | `/instances/{id}/delegate/` | Delegate approval | Approver role |
| GET | `/instances/{id}/actions/` | Approval action history | Authenticated |

**Approve Request:**
```json
{
  "comments": "Verified quantities against drawing A-101"
}
```

**Reject Request:**
```json
{
  "comments": "Rates need revision for cement items"
}
```

**Pending Approvals Response:**
```json
{
  "results": [
    {
      "workflow_instance_id": "uuid",
      "project_id": "uuid",
      "project_name": "Head Office Building",
      "entity_type": "estimation",
      "entity_id": "uuid",
      "entity_label": "Foundation Estimation v1",
      "current_step": "Head Estimator Review",
      "required_role": "head_estimator",
      "submitted_at": "2026-05-27T09:00:00Z"
    }
  ]
}
```

### Workflow Definition Codes

| Code | Entity | Steps |
|---|---|---|
| `wbs_approval` | `wbs_node` | Estimator → Head Estimator → PM |
| `estimation_approval` | `estimation` | Estimator → Head Estimator → PM |
| `execution_estimation_approval` | `execution_estimation` | HE → CM → PM |
| `material_requisition_approval` | `material_requisition` | PE → HE → PM → AO |
| `purchase_order_approval` | `purchase_order` | POF → PM → ACC |
| `bill_verification` | `bill` | STO → AO → PM → ACC |

---

## 16. Attachments

Base path: `/api/v1/attachments/`

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/` | List (filter by entity) | Authenticated |
| POST | `/` | Upload file (multipart) | Entity write permission |
| GET | `/{id}/` | Metadata | Authenticated |
| GET | `/{id}/download/` | Download file | Authenticated |
| DELETE | `/{id}/` | Delete (draft entities only) | Entity write permission |

**Upload (multipart/form-data):**
```
entity_type: estimation
entity_id: uuid
project_id: uuid
file: <binary>
```

**Response:**
```json
{
  "id": "uuid",
  "entity_type": "estimation",
  "entity_id": "uuid",
  "file_name": "drawing-a101.pdf",
  "mime_type": "application/pdf",
  "file_size_bytes": 2048000,
  "uploaded_by": "uuid",
  "uploaded_at": "2026-05-27T10:00:00Z",
  "download_url": "/api/v1/attachments/uuid/download/"
}
```

---

## 17. Notifications

Base path: `/api/v1/notifications/`

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/` | List my notifications | Authenticated |
| GET | `/{id}/` | Detail | Authenticated |
| POST | `/{id}/read/` | Mark as read | Authenticated |
| POST | `/read-all/` | Mark all read | Authenticated |
| GET | `/unread-count/` | Unread count | Authenticated |
| GET | `/preferences/` | My preferences | Authenticated |
| PUT | `/preferences/` | Update preferences | Authenticated |

**Filters:** `is_read`, `project_id`, `channel`

---

## 18. Dashboards & Reports

Base path: `/api/v1/projects/{project_id}/`

### 18.1 Dashboards

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/dashboard/` | Role-based dashboard | `projects.read` |
| GET | `/dashboard/pending-approvals/` | Pending approvals widget | Authenticated |
| GET | `/dashboard/stock-alerts/` | Low stock widget | `inventory.read` |
| GET | `/dashboard/budget-utilization/` | Budget vs actual | `finance.read` |
| GET | `/dashboard/work-progress/` | WBS progress | `execution.read` |

**Dashboard Response (PM example):**
```json
{
  "pending_approvals": 12,
  "low_stock_items": 5,
  "open_requisitions": 23,
  "budget_utilization_pct": 67.5,
  "active_pos": 8,
  "recent_activities": []
}
```

### 18.2 Reports

Base path: `/api/v1/projects/{project_id}/reports/`

| Method | Endpoint | Description | Export |
|---|---|---|---|
| GET | `/inventory/` | Inventory report | PDF, Excel, CSV |
| GET | `/material-consumption/` | Consumption by WBS | PDF, Excel, CSV |
| GET | `/purchases/` | Purchase report | PDF, Excel, CSV |
| GET | `/budget-vs-actual/` | Budget variance | PDF, Excel, CSV |
| GET | `/project-progress/` | Progress report | PDF, Excel, CSV |
| GET | `/vendors/` | Vendor spend/history | PDF, Excel, CSV |
| GET | `/manpower-utilization/` | Manpower report | PDF, Excel, CSV |
| GET | `/audit-trail/` | Audit report | PDF, Excel, CSV |

**Common query params:** `date_from`, `date_to`, `wbs_node_id`, `material_id`, `vendor_id`, `format` (`json`|`pdf`|`xlsx`|`csv`)

**Async export (large reports):**
| Method | Endpoint | Description |
|---|---|---|
| POST | `/reports/export/` | Queue export job |
| GET | `/reports/export/{job_id}/` | Poll job status / download |

---

## 19. Audit Logs

Base path: `/api/v1/audit-logs/`

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| GET | `/` | Search audit logs | `audit.read` |
| GET | `/{id}/` | Log detail | `audit.read` |

**Filters:** `project_id`, `user_id`, `entity_type`, `entity_id`, `action_type`, `date_from`, `date_to`

**Read-only:** No POST/PATCH/DELETE.

---

## 20. Offline Sync

Base path: `/api/v1/sync/`

| Method | Endpoint | Description | Permission |
|---|---|---|---|
| POST | `/push/` | Push offline transaction batch | Authenticated |
| GET | `/status/` | Sync queue status | Authenticated |
| GET | `/conflicts/` | List unresolved conflicts | Authenticated |
| POST | `/conflicts/{id}/resolve/` | Resolve conflict | Authenticated |
| GET | `/pull/` | Pull server changes since timestamp | Authenticated |

#### POST `/sync/push/`

**Request:**
```json
{
  "transactions": [
    {
      "client_tx_uuid": "uuid",
      "project_id": "uuid",
      "entity_type": "material_issue",
      "operation": "create",
      "payload": {},
      "created_at": "2026-05-27T08:00:00Z"
    }
  ]
}
```

**Response:**
```json
{
  "accepted": 5,
  "conflicts": 1,
  "failed": 0,
  "results": [
    {
      "client_tx_uuid": "uuid",
      "status": "synced",
      "server_entity_id": "uuid"
    },
    {
      "client_tx_uuid": "uuid",
      "status": "conflict",
      "conflict_id": "uuid"
    }
  ]
}
```

#### POST `/sync/conflicts/{id}/resolve/`

**Request:**
```json
{
  "resolution": "manual",
  "merged_payload": {}
}
```

`resolution`: `client_wins` | `server_wins` | `manual` | `merged`

#### GET `/sync/pull/?since=2026-05-27T00:00:00Z&project_id=uuid`

Returns changed entities the client should refresh.

---

## 21. Permissions Matrix

Permission codes follow `{module}.{action}`.

| Code | Roles (typical) |
|---|---|
| `projects.create` | SYS, PM |
| `projects.read` | All assigned |
| `projects.update` | SYS, PM |
| `wbs.create` | EST |
| `wbs.read` | All assigned |
| `wbs.update` | EST |
| `wbs.approve` | HE, PM |
| `estimation.create` | EST |
| `estimation.approve` | HE, PM |
| `execution.create` | PE |
| `execution.approve` | HE, CM, PM |
| `requisition.create` | PE, EST |
| `requisition.approve` | HE, PM, AO |
| `inventory.read` | STO, PE, PM |
| `inventory.issue` | STO |
| `inventory.create` | STO |
| `procurement.create` | POF |
| `procurement.approve` | PM |
| `finance.create` | ACC |
| `finance.approve` | PM, ACC |
| `masterdata.create` | SYS, AO |
| `audit.read` | PM, MGMT, SYS |

---

## 22. Error Codes

| HTTP | Code | Description |
|---|---|---|
| 400 | `validation_error` | Invalid input |
| 401 | `authentication_failed` | Invalid/expired token |
| 403 | `permission_denied` | Insufficient permissions |
| 404 | `not_found` | Resource not found |
| 409 | `conflict` | Status conflict, stock shortage, duplicate |
| 409 | `sync_conflict` | Offline sync conflict |
| 422 | `business_rule_violation` | e.g. edit approved record |
| 429 | `rate_limited` | Too many requests |
| 500 | `internal_error` | Server error |

**Error Response Format:**
```json
{
  "error": {
    "code": "business_rule_violation",
    "message": "Approved WBS node cannot be modified directly.",
    "details": {
      "entity_type": "wbs_node",
      "entity_id": "uuid",
      "hint": "Use POST /wbs/nodes/{id}/revise/"
    }
  }
}
```

**Stock Shortage (409):**
```json
{
  "error": {
    "code": "conflict",
    "message": "Insufficient stock for one or more items.",
    "details": {
      "shortage_items": [
        {
          "material_id": "uuid",
          "requested": 100,
          "available": 40
        }
      ]
    }
  }
}
```

---

## Appendix A — URL Registry (Quick Reference)

```
/api/v1/auth/
/api/v1/users/
/api/v1/roles/
/api/v1/permissions/
/api/v1/projects/
/api/v1/projects/{id}/members/
/api/v1/projects/{id}/store-locations/
/api/v1/projects/{id}/wbs/nodes/
/api/v1/projects/{id}/estimations/
/api/v1/projects/{id}/execution-estimations/
/api/v1/projects/{id}/material-requisitions/
/api/v1/projects/{id}/manpower-requisitions/
/api/v1/projects/{id}/inventory/
/api/v1/projects/{id}/procurement/
/api/v1/projects/{id}/finance/
/api/v1/projects/{id}/execution/
/api/v1/projects/{id}/dashboard/
/api/v1/projects/{id}/reports/
/api/v1/master/
/api/v1/workflows/
/api/v1/attachments/
/api/v1/notifications/
/api/v1/audit-logs/
/api/v1/sync/
```

---

## Appendix B — DRF ViewSet Mapping

| Entity | ViewSet | Serializer | FilterSet |
|---|---|---|---|
| Project | `ProjectViewSet` | `ProjectSerializer` | `ProjectFilter` |
| WbsNode | `WbsNodeViewSet` | `WbsNodeSerializer` | `WbsFilter` |
| Estimation | `EstimationViewSet` | `EstimationSerializer` | `EstimationFilter` |
| MaterialRequisition | `MaterialRequisitionViewSet` | `MaterialRequisitionSerializer` | `RequisitionFilter` |
| InventoryBalance | `InventoryBalanceViewSet` | `InventoryBalanceSerializer` | `InventoryFilter` |
| MaterialIssue | `MaterialIssueViewSet` | `MaterialIssueSerializer` | — |
| PurchaseOrder | `PurchaseOrderViewSet` | `PurchaseOrderSerializer` | `ProcurementFilter` |
| Payment | `PaymentViewSet` | `PaymentSerializer` | `FinanceFilter` |
| WorkflowInstance | `WorkflowInstanceViewSet` | `WorkflowInstanceSerializer` | `WorkflowFilter` |

Custom actions map to `@action(detail=True/False)` methods on ViewSets (e.g. `submit`, `approve`, `compare`, `confirm`).

---

## Appendix C — Django URL Example (`projects/urls.py`)

```python
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register("projects", views.ProjectViewSet, basename="project")

urlpatterns = [
    path("", include(router.urls)),
    path(
        "projects/<uuid:project_id>/wbs/",
        include("apps.wbs.urls"),
    ),
    path(
        "projects/<uuid:project_id>/estimations/",
        include("apps.estimations.urls"),
    ),
    # ... other nested modules
]
```

---

*End of API Specification v1.0*
