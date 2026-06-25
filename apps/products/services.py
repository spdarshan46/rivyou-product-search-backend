"""
Business logic services for product operations.

Contains all product-related business logic including search, CRUD operations,
and ranking functionality.
"""

from typing import List, Optional, Dict, Any, Tuple
from django.db.models import Q
from django.core.exceptions import ValidationError

from .models import Product
from .ranking import SearchRanker
from .serializers import ProductSerializer, ProductCreateSerializer


class ProductService:
    """
    Service class for product-related operations.
    """
    
    @staticmethod
    def get_all_products() -> List[Product]:
        """
        Get all products.
        
        Returns:
            List of all products
        """
        return list(Product.objects.all())
    
    @staticmethod
    def get_product_by_id(product_id: int) -> Optional[Product]:
        """
        Get a product by ID.
        
        Args:
            product_id: Product ID
            
        Returns:
            Product instance or None
        """
        try:
            return Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return None
    
    @staticmethod
    def get_products_by_category(category: str) -> List[Product]:
        """
        Get products by category (case-insensitive).
        
        Args:
            category: Category name
            
        Returns:
            List of products in the category
        """
        return list(Product.objects.filter(category__iexact=category))
    
    @staticmethod
    def search_products(
        query: str,
        limit: Optional[int] = None,
        category_filter: Optional[str] = None
    ) -> Tuple[List[Dict[str, Any]], int]:
        """
        Search products with ranking.
        
        Args:
            query: Search query
            limit: Maximum number of results
            category_filter: Optional category filter
            
        Returns:
            Tuple of (ranked results list, total count)
        """
        if not query or not query.strip():
            return [], 0
        
        query = query.strip()
        
        # Build base queryset
        queryset = Product.objects.all()
        
        # Apply category filter if provided
        if category_filter:
            queryset = queryset.filter(category__iexact=category_filter)
        
        # First, get all products that might match
        # We use broad matching to ensure we don't miss any
        matching_products = list(queryset.filter(
            Q(product_name__icontains=query) |
            Q(product_description__icontains=query) |
            Q(category__icontains=query) |
            Q(tags__icontains=query)
        ))
        
        if not matching_products:
            return [], 0
        
        # Rank the products
        ranker = SearchRanker(query, matching_products)
        ranked_results = ranker.rank()
        
        # Filter out zero-score results
        ranked_results = [r for r in ranked_results if r.relevance_score > 0]
        
        # Apply limit if specified
        total_count = len(ranked_results)
        if limit and limit > 0:
            ranked_results = ranked_results[:limit]
        
        # Convert to dictionaries
        result_dicts = [r.to_dict() for r in ranked_results]
        
        return result_dicts, total_count
    
    @staticmethod
    def create_product(data: Dict[str, Any]) -> Product:
        """
        Create a new product.
        
        Args:
            data: Product data
            
        Returns:
            Created Product instance
            
        Raises:
            ValidationError: If the data is invalid
        """
        serializer = ProductCreateSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        
        # Clean tags
        tags = serializer.validated_data.get('tags', [])
        if tags:
            tags = [tag.strip() for tag in tags if tag and tag.strip()]
        
        product = Product.objects.create(
            product_name=serializer.validated_data['product_name'],
            product_description=serializer.validated_data['product_description'],
            category=serializer.validated_data['category'],
            tags=tags
        )
        
        return product
    
    @staticmethod
    def update_product(product: Product, data: Dict[str, Any]) -> Product:
        """
        Update an existing product.
        
        Args:
            product: Product instance to update
            data: Update data
            
        Returns:
            Updated Product instance
            
        Raises:
            ValidationError: If the data is invalid
        """
        serializer = ProductSerializer(instance=product, data=data, partial=True)
        serializer.is_valid(raise_exception=True)
        
        # Update fields
        for field, value in serializer.validated_data.items():
            setattr(product, field, value)
        
        product.save()
        return product
    
    @staticmethod
    def delete_product(product: Product) -> None:
        """
        Delete a product.
        
        Args:
            product: Product instance to delete
        """
        product.delete()
    
    @staticmethod
    def get_category_count() -> Dict[str, int]:
        """
        Get count of products by category.
        
        Returns:
            Dictionary of category names and counts
        """
        from django.db.models import Count
        categories = Product.objects.values('category').annotate(
            count=Count('id')
        ).order_by('-count')
        
        return {item['category']: item['count'] for item in categories}
    
    @staticmethod
    def bulk_create_products(products_data: List[Dict[str, Any]]) -> int:
        """
        Bulk create products from a list of data dictionaries.
        
        Args:
            products_data: List of product data dictionaries
            
        Returns:
            Number of products created
        """
        created_count = 0
        errors = []
        
        for data in products_data:
            try:
                # Create product using service
                ProductService.create_product(data)
                created_count += 1
            except ValidationError as e:
                errors.append({
                    'data': data,
                    'error': str(e)
                })
        
        if errors:
            # Log errors but continue processing
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"Failed to create {len(errors)} products: {errors}")
        
        return created_count