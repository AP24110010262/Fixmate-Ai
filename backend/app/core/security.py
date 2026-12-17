from datetime import datetime, timedelta, timezone
import re
import uuid
import bcrypt
from jose import JWTError, jwt
from app.core.config import get_settings


SECRET_PATTERNS = [
    (re.compile(r"(gsk_[A-Za-z0-9]{10,})"), "[REDACTED_GROQ_KEY]"),
    (re.compile(r"(hsk_[A-Za-z0-9_\-]{10,})"), "[REDACTED_HINDSIGHT_KEY]"),
    (re.compile(r"(sk-[A-Za-z0-9_\-]{12,})"), "[REDACTED_API_KEY]"),
    (re.compile(r"(?i)(password|passwd|secret|token|api_key|apikey|authorization)\s*[:=]\s*['\"]?[^\s'\";\n]{4,}['\"]?"), r"\1=[REDACTED]"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"), "[REDACTED_PRIVATE_KEY]"),
    (re.compile(r"(?i)bearer\s+[A-Za-z0-9\-_\.=]{12,}"), "Bearer [REDACTED_TOKEN]"),
]


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except Exception:
        return False


def create_access_token(user_id: int, username: str) -> tuple[str, str, datetime]:
    settings = get_settings()
    jti = str(uuid.uuid4())
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "username": username,
        "jti": jti,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, jti, expire


def decode_access_token(token: str) -> dict | None:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        return None


def redact_secrets(text: str) -> str:
    """Strip passwords, private keys, API keys, and tokens before storing or sending to LLMs/Hindsight."""
    if not text:
        return ""
    sanitized = text
    for pattern, replacement in SECRET_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


def sanitize_output(text: str, max_chars: int = 8000) -> str:
    """Redact secrets, strip control characters, and enforce output-size bounds."""
    if not text:
        return ""
    cleaned = "".join(ch for ch in text if ch == "\n" or ch == "\t" or (ord(ch) >= 32 and ord(ch) != 127))
    cleaned = redact_secrets(cleaned)
    if len(cleaned) > max_chars:
        cleaned = cleaned[:max_chars] + "\n... [output truncated for safety]"
    return cleaned
