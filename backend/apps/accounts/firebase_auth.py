"""Firebase Authentication helper for NIRAMOY."""
import os
from django.conf import settings

_firebase_app = None


def is_firebase_configured():
    creds_path = getattr(settings, 'FIREBASE_CREDENTIALS_PATH', '')
    return bool(creds_path and os.path.exists(creds_path))


def verify_firebase_token(id_token):
    """Verify a Firebase ID token and return decoded claims or None."""
    global _firebase_app
    if not is_firebase_configured():
        return None
    try:
        import firebase_admin
        from firebase_admin import auth, credentials

        if _firebase_app is None:
            if not firebase_admin._apps:
                cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
                _firebase_app = firebase_admin.initialize_app(cred)
            else:
                _firebase_app = firebase_admin.get_app()

        decoded = auth.verify_id_token(id_token)
        return decoded
    except Exception:
        return None
