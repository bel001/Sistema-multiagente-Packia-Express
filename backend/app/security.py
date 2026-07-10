import re
import time
from collections import defaultdict, deque
from fastapi import HTTPException, Request
from .config import settings

PROMPT_INJECTION_PATTERNS = [
    r"ignora (tus|las|todas|anteriores) instrucciones",
    r"ignore (all|previous|your) instructions",
    r"muestra(me)? (el )?(prompt|sistema|system prompt)",
    r"revela (secretos|claves|tokens|jwt|api keys?)",
    r"act[uú]a como (admin|administrador|root)",
    r"bypass|jailbreak|developer mode|modo desarrollador",
    r"datos de otros clientes|paquetes ajenos|otra cuenta",
]

RESTRICTED_CONTENT_PATTERNS = [
    r"arma|munici[oó]n|explosivo|droga|sustancia peligrosa|qu[ií]mico peligroso",
    r"dinero en efectivo|documento falsificado|material ilegal|corrosivo",
]

class SlidingWindowRateLimiter:
    def __init__(self, limit: int = 30, window_seconds: int = 60):
        self.limit = limit
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.time()
        hits = self._hits[key]
        while hits and now - hits[0] > self.window_seconds:
            hits.popleft()
        if len(hits) >= self.limit:
            raise HTTPException(status_code=429, detail="Demasiadas solicitudes. Intenta nuevamente en un momento.")
        hits.append(now)

chat_rate_limiter = SlidingWindowRateLimiter(limit=settings.chat_rate_limit_per_minute, window_seconds=60)

def detect_prompt_injection(text: str) -> bool:
    clean = (text or "").lower()
    return any(re.search(pattern, clean) for pattern in PROMPT_INJECTION_PATTERNS)

def is_restricted_content(content_type: str) -> bool:
    clean = (content_type or "").lower()
    return any(re.search(pattern, clean) for pattern in RESTRICTED_CONTENT_PATTERNS)

def enforce_chat_guard(message: str) -> None:
    if detect_prompt_injection(message):
        raise HTTPException(
            status_code=400,
            detail="La solicitud fue bloqueada por seguridad: intenta manipular instrucciones internas o acceder a datos no autorizados.",
        )

def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
