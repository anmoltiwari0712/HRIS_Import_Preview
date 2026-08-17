""" 

Minimal Django settings for the HRIS Import Preview exercise. 

 

No database is required for this app's actual functionality: the CSV is 

parsed and analyzed entirely in memory, per request, and nothing about an 

employee or a reporting relationship is ever written to a table. Django's 

default sqlite DB is kept only because Django's own app-loading machinery 

expects DATABASES to be configured; the app itself never touches it. 

""" 

 

from pathlib import Path 

 

BASE_DIR = Path(__file__).resolve().parent.parent 

 

SECRET_KEY = "dev-secret-key-not-for-production-use" 

 

DEBUG = True 

 

ALLOWED_HOSTS = ["*"] 

 

INSTALLED_APPS = [ 

    "django.contrib.contenttypes", 

    "django.contrib.staticfiles", 

    "importpreview", 

] 

 

MIDDLEWARE = [ 

    "django.middleware.security.SecurityMiddleware", 

    "django.middleware.common.CommonMiddleware", 

] 

 

ROOT_URLCONF = "config.urls" 

 

TEMPLATES = [ 

    { 

        "BACKEND": "django.template.backends.django.DjangoTemplates", 

        "DIRS": [], 

        "APP_DIRS": True, 

        "OPTIONS": { 

            "context_processors": [ 

                "django.template.context_processors.request", 

            ], 

        }, 

    }, 

] 

 

WSGI_APPLICATION = "config.wsgi.application" 

 

DATABASES = { 

    "default": { 

        "ENGINE": "django.db.backends.sqlite3", 

        "NAME": BASE_DIR / "db.sqlite3", 

    } 

} 

 

STATIC_URL = "static/" 

 

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField" 

 

# 100k-row HRIS exports are comfortably a few MB of CSV text; keep uploads 

# in memory rather than spilling to disk so parsing stays simple and fast. 

DATA_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024  # 50 MB 

FILE_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024 

 

 