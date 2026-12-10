from routes import (
    admin_cms,
    admin_customers,
    admin_exports,
    admin_requests,
    admin_stamping,
    auth,
    customer,
    machines,
    public,
    worker,
)


def register_all_routes(app):
    """Register all application routes across modular route files."""
    public.register_routes(app)
    auth.register_routes(app)
    customer.register_routes(app)
    worker.register_routes(app)
    machines.register_routes(app)
    admin_requests.register_routes(app)
    admin_stamping.register_routes(app)
    admin_customers.register_routes(app)
    admin_cms.register_routes(app)
    admin_exports.register_routes(app)
