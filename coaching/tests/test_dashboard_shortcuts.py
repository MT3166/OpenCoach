from datetime import timedelta
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone

from coaching.models import Booking, CreditEntry, DirectLesson, Session, Submission, TrainingPlan
from coaching.training_summary import MUSCLE_EXERCISES
from coaching import booking, corrections, lessons
from .helpers import make_student


class DashboardShortcutsTests(TestCase):
    def setUp(self):
        self.coach = get_user_model().objects.create_user('dashboard-coach', is_staff=True)
        self.student = make_student('dashboard-student')
        self.other = make_student('dashboard-other')
        self.client.force_login(self.coach)

    def session(self, start, cancelled=False):
        return Session.objects.create(title='课', kind='group', start=start,
                                      end=start + timedelta(hours=1), location='室',
                                      capacity=3, cancelled=cancelled)

    def direct(self, student, day):
        return DirectLesson.objects.create(student=student, kind='private', occurred_on=day,
                                           operation_key=uuid4(), created_by=self.coach)

    def test_coach_dashboard_next_and_expiring_lots(self):
        today = timezone.localdate()
        start = timezone.now() + timedelta(days=2)
        self.session(start - timedelta(hours=1), cancelled=True)
        future = self.session(start)
        Booking.objects.create(student=self.student, session=future, operation_key=uuid4())
        Booking.objects.create(student=self.other, session=future, status='cancelled', operation_key=uuid4())
        purchase = CreditEntry.objects.create(student=self.student, kind='private', entry_type='purchase',
                                              units=3, expires_on=today + timedelta(days=7), operation_key=uuid4())
        lesson = self.direct(self.student, today)
        CreditEntry.objects.create(student=self.student, kind='private', entry_type='consume', units=1,
                                   direct_lesson=lesson, purchase=purchase)
        CreditEntry.objects.create(student=self.other, kind='group', entry_type='purchase', units=1,
                                   expires_on=today + timedelta(days=8), operation_key=uuid4())
        data = self.client.get('/api/v1/coach/dashboard/').json()['data']
        self.assertEqual(data['next_session']['id'], future.id)
        self.assertEqual(data['next_session']['student_names'], [self.student.name])
        self.assertEqual(data['expiring'], [{'student': {'id': self.student.id, 'name': self.student.name,
                                                         'registered': True}, 'kind': 'private',
                                             'expires_on': (today + timedelta(days=7)).isoformat(), 'units': 2}])

    def test_student_week_and_latest_feedback(self):
        today = timezone.localdate()
        self.direct(self.student, today)
        self.direct(self.student, today)
        self.direct(self.other, today)
        plan = TrainingPlan.objects.create(student=self.student, title='计划', due_date=today)
        reviewed = timezone.now()
        Submission.objects.create(plan=plan, feedback='很好', reviewed_at=reviewed)
        self.client.force_login(self.student.user)
        data = self.client.get('/api/v1/student/dashboard/').json()['data']
        self.assertEqual(data['week']['dates'], [today.isoformat()])
        self.assertEqual(data['week']['lesson_count'], 2)
        self.assertEqual(data['latest_feedback'], {'plan_id': plan.id, 'title': '计划',
                                                    'feedback': '很好', 'reviewed_at': reviewed.isoformat()})
        self.client.force_login(self.other.user)
        self.assertIsNone(self.client.get('/api/v1/student/dashboard/').json()['data']['latest_feedback'])

    @override_settings(OPENCOACH_CORRECTIONS_ENABLED=True)
    def test_corrected_lot_and_voided_training_are_consistent_across_dashboards(self):
        today = timezone.localdate()
        purchase = booking.add_credit(self.student, 'group', 5, uuid4(), expires_on=today + timedelta(days=3))
        corrections.correct_purchase(purchase.pk, self.coach, 4, '更正购课', uuid4(), 0)
        lesson = lessons.record_direct_lesson(self.student, self.coach, 'group', today, '', uuid4(), [{'name': '深蹲'}])
        corrections.void_direct_lesson(lesson.pk, self.coach, '重复登记', uuid4())
        dashboard = self.client.get('/api/v1/coach/dashboard/').json()['data']
        self.assertEqual(dashboard['expiring'][0]['units'], 4)
        self.assertEqual(dashboard['recorded_today'], 0)
        self.assertEqual(self.client.get('/api/v1/coach/lessons/shortcuts/').json()['data']['recent'], [])
        self.client.force_login(self.student.user)
        member = self.client.get('/api/v1/student/dashboard/').json()['data']
        self.assertEqual(member['completed_count'], 0)
        self.assertEqual(member['week']['muscle_days']['legs'], 0)
        self.assertEqual(member['week']['dates'], [])

    def test_shortcuts_distinct_taught_students_and_groups(self):
        today = timezone.localdate()
        self.direct(self.student, today - timedelta(days=3))
        self.direct(self.student, today - timedelta(days=2))
        session = self.session(timezone.now() - timedelta(hours=2))
        Booking.objects.create(student=self.other, session=session, status='completed', operation_key=uuid4())
        response = self.client.get('/api/v1/coach/lessons/shortcuts/')
        self.assertEqual(response.status_code, 200)
        data = response.json()['data']
        self.assertEqual([student['id'] for student in data['recent']], [self.other.id, self.student.id])
        self.assertEqual(data['groups'], [{'id': key, 'exercises': list(value)}
                                          for key, value in MUSCLE_EXERCISES.items()])
        self.client.force_login(self.student.user)
        self.assertEqual(self.client.get('/api/v1/coach/lessons/shortcuts/').status_code, 403)
