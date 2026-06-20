"""Generic project-scoped ViewSet factory for scaffold modules."""

from rest_framework import serializers, viewsets

from common.mixins import ProjectScopedMixin
from common.permissions import HasProjectAccess


def project_crud(model, extra_fields=None):
    meta_fields = extra_fields or "__all__"
    model_cls = model

    class _Serializer(serializers.ModelSerializer):
        class Meta:
            model = model_cls
            fields = meta_fields

    class _ViewSet(ProjectScopedMixin, viewsets.ModelViewSet):
        queryset = model_cls.objects.all()
        serializer_class = _Serializer
        permission_classes = [HasProjectAccess]

        def perform_create(self, serializer):
            kwargs = {"project_id": self.kwargs["project_id"]}
            if hasattr(model_cls, "created_by"):
                kwargs["created_by"] = self.request.user
            serializer.save(**kwargs)

    _ViewSet.__name__ = f"{model_cls.__name__}ViewSet"
    _Serializer.__name__ = f"{model_cls.__name__}Serializer"
    return _ViewSet, _Serializer
