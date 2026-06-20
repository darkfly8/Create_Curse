from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Attachment


class AttachmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attachment
        fields = "__all__"
        read_only_fields = ("uploaded_by", "file_size_bytes")


class AttachmentViewSet(viewsets.ModelViewSet):
    queryset = Attachment.objects.all()
    serializer_class = AttachmentSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["entity_type", "entity_id", "project_id"]

    def perform_create(self, serializer):
        f = self.request.FILES.get("file")
        extra = {"uploaded_by": self.request.user}
        if f:
            extra["file_size_bytes"] = f.size
            extra["mime_type"] = f.content_type or ""
            extra["file_name"] = f.name
        serializer.save(**extra)
