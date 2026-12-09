from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator


PAGE_SIZE = 10


def paginate(objects_list, request, per_page=PAGE_SIZE):
    paginator = Paginator(objects_list, per_page)
    page_number = request.GET.get("page", 1)

    try:
        page = paginator.page(page_number)
    except (PageNotAnInteger, EmptyPage):
        page = paginator.page(1)

    page.pagination_range = list(paginator.get_elided_page_range(page.number, on_each_side=2, on_ends=1))
    return page
