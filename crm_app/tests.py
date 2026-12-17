from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework.authtoken.models import Token
from django.urls import reverse

from .models import Activity, Contact, Customer, Lead, Team
from .roles import ADMIN, MANAGER, SALES_EMPLOYEE, assign_user_role

User = get_user_model()


class AuthenticationTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_registration_hashes_password_and_assigns_sales_role(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "sales-user",
                "email": "sales@example.com",
                "first_name": "Sales",
                "last_name": "User",
                "password": "Strong-password-9021!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data)
        user = User.objects.get(username="sales-user")
        self.assertTrue(user.check_password("Strong-password-9021!"))
        self.assertEqual(user.groups.get().name, SALES_EMPLOYEE)
        self.assertFalse(Token.objects.filter(user=user).exists())

    def test_registration_rejects_role_escalation_and_duplicate_email(self):
        payload = {
            "username": "new-user",
            "email": "new@example.com",
            "password": "Strong-password-9021!",
            "role": ADMIN,
        }
        response = self.client.post(reverse("register"), payload, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(username="new-user").exists())

        User.objects.create_user(
            username="existing",
            email="duplicate@example.com",
            password="Strong-password-9021!",
        )
        response = self.client.post(
            reverse("register"),
            {
                "username": "another",
                "email": "DUPLICATE@example.com",
                "password": "Strong-password-9021!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_login_returns_database_token_and_rejects_invalid_credentials(self):
        user = User.objects.create_user(
            username="login-user",
            password="Strong-password-9021!",
        )
        assign_user_role(user, SALES_EMPLOYEE)
        response = self.client.post(
            reverse("token-obtain-pair"),
            {"username": "login-user", "password": "Strong-password-9021!"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.data), {"token", "user"})
        self.assertEqual(response.data["user"], {
            "id": user.pk,
            "username": "login-user",
            "role": SALES_EMPLOYEE,
        })
        token = Token.objects.get(user=user)
        self.assertEqual(response.data["token"], token.key)
        self.assertEqual(len(response.data["token"]), 40)

        response = self.client.post(
            reverse("token-obtain-pair"),
            {"username": "login-user", "password": "incorrect"},
            format="json",
        )
        self.assertEqual(response.status_code, 401)

    def test_first_login_creates_token_and_profile_uses_token_authentication(self):
        user = User.objects.create_user(
            username="profile-user",
            email="profile@example.com",
            password="Strong-password-9021!",
        )
        assign_user_role(user, SALES_EMPLOYEE)
        login = self.client.post(
            reverse("token-obtain-pair"),
            {"username": "profile-user", "password": "Strong-password-9021!"},
            format="json",
        )
        self.assertEqual(login.status_code, 200)
        self.assertTrue(Token.objects.filter(user=user).exists())
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {login.data['token']}")
        profile = self.client.get(reverse("profile"))
        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.data["role"], SALES_EMPLOYEE)
        self.assertNotIn("password", profile.data)

        profile = self.client.patch(
            reverse("profile"),
            {"first_name": "Updated", "last_name": "Name"},
            format="json",
        )
        self.assertEqual(profile.status_code, 200)
        user.refresh_from_db()
        self.assertEqual(user.first_name, "Updated")

    def test_logout_deletes_token_and_rejects_it_on_later_requests(self):
        user = User.objects.create_user(
            username="logout-user",
            password="Strong-password-9021!",
        )
        login = self.client.post(
            reverse("token-obtain-pair"),
            {"username": "logout-user", "password": "Strong-password-9021!"},
            format="json",
        )
        token_key = login.data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token_key}")

        response = self.client.post(reverse("logout"))
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Token.objects.filter(user=user).exists())

        response = self.client.get(reverse("profile"))
        self.assertEqual(response.status_code, 401)


class CRMRolePermissionTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.manager = User.objects.create_user(
            username="manager", password="Strong-password-9021!"
        )
        self.employee = User.objects.create_user(
            username="employee", password="Strong-password-9021!"
        )
        self.other_employee = User.objects.create_user(
            username="other", password="Strong-password-9021!"
        )
        assign_user_role(self.manager, MANAGER)
        assign_user_role(self.employee, SALES_EMPLOYEE)
        assign_user_role(self.other_employee, SALES_EMPLOYEE)
        team = Team.objects.create(name="Sales Team", manager=self.manager)
        team.members.add(self.employee)

        self.employee_customer = Customer.objects.create(
            name="Team customer",
            email="team@example.com",
            phone="111",
            owner=self.employee,
            created_by=self.employee,
        )
        self.other_customer = Customer.objects.create(
            name="Private customer",
            email="private@example.com",
            phone="222",
            owner=self.other_employee,
            created_by=self.other_employee,
        )

    def authenticate_user(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def test_anonymous_users_cannot_access_crm(self):
        response = self.client.get(reverse("customer-list"))
        self.assertEqual(response.status_code, 401)

    def test_employee_only_lists_and_retrieves_own_records(self):
        self.authenticate_user(self.employee)
        response = self.client.get(reverse("customer-list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

        response = self.client.get(
            reverse("customer-detail", args=[self.other_customer.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_manager_can_access_team_records_but_not_other_teams(self):
        self.authenticate_user(self.manager)
        response = self.client.get(reverse("customer-list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            {item["id"] for item in response.data},
            {self.employee_customer.pk},
        )

    def test_admin_can_access_all_records_and_manage_user_roles(self):
        admin_user = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="Strong-password-9021!",
        )
        self.authenticate_user(admin_user)
        response = self.client.get(reverse("customer-list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)

        response = self.client.patch(
            reverse("auth-users-detail", args=[self.employee.pk]),
            {"role": MANAGER},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.groups.get().name, MANAGER)

    def test_client_cannot_change_customer_ownership_or_creator(self):
        self.authenticate_user(self.employee)
        response = self.client.patch(
            reverse("customer-detail", args=[self.employee_customer.pk]),
            {
                "owner": self.other_employee.pk,
                "created_by": self.other_employee.pk,
                "name": "Changed name",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.employee_customer.refresh_from_db()
        self.assertEqual(self.employee_customer.owner_id, self.employee.pk)
        self.assertEqual(self.employee_customer.created_by_id, self.employee.pk)

    def test_create_apis_set_creator_and_ownership_from_authenticated_user(self):
        self.authenticate_user(self.employee)
        customer_response = self.client.post(
            reverse("customer-list"),
            {
                "name": "New customer",
                "email": "new-customer@example.com",
                "phone": "333",
                "owner": self.other_employee.pk,
                "created_by": self.other_employee.pk,
            },
            format="json",
        )
        self.assertEqual(customer_response.status_code, 201)
        customer = Customer.objects.get(pk=customer_response.data["id"])
        self.assertEqual(customer.owner_id, self.employee.pk)
        self.assertEqual(customer.created_by_id, self.employee.pk)

        contact_response = self.client.post(
            reverse("contact-list"),
            {
                "customer": customer.pk,
                "first_name": "New",
                "created_by": self.other_employee.pk,
            },
            format="json",
        )
        self.assertEqual(contact_response.status_code, 201)
        contact = Contact.objects.get(pk=contact_response.data["id"])
        self.assertEqual(contact.created_by_id, self.employee.pk)

        lead_response = self.client.post(
            reverse("lead-list"),
            {
                "title": "New lead",
                "customer": customer.pk,
                "created_by": self.other_employee.pk,
                "assigned_to": self.other_employee.pk,
            },
            format="json",
        )
        self.assertEqual(lead_response.status_code, 201)
        lead = Lead.objects.get(pk=lead_response.data["id"])
        self.assertEqual(lead.created_by_id, self.employee.pk)
        self.assertEqual(lead.assigned_to_id, self.employee.pk)

        activity_response = self.client.post(
            reverse("activity-list"),
            {
                "lead": lead.pk,
                "activity_type": Activity.ActivityType.CALL,
                "subject": "Discovery call",
                "scheduled_at": "2026-12-17T12:00:00Z",
                "created_by": self.other_employee.pk,
                "assigned_to": self.other_employee.pk,
            },
            format="json",
        )
        self.assertEqual(activity_response.status_code, 201)
        activity = Activity.objects.get(pk=activity_response.data["id"])
        self.assertEqual(activity.created_by_id, self.employee.pk)
        self.assertEqual(activity.assigned_to_id, self.employee.pk)

    def test_all_crm_collections_hide_other_users_records(self):
        private_contact = Contact.objects.create(
            customer=self.other_customer,
            first_name="Private",
            created_by=self.other_employee,
        )
        private_lead = Lead.objects.create(
            title="Private lead",
            customer=self.other_customer,
            contact=private_contact,
            created_by=self.other_employee,
            assigned_to=self.other_employee,
        )
        private_activity = Activity.objects.create(
            lead=private_lead,
            contact=private_contact,
            activity_type=Activity.ActivityType.CALL,
            subject="Private call",
            scheduled_at="2026-12-17T12:00:00Z",
            created_by=self.other_employee,
            assigned_to=self.other_employee,
        )
        self.authenticate_user(self.employee)

        for endpoint, obj in (
            ("contact-list", private_contact),
            ("lead-list", private_lead),
            ("activity-list", private_activity),
        ):
            with self.subTest(endpoint=endpoint):
                response = self.client.get(reverse(endpoint))
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.data, [])

        for endpoint, obj in (
            ("contact-detail", private_contact),
            ("lead-detail", private_lead),
            ("activity-detail", private_activity),
        ):
            with self.subTest(endpoint=endpoint):
                response = self.client.get(reverse(endpoint, args=[obj.pk]))
                self.assertEqual(response.status_code, 404)

    def test_employee_cannot_create_contact_for_inaccessible_customer(self):
        self.authenticate_user(self.employee)
        response = self.client.post(
            reverse("contact-list"),
            {
                "customer": self.other_customer.pk,
                "first_name": "Unauthorized",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Contact.objects.filter(first_name="Unauthorized").exists())
