"""MySQL backend that accepts XAMPP's MariaDB 10.4.

Django 5.2 officially requires MariaDB 10.5+. The features this project uses
(JSON columns, transactions, ordinary queries) work on 10.4, so only the
version gate is relaxed. Upgrade MariaDB and switch ENGINE back to
django.db.backends.mysql when possible.
"""
from django.db.backends.mysql import base, features


class DatabaseFeatures(features.DatabaseFeatures):
    # INSERT ... RETURNING arrived in MariaDB 10.5; on 10.4 use LAST_INSERT_ID().
    can_return_columns_from_insert = False
    can_return_rows_from_bulk_insert = False

    @property
    def minimum_database_version(self):
        return (10, 4) if self.connection.mysql_is_mariadb else (8, 0, 11)


class DatabaseWrapper(base.DatabaseWrapper):
    features_class = DatabaseFeatures
