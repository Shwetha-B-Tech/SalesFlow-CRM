from django.contrib.auth import authenticate, get_user_model
from rest_framework import generics, permissions, status, viewsets
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Activity, Contact, Customer, Lead
from .roles import (
    ADMIN,
    get_user_role,
    visible_activities,
    visible_contacts,
    visible_customers,
    visible_leads,
)
from .serializers import (
    ActivitySerializer,
    ContactSerializer,
    CustomerSerializer,
    LeadSerializer,
    RegistrationSerializer,
    UserManagementSerializer,
    UserProfileSerializer,
)

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    serializer_class = RegistrationSerializer
    permission_classes = (permissions.AllowAny,)


class LoginView(APIView):
    authentication_classes = ()
    permission_classes = (permissions.AllowAny,)

    def post(self, request, *args, **kwargs):
        username = request.data.get("username")
        password = request.data.get("password")
        if not isinstance(username, str) or not isinstance(password, str):
            return Response(
                {"detail": "Invalid username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        user = authenticate(request=request, username=username, password=password)
        if user is None:
            return Response(
                {"detail": "Invalid username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                "token": token.key,
                "user": {
                    "id": user.pk,
                    "username": user.get_username(),
                    "role": get_user_role(user),
                },
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    authentication_classes = (TokenAuthentication,)
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        request.auth.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer

    def get_object(self):
        return self.request.user


class IsAdminRole(permissions.BasePermission):
    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and get_user_role(request.user) == ADMIN
        )


class UserManagementViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by("id")
    serializer_class = UserManagementSerializer
    permission_classes = (IsAdminRole,)
    http_method_names = ("get", "patch", "head", "options")


class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.select_related("created_by").all()
    serializer_class = CustomerSerializer

    def get_queryset(self):
        return visible_customers(self.request.user).select_related(
            "created_by", "owner"
        )

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user, owner=self.request.user)


class ContactViewSet(viewsets.ModelViewSet):
    queryset = Contact.objects.select_related("customer", "created_by").all()
    serializer_class = ContactSerializer

    def get_queryset(self):
        return visible_contacts(self.request.user).select_related(
            "customer", "created_by"
        )

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class LeadViewSet(viewsets.ModelViewSet):
    queryset = Lead.objects.select_related(
        "customer", "contact", "assigned_to", "created_by"
    ).all()
    serializer_class = LeadSerializer

    def get_queryset(self):
        return visible_leads(self.request.user).select_related(
            "customer", "contact", "assigned_to", "created_by"
        )

    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user,
            assigned_to=self.request.user,
        )


class ActivityViewSet(viewsets.ModelViewSet):
    queryset = Activity.objects.select_related(
        "lead", "contact", "assigned_to", "created_by"
    ).all()
    serializer_class = ActivitySerializer

    def get_queryset(self):
        return visible_activities(self.request.user).select_related(
            "lead", "contact", "assigned_to", "created_by"
        )

    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user,
            assigned_to=self.request.user,
        )
