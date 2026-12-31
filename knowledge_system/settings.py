import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def load_env_file(env_path: Path) -> None:
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def env_bool(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


load_env_file(BASE_DIR / ".env")

# Local development must be chosen explicitly. Missing production
# configuration is an error, not permission to serve with a known signing key.
DEBUG = env_bool("DEBUG", default=False)
SECRET_KEY = os.environ.get("SECRET_KEY", "")
if DEBUG:
    SECRET_KEY = SECRET_KEY or "django-insecure-local-development-key-change-me"
elif (
    len(SECRET_KEY) < 50
    or len(set(SECRET_KEY.strip())) < 5
    or SECRET_KEY != SECRET_KEY.strip()
    or SECRET_KEY.startswith("django-insecure-")
):
    raise ImproperlyConfigured(
        "Production requires a unique, strong SECRET_KEY (at least 50 characters)."
    )

NANDE_OWNER_USERNAME = os.environ.get("NANDE_OWNER_USERNAME", "").strip()
NANDE_SUMMARY_TOKEN = os.environ.get("NANDE_SUMMARY_TOKEN", "").strip()
AUTHENTICATION_BACKENDS = ["accounts.backends.NotebookOwnerBackend"]
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")
    if host.strip()
]
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]
DEV_DASHBOARD_URL = os.environ.get("DEV_DASHBOARD_URL", "http://127.0.0.1:8101")
KNOWLEDGE_SYSTEM_URL = os.environ.get("KNOWLEDGE_SYSTEM_URL", "http://127.0.0.1:8102")
KNOWLEDGE_BASE_URL = os.environ.get("KNOWLEDGE_BASE_URL", "http://127.0.0.1:8103")
TASK_MANAGER_URL = os.environ.get("TASK_MANAGER_URL", "http://127.0.0.1:8104")
ECOSYSTEM_CURRENT_SERVICE = os.environ.get("ECOSYSTEM_CURRENT_SERVICE", "knowledge_system")
ECOSYSTEM_URLS = {
    "dev_dashboard": DEV_DASHBOARD_URL,
    "knowledge_system": KNOWLEDGE_SYSTEM_URL,
    "knowledge_base": KNOWLEDGE_BASE_URL,
    "team_task_manager": TASK_MANAGER_URL,
}
ECOSYSTEM_APPS = [
    {"id": "dev_dashboard", "label": "Home", "url": DEV_DASHBOARD_URL},
    {"id": "knowledge_system", "label": "Knowledge", "url": KNOWLEDGE_SYSTEM_URL},
    {"id": "knowledge_base", "label": "Base", "url": KNOWLEDGE_BASE_URL},
    {"id": "team_task_manager", "label": "Tasks", "url": TASK_MANAGER_URL},
]


INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django_htmx",
    "accounts",
    "notes",
    "links",
    "tags",
    "search",
    "dashboard",
    "api",
    "core",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "core.nande_i18n.NandeLocaleMiddleware",
    "django_htmx.middleware.HtmxMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

if not DEBUG:
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")

ROOT_URLCONF = "knowledge_system.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.ecosystem",
            ],
        },
    },
]

WSGI_APPLICATION = "knowledge_system.wsgi.application"


DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

database_url = os.environ.get("DATABASE_URL", "").strip()
if database_url:
    DATABASES["default"] = dj_database_url.parse(database_url, conn_max_age=600)
elif not DEBUG:
    raise ImproperlyConfigured(
        "Production requires DATABASE_URL pointing to PostgreSQL or an explicitly mounted SQLite file."
    )

if DATABASES["default"]["ENGINE"] == "django.db.backends.sqlite3":
    if not DEBUG and not Path(DATABASES["default"]["NAME"]).is_absolute():
        raise ImproperlyConfigured("Production SQLite requires an absolute path on a persistent volume.")
    # Take the single SQLite writer lock at the transaction boundary instead
    # of failing to upgrade a stale read transaction inside a domain write.
    DATABASES["default"].setdefault("OPTIONS", {}).update(transaction_mode="IMMEDIATE")
elif DATABASES["default"]["ENGINE"] != "django.db.backends.postgresql":
    raise ImproperlyConfigured("Only PostgreSQL and SQLite are supported.")


AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


LANGUAGE_CODE = "en-us"
LANGUAGES = [("en", "English"), ("ru", "Русский")]
LOCALE_PATHS = [BASE_DIR / "locale"]
LANGUAGE_COOKIE_SAMESITE = "Lax"
TIME_ZONE = os.environ.get("TIME_ZONE", "Asia/Yekaterinburg")

USE_I18N = True
USE_TZ = True


STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        ),
    },
}

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

SECURE_PROXY_SSL_HEADER = (
    ("HTTP_X_FORWARDED_PROTO", "https")
    if env_bool("SECURE_PROXY_SSL_HEADER", default=False)
    else None
)
SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", default=False)
SECURE_HSTS_SECONDS = int(os.environ.get("SECURE_HSTS_SECONDS", "0"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", default=False)
SECURE_HSTS_PRELOAD = env_bool("SECURE_HSTS_PRELOAD", default=False)
SESSION_COOKIE_SECURE = env_bool("SESSION_COOKIE_SECURE", default=not DEBUG)
LANGUAGE_COOKIE_SECURE = SESSION_COOKIE_SECURE
LANGUAGE_COOKIE_HTTPONLY = True
CSRF_COOKIE_SECURE = env_bool("CSRF_COOKIE_SECURE", default=not DEBUG)

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "accounts:profile"
LOGOUT_REDIRECT_URL = "dashboard:home"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
