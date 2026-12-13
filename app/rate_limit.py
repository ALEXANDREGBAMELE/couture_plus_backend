"""Limiteur de tentatives en mémoire (fenêtre glissante).

Suffisant tant que l'API tourne en une seule instance (voir render.yaml) ;
avec plusieurs instances il faudrait un stockage partagé (Redis, PostgreSQL).
"""
import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import HTTPException, Request


class SlidingWindowLimiter:
    def __init__(self, max_events: int, window_seconds: int):
        self.max_events = max_events
        self.window_seconds = window_seconds
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def _prune(self, key: str, now: float) -> deque[float] | None:
        events = self._events.get(key)
        if events is None:
            return None
        while events and now - events[0] >= self.window_seconds:
            events.popleft()
        if not events:
            # Ne pas garder de clés vides : la mémoire ne doit pas grossir sans fin.
            del self._events[key]
            return None
        return events

    def retry_after(self, key: str) -> int:
        """Secondes à attendre si la limite est atteinte, sinon 0."""
        now = time.monotonic()
        with self._lock:
            events = self._prune(key, now)
            if events is None or len(events) < self.max_events:
                return 0
            return max(1, int(self.window_seconds - (now - events[0])) + 1)

    def hit(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            if len(self._events) > 10_000:
                for stale_key in list(self._events):
                    self._prune(stale_key, now)
            self._prune(key, now)
            self._events[key].append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._events.pop(key, None)


def client_ip(request: Request) -> str:
    # Render ajoute l'adresse réelle du client en dernier dans X-Forwarded-For ;
    # les entrées précédentes peuvent être fournies par le client lui-même.
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"


def ensure_allowed(limiter: SlidingWindowLimiter, key: str) -> None:
    wait = limiter.retry_after(key)
    if wait:
        minutes = max(1, (wait + 59) // 60)
        raise HTTPException(
            429,
            f"Trop de tentatives. Réessayez dans {minutes} minute{'s' if minutes > 1 else ''}.",
            headers={"Retry-After": str(wait)},
        )


# Échecs de connexion par adresse e-mail et par IP, inscriptions par IP.
login_failures_by_email = SlidingWindowLimiter(max_events=10, window_seconds=15 * 60)
login_failures_by_ip = SlidingWindowLimiter(max_events=50, window_seconds=15 * 60)
registrations_by_ip = SlidingWindowLimiter(max_events=10, window_seconds=60 * 60)
