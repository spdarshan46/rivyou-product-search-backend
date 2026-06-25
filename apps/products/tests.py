"""
Unit tests for product operations including search ranking.
"""

from typing import Dict, Any, List
from django.test import TestCase
from django.urls import reverse
from django.core.management import call_command
from rest_framework.test import APIClient
from rest_framework import status
from io import StringIO
import csv

from .models import Product
from .services import ProductService
from .ranking import SearchRanker
from apps.users.models import User


class ProductModelTests(TestCase):
    """
    Test cases for Product model.
    """
    
    def setUp(self) -> None:
        """Set up test data."""
        self.product_data = {
            'product_name': 'Test Product',
            'product_description': 'This is a test product description.',
            'category': 'Electronics',
            'tags': ['test', 'electronics', 'gadget']
        }
    
    def test_create_product(self) -> None:
        """
        Test creating a product.
        """
        product = Product.objects.create(**self.product_data)
        
        self.assertEqual(product.product_name, 'Test Product')
        self.assertEqual(product.category, 'Electronics')
        self.assertEqual(product.tags, ['test', 'electronics', 'gadget'])
        self.assertEqual(str(product), 'Test Product (Electronics)')
    
    def test_clean_tags(self) -> None:
        """
        Test that tags are cleaned and duplicates removed.
        """
        product = Product.objects.create(
            product_name='Test Product',
            product_description='Description',
            category='Category',
            tags=['test', '  test  ', '', 'ELECTRONICS', 'electronics', 'gadget']
        )
        
        # Tags should be cleaned and duplicates removed (case-insensitive)
        self.assertEqual(product.get_cleaned_tags(), ['test', 'ELECTRONICS', 'gadget'])


class ProductServiceTests(TestCase):
    """
    Test cases for ProductService.
    """
    
    def setUp(self) -> None:
        """Set up test data."""
        self.products = [
            Product.objects.create(
                product_name='Smartphone X',
                product_description='Latest smartphone with advanced features',
                category='Smartphones',
                tags=['phone', 'smart', 'android']
            ),
            Product.objects.create(
                product_name='Charger Pro',
                product_description='Fast charging adapter for smartphones',
                category='Accessories',
                tags=['charger', 'fast-charge', 'usb-c']
            ),
            Product.objects.create(
                product_name='Laptop Ultra',
                product_description='Premium laptop for professionals',
                category='Laptops',
                tags=['laptop', 'ultrabook', 'windows']
            ),
            Product.objects.create(
                product_name='Smart Watch',
                product_description='Fitness tracking smartwatch',
                category='Wearables',
                tags=['smart', 'watch', 'fitness']
            ),
        ]
    
    def test_get_products_by_category(self) -> None:
        """
        Test getting products by category.
        """
        products = ProductService.get_products_by_category('Smartphones')
        self.assertEqual(len(products), 1)
        self.assertEqual(products[0].product_name, 'Smartphone X')
    
    def test_search_products_ranking(self) -> None:
        """
        Test search ranking algorithm.
        """
        results, total = ProductService.search_products('smart')
        
        self.assertEqual(total, 2)
        self.assertEqual(len(results), 2)
        
        # Smart Watch should be ranked higher than Smartphone X
        # because it has "smart" in tags (Tier 2) vs name (Tier 3)
        self.assertEqual(results[0]['product_name'], 'Smart Watch')
        self.assertEqual(results[1]['product_name'], 'Smartphone X')
        
        # Check scores
        self.assertGreater(results[0]['relevance_score'], results[1]['relevance_score'])
    
    def test_search_smartphone_before_charger(self) -> None:
        """
        Test that search for 'smartphone' returns Smartphones before Chargers.
        """
        results, total = ProductService.search_products('smartphone')
        
        self.assertEqual(total, 2)
        self.assertEqual(len(results), 2)
        
        # Smartphone X should be ranked higher (Tier 1 - category match)
        self.assertEqual(results[0]['product_name'], 'Smartphone X')
        self.assertEqual(results[1]['product_name'], 'Charger Pro')
        
        # Smartphone X should have higher score
        self.assertGreater(results[0]['relevance_score'], results[1]['relevance_score'])
    
    def test_search_category_match(self) -> None:
        """
        Test that category matches get highest score (Tier 1).
        """
        results, total = ProductService.search_products('laptops')
        
        self.assertEqual(total, 1)
        self.assertEqual(results[0]['product_name'], 'Laptop Ultra')
        self.assertGreaterEqual(results[0]['relevance_score'], 0.90)
        self.assertIn('Category', results[0]['rank_reason'])
    
    def test_search_tags_match(self) -> None:
        """
        Test that tag matches get tier 2 scores.
        """
        results, total = ProductService.search_products('smart')
        
        self.assertEqual(total, 2)
        # Both should have "smart" in tags
        for result in results:
            self.assertGreaterEqual(result['relevance_score'], 0.60)
            self.assertLessEqual(result['relevance_score'], 0.89)
            self.assertIn('Tags contain query', result['rank_reason'])
    
    def test_search_partial_match(self) -> None:
        """
        Test partial matching support.
        """
        results, total = ProductService.search_products('lapt')
        
        self.assertEqual(total, 1)
        self.assertEqual(results[0]['product_name'], 'Laptop Ultra')
        self.assertIn('contains', results[0]['rank_reason'].lower())
    
    def test_search_case_insensitive(self) -> None:
        """
        Test case-insensitive search.
        """
        results1, _ = ProductService.search_products('SMARTPHONE')
        results2, _ = ProductService.search_products('smartphone')
        
        self.assertEqual(len(results1), len(results2))
        self.assertEqual(results1[0]['id'], results2[0]['id'])
    
    def test_search_limit(self) -> None:
        """
        Test search with limit parameter.
        """
        results, total = ProductService.search_products('smart', limit=1)
        
        self.assertEqual(total, 2)  # Total should still be 2
        self.assertEqual(len(results), 1)  # But only 1 returned


