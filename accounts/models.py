from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.TextChoices):
    OFFICER = "officer", "Environmental Officer / Compliance Personnel"
    VIEWER = "viewer", "Viewer"
    ADMIN = "admin", "Administrator"


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create(self, email, password, **extra):
        if not email:
            raise ValueError("Email is required.")
        user = self.model(email=self.normalize_email(email).lower(), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("role", Role.VIEWER)
        return self._create(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.update(role=Role.ADMIN, is_staff=True, is_superuser=True)
        return self._create(email, password, **extra)


class User(AbstractUser):
    """A system user. Signs in with email; the role decides what they can do."""

    username = None
    email = models.EmailField("email", unique=True)
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.VIEWER)
    position = models.CharField(max_length=120, blank=True, help_text="Job title, for the audit log and reports.")
    receives_alert_email = models.BooleanField(default=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = UserManager()

    class Meta:
        ordering = ["last_name", "first_name", "email"]

    def __str__(self):
        return self.get_full_name() or self.email

    # Role helpers ---------------------------------------------------------
    @property
    def is_admin(self):
        return self.role == Role.ADMIN

    @property
    def is_officer(self):
        return self.role == Role.OFFICER

    @property
    def is_viewer(self):
        return self.role == Role.VIEWER

    def can(self, permission):
        from .permissions import role_can

        return self.is_active and role_can(self.role, permission)
