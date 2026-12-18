
from django.contrib.auth import get_user_model, password_validation
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from .models import Activity, Contact, Customer, Lead
from .roles import (
    ROLE_NAMES,
    SALES_EMPLOYEE,
    assign_user_role,
    get_user_role,
    visible_contacts,
    visible_customers,
    visible_leads,
    visible_user_ids,
)

User = get_user_model()


class RegistrationSerializer(serializers.ModelSerializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = User
        fields = ("username", "email", "first_name", "last_name", "password")

    def to_internal_value(self, data):
        if "role" in data:
            raise serializers.ValidationError({
                "role": "Role assignment is not available during registration."
            })
        return super().to_internal_value(data)

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("This username is already in use.")
        return value

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("This email is already in use.")
        return value

    def validate_password(self, value):
        password_validation.validate_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        with transaction.atomic():
            user = User.objects.create_user(password=password, **validated_data)
            assign_user_role(user, SALES_EMPLOYEE)
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("username", "email", "first_name", "last_name", "role")
        read_only_fields = ("username", "role")

    def get_role(self, obj):
        return get_user_role(obj)

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exclude(pk=self.instance.pk).exists():
            raise serializers.ValidationError("This email is already in use.")
        return value


class UserRoleField(serializers.Field):
    def get_attribute(self, instance):
        return instance

    def to_representation(self, user):
        return get_user_role(user)

    def to_internal_value(self, data):
        if data not in ROLE_NAMES:
            raise serializers.ValidationError(
                f"Role must be one of: {', '.join(ROLE_NAMES)}."
            )
        return data


class UserManagementSerializer(serializers.ModelSerializer):
    role = UserRoleField()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "is_active",
            "role",
        )
        read_only_fields = ("id", "username")

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exclude(pk=self.instance.pk).exists():
            raise serializers.ValidationError("This email is already in use.")
        return value

    def update(self, instance, validated_data):
        role = validated_data.pop("role", None)
        instance = super().update(instance, validated_data)
        if role is not None:
            assign_user_role(instance, role)
        return instance


class CustomerSerializer(serializers.ModelSerializer):
    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            fields["owner"].read_only = True
        return fields

    class Meta:
        model = Customer
        fields = "__all__"
        read_only_fields = (
            "created_by",
            "created_at",
            "updated_at",
        )


class ContactSerializer(serializers.ModelSerializer):
    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            fields["customer"].queryset = visible_customers(request.user)
        return fields

    class Meta:
        model = Contact
        fields = "__all__"
        read_only_fields = (
            "created_by",
            "created_at",
            "updated_at",
        )


class LeadSerializer(serializers.ModelSerializer):
    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            user_ids = visible_user_ids(request.user)
            if user_ids is not None:
                fields["customer"].queryset = visible_customers(request.user)
                fields["contact"].queryset = visible_contacts(request.user)
                fields["assigned_to"].queryset = User.objects.filter(
                    pk__in=user_ids
                )
            fields["assigned_to"].read_only = True
        return fields

    def validate(self, attrs):
        customer = attrs.get(
            "customer",
            getattr(self.instance, "customer", None)
        )
        contact = attrs.get(
            "contact",
            getattr(self.instance, "contact", None)
        )

        if contact and customer and contact.customer_id != customer.id:
            raise serializers.ValidationError({
                "contact": "This contact does not belong to the selected customer."
            })

        return attrs

    class Meta:
        model = Lead
        fields = "__all__"
        read_only_fields = (
            "created_by",
            "created_at",
            "updated_at",
        )


class ActivitySerializer(serializers.ModelSerializer):
    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            user_ids = visible_user_ids(request.user)
            if user_ids is not None:
                fields["lead"].queryset = visible_leads(request.user)
                fields["contact"].queryset = visible_contacts(request.user)
                fields["assigned_to"].queryset = User.objects.filter(
                    pk__in=user_ids
                )
            fields["assigned_to"].read_only = True
        return fields

    def validate(self, attrs):
        lead = attrs.get(
            "lead",
            getattr(self.instance, "lead", None)
        )
        contact = attrs.get(
            "contact",
            getattr(self.instance, "contact", None)
        )

        if contact and lead and lead.customer_id != contact.customer_id:
            raise serializers.ValidationError({
                "contact": "This contact does not belong to the lead's customer."
            })

        if attrs.get("completed") is True:
            attrs.setdefault("completed_at", timezone.now())

        return attrs

    class Meta:
        model = Activity
        fields = "__all__"
        read_only_fields = (
            "created_by",
            "created_at",
            "updated_at",
            "completed_at",
        )
