from django import forms

from .models import Project


class ProjectForm(forms.ModelForm):
    status = forms.ChoiceField(
        label="Статус",
        choices=[(Project.STATUS_OPEN, "Открыт"), (Project.STATUS_CLOSED, "Закрыт")],
    )

    class Meta:
        model = Project
        fields = ["name", "description", "github_url", "status"]
        labels = {
            "name": "Название проекта *",
            "description": "Описание проекта",
            "github_url": "Ссылка на GitHub репозиторий",
        }
        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 4, "placeholder": "Опишите ваш проект..."}
            ),
            "github_url": forms.URLInput(
                attrs={"placeholder": "https://github.com/username/repository"}
            ),
        }
