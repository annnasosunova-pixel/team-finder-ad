import json
from http import HTTPStatus
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from team_finder.utils import paginate

from .forms import LoginForm, ProfileForm, RegisterForm
from .models import SKILL_NAME_MAX_LENGTH, Skill, User

USERS_PER_PAGE = 12
AUTOCOMPLETE_LIMIT = 10


def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("users:login")
    else:
        form = RegisterForm()
    return render(request, "users/register.html", {"form": form})


def login_view(request):
    if request.method == "POST":
        form = LoginForm(request.POST, request=request)
        if form.is_valid():
            login(request, form.user)
            return redirect("projects:list")
    else:
        form = LoginForm()
    return render(request, "users/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("projects:list")


def user_detail(request, user_id):
    profile_user = get_object_or_404(User, pk=user_id)
    return render(request, "users/user-details.html", {"user": profile_user})


def user_list(request):
    users = User.objects.filter(is_active=True).order_by("-id")
    active_skill = request.GET.get("skill", "").strip()
    if active_skill:
        users = users.filter(skills__name=active_skill).distinct()
    page_obj = paginate(request, users, USERS_PER_PAGE)
    query_prefix = urlencode({"skill": active_skill}) + "&" if active_skill else ""
    return render(
        request,
        "users/participants.html",
        {
            "participants": page_obj,
            "page_obj": page_obj,
            "all_skills": list(Skill.objects.values_list("name", flat=True)),
            "active_skill": active_skill,
            "query_prefix": query_prefix,
        },
    )


@login_required
def edit_profile(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect("users:detail", user_id=request.user.pk)
    else:
        form = ProfileForm(instance=request.user)
    return render(request, "users/edit_profile.html", {"form": form})


@login_required
def change_password(request):
    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Пароль изменён")
            return redirect("users:detail", user_id=user.pk)
    else:
        form = PasswordChangeForm(request.user)
    return render(request, "users/change_password.html", {"form": form})


@require_GET
def skill_autocomplete(request):
    query = request.GET.get("q", "").strip()
    skills = Skill.objects.filter(name__istartswith=query).order_by("name")[
        :AUTOCOMPLETE_LIMIT
    ]
    return JsonResponse(list(skills.values("id", "name")), safe=False)


def _request_data(request):
    if request.content_type == "application/json":
        try:
            data = json.loads(request.body or b"{}")
        except ValueError:
            return {}
        return data if isinstance(data, dict) else {}
    return request.POST


@require_POST
def add_skill(request, user_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Требуется вход"}, status=HTTPStatus.UNAUTHORIZED)
    if request.user.pk != user_id:
        return JsonResponse({"error": "Нет прав"}, status=HTTPStatus.FORBIDDEN)

    data = _request_data(request)
    skill_id = data.get("skill_id")
    name = str(data.get("name") or "").strip()[:SKILL_NAME_MAX_LENGTH]
    created = False
    if skill_id:
        try:
            skill = Skill.objects.get(pk=int(skill_id))
        except (Skill.DoesNotExist, ValueError, TypeError):
            return JsonResponse(
                {"error": "Навык не найден"}, status=HTTPStatus.NOT_FOUND
            )
    elif name:
        skill = Skill.objects.filter(name__iexact=name).first()
        if skill is None:
            skill = Skill.objects.create(name=name)
            created = True
    else:
        return JsonResponse(
            {"error": "Нужен skill_id или name"}, status=HTTPStatus.BAD_REQUEST
        )

    added = not request.user.skills.filter(pk=skill.pk).exists()
    if added:
        request.user.skills.add(skill)
    # id и name дополнительно нужны static/js/skills.js, чтобы нарисовать тег.
    return JsonResponse(
        {
            "skill_id": skill.pk,
            "created": created,
            "added": added,
            "id": skill.pk,
            "name": skill.name,
        }
    )


@require_POST
def remove_skill(request, user_id, skill_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Требуется вход"}, status=HTTPStatus.UNAUTHORIZED)
    if request.user.pk != user_id:
        return JsonResponse({"error": "Нет прав"}, status=HTTPStatus.FORBIDDEN)
    skill = Skill.objects.filter(pk=skill_id).first()
    if skill is None:
        return JsonResponse({"error": "Навык не найден"}, status=HTTPStatus.NOT_FOUND)
    if not request.user.skills.filter(pk=skill.pk).exists():
        return JsonResponse(
            {"error": "У пользователя нет этого навыка"}, status=HTTPStatus.NOT_FOUND
        )
    request.user.skills.remove(skill)
    return JsonResponse({"status": "ok"})
