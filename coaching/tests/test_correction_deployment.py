from pathlib import Path
import os
import subprocess
import sys
import tempfile
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from coaching import lessons, corrections
from .helpers import make_student


class CorrectionReleaseTests(SimpleTestCase):
    def test_switch_does_not_start_without_compatible_recovery(self):
        from tools.deploy_support import release_with_recovery
        state=[]
        with self.assertRaises(RuntimeError):
            release_with_recovery(True,False,False,
                lambda:state.append('start'),lambda:state.append('verify'),lambda:state.append('restore'))
        self.assertEqual(state,[])

    def test_start_and_verification_failures_restore_the_service(self):
        from tools.deploy_support import release_with_recovery
        for stage in ['start','verify']:
            state=[]
            def start():
                state.append('new')
                if stage=='start':raise RuntimeError('health failed')
            def verify():
                if stage=='verify':raise RuntimeError('data mismatch')
            def restore():state.append('compatible-old')
            with self.subTest(stage=stage),self.assertRaises(RuntimeError):
                release_with_recovery(True,True,True,start,verify,restore)
            self.assertEqual(state,['new','compatible-old'])

    def test_switch_preserves_configuration_and_rejects_legacy_frontend(self):
        from tools.deploy_support import corrections_env, frontend_env
        original='DJANGO_SECRET_KEY='+'x'*48+'\nOPENCOACH_PORT=8001\nDJANGO_DEBUG=0\nDJANGO_ALLOWED_HOSTS=coach.qtedu.ac.cn\nDJANGO_CSRF_ORIGINS=https://coach.qtedu.ac.cn\nDJANGO_SECURE_COOKIES=1\nOPENCOACH_FRONTEND_ENABLED=1\nCOACH_NAME=原教练\n'
        enabled=corrections_env(original,1)
        self.assertIn('COACH_NAME=原教练',enabled)
        self.assertEqual(corrections_env(enabled,0).count('OPENCOACH_CORRECTIONS_ENABLED='),1)
        with self.assertRaises(RuntimeError):frontend_env(enabled,0)
        with self.assertRaises(RuntimeError):corrections_env(original,2)

    def test_real_probe_accepts_new_reader_and_rejects_old_balance_algorithm(self):
        from tools.deploy_checks import CORRECTION_PROBE_SETUP, CORRECTION_PROBE_READ
        root=Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory(prefix='opencoach-probe-test-') as directory:
            env={**os.environ,'OPENCOACH_DATA_DIR':directory,'DJANGO_SETTINGS_MODULE':'opencoach.settings',
                 'DJANGO_DEBUG':'1','DJANGO_ALLOWED_HOSTS':'coach.qtedu.ac.cn,testserver'}
            bootstrap="import django,io;django.setup();from django.core.management import call_command;call_command('migrate',interactive=False,stdout=io.StringIO())\n"
            result=subprocess.run([sys.executable,'-c',bootstrap+CORRECTION_PROBE_SETUP+CORRECTION_PROBE_READ],
                cwd=root,env=env,capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            old_reader="""
import django
django.setup()
import coaching.booking
from coaching.models import CreditEntry, Booking
from django.db.models import Sum
def old_balances(student,kind):
    entries=CreditEntry.objects.filter(student=student,kind=kind)
    bought=entries.filter(entry_type='purchase').aggregate(n=Sum('units'))['n'] or 0
    used=entries.filter(entry_type='consume').aggregate(n=Sum('units'))['n'] or 0
    reserved=Booking.objects.filter(student=student,session__kind=kind,status='booked').count()
    return {'remaining':bought-used,'reserved':reserved,'available':bought-used-reserved}
coaching.booking.balances=old_balances
"""
            bad=subprocess.run([sys.executable,'-c',old_reader+CORRECTION_PROBE_READ],
                cwd=root,env=env,capture_output=True,text=True,timeout=30)
            self.assertNotEqual(bad.returncode,0)
            self.assertIn('Candidate ignores correction ledger',bad.stderr)


@override_settings(OPENCOACH_CORRECTIONS_ENABLED=True,OPENCOACH_FRONTEND_ENABLED=False)
class CorrectionLegacyGuardTests(TestCase):
    def test_only_h5_is_served_after_correction_even_with_legacy_flag(self):
        actor=get_user_model().objects.create_user('legacy-correction-coach',is_staff=True)
        student=make_student('legacy-correction-student')
        self.client.force_login(actor)
        import uuid
        item=lessons.record_direct_lesson(student,actor,'private',timezone.localdate(),'',uuid.uuid4())
        corrections.void_direct_lesson(item.id,actor,'重复记录',uuid.uuid4())
        self.assertEqual(self.client.get('/api/v1/coach/dashboard/').status_code,200)
        self.assertEqual(self.client.get('/health/').status_code,200)
        with tempfile.TemporaryDirectory() as directory:
            Path(directory,'index.html').write_text('<div id="app"></div>')
            with override_settings(FRONTEND_DIST=Path(directory)):
                response = self.client.get('/coach/')
                self.assertEqual(response.status_code, 200)
                self.assertIn(b'id="app"', b''.join(response.streaming_content))
