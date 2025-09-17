import jwt
import logging
from django.conf import settings
from django.http import JsonResponse

logger = logging.getLogger(__name__)

def get_jwt_user(request):
    """
    Decode a JWT taken from either:
      - Authorization header: "Bearer <token>"
      - OR cookie named 'jwt_token' (fallback)
    Returns: (payload, None) on success, or (None, JsonResponse) on error.
    """
    auth_header = request.META.get("HTTP_AUTHORIZATION", "")
    token = None

    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()
    else:
        token = request.COOKIES.get("jwt_token")

    if not token:
        logger.debug("JWT missing. Authorization header: %s, jwt_token cookie: %s", auth_header, request.COOKIES.get("jwt_token"))
        return None, JsonResponse({"error": "Missing token"}, status=401)

    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        if "user_id" not in payload or "role" not in payload:
            logger.warning("JWT missing expected claims: %s", payload)
            return None, JsonResponse({"error": "Invalid token claims"}, status=401)
        return payload, None
    except jwt.ExpiredSignatureError:
        logger.info("JWT expired for token: %s", token[:30] + "..." if token else None)
        return None, JsonResponse({"error": "Token expired"}, status=401)
    except jwt.InvalidTokenError as exc:
        logger.warning("Invalid JWT: %s (%s)", token[:30] + "...", exc)
        return None, JsonResponse({"error": "Invalid token"}, status=401)
    except Exception as exc:
        logger.exception("Unexpected error decoding JWT")
        return None, JsonResponse({"error": "Token decode error", "detail": str(exc)}, status=400)
