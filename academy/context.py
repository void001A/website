from .store import store


def site_context(request):
    # One-shot flash message written by views.notice(); consumed on the next render.
    return {'site': store.get('content', 'site'), 'nav_categories': store.all('categories'),
            'flash_notice': request.session.pop('notice', '')}
