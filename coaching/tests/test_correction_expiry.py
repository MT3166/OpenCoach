import uuid
from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from coaching import booking, corrections, lessons, reports
from coaching.credits import wallet
from coaching.errors import DomainError
from coaching.models import Booking, CreditEntry
from .helpers import make_student, make_session


@override_settings(OPENCOACH_CORRECTIONS_ENABLED=True)
class CorrectionExpiryTests(TestCase):
    def setUp(self):
        self.coach=get_user_model().objects.create_user('correction-expiry-coach',is_staff=True)
        self.student=make_student('correction-expiry-student',credits=0)
        self.day=timezone.localdate()

    def purchase(self,units,expiry=None):
        return booking.add_credit(self.student,'private',units,uuid.uuid4(),expiry)

    def test_expired_purchase_correction_keeps_valid_reservation(self):
        expired=self.purchase(3,self.day-timedelta(days=1))
        self.purchase(1)
        item=booking.reserve(self.student,make_session().pk,uuid.uuid4())
        corrections.correct_purchase(expired.pk,self.coach,1,'过期课包数量录错',uuid.uuid4(),0)
        value=wallet(self.student,'private')
        self.assertEqual((value['remaining'],value['expired'],value['reserved'],value['available']),(2,1,1,0))
        item.refresh_from_db();self.assertEqual(item.status,'booked')

    def test_void_restores_original_expiry_without_making_it_available(self):
        source=self.purchase(1,self.day)
        lesson=lessons.record_direct_lesson(self.student,self.coach,'private',self.day,'原记录',uuid.uuid4())
        with patch('django.utils.timezone.localdate',return_value=self.day+timedelta(days=1)):
            event=corrections.void_direct_lesson(lesson.pk,self.coach,'重复记课',uuid.uuid4())
            value=wallet(self.student,'private')
            self.assertEqual((value['remaining'],value['expired'],value['available']),(1,1,0))
            self.assertEqual(event.credit_purchase_id,source.pk)
        self.assertEqual(CreditEntry.objects.get(direct_lesson=lesson).purchase_id,source.pk)

    def test_recharge_uses_valid_purchase_and_next_refund_returns_to_it(self):
        source=self.purchase(1,self.day)
        item=Booking.objects.create(student=self.student,session=make_session(offset=-2),operation_key=uuid.uuid4())
        booking.finish(item.pk,self.coach,'completed')
        corrections.correct_booking_outcome(item.pk,self.coach,'no_show_waived','免消课',uuid.uuid4(),'completed',0)
        active=self.purchase(1)
        with patch('django.utils.timezone.localdate',return_value=self.day+timedelta(days=1)):
            event=corrections.correct_booking_outcome(item.pk,self.coach,'completed','实际到课',uuid.uuid4(),'no_show_waived',1)
            self.assertEqual(event.credit_purchase_id,active.pk)
            value=wallet(self.student,'private')
            self.assertEqual((value['remaining'],value['expired'],value['available']),(1,1,0))
            refund=corrections.correct_booking_outcome(item.pk,self.coach,'no_show_waived','再次核对',uuid.uuid4(),'completed',2)
            self.assertEqual(refund.credit_purchase_id,active.pk)
            self.assertEqual(wallet(self.student,'private')['available'],1)
        self.assertEqual(CreditEntry.objects.get(booking=item).purchase_id,source.pk)
        self.assertEqual(CreditEntry.objects.filter(booking=item).count(),1)

    def test_purchase_cannot_reduce_below_its_own_consumption(self):
        source=self.purchase(1,self.day)
        lessons.record_direct_lesson(self.student,self.coach,'private',self.day,'',uuid.uuid4())
        self.purchase(5)
        with self.assertRaises(DomainError):
            corrections.correct_purchase(source.pk,self.coach,0,'误录购买',uuid.uuid4(),0)
        self.assertEqual(wallet(self.student,'private')['remaining'],5)

    def test_legacy_charge_refund_and_new_charge_preserve_purchase_units(self):
        source=self.purchase(1)
        lesson=lessons.record_direct_lesson(self.student,self.coach,'private',self.day,'',uuid.uuid4())
        CreditEntry.objects.filter(direct_lesson=lesson).update(purchase=None)
        event=corrections.void_direct_lesson(lesson.pk,self.coach,'旧记课重复',uuid.uuid4())
        self.assertEqual(event.credit_purchase_id,source.pk)
        lessons.record_direct_lesson(self.student,self.coach,'private',self.day,'重录',uuid.uuid4())
        self.assertEqual(wallet(self.student,'private')['remaining'],0)
        self.assertIsNone(CreditEntry.objects.get(direct_lesson=lesson).purchase_id)

    def test_monthly_report_excludes_voided_direct_lesson(self):
        self.purchase(1)
        lesson=lessons.record_direct_lesson(self.student,self.coach,'private',self.day,'',uuid.uuid4())
        corrections.void_direct_lesson(lesson.pk,self.coach,'重复',uuid.uuid4())
        self.assertEqual(reports.monthly(self.day.strftime('%Y-%m'))['direct_attended'],0)
