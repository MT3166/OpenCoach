from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import TestCase

from coaching.models import Booking, DirectLesson, Session, TrainingRecord
from .helpers import make_student


class TrainingSummaryTests(TestCase):
    endpoint = '/api/v1/student/training-summary/'

    def setUp(self):
        self.coach = get_user_model().objects.create_user('summary-coach', is_staff=True)
        self.student = make_student('summary-student')
        self.other = make_student('summary-other')
        today_patch = patch('django.utils.timezone.localdate', return_value=date(2026, 12, 7))
        today_patch.start()
        self.addCleanup(today_patch.stop)

    def direct_lesson(self, student, day, *names):
        return DirectLesson.objects.create(
            student=student, kind='private', occurred_on=day, operation_key=uuid4(),
            created_by=self.coach, exercises=[{'name': name} for name in names],
        )

    def booked_lesson(self, student, start, status, *names):
        session = Session.objects.create(
            title='训练课', kind='private', start=start, end=start + timedelta(hours=1),
            location='训练室', capacity=1,
        )
        booking = Booking.objects.create(
            student=student, session=session, status=status, operation_key=uuid4(),
        )
        TrainingRecord.objects.create(booking=booking, exercises=[{'name': name} for name in names])
        return booking

    def get_summary(self, **params):
        response = self.client.get(self.endpoint, params)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['Cache-Control'], 'no-store')
        return response.json()['data']

    def test_previous_week_combines_records_at_shanghai_week_boundary(self):
        self.direct_lesson(self.student, date(2026, 11, 30), ' 高脚杯深蹲 ', '杠铃深蹲')
        self.direct_lesson(self.student, date(2026, 12, 3), '小班热身动作')
        self.direct_lesson(self.student, date(2026, 12, 6))
        self.direct_lesson(self.student, date(2026, 12, 7), '深蹲')
        self.direct_lesson(self.other, date(2026, 12, 2), '卧推')
        self.booked_lesson(self.student, datetime(2026, 11, 29, 16, tzinfo=timezone.utc),
                           'completed', '深蹲', '划船')
        self.booked_lesson(self.student, datetime(2026, 12, 5, 16, tzinfo=timezone.utc),
                           'no_show_charged', '卧推')
        self.booked_lesson(self.student, datetime(2026, 12, 6, 16, tzinfo=timezone.utc),
                           'completed', '臀桥')
        self.client.force_login(self.student.user)

        summary = self.get_summary()

        self.assertEqual((summary['week_start'], summary['week_end'], summary['in_progress']),
                         ('2026-11-30', '2026-12-06', False))
        self.assertEqual((summary['lesson_count'], summary['training_days'],
                          summary['lessons_with_exercises'], summary['unmapped_exercises']), (4, 3, 3, 1))
        self.assertEqual(summary['muscle_days'], {
            'chest': 0, 'back': 1, 'shoulders': 0, 'arms': 0, 'core': 0, 'glutes': 0, 'legs': 1,
        })
        current = self.get_summary(period='current')
        self.assertTrue(current['in_progress'])
        self.assertEqual(current['week_start'], '2026-12-07')
        self.assertEqual(current['lesson_count'], 2)
        self.assertEqual(current['muscle_days']['glutes'], 1)

    def test_only_member_can_read_their_summary(self):
        self.assertEqual(self.client.get(self.endpoint).status_code, 401)
        self.client.force_login(self.coach)
        self.assertEqual(self.client.get(self.endpoint).status_code, 403)
        self.direct_lesson(self.student, date(2026, 12, 1), '臀桥')
        self.client.force_login(self.other.user)
        self.assertEqual(self.get_summary(student_id=self.student.id)['lesson_count'], 0)
        self.assertEqual(self.client.get(self.endpoint, {'period': 'year'}).status_code, 400)

    def test_text_only_lesson_keeps_class_count(self):
        lesson = self.direct_lesson(self.student, date(2026, 12, 1))
        lesson.note = '做了深蹲'
        lesson.save(update_fields=['note'])
        self.client.force_login(self.student.user)

        summary = self.get_summary()

        self.assertEqual(summary['lesson_count'], 1)
        self.assertEqual(summary['lessons_with_exercises'], 0)
        self.assertFalse(any(summary['muscle_days'].values()))
