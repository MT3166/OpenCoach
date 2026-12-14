from pathlib import Path
from django.conf import settings
from django.http import FileResponse, HttpResponse, HttpResponseNotFound, HttpResponseNotAllowed

def h5_entry(status=200):
    index = Path(settings.FRONTEND_DIST) / 'index.html'
    try:
        stream = index.open('rb')
    except FileNotFoundError:
        return HttpResponse('前端尚未构建', status=503, content_type='text/plain; charset=utf-8')
    response = FileResponse(stream, status=status, content_type='text/html; charset=utf-8')
    response['Cache-Control'] = 'no-store'
    return response


def page(request, **kwargs):
    if request.method not in ('GET', 'HEAD'):
        return HttpResponseNotAllowed(['GET', 'HEAD'])
    return h5_entry()


def page_not_found(request, exception):
    if (
        request.method in ('GET', 'HEAD') and 'text/html' in request.headers.get('Accept', '')
        and not request.path.startswith(('/api/', '/static/', '/health/'))
    ):
        return h5_entry(status=404)
    return HttpResponseNotFound('未找到请求的资源', content_type='text/plain; charset=utf-8')
