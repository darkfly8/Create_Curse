from rest_framework import serializers

from .models import WbsNode, WbsRevision


class WbsNodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = WbsNode
        fields = (
            "id",
            "project_id",
            "parent_id",
            "code",
            "name",
            "description",
            "sequence_no",
            "level",
            "path",
            "status",
            "version",
            "is_leaf",
            "created_by",
            "approved_by",
            "approved_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "project_id",
            "level",
            "status",
            "version",
            "created_by",
            "approved_by",
            "approved_at",
            "created_at",
            "updated_at",
        )


class WbsNodeTreeSerializer(WbsNodeSerializer):
    children = serializers.SerializerMethodField()

    class Meta(WbsNodeSerializer.Meta):
        fields = WbsNodeSerializer.Meta.fields + ("children",)

    def get_children(self, obj):
        children = obj.children.all().order_by("sequence_no")
        return WbsNodeTreeSerializer(children, many=True).data


class WbsRevisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = WbsRevision
        fields = "__all__"
