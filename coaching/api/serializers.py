from datetime import timedelta
from django.conf import settings
from django.utils import timezone
from coaching.models import Kind
from coaching.credits import wallet

def student_data(item):
    return {'id':item.id,'name':item.name,'registered':bool(item.user_id)}

def wallets(student):
    return [{'kind':kind,'label':label,**wallet(student,kind)} for kind,label in Kind.choices]

def course_data(item):
    occupied = getattr(item,'occupied',None)
    if occupied is None:
        occupied = item.bookings.exclude(status='cancelled').count()
    return {'id':item.id,'title':item.title,'kind':item.kind,'start':item.start.isoformat(),
            'end':item.end.isoformat(),'location':item.location,'capacity':item.capacity,
            'occupied':occupied,'slots_left':item.capacity-occupied,'cancelled':item.cancelled,
            'my_booking_id':getattr(item,'my_booking_id',None),
            'my_waitlist_id':getattr(item,'my_waitlist_id',None)}

def booking_data(item, coach=False, include_record=False):
    corrections=[correction_data(row) for row in item.corrections.all()]
    data = {'id':item.id,'status':item.status,'session':course_data(item.session),
            'correction_revision':len(corrections),'corrections':corrections,
            'can_cancel':item.status=='booked' and timezone.now() <= item.session.start-timedelta(hours=12),
            'can_finish':item.status=='booked' and item.session.start <= timezone.now() and not item.session.cancelled}
    if coach:
        data['student'] = student_data(item.student)
    else:
        data['session']['my_booking_id'] = item.id
    if include_record:
        data['record'] = record_data(getattr(item, 'record', None))
    return data

def record_data(item):
    if not item:
        return None
    return {'id':item.id,'booking_id':item.booking_id,'exercises':item.exercises,
            'note':item.note,'updated_at':item.updated_at.isoformat()}

def lesson_data(item, source):
    record = getattr(item,'record',None) if source=='booking' else item
    correction=getattr(item,'void_correction',None) if source=='direct' else None
    return {'source':source,'id':item.id,'student':student_data(item.student),
            'title':item.session.title if source=='booking' else None,
            'status':'voided' if correction else 'active',
            'corrections':[correction_data(correction)] if correction else
                [correction_data(row) for row in item.corrections.all()] if source=='booking' else [],
            'kind':item.session.kind if source=='booking' else item.kind,
            'occurred_on':(timezone.localdate(item.session.start) if source=='booking' else item.occurred_on).isoformat(),
            'exercises':record.exercises if record else [],'note':record.note if record else ''}

def credit_data(item):
    events=[correction_data(row) for row in item.corrections.all()]
    return {'id':item.id,'source':'entry','kind':item.kind,'entry_type':item.entry_type,'units':item.units,
            'delta':item.units if item.entry_type=='purchase' else -item.units,
            'effective_units':item.units+sum(row['delta'] for row in events) if item.entry_type=='purchase' else None,
            'correction_revision':len(events),'corrections':events,
            'booking_id':item.booking_id,'direct_lesson_id':item.direct_lesson_id,
            'created_at':item.created_at.isoformat(),
            'expires_on':item.expires_on.isoformat() if item.expires_on else None,
            'title':item.booking.session.title if item.booking_id else ('直接记课' if item.direct_lesson_id else '购买 / 续课录入')}

def correction_data(item):
    charged={'completed','no_show_charged'}
    return {'id':item.id,'action':item.action,'delta':item.delta,
            'balance_change':int(item.before_status in charged)-int(item.after_status in charged)
                if item.action=='booking_outcome' else item.delta,
            'before_units':item.before_units,'after_units':item.after_units,
            'before_status':item.before_status,'after_status':item.after_status,
            'reason':item.reason,'created_at':item.created_at.isoformat(),
            'actor_name':settings.COACH_NAME}

def correction_credit_data(item):
    target=item.purchase_entry or item.direct_lesson or item.booking
    kind=target.session.kind if item.booking_id else target.kind
    event=correction_data(item)
    return {'id':item.id,'source':'correction','kind':kind,'entry_type':'correction',
            'units':abs(item.delta),'delta':item.delta,'effective_units':None,
            'correction_revision':None,'corrections':[event],
            'booking_id':item.booking_id,'direct_lesson_id':item.direct_lesson_id,
            'created_at':item.created_at.isoformat(),'expires_on':None,
            'title':{'purchase_units':'购课次数更正','direct_void':'记课作废','booking_outcome':'出勤结果更正'}[item.action]}

def submission_data(item):
    if not item:
        return None
    return {'id':item.id,'exercises':item.exercises,'note':item.note,
            'submitted_at':item.submitted_at.isoformat() if item.submitted_at else None,
            'feedback':item.feedback,'reviewed_at':item.reviewed_at.isoformat() if item.reviewed_at else None,
            'updated_at':item.updated_at.isoformat()}

def plan_data(item, coach=False):
    submission = getattr(item,'submission',None)
    state = 'reviewed' if submission and submission.reviewed_at else 'submitted' if submission and submission.submitted_at else 'draft' if submission else 'pending'
    data = {'id':item.id,'title':item.title,'due_date':item.due_date.isoformat(),
            'source_corrections':[correction_data(row) for row in item.booking.corrections.all()] if item.booking_id else [],
            'exercises':item.exercises,'note':item.note,'booking_id':item.booking_id,
            'status':state,'submission':submission_data(submission)}
    if coach:
        data['student'] = student_data(item.student)
    return data
