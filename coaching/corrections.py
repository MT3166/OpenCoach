"""有目标的课务更正：保留原账目，所有状态与差额原子提交。"""
from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from .booking import require_coach, operation_uuid, balances
from .errors import DomainError
from .models import Booking, CourseCorrection, CreditEntry, DirectLesson
from .credits import allocation, original_purchase, purchase_for_charge

CHARGED = {'completed','no_show_charged'}
PROCESSED = CHARGED | {'no_show_waived'}

def require_corrections_enabled():
    if not getattr(settings,'OPENCOACH_CORRECTIONS_ENABLED',False):
        raise DomainError('更正功能暂未开放，请联系维护人员')

def clean_reason(reason):
    if not isinstance(reason,str) or not 1 <= len(reason.strip()) <= 500:
        raise DomainError('请填写1—500字的更正原因')
    return reason.strip()

def intent(actor, action, reason, key, **fields):
    require_coach(actor)
    require_corrections_enabled()
    return dict(created_by_id=actor.id,action=action,reason=clean_reason(reason),
                operation_key=operation_uuid(key),**fields)

def retry(data):
    old=CourseCorrection.objects.filter(operation_key=data['operation_key']).first()
    if old and any(getattr(old,key)!=value for key,value in data.items()):
        raise DomainError('操作标识已用于其他更正，请先核对更正历史')
    return old

def check_revision(revision, events):
    if type(revision) is not int or revision < 0 or revision != events.count():
        raise DomainError('记录已变化，请刷新后核对再更正')

def correct_purchase(entry_id, actor, units, reason, operation_key, expected_revision):
    data=intent(actor,'purchase_units',reason,operation_key,purchase_entry_id=entry_id,
                after_units=units,expected_revision=expected_revision)
    if type(units) is not int or not 0 <= units <= 10000 or type(expected_revision) is not int:
        raise DomainError('正确次数须为0—10000的整数，并使用最新记录')
    with transaction.atomic():
        old=retry(data)
        if old:
            return old
        entry=get_object_or_404(CreditEntry.objects.select_related('student'),pk=entry_id)
        if entry.entry_type!='purchase':
            raise DomainError('只能更正实际购买的课时录入')
        check_revision(expected_revision,entry.corrections)
        current=entry.units+(entry.corrections.aggregate(total=Sum('delta'))['total'] or 0)
        delta=units-current
        if not delta:
            raise DomainError('正确次数与当前次数相同，无需更正')
        batches,_,_,holds=allocation(entry.student,entry.kind)
        lot=next(row for row in batches if row['entry'].pk==entry.pk)
        if lot['units']+delta < 0:
            raise DomainError('更正后课时不足以覆盖已消耗和预约预占，请先核对相关课程')
        event=CourseCorrection.objects.create(**data,before_units=current,delta=delta)
        if not holds.keys() <= allocation(entry.student,entry.kind)[3].keys():
            raise DomainError('更正后课时不足以覆盖已消耗和预约预占，请先核对相关课程')
        return event

def void_direct_lesson(lesson_id, actor, reason, operation_key):
    data=intent(actor,'direct_void',reason,operation_key,direct_lesson_id=lesson_id)
    with transaction.atomic():
        old=retry(data)
        if old:
            return old
        lesson=get_object_or_404(DirectLesson,pk=lesson_id)
        if CourseCorrection.objects.filter(direct_lesson=lesson).exists():
            raise DomainError('这次记课已作废，课时已恢复')
        charge=CreditEntry.objects.filter(direct_lesson=lesson).first()
        if not charge or (charge.student_id,charge.kind)!=(lesson.student_id,lesson.kind):
            raise DomainError('原消课记录异常，请先核对账目')
        return CourseCorrection.objects.create(**data,delta=1,credit_purchase=original_purchase(charge))

def correct_booking_outcome(booking_id, actor, outcome, reason, operation_key,
                            expected_status, expected_revision):
    data=intent(actor,'booking_outcome',reason,operation_key,booking_id=booking_id,
                after_status=outcome,before_status=expected_status,expected_revision=expected_revision)
    if outcome not in PROCESSED | {'cancelled'} or type(expected_revision) is not int:
        raise DomainError('请选择有效的更正结果并使用最新记录')
    with transaction.atomic():
        old=retry(data)
        if old:
            return old
        item=get_object_or_404(Booking.objects.select_related('student','session'),pk=booking_id)
        check_revision(expected_revision,item.corrections)
        if item.status!=expected_status:
            raise DomainError('出勤已变化，请刷新后核对再更正')
        if item.status not in PROCESSED or outcome==item.status:
            raise DomainError('只能更正已处理的出勤结果，不能恢复已取消预约')
        if item.session.cancelled and outcome!='cancelled':
            raise DomainError('整堂课程已取消，不能恢复出勤或消课')
        charge=CreditEntry.objects.filter(booking=item).first()
        adjustment=item.corrections.aggregate(total=Sum('delta'))['total'] or 0
        if (int(charge is not None)-adjustment != int(item.status in CHARGED)
                or (charge and (charge.student_id,charge.kind)!=(item.student_id,item.session.kind))):
            raise DomainError('原消课记录异常，请先核对账目')
        delta=0;purchase=None
        if item.status in CHARGED and outcome not in CHARGED:
            delta=1
            debit=item.corrections.filter(delta=-1).order_by('-created_at','-pk').first()
            purchase=debit.credit_purchase if debit else original_purchase(charge)
        elif item.status not in CHARGED and outcome in CHARGED:
            if balances(item.student,item.session.kind)['available'] < 1:
                raise DomainError('可用课时不足，请先核对其他预约预占或录入续课')
            if charge:
                delta=-1
                purchase=purchase_for_charge(item.student,item.session.kind)
            else:
                CreditEntry.objects.create(student=item.student,kind=item.session.kind,
                    entry_type='consume',units=1,booking=item,purchase=purchase_for_charge(item.student,item.session.kind))
        item.status=outcome
        item.save(update_fields=['status'])
        return CourseCorrection.objects.create(**data,delta=delta,credit_purchase=purchase)
