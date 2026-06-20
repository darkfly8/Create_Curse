from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.choices import ConflictResolution, SyncStatus

from .models import SyncConflict, SyncQueue
from .serializers import (
    ConflictResolveSerializer,
    SyncConflictSerializer,
    SyncPushSerializer,
    SyncQueueSerializer,
)
from .services import push_transactions, resolve_conflict


class SyncPushView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = SyncPushSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            push_transactions(request.user, serializer.validated_data["transactions"])
        )


class SyncStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = SyncQueue.objects.filter(user=request.user)
        return Response(
            {
                "pending": qs.filter(status=SyncStatus.PENDING).count(),
                "synced": qs.filter(status=SyncStatus.SYNCED).count(),
                "failed": qs.filter(status=SyncStatus.FAILED).count(),
                "conflicts": SyncConflict.objects.filter(
                    sync_queue__user=request.user,
                    resolution=ConflictResolution.PENDING,
                ).count(),
            }
        )


class SyncQueueViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = SyncQueueSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["project_id", "entity_type", "operation", "status"]
    ordering_fields = ["created_at", "synced_at"]

    def get_queryset(self):
        user = self.request.user
        qs = SyncQueue.objects.select_related("project", "user")
        if getattr(user, "is_system_admin", False):
            return qs
        return qs.filter(user=user)


class SyncConflictViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = SyncConflictSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["entity_type", "resolution", "sync_queue__project_id"]
    ordering_fields = ["created_at", "resolved_at"]

    def get_queryset(self):
        user = self.request.user
        qs = SyncConflict.objects.select_related("sync_queue", "resolved_by")
        if getattr(user, "is_system_admin", False):
            return qs
        return qs.filter(sync_queue__user=user)

    @action(detail=True, methods=["post"])
    def resolve(self, request, pk=None):
        serializer = ConflictResolveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        conflict = resolve_conflict(
            self.get_object(),
            request.user,
            serializer.validated_data["resolution"],
            serializer.validated_data.get("merged_version"),
        )
        return Response(self.get_serializer(conflict).data)
