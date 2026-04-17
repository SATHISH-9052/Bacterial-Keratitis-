from auth.rbac import has_access
from auth.permissions import PERMISSIONS
from analytics.dashboard import get_analytics_summary


def view_analytics(staff_role):
    if not has_access(staff_role, PERMISSIONS["view_analytics"]):
        raise PermissionError("Analytics access denied")

    return get_analytics_summary()
