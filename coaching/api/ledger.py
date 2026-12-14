from django.db.models import Q, Value, CharField
from coaching.models import CourseCorrection, Kind
from .common import query_choice, query_int
from .serializers import credit_data, correction_credit_data

def ledger_data(request, student):
    entries=student.credits.all()
    events=CourseCorrection.objects.filter(Q(purchase_entry__student=student)
        | Q(direct_lesson__student=student) | Q(booking__student=student))
    kind=query_choice(request,'kind',Kind.values)
    if kind:
        entries=entries.filter(kind=kind)
        events=events.filter(Q(purchase_entry__kind=kind)|Q(direct_lesson__kind=kind)|Q(booking__session__kind=kind))
    a=entries.order_by().annotate(source=Value('entry',output_field=CharField())).values('pk','created_at','source')
    b=events.order_by().annotate(source=Value('correction',output_field=CharField())).values('pk','created_at','source')
    combined=a.union(b).order_by('-created_at','source','-pk')
    page=query_int(request,'page',1); size=query_int(request,'page_size',30,maximum=100)
    rows=list(combined[(page-1)*size:page*size])
    originals={x.pk:x for x in entries.filter(pk__in=[r['pk'] for r in rows if r['source']=='entry'])
        .select_related('booking__session','direct_lesson').prefetch_related('corrections')}
    corrections={x.pk:x for x in events.filter(pk__in=[r['pk'] for r in rows if r['source']=='correction'])
        .select_related('purchase_entry','direct_lesson','booking__session')}
    items=[credit_data(originals[r['pk']]) if r['source']=='entry' else correction_credit_data(corrections[r['pk']]) for r in rows]
    return {'items':items,'pagination':{'page':page,'page_size':size,'total':combined.count()}}
