from django.contrib.auth.models import UserManager as DjangoUserManager


class UserManager(DjangoUserManager):
    """Give the production bootstrap account the same office role as the UI."""

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("role", "ADMIN")
        if extra_fields["role"] != "ADMIN":
            raise ValueError("Superusers must have the ADMIN role.")
        return super().create_superuser(username, email, password, **extra_fields)
