from django.contrib.auth.models import Group
from django.db.models import Q


ADMIN = "ADMIN"
MANAGER = "MANAGER"
SALES_EMPLOYEE = "SALES_EMPLOYEE"
ROLE_NAMES = (ADMIN, MANAGER, SALES_EMPLOYEE)


def get_user_role(user):
    if not user.is_authenticated:
        return None
    if user.is_superuser or user.groups.filter(name=ADMIN).exists():
        return ADMIN
    if user.groups.filter(name=MANAGER).exists():
        return MANAGER
    return SALES_EMPLOYEE


def assign_user_role(user, role):
    if role not in ROLE_NAMES:
        raise ValueError(f"Unsupported role: {role}")
    group, _ = Group.objects.get_or_create(name=role)
    user.groups.remove(
        *Group.objects.filter(name__in=ROLE_NAMES).exclude(name=role)
    )
    user.groups.add(group)


def visible_user_ids(user):
    role = get_user_role(user)
    if role == ADMIN:
        return None
    user_ids = [user.pk]
    if role == MANAGER:
        from .models import Team

        member_ids = Team.objects.filter(manager=user).values_list(
            "members__pk", flat=True
        )
        user_ids.extend(member_id for member_id in member_ids if member_id)
    return set(user_ids)


def visible_customers(user):
    from .models import Customer

    user_ids = visible_user_ids(user)
    if user_ids is None:
        return Customer.objects.all()
    return Customer.objects.filter(
        Q(owner_id__in=user_ids) | Q(created_by_id__in=user_ids)
    ).distinct()


def visible_contacts(user):
    from .models import Contact

    user_ids = visible_user_ids(user)
    if user_ids is None:
        return Contact.objects.all()
    return Contact.objects.filter(
        Q(created_by_id__in=user_ids)
        | Q(customer__owner_id__in=user_ids)
        | Q(customer__created_by_id__in=user_ids)
    ).distinct()


def visible_leads(user):
    from .models import Lead

    user_ids = visible_user_ids(user)
    if user_ids is None:
        return Lead.objects.all()
    return Lead.objects.filter(
        Q(assigned_to_id__in=user_ids)
        | Q(created_by_id__in=user_ids)
        | Q(customer__owner_id__in=user_ids)
        | Q(customer__created_by_id__in=user_ids)
    ).distinct()


def visible_activities(user):
    from .models import Activity

    user_ids = visible_user_ids(user)
    if user_ids is None:
        return Activity.objects.all()
    return Activity.objects.filter(
        Q(assigned_to_id__in=user_ids)
        | Q(created_by_id__in=user_ids)
        | Q(lead__in=visible_leads(user))
    ).distinct()
