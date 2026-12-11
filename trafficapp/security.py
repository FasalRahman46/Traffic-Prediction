"""Role-specific session authentication for the existing legacy account tables."""
from functools import wraps
from django.contrib.auth.hashers import check_password, make_password
from django.shortcuts import redirect
from django.utils.crypto import constant_time_compare, salted_hmac
from .models import regmodel, adminreg

ROLES = {"user": regmodel, "admin": adminreg}

def authenticate_account(role, username, password):
    if role not in ROLES or not username or not password or len(password) > 128:
        return None
    matches = list(ROLES[role].objects.filter(uname=username)[:2])
    if len(matches) != 1:
        # Perform comparable password hashing work for invalid usernames.
        make_password(password)
        return None
    account = matches[0]
    return account if check_password(password, account.password) else None

def _signature(role, account):
    return salted_hmac("trafficapp.session.v1", f"{role}:{account.pk}:{account.password}", algorithm="sha256").hexdigest()

def start_session(request, role, account):
    request.session.flush()
    request.session["traffic_role"] = role
    request.session["traffic_account_id"] = account.pk
    request.session["traffic_signature"] = _signature(role, account)

def current_account(request, role):
    if request.session.get("traffic_role") != role:
        return None
    account = ROLES[role].objects.filter(pk=request.session.get("traffic_account_id")).first()
    if account is None or not constant_time_compare(request.session.get("traffic_signature", ""), _signature(role, account)):
        request.session.flush()
        return None
    return account

def require_role(role):
    def decorate(view):
        @wraps(view)
        def guarded(request, *args, **kwargs):
            account = current_account(request, role)
            if account is None:
                return redirect("/adlogin/" if role == "admin" else "/login/")
            request.traffic_account = account
            return view(request, *args, **kwargs)
        return guarded
    return decorate
