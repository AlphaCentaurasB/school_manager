from django.apps import AppConfig


class AccountantConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accountant"

    def ready(self):
        # Import signals so they are registered when the app is ready
        import accountant.signals
