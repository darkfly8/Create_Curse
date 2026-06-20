from django.db import models


class ProjectStatus(models.TextChoices):
    PLANNED = "planned", "Planned"
    ACTIVE = "active", "Active"
    ON_HOLD = "on_hold", "On Hold"
    COMPLETED = "completed", "Completed"
    CLOSED = "closed", "Closed"
    ARCHIVED = "archived", "Archived"


class RecordStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    SUBMITTED = "submitted", "Submitted"
    PENDING_REVIEW = "pending_review", "Pending Review"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    REVISED = "revised", "Revised"
    PARTIALLY_FULFILLED = "partially_fulfilled", "Partially Fulfilled"
    CLOSED = "closed", "Closed"
    CANCELLED = "cancelled", "Cancelled"


class PriorityLevel(models.TextChoices):
    LOW = "low", "Low"
    NORMAL = "normal", "Normal"
    HIGH = "high", "High"
    CRITICAL = "critical", "Critical"


class InventoryTxType(models.TextChoices):
    OPENING = "opening", "Opening"
    RECEIPT = "receipt", "Receipt"
    ISSUE = "issue", "Issue"
    RETURN = "return", "Return"
    ADJUSTMENT = "adjustment", "Adjustment"
    TRANSFER = "transfer", "Transfer"


class PaymentMethod(models.TextChoices):
    CASH = "cash", "Cash"
    BANK_TRANSFER = "bank_transfer", "Bank Transfer"
    CHEQUE = "cheque", "Cheque"
    MOBILE_BANKING = "mobile_banking", "Mobile Banking"
    OTHER = "other", "Other"


class PaymentType(models.TextChoices):
    ADVANCE = "advance", "Advance"
    PARTIAL = "partial", "Partial"
    FINAL = "final", "Final"
    ADJUSTMENT = "adjustment", "Adjustment"
    REFUND = "refund", "Refund"


class NotificationChannel(models.TextChoices):
    IN_APP = "in_app", "In App"
    EMAIL = "email", "Email"
    PUSH = "push", "Push"


class SyncStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    SYNCING = "syncing", "Syncing"
    SYNCED = "synced", "Synced"
    CONFLICT = "conflict", "Conflict"
    FAILED = "failed", "Failed"


class ConflictResolution(models.TextChoices):
    PENDING = "pending", "Pending"
    CLIENT_WINS = "client_wins", "Client Wins"
    SERVER_WINS = "server_wins", "Server Wins"
    MANUAL = "manual", "Manual"
    MERGED = "merged", "Merged"


class ValuationMethod(models.TextChoices):
    WEIGHTED_AVERAGE = "weighted_average", "Weighted Average"
    FIFO = "fifo", "FIFO"
    SPECIFIC_IDENTIFICATION = "specific_identification", "Specific Identification"


class MismatchType(models.TextChoices):
    QUANTITY = "quantity", "Quantity"
    RATE = "rate", "Rate"
    MATERIAL = "material", "Material"
    EQUIPMENT = "equipment", "Equipment"
    MANPOWER = "manpower", "Manpower"
