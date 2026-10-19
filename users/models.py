import uuid

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models

from team_finder.validators import validate_github_url

from .avatars import make_avatar
from .managers import UserManager

SKILL_NAME_MAX_LENGTH = 124
USER_NAME_MAX_LENGTH = 124
PHONE_MAX_LENGTH = 12


class Skill(models.Model):
    name = models.CharField(max_length=SKILL_NAME_MAX_LENGTH, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=USER_NAME_MAX_LENGTH)
    surname = models.CharField(max_length=USER_NAME_MAX_LENGTH)
    avatar = models.ImageField(upload_to="avatars/", blank=True)
    # Телефон нет в форме регистрации, поэтому при регистрации он пустой (NULL),
    # а при заполнении профиля становится уникальным номером в формате +7XXXXXXXXXX.
    phone = models.CharField(
        max_length=PHONE_MAX_LENGTH, unique=True, null=True, blank=True
    )
    github_url = models.URLField(blank=True, validators=[validate_github_url])
    about = models.TextField(max_length=256, blank=True)
    skills = models.ManyToManyField(Skill, related_name="users", blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]

    def __str__(self):
        return f"{self.name} {self.surname} <{self.email}>"

    def save(self, *args, **kwargs):
        # Первоначальная аватарка генерируется до сохранения в БД.
        if not self.avatar:
            self.avatar.save(
                f"avatar_{uuid.uuid4()}.png", make_avatar(self.name), save=False
            )
        super().save(*args, **kwargs)
