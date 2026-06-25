"""
Analytics models for tracking product and search activity.
"""
from django.db import models


class SearchAnalytics(models.Model):
    """
    Track search queries and their performance.
    """
    query = models.CharField(max_length=255, db_index=True)
    results_count = models.IntegerField(default=0)
    search_time = models.FloatField(help_text="Time in milliseconds")
    category_filter = models.CharField(max_length=100, blank=True, null=True)
    limit = models.IntegerField(default=20)
    
    # User tracking
    user_id = models.CharField(max_length=255, blank=True, null=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'search_analytics'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['query']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self) -> str:
        return f"Search: {self.query} ({self.results_count} results)"