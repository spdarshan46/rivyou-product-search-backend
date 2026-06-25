"""
Product model for the application.

Defines the product structure with JSON field for tags and proper indexes.
"""

from typing import List, Dict, Any
from django.db import models
from django.contrib.postgres.fields import JSONField
from django.core.exceptions import ValidationError


class Product(models.Model):
    """
    Product model representing items in the catalog.
    """
    product_name = models.CharField(
        max_length=255,
        db_index=True,
        help_text="The name of the product"
    )
    product_description = models.TextField(
        help_text="Detailed description of the product"
    )
    category = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Product category (e.g., Electronics, Clothing, Books)"
    )
    tags = models.JSONField(
        default=list,
        help_text="List of tags associated with the product"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'products'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['category']),
            models.Index(fields=['product_name']),
            models.Index(fields=['product_name', 'category']),
        ]
    
    def __str__(self) -> str:
        return f"{self.product_name} ({self.category})"
    
    def clean(self) -> None:
        """
        Validate the product data before saving.
        """
        if not self.product_name or not self.product_name.strip():
            raise ValidationError({'product_name': 'Product name is required.'})
        
        if not self.category or not self.category.strip():
            raise ValidationError({'category': 'Category is required.'})
        
        if not isinstance(self.tags, list):
            raise ValidationError({'tags': 'Tags must be a list.'})
        
        # Clean up tags
        self.tags = [tag.strip() for tag in self.tags if tag and tag.strip()]
    
    def save(self, *args: Any, **kwargs: Any) -> None:
        """Override save to clean data before saving."""
        self.clean()
        super().save(*args, **kwargs)
    
    def get_cleaned_tags(self) -> List[str]:
        """
        Get cleaned tags (remove empty strings).
        
        Returns:
            List of non-empty tags
        """
        return [tag for tag in self.tags if tag and isinstance(tag, str) and tag.strip()]