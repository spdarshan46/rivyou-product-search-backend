"""
Django management command to wait for the database to be ready.

This is useful for Docker environments where the database might not be
fully initialized before the application starts.
"""

import time
from typing import Any
from django.db import connections
from django.db.utils import OperationalError
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    """Django command to wait for database to be available."""

    help = 'Waits for the database to be available before proceeding.'

    def add_arguments(self, parser: Any) -> None:
        """Add command arguments."""
        parser.add_argument(
            '--retries',
            type=int,
            default=30,
            help='Number of retry attempts.'
        )
        parser.add_argument(
            '--delay',
            type=int,
            default=2,
            help='Delay in seconds between retries.'
        )

    def handle(self, *args: Any, **options: Any) -> None:
        """Execute the command."""
        self.stdout.write('Waiting for database...')
        db_conn = None
        retries = options['retries']
        delay = options['delay']

        while not db_conn and retries > 0:
            try:
                db_conn = connections['default']
                db_conn.cursor()
                self.stdout.write(self.style.SUCCESS('Database available!'))
                return
            except OperationalError:
                self.stdout.write(
                    f'Database unavailable, waiting {delay} seconds... '
                    f'({retries} retries left)'
                )
                time.sleep(delay)
                retries -= 1

        if not db_conn:
            self.stdout.write(
                self.style.ERROR('Database connection failed after all retries.')
            )
            raise OperationalError('Database connection failed')