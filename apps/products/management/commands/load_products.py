"""
Django management command to import products from CSV file.

Usage:
    python manage.py load_products sample_data/products_data.csv
"""

import csv
import logging
from typing import Any, Dict, List
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.core.exceptions import ValidationError

from apps.products.models import Product
from apps.products.services import ProductService

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    """
    Import products from a CSV file.
    """
    help = 'Import products from a CSV file'
    
    def add_arguments(self, parser) -> None:
        """Add command arguments."""
        parser.add_argument(
            'csv_file',
            type=str,
            help='Path to the CSV file containing product data'
        )
        parser.add_argument(
            '--batch-size',
            type=int,
            default=100,
            help='Number of products to import in each batch (default: 100)'
        )
        parser.add_argument(
            '--skip-errors',
            action='store_true',
            help='Skip rows with errors instead of stopping'
        )
    
    def handle(self, *args: Any, **options: Any) -> None:
        """
        Execute the command.
        
        Args:
            csv_file: Path to CSV file
            batch_size: Number of records per batch
            skip_errors: Whether to skip rows with errors
        """
        csv_file_path = options['csv_file']
        batch_size = options['batch_size']
        skip_errors = options['skip_errors']
        
        self.stdout.write(f'Starting product import from: {csv_file_path}')
        
        try:
            products_data = self._read_csv_file(csv_file_path)
        except FileNotFoundError:
            raise CommandError(f'File not found: {csv_file_path}')
        except Exception as e:
            raise CommandError(f'Error reading CSV file: {str(e)}')
        
        if not products_data:
            self.stdout.write(self.style.WARNING('No data found in CSV file.'))
            return
        
        self.stdout.write(f'Found {len(products_data)} products to import.')
        
        # Import products in batches
        imported_count = 0
        error_count = 0
        batch = []
        
        for i, product_data in enumerate(products_data, 1):
            try:
                # Validate and prepare product data
                validated_data = self._prepare_product_data(product_data)
                batch.append(validated_data)
                
                # Process batch when it reaches the batch size
                if len(batch) >= batch_size:
                    imported_count += self._import_batch(batch)
                    batch = []
                    self.stdout.write(f'Progress: {i}/{len(products_data)} products processed')
            
            except Exception as e:
                error_count += 1
                if skip_errors:
                    self.stdout.write(
                        self.style.WARNING(f'Error processing row {i}: {str(e)}')
                    )
                else:
                    self.stdout.write(
                        self.style.ERROR(f'Error processing row {i}: {str(e)}')
                    )
                    raise CommandError(f'Import stopped due to error at row {i}')
        
        # Process remaining batch
        if batch:
            imported_count += self._import_batch(batch)
        
        # Display summary
        self.stdout.write('-' * 50)
        self.stdout.write(
            self.style.SUCCESS(f'✓ Import completed successfully!')
        )
        self.stdout.write(f'Total products imported: {imported_count}')
        if error_count > 0:
            self.stdout.write(
                self.style.WARNING(f'Errors encountered: {error_count}')
            )
        self.stdout.write('-' * 50)
    
    def _read_csv_file(self, file_path: str) -> List[Dict[str, str]]:
        """
        Read and parse CSV file.
        
        Args:
            file_path: Path to CSV file
            
        Returns:
            List of dictionaries containing product data
        """
        products_data = []
        
        with open(file_path, 'r', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            
            # Validate required columns
            required_columns = ['product_name', 'product_description', 'category']
            missing_columns = [col for col in required_columns if col not in reader.fieldnames]
            
            if missing_columns:
                raise CommandError(
                    f'CSV file missing required columns: {", ".join(missing_columns)}'
                )
            
            for row in reader:
                products_data.append(row)
        
        return products_data
    
    def _prepare_product_data(self, data: Dict[str, str]) -> Dict[str, Any]:
        """
        Prepare and validate product data from CSV row.
        
        Args:
            data: Raw data from CSV row
            
        Returns:
            Validated product data dictionary
        """
        # Clean and trim data
        product_name = data.get('product_name', '').strip()
        product_description = data.get('product_description', '').strip()
        category = data.get('category', '').strip()
        
        # Process tags if present
        tags = data.get('tags', '')
        if tags:
            tags = [tag.strip() for tag in tags.split(',') if tag.strip()]
        else:
            tags = []
        
        # Validate required fields
        if not product_name:
            raise ValidationError('Product name is required')
        if not product_description:
            raise ValidationError('Product description is required')
        if not category:
            raise ValidationError('Category is required')
        
        return {
            'product_name': product_name,
            'product_description': product_description,
            'category': category,
            'tags': tags
        }
    
    def _import_batch(self, batch: List[Dict[str, Any]]) -> int:
        """
        Import a batch of products using transaction.
        
        Args:
            batch: List of validated product data
            
        Returns:
            Number of products successfully imported
        """
        try:
            with transaction.atomic():
                count = ProductService.bulk_create_products(batch)
                return count
        except Exception as e:
            logger.error(f'Error importing batch: {str(e)}')
            raise