from django.apps import AppConfig


class CmappsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'CMApps'

    def ready(self):
        try:
            from . import scheduler
            scheduler.start()
        except ImportError:
            pass