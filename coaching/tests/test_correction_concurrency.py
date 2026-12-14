import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from django.contrib.auth import get_user_model
from django.db import connection, close_old_connections
from django.test import TransactionTestCase, override_settings
from django.utils import timezone
from coaching import booking, lessons, corrections
from coaching.errors import DomainError
from coaching.models import CourseCorrection, CreditEntry, Booking
from .helpers import make_student, make_session


@override_settings(OPENCOACH_CORRECTIONS_ENABLED=True)
class CorrectionConcurrencyTests(TransactionTestCase):
    def setUp(self):
        self.coach=get_user_model().objects.create_user('correction-race-coach',is_staff=True)
        self.student=make_student('correction-race-student',credits=1)

    def race(self, actions):
        gate=Barrier(2)
        def run(action):
            close_old_connections()
            try:
                connection.ensure_connection()
                gate.wait(timeout=10)
                try:
                    return action().pk
                except DomainError:
                    return None
            finally:
                connection.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(run,actions))

    def purchase(self,key):
        entry=self.student.credits.get()
        return lambda:corrections.correct_purchase(entry.id,self.coach,0,'购课录错',key,0)

    def test_identical_correction_returns_same_event(self):
        key=uuid.uuid4()
        result=self.race([self.purchase(key),self.purchase(key)])
        self.assertIsNotNone(result[0]); self.assertEqual(result[0],result[1])
        self.assertEqual(CourseCorrection.objects.count(),1)

    def test_conflicting_revisions_only_apply_once(self):
        result=self.race([self.purchase(uuid.uuid4()),self.purchase(uuid.uuid4())])
        self.assertEqual(sum(x is not None for x in result),1)
        self.assertEqual(booking.balances(self.student,'private')['available'],0)

    def test_reduce_purchase_and_reservation_compete_atomically(self):
        course=make_session()
        result=self.race([self.purchase(uuid.uuid4()),lambda:booking.reserve(self.student,course.id,uuid.uuid4())])
        self.assertEqual(sum(x is not None for x in result),1)
        self.assertEqual(booking.balances(self.student,'private')['available'],0)

    def test_reduce_purchase_and_direct_lesson_compete_atomically(self):
        result=self.race([self.purchase(uuid.uuid4()),lambda:lessons.record_direct_lesson(
            self.student,self.coach,'private',timezone.localdate(),'',uuid.uuid4())])
        self.assertEqual(sum(x is not None for x in result),1)
        self.assertEqual(booking.balances(self.student,'private')['available'],0)

    def test_waived_recharge_and_reservation_compete_atomically(self):
        item=Booking.objects.create(student=self.student,session=make_session(offset=-2),
            status='no_show_waived',operation_key=uuid.uuid4())
        course=make_session()
        result=self.race([lambda:corrections.correct_booking_outcome(item.id,self.coach,
            'completed','实际到课',uuid.uuid4(),'no_show_waived',0),
            lambda:booking.reserve(self.student,course.id,uuid.uuid4())])
        self.assertEqual(sum(x is not None for x in result),1)
        self.assertEqual(booking.balances(self.student,'private')['available'],0)

    def test_concurrent_void_restores_only_once(self):
        item=lessons.record_direct_lesson(self.student,self.coach,'private',timezone.localdate(),'',uuid.uuid4())
        result=self.race([lambda:corrections.void_direct_lesson(item.id,self.coach,'录错',uuid.uuid4()),
                          lambda:corrections.void_direct_lesson(item.id,self.coach,'录错',uuid.uuid4())])
        self.assertEqual(sum(x is not None for x in result),1)
        self.assertEqual(CreditEntry.objects.filter(direct_lesson=item).count(),1)
        self.assertEqual(booking.balances(self.student,'private')['remaining'],1)
