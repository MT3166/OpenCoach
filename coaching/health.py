from django.db import DatabaseError
from django.http import JsonResponse

from .models import Student


def health(request):
    try:
        Student.objects.exists()
    except DatabaseError:
        return JsonResponse({'status': 'unavailable'}, status=503)
    return JsonResponse({'status': 'ok'})
