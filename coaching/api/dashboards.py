from collections import defaultdict
from datetime import timedelta
from django.db.models import Count, OuterRef, Prefetch, Q, Subquery
from django.utils import timezone
from coaching.credits import remaining_lots
from coaching.models import Session, Student, Booking, Submission, DirectLesson, CreditEntry
from coaching.training_summary import weekly_training_summary
from .common import CoachView, StudentView, success
from .serializers import course_data, booking_data, wallets, plan_data, student_data
from .lessons import history_data

def expiring_credits(today):
    deadline = today + timedelta(days=7)
    candidates = CreditEntry.objects.filter(
        entry_type='purchase', expires_on__range=(today, deadline),
    ).order_by().values('student_id')
    entries = CreditEntry.objects.filter(student_id__in=candidates).select_related('student').prefetch_related(
        'corrections', 'course_adjustments',
    ).order_by('created_at', 'id')
    grouped = defaultdict(list)
    for entry in entries:
        grouped[(entry.student_id, entry.kind)].append(entry)
    expiring = []
    for ledger in grouped.values():
        for lot in remaining_lots(ledger):
            entry = lot['entry']
            if lot['units'] > 0 and entry.expires_on and today <= entry.expires_on <= deadline:
                expiring.append({'student': student_data(entry.student), 'kind': entry.kind,
                                 'expires_on': entry.expires_on.isoformat(), 'units': lot['units']})
    return sorted(expiring, key=lambda item: (item['expires_on'], item['student']['id'], item['kind']))


def dashboard_course(item):
    return {**course_data(item), 'student_names': [booking.student.name for booking in item.active_bookings]}


class CoachDashboardView(CoachView):
    def get(self, request):
        today = timezone.localdate()
        active_bookings = Booking.objects.exclude(status='cancelled').select_related('student').order_by('id')
        courses = Session.objects.filter(cancelled=False).annotate(occupied=Count('bookings',filter=~Q(bookings__status='cancelled'))).prefetch_related(Prefetch('bookings',queryset=active_bookings,to_attr='active_bookings'))
        sessions = courses.filter(start__date=today)
        next_session = courses.filter(start__gt=timezone.now()).first()
        pending = Submission.objects.filter(submitted_at__isnull=False,reviewed_at__isnull=True).select_related('plan__student').order_by('submitted_at','id')
        occupied = Session.objects.filter(pk=OuterRef('session_id')).annotate(total=Count('bookings',filter=~Q(bookings__status='cancelled'))).values('total')
        unconfirmed = Booking.objects.filter(status='booked',session__start__lte=timezone.now(),session__cancelled=False).select_related('student','session').annotate(session_occupied=Subquery(occupied)).order_by('session__start','id')
        unconfirmed_items = list(unconfirmed.prefetch_related('corrections')[:10])
        for item in unconfirmed_items:
            item.session.occupied = item.session_occupied
        return success({'today':today.isoformat(),'student_count':Student.objects.count(),
            'booking_count':Booking.objects.filter(session__start__date=today).exclude(status='cancelled').count(),
            'sessions':[dashboard_course(item) for item in sessions], 'next_session':dashboard_course(next_session) if next_session else None,
            'expiring':expiring_credits(today), 'pending_count':pending.count(),
            'pending':[{'submission_id':item.id,'plan_id':item.plan_id,'student_name':item.plan.student.name,'title':item.plan.title} for item in pending[:5]],
            'unconfirmed_count':unconfirmed.count(),'unconfirmed':[booking_data(item,True) for item in unconfirmed_items],
            'recorded_today':DirectLesson.objects.filter(occurred_on=today,void_correction__isnull=True).count()+Booking.objects.filter(status='completed',session__start__date=today).count(),
            'recent_lessons':history_data(request,limit=5)['items']})

class StudentDashboardView(StudentView):
    def get(self, request):
        student = request.student
        upcoming = student.bookings.filter(status='booked',session__end__gt=timezone.now()).select_related('session').order_by('session__start')[:3]
        plans = student.plans.filter(Q(submission__isnull=True)|Q(submission__submitted_at__isnull=True)).select_related('submission')[:4]
        feedback = Submission.objects.filter(plan__student=student,reviewed_at__isnull=False).select_related('plan').order_by('-reviewed_at','-id').first()
        return success({'today':timezone.localdate().isoformat(),'student':student_data(student),'wallets':wallets(student),
            'upcoming':[booking_data(item) for item in upcoming], 'plans':[plan_data(item) for item in plans],
            'week':weekly_training_summary(student,'current',include_dates=True),
            'latest_feedback':{'plan_id':feedback.plan_id,'title':feedback.plan.title,'feedback':feedback.feedback,'reviewed_at':feedback.reviewed_at.isoformat()} if feedback else None,
            'completed_count':student.bookings.filter(status='completed').count()+student.direct_lessons.filter(void_correction__isnull=True).count(),
            'recent_lessons':history_data(request,student,limit=3)['items']})
