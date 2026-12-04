from .base import *  # noqa: F403

DEBUG = True
SECRET_KEY = "dev-only-no-usar-en-produccion"  # noqa: S105
ALLOWED_HOSTS = ["*"]
CSRF_TRUSTED_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
REST_FRAMEWORK = {**REST_FRAMEWORK, "DEFAULT_THROTTLE_RATES": {"login": "1000/hour"}}  # noqa: F405
