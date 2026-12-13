class FakeDataSourcesRouter:
    """
    Route all fake_data_sources app models to the 'fake_data_db' (PostgreSQL) database.
    Stay neutral on all other requests.
    """

    def db_for_read(self, model, **hints):
        if model._meta.app_label == 'fake_data_sources':
            return 'fake_data_db'
        return None

    def db_for_write(self, model, **hints):
        if model._meta.app_label == 'fake_data_sources':
            return 'fake_data_db'
        return None

    def allow_relation(self, obj1, obj2, **hints):
        if obj1._meta.app_label == 'fake_data_sources' and obj2._meta.app_label != 'fake_data_sources':
            return False
        if obj2._meta.app_label == 'fake_data_sources' and obj1._meta.app_label != 'fake_data_sources':
            return False
        return None

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        if app_label == 'fake_data_sources':
            return False 
        return None
