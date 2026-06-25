"""
Views for product operations.

Implements CRUD operations, search with ranking, and category filtering.
"""

from typing import Dict, Any
from rest_framework import status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from django.core.exceptions import ValidationError

from .models import Product
from .serializers import ProductSerializer
from .services import ProductService
from apps.core.permissions import IsAdminUser
from apps.core.pagination import CustomPagination


class ProductSearchView(APIView):
    """
    Product search with intelligent ranking.
    """
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    
    def get(self, request):
        """
        Search products with ranking.
        
        Query Parameters:
            q (required): Search query
            limit (optional): Maximum number of results (default: 20)
            category_filter (optional): Filter by category
            
        Returns:
            Ranked list of products with relevance scores
        """
        query = request.query_params.get('q', '').strip()
        limit = request.query_params.get('limit')
        category_filter = request.query_params.get('category_filter')
        
        if not query:
            return Response({
                'error': 'Search query parameter "q" is required.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Parse limit
        try:
            if limit:
                limit = int(limit)
                if limit < 1:
                    limit = 20
        except ValueError:
            limit = 20
        
        # Perform search
        results, total_count = ProductService.search_products(
            query=query,
            limit=limit,
            category_filter=category_filter
        )
        
        return Response({
            'query': query,
            'total_count': total_count,
            'results': results[:limit] if limit else results,
            'search_info': {
                'ranking_tiers': {
                    'Tier 1': 'Category matches query (0.90-1.00)',
                    'Tier 2': 'Tags contain query (0.60-0.89)',
                    'Tier 3': 'Name or description contains query (0.20-0.59)'
                }
            }
        }, status=status.HTTP_200_OK)


class ProductListView(APIView):
    """
    List all products with pagination.
    """
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    
    def get(self, request):
        """
        Get list of all products.
        """
        products = ProductService.get_all_products()
        
        # Apply pagination
        paginator = CustomPagination()
        paginated_products = paginator.paginate_queryset(products, request)
        serializer = ProductSerializer(paginated_products, many=True)
        
        return paginator.get_paginated_response(serializer.data)


class ProductDetailView(APIView):
    """
    Get product by ID.
    """
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    
    def get(self, request, product_id: int):
        """
        Get a specific product by ID.
        
        Args:
            product_id: Product ID
            
        Returns:
            Product details
        """
        product = ProductService.get_product_by_id(product_id)
        
        if not product:
            return Response({
                'error': 'Product not found.'
            }, status=status.HTTP_404_NOT_FOUND)
        
        serializer = ProductSerializer(product)
        return Response(serializer.data, status=status.HTTP_200_OK)


class ProductCategoryView(APIView):
    """
    Get products by category.
    """
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    
    def get(self, request, category: str):
        """
        Get all products in a category.
        
        Args:
            category: Category name
            
        Returns:
            List of products in the category
        """
        products = ProductService.get_products_by_category(category)
        
        if not products:
            return Response({
                'message': f'No products found in category: {category}',
                'results': []
            }, status=status.HTTP_200_OK)
        
        serializer = ProductSerializer(products, many=True)
        return Response({
            'category': category,
            'count': len(products),
            'results': serializer.data
        }, status=status.HTTP_200_OK)


class ProductCreateView(APIView):
    """
    Create a new product (Admin only).
    """
    permission_classes = [IsAdminUser]
    
    def post(self, request):
        """
        Create a new product.
        
        Args:
            request: HTTP request with product data
            
        Returns:
            Created product data
        """
        try:
            product = ProductService.create_product(request.data)
            serializer = ProductSerializer(product)
            return Response({
                'message': 'Product created successfully.',
                'product': serializer.data
            }, status=status.HTTP_201_CREATED)
        except ValidationError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)


class ProductUpdateView(APIView):
    """
    Update an existing product (Admin only).
    """
    permission_classes = [IsAdminUser]
    
    def put(self, request, product_id: int):
        """
        Update a product by ID.
        
        Args:
            product_id: Product ID
            request: HTTP request with updated data
            
        Returns:
            Updated product data
        """
        product = ProductService.get_product_by_id(product_id)
        
        if not product:
            return Response({
                'error': 'Product not found.'
            }, status=status.HTTP_404_NOT_FOUND)
        
        try:
            updated_product = ProductService.update_product(product, request.data)
            serializer = ProductSerializer(updated_product)
            return Response({
                'message': 'Product updated successfully.',
                'product': serializer.data
            }, status=status.HTTP_200_OK)
        except ValidationError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)


class ProductDeleteView(APIView):
    """
    Delete a product (Admin only).
    """
    permission_classes = [IsAdminUser]
    
    def delete(self, request, product_id: int):
        """
        Delete a product by ID.
        
        Args:
            product_id: Product ID
            
        Returns:
            Confirmation message
        """
        product = ProductService.get_product_by_id(product_id)
        
        if not product:
            return Response({
                'error': 'Product not found.'
            }, status=status.HTTP_404_NOT_FOUND)
        
        ProductService.delete_product(product)
        
        return Response({
            'message': 'Product deleted successfully.'
        }, status=status.HTTP_200_OK)