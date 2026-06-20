from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.middleware import require_project_access
from common.permissions import HasProjectAccess

from .models import Project
from .reporting import (
    audit_trail_report,
    budget_vs_actual_report,
    inventory_report,
    manpower_utilization_report,
    material_consumption_report,
    maybe_csv,
    parse_report_filters,
    project_progress_report,
    purchases_report,
    vendors_report,
)


class BaseReportView(APIView):
    permission_classes = [IsAuthenticated, HasProjectAccess]
    report_name = "report"
    builder = None

    def get(self, request, project_id):
        request.project_id = project_id
        require_project_access(request)
        project = Project.objects.get(id=project_id)
        filters = parse_report_filters(request)
        rows = self.builder(project, filters) if self.builder else []
        csv_response = maybe_csv(self.report_name, rows, filters)
        if csv_response:
            return csv_response
        return Response(
            {
                "report": self.report_name,
                "project_id": str(project_id),
                "filters": {
                    key: value
                    for key, value in filters.items()
                    if key != "format" and value
                },
                "count": len(rows),
                "results": rows,
            }
        )


class InventoryReportView(BaseReportView):
    report_name = "inventory"
    builder = staticmethod(inventory_report)


class MaterialConsumptionReportView(BaseReportView):
    report_name = "material-consumption"
    builder = staticmethod(material_consumption_report)


class PurchasesReportView(BaseReportView):
    report_name = "purchases"
    builder = staticmethod(purchases_report)


class BudgetVsActualReportView(BaseReportView):
    report_name = "budget-vs-actual"
    builder = staticmethod(budget_vs_actual_report)


class ProjectProgressReportView(BaseReportView):
    report_name = "project-progress"
    builder = staticmethod(project_progress_report)


class VendorsReportView(BaseReportView):
    report_name = "vendors"
    builder = staticmethod(vendors_report)


class ManpowerUtilizationReportView(BaseReportView):
    report_name = "manpower-utilization"
    builder = staticmethod(manpower_utilization_report)


class AuditTrailReportView(BaseReportView):
    report_name = "audit-trail"
    builder = staticmethod(audit_trail_report)
