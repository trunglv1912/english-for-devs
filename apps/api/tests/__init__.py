import os

# WHY: app.main builds the app at import, and Settings has no APP_ENV default.
os.environ.setdefault("APP_ENV", "test")
