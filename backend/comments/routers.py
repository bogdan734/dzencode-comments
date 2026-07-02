"""Primary/replica DB router.

Reads → 'replica' (when configured), writes → 'default'. Enabled when
DATABASE_URL_REPLICA is set. Documented in ARCHITECTURE.md; supports the
1M-messages / 100k-users scaling target by offloading list/read queries.
"""
from __future__ import annotations


class PrimaryReplicaRouter:
    route_app_labels = {"comments"}

    def db_for_read(self, model, **hints):
        if model._meta.app_label in self.route_app_labels:
            return "replica"
        return None

    def db_for_write(self, model, **hints):
        if model._meta.app_label in self.route_app_labels:
            return "default"
        return None

    def allow_relation(self, obj1, obj2, **hints):
        return True

    def allow_migrate(self, db, app_label, **hints):
        if db == "replica":
            return False
        return True
