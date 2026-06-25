"""
Serializers for product operations.

Handles validation, serialization, and deserialization of product data.
"""

from typing import Dict, Any, List
from rest_framework import serializers
from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    """
    Main serializer for Product model with all fields.
    """
    tags = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=False,
        default=list,
        help_text="List of product tags"
    )
    
    class Meta:
        model = Product
        fields = [
            'id', 'product_name', 'product_description', 'category',
            'tags', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_tags(self, value: List[str]) -> List[str]:
        """
        Validate and clean tags.
        """
        if not isinstance(value, list):
            raise serializers.ValidationError("Tags must be a list.")
        
        # Clean tags: remove empty strings and strip whitespace
        cleaned_tags = []
        for tag in value:
            if tag and isinstance(tag, str):
                tag = tag.strip()
                if tag:
                    cleaned_tags.append(tag)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_tags = []
        for tag in cleaned_tags:
            if tag.lower() not in seen:
                seen.add(tag.lower())
                unique_tags.append(tag)
        
        return unique_tags
    
    def validate_product_name(self, value: str) -> str:
        """
        Validate product name.
        """
        if not value or not value.strip():
            raise serializers.ValidationError("Product name is required.")
        return value.strip()
    
    def validate_category(self, value: str) -> str:
        """
        Validate category.
        """
        if not value or not value.strip():
            raise serializers.ValidationError("Category is required.")
        return value.strip()


class ProductSearchSerializer(serializers.Serializer):
    """
    Serializer for product search with ranking results.
    """
    id = serializers.IntegerField()
    product_name = serializers.CharField()
    product_description = serializers.CharField()
    category = serializers.CharField()
    tags = serializers.ListField(child=serializers.CharField())
    relevance_score = serializers.FloatField()
    rank_reason = serializers.CharField()
    
    class Meta:
        fields = [
            'id', 'product_name', 'product_description', 'category',
            'tags', 'relevance_score', 'rank_reason'
        ]


class ProductCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating products (admin only).
    """
    tags = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=False,
        default=list
    )
    
    class Meta:
        model = Product
        fields = [
            'product_name', 'product_description', 'category', 'tags'
        ]
    
    def validate(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate the entire product data.
        """
        # Ensure required fields are present
        required_fields = ['product_name', 'product_description', 'category']
        for field in required_fields:
            if field not in data or not data[field]:
                raise serializers.ValidationError({field: f"{field} is required."})
        
        return data