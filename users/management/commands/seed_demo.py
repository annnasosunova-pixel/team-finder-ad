from django.core.management.base import BaseCommand

from projects.models import Project
from users.models import Skill, User

DEMO_PASSWORD = "password"

USERS = [
    (
        "maria@yandex.ru",
        "Мария",
        "Петрова",
        "UX/UI дизайнер, увлекаюсь интерфейсами",
        ["Figma", "UX"],
    ),
    (
        "alexey@example.com",
        "Алексей",
        "Иванов",
        "Frontend разработчик с опытом работы в React",
        ["React", "TypeScript", "JavaScript"],
    ),
    (
        "dmitry@example.com",
        "Дмитрий",
        "Сидоров",
        "Backend разработчик, специализируюсь на Python",
        ["Python", "Django", "PostgreSQL"],
    ),
    (
        "olga@example.com",
        "Ольга",
        "Васильева",
        "Product-менеджер, ищу команду для стартапа",
        ["Product"],
    ),
]

PROJECTS = [
    (
        "maria@yandex.ru",
        "Мобильное приложение для фитнеса",
        "Разрабатываем приложение для отслеживания тренировок и питания.",
        "open",
    ),
    (
        "alexey@example.com",
        "Социальная сеть для программистов",
        "Создаём платформу для общения разработчиков и поиска команды для проектов.",
        "open",
    ),
    (
        "dmitry@example.com",
        "Сервис учёта расходов",
        "Backend на Django, нужен frontend-разработчик.",
        "open",
    ),
    (
        "olga@example.com",
        "Приложение для инвестиций",
        "Ищу UX/UI-дизайнера для разработки приложения.",
        "closed",
    ),
]


class Command(BaseCommand):
    help = (
        "Создаёт демонстрационных пользователей и проекты (повторный запуск безопасен)."
    )

    def handle(self, *args, **options):
        users = {}
        for email, name, surname, about, skills in USERS:
            user, created = User.objects.get_or_create(
                email=email, defaults={"name": name, "surname": surname, "about": about}
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save()
                user.skills.add(
                    *[Skill.objects.get_or_create(name=s)[0] for s in skills]
                )
            users[email] = user
        for email, name, description, status in PROJECTS:
            owner = users[email]
            project, created = Project.objects.get_or_create(
                name=name,
                owner=owner,
                defaults={"description": description, "status": status},
            )
            if created:
                project.participants.add(owner)
        self.stdout.write(
            self.style.SUCCESS(
                f"Готово. Демо-пользователи: пароль «{DEMO_PASSWORD}», например maria@yandex.ru"
            )
        )