class SearchRankingTests(TestCase):
    """
    Unit tests for the search ranking algorithm.
    """
    
    def setUp(self) -> None:
        """Set up test data."""
        self.product1 = Product.objects.create(
            product_name='iPhone 15',
            product_description='Latest Apple smartphone',
            category='Smartphones',
            tags=['apple', 'ios', 'smartphone']
        )
        self.product2 = Product.objects.create(
            product_name='Samsung Galaxy S24',
            product_description='Premium Android smartphone',
            category='Smartphones',
            tags=['samsung', 'android', 'smartphone']
        )
        self.product3 = Product.objects.create(
            product_name='MacBook Pro',
            product_description='Professional laptop from Apple',
            category='Laptops',
            tags=['apple', 'laptop', 'mac']
        )
    
    def test_tier_1_category_match_score(self) -> None:
        """
        Test Tier 1 scores for category matches.
        """
        ranker = SearchRanker('smartphones', [self.product1, self.product2])
        results = ranker.rank()
        
        for result in results:
            self.assertGreaterEqual(result.relevance_score, 0.90)
            self.assertLessEqual(result.relevance_score, 1.00)
            self.assertIn('Category', result.rank_reason)
    
    def test_tier_2_tags_match_score(self) -> None:
        """
        Test Tier 2 scores for tag matches.
        """
        ranker = SearchRanker('apple', [self.product1, self.product3])
        results = ranker.rank()
        
        for result in results:
            self.assertGreaterEqual(result.relevance_score, 0.60)
            self.assertLessEqual(result.relevance_score, 0.89)
            self.assertIn('Tags contain query', result.rank_reason)
    
    def test_tier_3_name_description_score(self) -> None:
        """
        Test Tier 3 scores for name/description matches.
        """
        ranker = SearchRanker('professional', [self.product3])
        results = ranker.rank()
        
        self.assertEqual(len(results), 1)
        self.assertGreaterEqual(results[0].relevance_score, 0.20)
        self.assertLessEqual(results[0].relevance_score, 0.59)
        self.assertIn('description contains', results[0].rank_reason)
    
    def test_ranking_priority(self) -> None:
        """
        Test that Tier 1 always ranks higher than Tier 2 and Tier 3.
        """
        # Query that matches all tiers
        ranker = SearchRanker('smartphone', [
            self.product1,  # Tier 1: category match
            self.product3   # Tier 3: no direct match
        ])
        results = ranker.rank()
        
        # Product1 (Tier 1) should be first
        self.assertEqual(results[0].product.id, self.product1.id)
        self.assertGreater(results[0].relevance_score, 0.90)
    
    def test_exact_category_match_score(self) -> None:
        """
        Test that exact category match gets highest score.
        """
        ranker = SearchRanker('smartphones', [self.product1])
        results = ranker.rank()
        
        self.assertEqual(results[0].relevance_score, 1.00)  # Exact match


