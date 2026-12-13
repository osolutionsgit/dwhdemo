class WarehouseRouter:
    """
    Route all warehouse app models to the 'warehouse' (MS SQL) database.
    Stay neutral on all other requests.
    """

    def db_for_read(self, model, **hints):
        if model._meta.app_label == 'warehouse':
            return 'warehouse_db'
        return None

    def db_for_write(self, model, **hints):
        if model._meta.app_label == 'warehouse':
            return 'warehouse_db'
        return None

    def allow_relation(self, obj1, obj2, **hints):
        if obj1._meta.app_label == 'warehouse' and obj2._meta.app_label != 'warehouse':
            return False
        if obj2._meta.app_label == 'warehouse' and obj1._meta.app_label != 'warehouse':
            return False
        return None

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        if app_label == 'warehouse':
            return False 
        return None
