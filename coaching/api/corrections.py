from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from coaching import corrections
from coaching.models import CourseCorrection, CreditEntry
from .common import CoachView, InputSerializer, StrictIntegerField, validated, success
from .serializers import correction_data, credit_data, lesson_data, booking_data, wallets

class ReasonInput(InputSerializer):
    reason=serializers.CharField(min_length=1,max_length=500)
    operation_key=serializers.UUIDField()

class PurchaseInput(ReasonInput):
    units=StrictIntegerField(min_value=0,max_value=10000)
    expected_revision=StrictIntegerField(min_value=0)

class OutcomeInput(ReasonInput):
    outcome=serializers.ChoiceField(choices=['completed','no_show_charged','no_show_waived','cancelled'])
    expected_status=serializers.ChoiceField(choices=['completed','no_show_charged','no_show_waived'])
    expected_revision=StrictIntegerField(min_value=0)

def result(event, old, student, target):
    return success({'correction':correction_data(event),'wallets':wallets(student),'target':target},200 if old else 201)

class PurchaseCorrectionView(CoachView):
    def get(self,request,pk,entry_id):
        entry=get_object_or_404(CreditEntry.objects.select_related('student'),pk=entry_id,student_id=pk,entry_type='purchase')
        return success({'target':credit_data(entry),'wallets':wallets(entry.student)})
    def post(self,request,pk,entry_id):
        corrections.require_corrections_enabled()
        data=validated(PurchaseInput,request)
        with transaction.atomic():
            entry=get_object_or_404(CreditEntry.objects.select_related('student'),pk=entry_id,student_id=pk,entry_type='purchase')
            old=CourseCorrection.objects.filter(operation_key=data['operation_key']).exists()
            event=corrections.correct_purchase(entry.id,request.user,**data)
            return result(event,old,entry.student,credit_data(entry))

class DirectVoidView(CoachView):
    def post(self,request,pk):
        corrections.require_corrections_enabled()
        data=validated(ReasonInput,request)
        with transaction.atomic():
            old=CourseCorrection.objects.filter(operation_key=data['operation_key']).exists()
            event=corrections.void_direct_lesson(pk,request.user,**data)
            return result(event,old,event.direct_lesson.student,lesson_data(event.direct_lesson,'direct'))

class BookingCorrectionView(CoachView):
    def post(self,request,pk):
        corrections.require_corrections_enabled()
        data=validated(OutcomeInput,request)
        with transaction.atomic():
            old=CourseCorrection.objects.filter(operation_key=data['operation_key']).exists()
            event=corrections.correct_booking_outcome(pk,request.user,**data)
            return result(event,old,event.booking.student,booking_data(event.booking,True))
