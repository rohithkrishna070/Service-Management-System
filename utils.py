from functools import wraps
from flask import redirect, session

ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png'}


def allowed_file(filename):
    """Check whether an uploaded filename has an allowed extension."""
    return (
        '.' in filename
        and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def admin_required(view_func):
    """Redirect unauthenticated or non-admin users to the admin login page."""
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if session.get('role') != 'admin':
            return redirect('/weighcare-admin')
        return view_func(*args, **kwargs)
    return wrapped


def customer_required(view_func):
    """Redirect unauthenticated or non-customer users to the customer login page."""
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if session.get('role') != 'customer':
            return redirect('/login')
        return view_func(*args, **kwargs)
    return wrapped


def worker_required(view_func):
    """Redirect unauthenticated or non-worker users to the worker login page."""
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if session.get('role') != 'worker':
            return redirect('/worker/login')
        return view_func(*args, **kwargs)
    return wrapped
