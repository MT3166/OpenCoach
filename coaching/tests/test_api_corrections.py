import uuid
from django.contrib.auth import get_user_model
from django.test import TestCase, Client, override_settings
from django.utils import timezone
from coaching import booking, lessons, corrections, training
from coaching.models import Booking, CourseCorrection, CreditEntry
from .helpers import make_student, make_session


@override_settings(OPENCOACH_CORRECTIONS_ENABLED=True)
class ApiCorrectionTests(TestCase):
    def setUp(self):
        self.coach=get_user_model().objects.create_user('correction-api-coach',is_staff=True)
        self.student=make_student('correction-api-student',credits=5)
        self.other=make_student('correction-api-other',credits=3)
        self.entry=self.student.credits.get()
        self.client.force_login(self.coach)

    def post(self,path,data):
        return self.client.post('/api/v1/'+path,data,content_type='application/json')

    def purchase_path(self,student=None):
        return f'coach/students/{(student or self.student).id}/credits/{self.entry.id}/corrections/'

    def payload(self,**changes):
        data={'units':3,'reason':'核对购买记录','operation_key':str(uuid.uuid4()),'expected_revision':0}
        data.update(changes); return data

    def direct(self):
        return lessons.record_direct_lesson(self.student,self.coach,'private',timezone.localdate(),'原总结',uuid.uuid4())

    def test_purchase_retry_and_ledger_have_correct_signed_rows(self):
        data=self.payload()
        first=self.post(self.purchase_path(),data)
        self.assertEqual(first.status_code,201)
        second=self.post(self.purchase_path(),data)
        self.assertEqual(second.status_code,200)
        self.assertEqual(first.json()['data']['correction']['id'],second.json()['data']['correction']['id'])
        self.assertEqual(first.json()['data']['target']['effective_units'],3)
        self.assertEqual(first.json()['data']['target']['correction_revision'],1)
        latest=self.client.get('/api/v1/'+self.purchase_path()).json()['data']
        self.assertEqual(latest['target']['effective_units'],3)
        self.assertEqual(latest['target']['correction_revision'],1)
        path=f'/api/v1/coach/students/{self.student.id}/credits/?page_size=1'
        a=self.client.get(path).json()['data']
        b=self.client.get(path+'&page=2').json()['data']
        self.assertEqual(a['pagination']['total'],2)
        self.assertEqual(a['items'][0]['delta'],-2)
        self.assertEqual(b['items'][0]['delta'],5)
        self.assertNotEqual(a['items'][0]['source'],b['items'][0]['source'])

    def test_void_updates_both_sides_counts_and_preserves_original(self):
        item=self.direct()
        result=self.post(f'coach/lessons/{item.id}/void/',{'reason':'重复记录','operation_key':str(uuid.uuid4())})
        self.assertEqual(result.status_code,201)
        self.assertEqual(result.json()['data']['target']['status'],'voided')
        self.assertEqual(self.client.get('/api/v1/coach/dashboard/').json()['data']['recorded_today'],0)
        detail=self.client.get(f'/api/v1/coach/students/{self.student.id}/').json()['data']
        self.assertEqual(detail['attendance']['direct_attended'],0)
        self.assertEqual(self.client.get('/api/v1/coach/lessons/').json()['data']['pagination']['total'],0)
        included=self.client.get('/api/v1/coach/lessons/?include_voided=1').json()['data']['items']
        self.assertEqual((included[0]['status'],included[0]['note']),('voided','原总结'))
        self.client.force_login(self.student.user)
        home=self.client.get('/api/v1/student/dashboard/').json()['data']
        self.assertEqual(home['completed_count'],0)
        self.assertEqual(home['wallets'][0]['remaining'],5)
        self.assertEqual(self.client.get('/api/v1/student/lessons/?include_voided=1').json()['data']['pagination']['total'],1)
        ledger=self.client.get('/api/v1/student/credits/').json()['data']['items']
        self.assertEqual([x['delta'] for x in ledger],[1,-1,5])
        self.client.force_login(self.other.user)
        self.assertEqual(self.client.get(f'/api/v1/student/lessons/{item.id}/').status_code,404)
        self.assertEqual(self.client.get('/api/v1/student/lessons/?include_voided=1').json()['data']['items'],[])

    def test_first_waived_recharge_explains_actual_effect(self):
        item=Booking.objects.create(student=self.student,session=make_session(offset=-2),
            status='no_show_waived',operation_key=uuid.uuid4())
        response=self.post(f'coach/bookings/{item.id}/corrections/',dict(outcome='completed',
            reason='实际到课',operation_key=str(uuid.uuid4()),expected_status='no_show_waived',expected_revision=0))
        self.assertEqual(response.status_code,201)
        event=response.json()['data']['correction']
        self.assertEqual((event['delta'],event['balance_change']),(0,-1))
        self.assertEqual(response.json()['data']['wallets'][0]['remaining'],4)
        self.assertEqual(CreditEntry.objects.filter(booking=item).count(),1)

    def test_booking_corrections_survive_in_plan_and_record(self):
        item=Booking.objects.create(student=self.student,session=make_session(offset=-2),operation_key=uuid.uuid4())
        booking.finish(item.id,self.coach,'completed')
        training.save_record(item.id,self.coach,[],'原总结')
        plan=training.create_plan(self.student,self.coach,'练习',timezone.localdate(),[{'name':'划船'}],'原练习',item)
        corrections.correct_booking_outcome(item.id,self.coach,'cancelled','实际未上课',uuid.uuid4(),'completed',0)
        data=self.client.get(f'/api/v1/coach/bookings/{item.id}/').json()['data']
        self.assertEqual(data['record']['note'],'原总结')
        self.assertEqual(data['booking']['correction_revision'],1)
        self.client.force_login(self.student.user)
        data=self.client.get(f'/api/v1/student/plans/{plan.id}/').json()['data']
        self.assertEqual(data['source_corrections'][0]['after_status'],'cancelled')
        self.assertNotIn('username',data['source_corrections'][0])

    def test_permission_ownership_csrf_and_unknown_fields(self):
        self.assertEqual(self.post(self.purchase_path(self.other),self.payload()).status_code,404)
        self.assertEqual(self.post(self.purchase_path(),self.payload(extra=1)).status_code,400)
        self.assertEqual(self.post(self.purchase_path(),self.payload(units=True)).status_code,400)
        self.assertEqual(self.post(self.purchase_path(),self.payload(reason='  ')).status_code,400)
        self.client.force_login(self.student.user)
        self.assertEqual(self.post(self.purchase_path(),self.payload()).status_code,403)
        self.client.logout()
        self.assertEqual(self.post(self.purchase_path(),self.payload()).status_code,401)
        secure=Client(enforce_csrf_checks=True); secure.force_login(self.coach)
        self.assertEqual(secure.post('/api/v1/'+self.purchase_path(),self.payload(),content_type='application/json').status_code,403)

    def test_disabled_write_still_reads_corrections(self):
        corrections.correct_purchase(self.entry.id,self.coach,3,'核对',uuid.uuid4(),0)
        with override_settings(OPENCOACH_CORRECTIONS_ENABLED=False):
            self.assertEqual(self.post(self.purchase_path(),self.payload(units=2,expected_revision=1)).status_code,409)
            self.assertFalse(self.client.get('/api/v1/session/').json()['data']['features']['corrections_enabled'])
            self.assertEqual(self.client.get(f'/api/v1/coach/students/{self.student.id}/').json()['data']['wallets'][0]['remaining'],3)

    def test_invalid_include_voided_and_stale_revision_are_conflicts(self):
        self.assertEqual(self.client.get('/api/v1/coach/lessons/?include_voided=yes').status_code,400)
        self.assertEqual(self.post(self.purchase_path(),self.payload(expected_revision=1)).status_code,409)

    def test_history_filters_exclude_voided_and_other_kinds(self):
        self.direct(); second=self.direct()
        corrections.void_direct_lesson(second.id,self.coach,'重复',uuid.uuid4())
        booking.add_credit(self.student,'group',2,uuid.uuid4())
        lessons.record_direct_lesson(self.student,self.coach,'group',timezone.localdate(),'',uuid.uuid4())
        response=self.client.get('/api/v1/coach/lessons/',{'student_id':self.student.id,
            'day':timezone.localdate().isoformat(),'kind':'private','page_size':5})
        self.assertEqual(response.json()['data']['pagination']['total'],1)

    def test_create_retry_exposes_void_and_patch_does_not_edit(self):
        key=uuid.uuid4()
        item=lessons.record_direct_lesson(self.student,self.coach,'private',timezone.localdate(),'原总结',key)
        corrections.void_direct_lesson(item.id,self.coach,'错记',uuid.uuid4())
        data={'student_id':self.student.id,'kind':'private','occurred_on':timezone.localdate().isoformat(),
              'note':'原总结','operation_key':str(key)}
        retry=self.post('coach/lessons/',data)
        self.assertEqual(retry.status_code,200)
        self.assertEqual(retry.json()['data']['lesson']['status'],'voided')
        self.assertEqual(self.client.patch(f'/api/v1/coach/lessons/{item.id}/',{'note':'覆盖'},content_type='application/json').status_code,409)

    def test_merged_ledger_pagination_is_stable_when_timestamps_match(self):
        item=self.direct()
        corrections.void_direct_lesson(item.id,self.coach,'重复',uuid.uuid4())
        corrections.correct_purchase(self.entry.id,self.coach,4,'核对购买',uuid.uuid4(),0)
        stamp=timezone.now()
        CreditEntry.objects.filter(student=self.student).update(created_at=stamp)
        CourseCorrection.objects.all().update(created_at=stamp)
        path=f'/api/v1/coach/students/{self.student.id}/credits/'
        expected=self.client.get(path).json()['data']['items']
        paged=[]
        for page in range(1,5):
            response=self.client.get(path,{'page':page,'page_size':1}).json()['data']
            self.assertEqual(response['pagination']['total'],4)
            paged.extend(response['items'])
        keys=lambda rows:[(row['source'],row['id']) for row in rows]
        self.assertEqual(keys(paged),keys(expected))
        self.assertEqual(len(set(keys(paged))),4)
        self.assertEqual(sum(row['delta'] for row in paged),4)
