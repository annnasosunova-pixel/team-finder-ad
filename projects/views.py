from http import HTTPStatus

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from team_finder.utils import paginate

from .forms import ProjectForm
from .models import Project

PROJECTS_PER_PAGE = 12


def project_list(request):
    projects = Project.objects.select_related("owner").prefetch_related("participants")
    page_obj = paginate(request, projects, PROJECTS_PER_PAGE)
    return render(
        request,
        "projects/project_list.html",
        {
            "projects": page_obj,
            "page_obj": page_obj,
            "query_prefix": "",
        },
    )


def project_detail(request, project_id):
    project = get_object_or_404(
        Project.objects.select_related("owner").prefetch_related("participants"),
        pk=project_id,
    )
    return render(request, "projects/project-details.html", {"project": project})


@login_required
def create_project(request):
    if request.method == "POST":
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.owner = request.user
            project.save()
            project.participants.add(request.user)
            return redirect("projects:detail", project_id=project.pk)
    else:
        form = ProjectForm()
    return render(
        request, "projects/create-project.html", {"form": form, "is_edit": False}
    )


@login_required
def edit_project(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.owner_id != request.user.pk and not request.user.is_staff:
        raise PermissionDenied
    if request.method == "POST":
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            return redirect("projects:detail", project_id=project.pk)
    else:
        form = ProjectForm(instance=project)
    return render(
        request, "projects/create-project.html", {"form": form, "is_edit": True}
    )


@require_POST
def complete_project(request, project_id):
    if not request.user.is_authenticated:
        return JsonResponse(
            {"status": "error", "error": "Требуется вход"},
            status=HTTPStatus.UNAUTHORIZED,
        )
    project = Project.objects.filter(pk=project_id).first()
    if project is None:
        return JsonResponse(
            {"status": "error", "error": "Проект не найден"},
            status=HTTPStatus.NOT_FOUND,
        )
    if project.owner_id != request.user.pk:
        return JsonResponse(
            {"status": "error", "error": "Нет прав"}, status=HTTPStatus.FORBIDDEN
        )
    if project.status != Project.STATUS_OPEN:
        return JsonResponse(
            {"status": "error", "error": "Проект уже закрыт"},
            status=HTTPStatus.BAD_REQUEST,
        )
    project.status = Project.STATUS_CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok", "project_status": Project.STATUS_CLOSED})


@require_POST
def toggle_participate(request, project_id):
    if not request.user.is_authenticated:
        return JsonResponse(
            {"status": "error", "error": "Требуется вход"},
            status=HTTPStatus.UNAUTHORIZED,
        )
    project = Project.objects.filter(pk=project_id).first()
    if project is None:
        return JsonResponse(
            {"status": "error", "error": "Проект не найден"},
            status=HTTPStatus.NOT_FOUND,
        )
    if project.owner_id == request.user.pk:
        return JsonResponse(
            {"status": "error", "error": "Автор уже участник"},
            status=HTTPStatus.BAD_REQUEST,
        )
    participant = not project.participants.filter(pk=request.user.pk).exists()
    if participant:
        project.participants.add(request.user)
    else:
        project.participants.remove(request.user)
    return JsonResponse({"status": "ok", "participant": participant})