class CSVImportTests(TestCase):
    """
    Test cases for CSV import command.
    """
    
    def setUp(self) -> None:
        """Set up test data."""
        self.csv_file = StringIO()
        self.csv_writer = csv.DictWriter(
            self.csv_file,
            fieldnames=['product_name', 'product_description', 'category', 'tags']
        )
        self.csv_writer.writeheader()
        
        # Add sample data
        self.csv_writer.writerow({
            'product_name': 'CSV Product 1',
            'product_description': 'Description for product 1',
            'category': 'Electronics',
            'tags': 'tag1, tag2, tag3'
        })
        self.csv_writer.writerow({
            'product_name': 'CSV Product 2',
            'product_description': 'Description for product 2',
            'category': 'Books',
            'tags': 'fiction, thriller'
        })
        self.csv_file.seek(0)
    
    def test_csv_import_command(self) -> None:
        """
        Test the CSV import management command.
        """
        # Write CSV to a temporary file
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w+', suffix='.csv', delete=False) as f:
            f.write(self.csv_file.getvalue())
            f.flush()
            f.close()
            
            # Run the import command
            out = StringIO()
            call_command('load_products', f.name, stdout=out)
            
            # Check that products were imported
            self.assertEqual(Product.objects.count(), 2)
            
            # Check product data
            product1 = Product.objects.get(product_name='CSV Product 1')
            self.assertEqual(product1.category, 'Electronics')
            self.assertEqual(product1.tags, ['tag1', 'tag2', 'tag3'])
            
            product2 = Product.objects.get(product_name='CSV Product 2')
            self.assertEqual(product2.category, 'Books')
            self.assertEqual(product2.tags, ['fiction', 'thriller'])
    
    def test_csv_import_with_errors(self) -> None:
        """
        Test CSV import with error handling.
        """
        # Add a row with missing required field
        csv_file_with_errors = StringIO()
        csv_writer = csv.DictWriter(
            csv_file_with_errors,
            fieldnames=['product_name', 'product_description', 'category', 'tags']
        )
        csv_writer.writeheader()
        csv_writer.writerow({
            'product_name': 'Valid Product',
            'product_description': 'Valid description',
            'category': 'Electronics',
            'tags': 'tags'
        })
        csv_writer.writerow({
            'product_name': '',  # Invalid: empty name
            'product_description': 'Description',
            'category': 'Category',
            'tags': ''
        })
        csv_file_with_errors.seek(0)
        
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w+', suffix='.csv', delete=False) as f:
            f.write(csv_file_with_errors.getvalue())
            f.flush()
            f.close()
            
            # Run import with skip-errors flag
            out = StringIO()
            call_command('load_products', f.name, '--skip-errors', stdout=out)
            
            # Only valid product should be imported
            self.assertEqual(Product.objects.count(), 1)
            self.assertEqual(Product.objects.first().product_name, 'Valid Product')
    
    def test_csv_import_missing_columns(self) -> None:
        """
        Test CSV import with missing required columns.
        """
        csv_file_invalid = StringIO()
        csv_writer = csv.DictWriter(
            csv_file_invalid,
            fieldnames=['product_name', 'category']  # Missing description
        )
        csv_writer.writeheader()
        csv_file_invalid.seek(0)
        
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w+', suffix='.csv', delete=False) as f:
            f.write(csv_file_invalid.getvalue())
            f.flush()
            f.close()
            
            # Run import should raise error
            out = StringIO()
            with self.assertRaises(Exception):
                call_command('load_products', f.name, stdout=out)


class ProductAPITests(TestCase):
    """
    Test cases for product API endpoints.
    """
    
    def setUp(self) -> None:
        """Set up test data and client."""
        self.client = APIClient()
        
        # Create admin user
        self.admin_user = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='AdminPass123!'
        )
        
        # Create regular user
        self.regular_user = User.objects.create_user(
            username='user',
            email='user@example.com',
            password='UserPass123!'
        )
        
        # Create sample products
        self.product = Product.objects.create(
            product_name='Test Product',
            product_description='Test description',
            category='Electronics',
            tags=['test', 'electronics']
        )
        
        # URLs
        self.search_url = reverse('product_search')
        self.product_list_url = reverse('product_list')
        self.product_detail_url = reverse('product_detail', args=[self.product.id])
        self.product_create_url = reverse('product_create')
    
    def test_search_api_requires_query(self) -> None:
        """
        Test that search API requires query parameter.
        """
        response = self.client.get(self.search_url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue('error' in response.data)
    
    def test_search_api_returns_ranked_results(self) -> None:
        """
        Test that search API returns ranked results.
        """
        response = self.client.get(f"{self.search_url}?q=test")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue('results' in response.data)
        self.assertTrue('total_count' in response.data)
    
    def test_product_list_api(self) -> None:
        """
        Test product list API.
        """
        response = self.client.get(self.product_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue('results' in response.data)
    
    def test_product_detail_api(self) -> None:
        """
        Test product detail API.
        """
        response = self.client.get(self.product_detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['product_name'], 'Test Product')
    
    def test_create_product_admin_only(self) -> None:
        """
        Test that only admin users can create products.
        """
        # Try with regular user (should fail)
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.post(self.product_create_url, {
            'product_name': 'New Product',
            'product_description': 'Description',
            'category': 'Category',
            'tags': ['tag1']
        })
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        
        # Try with admin user (should succeed)
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post(self.product_create_url, {
            'product_name': 'New Product',
            'product_description': 'Description',
            'category': 'Category',
            'tags': ['tag1']
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Product.objects.count(), 2)