import uuid
from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.utils import timezone
from coaching import booking, lessons, corrections
from coaching.errors import DomainError
from coaching.models import Booking, CreditEntry
from .helpers import make_student, make_session


class CorrectionModelTests(TestCase):
    def setUp(self):
        self.coach = get_user_model().objects.create_user('correction-coach', is_staff=True)
        self.student = make_student('correction-student', credits=100)

    def model(self):
        return apps.get_model('coaching', 'CourseCorrection')

    def purchase(self, **changes):
        data = dict(operation_key=uuid.uuid4(), action='purchase_units',
            purchase_entry=self.student.credits.get(entry_type='purchase'),
            before_units=100, after_units=10, delta=-90, expected_revision=0,
            reason='实际购买10次', created_by=self.coach)
        data.update(changes)
        return self.model().objects.create(**data)

    def test_purchase_correction_preserves_original_and_changes_balance(self):
        entry = self.student.credits.get()
        self.purchase()
        self.assertEqual(booking.balances(self.student, 'private'),
                         {'remaining':10, 'reserved':0, 'available':10})
        entry.refresh_from_db()
        self.assertEqual(entry.units, 100)

    def test_invalid_target_shape_and_delta_are_rejected(self):
        for changes in [dict(purchase_entry=None), dict(delta=-89),
                        dict(after_units=None), dict(before_status='completed'),
                        dict(after_units=100, delta=0)]:
            with self.subTest(changes=changes), self.assertRaises(IntegrityError), transaction.atomic():
                self.purchase(**changes)

    def test_same_purchase_revision_cannot_be_written_twice(self):
        self.purchase()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.purchase()

    def test_direct_and_booking_targets_enforce_shape_and_uniqueness(self):
        item=lessons.record_direct_lesson(self.student,self.coach,'private',timezone.localdate(),'',uuid.uuid4())
        booked=Booking.objects.create(student=self.student,session=make_session(offset=-2),operation_key=uuid.uuid4())
        direct=dict(action='direct_void',direct_lesson=item,delta=1,created_by=self.coach,reason='重复记录',credit_purchase=item.charge.purchase)
        outcome=dict(action='booking_outcome',booking=booked,before_status='completed',
            after_status='no_show_waived',delta=1,created_by=self.coach,reason='核对出勤',credit_purchase=item.charge.purchase)
        invalid=[{**direct,'purchase_entry':self.student.credits.get(entry_type='purchase')},
            {**direct,'action':'purchase_units'}, {**direct,'delta':0}, {**direct,'expected_revision':1},
            {**outcome,'before_status':'booked'}, {**outcome,'after_status':'booked'},
            {**outcome,'after_status':'completed'}, {**outcome,'delta':2}]
        for values in invalid:
            with self.subTest(values=values),self.assertRaises(IntegrityError),transaction.atomic():
                self.model().objects.create(operation_key=uuid.uuid4(),**values)
        for values in [direct,outcome]:
            self.model().objects.create(operation_key=uuid.uuid4(),**values)
            with self.assertRaises(IntegrityError),transaction.atomic():
                self.model().objects.create(operation_key=uuid.uuid4(),**values)


