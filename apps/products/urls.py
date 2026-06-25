"""
URL routing for product operations.
"""

from django.urls import path
from .views import (
    ProductSearchView,
    ProductListView,
    ProductDetailView,
    ProductCategoryView,
    ProductCreateView,
    ProductUpdateView,
    ProductDeleteView
)

urlpatterns = [
    # Search endpoint
    path('search/', ProductSearchView.as_view(), name='product_search'),
    
    # List all products
    path('', ProductListView.as_view(), name='product_list'),
    
    # Create product (admin only)
    path('create/', ProductCreateView.as_view(), name='product_create'),
    
    # Product by ID
    path('<int:product_id>/', ProductDetailView.as_view(), name='product_detail'),
    
    # Update product (admin only)
    path('<int:product_id>/update/', ProductUpdateView.as_view(), name='product_update'),
    
    # Delete product (admin only)
    path('<int:product_id>/delete/', ProductDeleteView.as_view(), name='product_delete'),
    
    # Products by category
    path('category/<str:category>/', ProductCategoryView.as_view(), name='product_category'),
]