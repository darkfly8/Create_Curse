from rest_framework import serializers

from .models import Estimation, EstimationItem


class EstimationItemSerializer(serializers.ModelSerializer):
    total_cost = serializers.SerializerMethodField()

    class Meta:
        model = EstimationItem
        fields = "__all__"
        read_only_fields = ("estimation",)

    def get_total_cost(self, obj):
        return obj.total_cost


class EstimationSerializer(serializers.ModelSerializer):
    items = EstimationItemSerializer(many=True, read_only=True)

    class Meta:
        model = Estimation
        fields = "__all__"
        read_only_fields = ("project_id", "created_by", "total_cost")


class CalculateRequestSerializer(serializers.Serializer):
    calculation_type = serializers.ChoiceField(
        choices=["excavation", "formwork", "rebar", "custom"]
    )
    inputs = serializers.DictField()