@override_settings(OPENCOACH_CORRECTIONS_ENABLED=True)
class CorrectionServiceTests(TestCase):
    def setUp(self):
        self.coach = get_user_model().objects.create_user('service-correction-coach', is_staff=True)
        self.student = make_student('service-correction-student', credits=5)
        self.service = corrections
        self.model = apps.get_model('coaching','CourseCorrection')

    def purchase(self, units, key=None, revision=0, reason='核对原始购课记录'):
        return self.service.correct_purchase(self.student.credits.get(entry_type='purchase').id,
            self.coach, units, reason, key or uuid.uuid4(), revision)

    def direct(self):
        return lessons.record_direct_lesson(self.student,self.coach,'private',timezone.localdate(),
                                           '保留原总结',uuid.uuid4())

    def booked(self, status='completed'):
        item=Booking.objects.create(student=self.student,session=make_session(offset=-2),operation_key=uuid.uuid4())
        return booking.finish(item.id,self.coach,status)

    def change(self,item,outcome,revision=0,key=None,reason='核对实际出勤'):
        return self.service.correct_booking_outcome(item.id,self.coach,outcome,reason,
            key or uuid.uuid4(),item.status,revision)

    def test_purchase_retries_and_multiple_revisions(self):
        key=uuid.uuid4()
        a=self.purchase(3,key)
        self.assertEqual(self.purchase(3,key).id,a.id)
        self.purchase(2,revision=1)
        self.assertEqual(booking.balances(self.student,'private')['remaining'],2)
        self.assertEqual(list(self.model.objects.values_list('delta',flat=True)),[-2,-1])
        self.assertEqual(self.student.credits.get().units,5)

    def test_same_key_changed_reason_target_or_quantity_is_rejected(self):
        key=uuid.uuid4()
        self.purchase(3,key)
        for kwargs in [dict(units=2),dict(units=3,reason='不同意图'),dict(units=3,revision=1)]:
            with self.subTest(kwargs=kwargs), self.assertRaises(DomainError):
                self.purchase(key=key,**kwargs)
        other=make_student('different-target')
        with self.assertRaises(DomainError):
            self.service.correct_purchase(other.credits.get().id,self.coach,3,'核对原始购课记录',key,0)

    def test_purchase_cannot_take_reserved_or_consumed_credits(self):
        self.direct(); self.direct()
        booking.reserve(self.student,make_session().id,uuid.uuid4())
        booking.reserve(self.student,make_session(offset=32).id,uuid.uuid4())
        with self.assertRaises(DomainError):
            self.purchase(3)
        self.assertEqual(self.model.objects.count(),0)
        self.assertEqual(booking.balances(self.student,'private'),{'remaining':3,'reserved':2,'available':1})

    def test_invalid_quantity_reason_revision_and_no_change_are_rejected(self):
        for units in [True,-1,1.5,10001,5]:
            with self.subTest(units=units), self.assertRaises(DomainError): self.purchase(units)
        for reason in ['', '   ', 'x'*501, None]:
            with self.subTest(reason=reason), self.assertRaises(DomainError): self.purchase(3,reason=reason)
        for revision in [True,-1,1,'0']:
            with self.subTest(revision=revision), self.assertRaises(DomainError): self.purchase(3,revision=revision)

    def test_direct_void_restores_once_preserves_note_and_rejects_edits(self):
        item=self.direct(); key=uuid.uuid4()
        first=self.service.void_direct_lesson(item.id,self.coach,'记错日期',key)
        self.assertEqual(self.service.void_direct_lesson(item.id,self.coach,'记错日期',key).id,first.id)
        with self.assertRaises(DomainError): self.service.void_direct_lesson(item.id,self.coach,'重复作废',uuid.uuid4())
        with self.assertRaises(DomainError): lessons.update_lesson_note(item.id,self.coach,'改写')
        item.refresh_from_db()
        self.assertEqual(item.note,'保留原总结')
        self.assertEqual(CreditEntry.objects.filter(direct_lesson=item).count(),1)
        self.assertEqual(booking.balances(self.student,'private')['remaining'],5)

    def test_void_create_retry_returns_original_without_new_consumption(self):
        key=uuid.uuid4()
        item=lessons.record_direct_lesson(self.student,self.coach,'private',timezone.localdate(),'',key)
        self.service.void_direct_lesson(item.id,self.coach,'录错',uuid.uuid4())
        retried=lessons.record_direct_lesson(self.student,self.coach,'private',timezone.localdate(),'',key)
        self.assertEqual(retried.id,item.id)
        self.assertEqual(booking.balances(self.student,'private')['remaining'],5)

    def test_booking_recharging_keeps_one_consume(self):
        for initial in ['completed','no_show_waived']:
            with self.subTest(initial=initial):
                item=self.booked(initial)
                start=booking.balances(self.student,'private')['remaining']
                outcomes=['no_show_charged','no_show_waived','completed']
                for revision,outcome in enumerate(outcomes):
                    self.change(item,outcome,revision)
                    item.refresh_from_db()
                self.assertEqual(CreditEntry.objects.filter(booking=item).count(),1)
                self.assertEqual(booking.balances(self.student,'private')['remaining'],start-(initial=='no_show_waived'))

    def test_booking_changed_status_aba_and_old_finish_cannot_overwrite(self):
        item=self.booked(); old_status=item.status
        self.change(item,'no_show_waived')
        with self.assertRaises(DomainError): booking.finish(item.id,self.coach,'completed')
        item.refresh_from_db(); self.change(item,'completed',1)
        with self.assertRaises(DomainError):
            self.service.correct_booking_outcome(item.id,self.coach,'cancelled','旧请求',uuid.uuid4(),old_status,0)

    def test_waived_charge_cannot_take_another_reservation(self):
        item=self.booked('no_show_waived')
        self.purchase(1)
        booking.reserve(self.student,make_session().id,uuid.uuid4())
        with self.assertRaises(DomainError): self.change(item,'completed')
        item.refresh_from_db()
        self.assertEqual(item.status,'no_show_waived')
        self.assertFalse(CreditEntry.objects.filter(booking=item).exists())

    def test_cancelled_booked_and_cancelled_session_are_not_restored(self):
        item=self.booked('no_show_waived')
        booking.cancel_session(item.session_id,self.coach)
        with self.assertRaises(DomainError): self.change(item,'completed')
        self.change(item,'cancelled')
        item.refresh_from_db()
        with self.assertRaises(DomainError): self.change(item,'completed',1)
        pending=Booking.objects.create(student=self.student,session=make_session(),operation_key=uuid.uuid4())
        with self.assertRaises(DomainError): self.change(pending,'completed')

    def test_training_plan_submission_and_feedback_survive_outcome_change(self):
        from coaching import training
        item=self.booked()
        record=training.save_record(item.id,self.coach,[],'原课上总结')
        plan=training.create_plan(self.student,self.coach,'练习',timezone.localdate(),[{'name':'深蹲'}],'原计划',item)
        submission=training.save_submission(plan.id,self.student.user,[{'name':'深蹲','reps':8}],'已完成',True)
        training.review_submission(submission.id,self.coach,'原点评')
        self.change(item,'cancelled')
        record.refresh_from_db(); plan.refresh_from_db(); submission.refresh_from_db()
        self.assertEqual((record.note,plan.note,submission.feedback),('原课上总结','原计划','原点评'))
        self.assertIsNotNone(submission.submitted_at)
        self.assertEqual(booking.balances(self.student,'private')['remaining'],5)

    def test_unregistered_student_and_separate_kind(self):
        from coaching.models import Student
        other=Student.objects.create(name='未注册档案')
        entry=booking.add_credit(other,'group',3,uuid.uuid4())
        self.service.correct_purchase(entry.id,self.coach,2,'小班购课录错',uuid.uuid4(),0)
        self.assertEqual(booking.balances(other,'group')['remaining'],2)
        self.assertEqual(booking.balances(self.student,'private')['remaining'],5)

    def test_disabled_service_rejects_all_writes_but_keeps_balance(self):
        item=self.direct(); booked=self.booked(); self.purchase(4)
        with override_settings(OPENCOACH_CORRECTIONS_ENABLED=False):
            for action in [lambda:self.purchase(3,revision=1),
                lambda:self.service.void_direct_lesson(item.id,self.coach,'作废',uuid.uuid4()),
                lambda:self.change(booked,'no_show_waived')]:
                with self.assertRaises(DomainError): action()
        self.assertEqual(booking.balances(self.student,'private')['remaining'],2)

    def test_student_cannot_correct(self):
        from django.core.exceptions import PermissionDenied
        with self.assertRaises(PermissionDenied):
            self.service.correct_purchase(self.student.credits.get().id,self.student.user,2,'修改',uuid.uuid4(),0)
