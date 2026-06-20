from contextlib import contextmanager
from threading import local


_audit_state = local()


def set_audit_context(*, user=None, ip_address=None, user_agent=""):
    _audit_state.user = user
    _audit_state.ip_address = ip_address
    _audit_state.user_agent = user_agent or ""


def clear_audit_context():
    _audit_state.user = None
    _audit_state.ip_address = None
    _audit_state.user_agent = ""


def get_audit_context():
    return {
        "user": getattr(_audit_state, "user", None),
        "ip_address": getattr(_audit_state, "ip_address", None),
        "user_agent": getattr(_audit_state, "user_agent", ""),
    }


@contextmanager
def audit_context(user=None, ip_address=None, user_agent=""):
    set_audit_context(user=user, ip_address=ip_address, user_agent=user_agent)
    try:
        yield
    finally:
        clear_audit_context()
