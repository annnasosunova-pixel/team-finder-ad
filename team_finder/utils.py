from django.core.paginator import Paginator


def paginate(request, queryset, per_page):
    """Возвращает страницу queryset по параметру page из GET-запроса."""
    return Paginator(queryset, per_page).get_page(request.GET.get("page"))
