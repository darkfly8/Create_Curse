from django.urls import path

from .views_reports import (
    AuditTrailReportView,
    BudgetVsActualReportView,
    InventoryReportView,
    ManpowerUtilizationReportView,
    MaterialConsumptionReportView,
    ProjectProgressReportView,
    PurchasesReportView,
    VendorsReportView,
)

urlpatterns = [
    path("inventory/", InventoryReportView.as_view()),
    path("material-consumption/", MaterialConsumptionReportView.as_view()),
    path("purchases/", PurchasesReportView.as_view()),
    path("budget-vs-actual/", BudgetVsActualReportView.as_view()),
    path("project-progress/", ProjectProgressReportView.as_view()),
    path("vendors/", VendorsReportView.as_view()),
    path("manpower-utilization/", ManpowerUtilizationReportView.as_view()),
    path("audit-trail/", AuditTrailReportView.as_view()),
]
