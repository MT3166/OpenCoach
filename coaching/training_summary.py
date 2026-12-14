from datetime import datetime, time, timedelta
from itertools import chain
from unicodedata import normalize

from django.db.models.functions import TruncDate
from django.utils import timezone

from .models import Booking, DirectLesson


MUSCLE_EXERCISES = {
    'chest': ('俯卧撑', '卧推', '杠铃卧推', '哑铃卧推', '哑铃飞鸟', '夹胸'),
    'back': ('划船', '俯身划船', '坐姿划船', '单臂哑铃划船', '高位下拉', '引体向上'),
    'shoulders': ('推举', '哑铃推举', '肩上推举', '侧平举', '前平举', '面拉'),
    'arms': ('弯举', '哑铃弯举', '杠铃弯举', '锤式弯举', '绳索下压', '臂屈伸'),
    'core': ('平板支撑', '侧支撑', '侧平板支撑', '死虫式', '死虫', '卷腹', '鸟狗式'),
    'glutes': ('臀桥', '单腿臀桥', '臀推', '蚌式开合', '侧卧抬腿'),
    'legs': ('深蹲', '高脚杯深蹲', '杠铃深蹲', '徒手深蹲', '弓步蹲', '腿举', '提踵'),
}
EXERCISE_MUSCLES = {
    name: muscle for muscle, exercises in MUSCLE_EXERCISES.items() for name in exercises
}


def weekly_training_summary(student, period, include_dates=False):
    today = timezone.localdate()
    monday = today - timedelta(days=today.weekday())
    start = monday if period == 'current' else monday - timedelta(days=7)
    end = start + timedelta(days=7)
    local_tz = timezone.get_current_timezone()
    direct = DirectLesson.objects.filter(
        student=student, occurred_on__gte=start, occurred_on__lt=end, void_correction__isnull=True,
    ).order_by().values_list('occurred_on', 'exercises')
    booked = Booking.objects.filter(
        student=student, status=Booking.Status.COMPLETED,
        session__start__gte=datetime.combine(start, time.min, tzinfo=local_tz),
        session__start__lt=datetime.combine(end, time.min, tzinfo=local_tz),
    ).order_by().annotate(day=TruncDate('session__start', tzinfo=local_tz)).values_list('day', 'record__exercises')

    lesson_count = lessons_with_exercises = unmapped_exercises = 0
    training_days = set()
    muscle_days = {muscle: set() for muscle in MUSCLE_EXERCISES}
    for day, exercises in chain(direct.iterator(), booked.iterator()):
        lesson_count += 1
        training_days.add(day)
        if not isinstance(exercises, list) or not exercises:
            continue
        lessons_with_exercises += 1
        for exercise in exercises:
            name = exercise.get('name') if isinstance(exercise, dict) else None
            muscle = EXERCISE_MUSCLES.get(normalize('NFKC', name).strip()) if isinstance(name, str) else None
            if muscle:
                muscle_days[muscle].add(day)
            else:
                unmapped_exercises += 1

    summary = {
        'week_start': start.isoformat(),
        'week_end': (end - timedelta(days=1)).isoformat(),
        'in_progress': period == 'current',
        'lesson_count': lesson_count,
        'training_days': len(training_days),
        'lessons_with_exercises': lessons_with_exercises,
        'unmapped_exercises': unmapped_exercises,
        'muscle_days': {muscle: len(days) for muscle, days in muscle_days.items()},
    }
    if include_dates:
        summary['dates'] = [day.isoformat() for day in sorted(training_days)]
    return summary
