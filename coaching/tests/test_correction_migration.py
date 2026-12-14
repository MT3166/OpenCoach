import uuid
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase
from django.utils import timezone


class CorrectionMigrationTests(TransactionTestCase):
    def test_existing_sources_and_training_survive(self):
        executor=MigrationExecutor(connection)
        old_target=[('coaching','0002_direct_lesson')]
        executor.migrate(old_target)
        try:
            old=executor.loader.project_state(old_target).apps
            User=old.get_model('auth','User')
            Student=old.get_model('coaching','Student')
            Direct=old.get_model('coaching','DirectLesson')
            Credit=old.get_model('coaching','CreditEntry')
            actor=User.objects.create(username='migration-correction-coach',is_staff=True)
            student=Student.objects.create(name='迁移更正学员')
            entry=Credit.objects.create(student=student,kind='private',entry_type='purchase',units=3,operation_key=uuid.uuid4())
            lesson=Direct.objects.create(student=student,kind='private',occurred_on=timezone.localdate(),
                note='原始总结',exercises=[{'name':'划船','weight':'9.5'}],operation_key=uuid.uuid4(),created_by=actor)
            charge=Credit.objects.create(student=student,kind='private',entry_type='consume',units=1,direct_lesson=lesson)
            expected=(entry.pk,lesson.pk,charge.pk)
        finally:
            executor=MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes('coaching'))
        from coaching.models import CourseCorrection, CreditEntry, DirectLesson, Student
        from coaching.booking import balances
        self.assertEqual(CourseCorrection.objects.count(),0)
        self.assertEqual(CreditEntry.objects.get(pk=expected[0]).units,3)
        self.assertEqual(DirectLesson.objects.get(pk=expected[1]).exercises,[{'name':'划船','weight':'9.5'}])
        self.assertEqual(CreditEntry.objects.get(pk=expected[2]).direct_lesson_id,expected[1])
        self.assertEqual(balances(Student.objects.get(pk=student.pk),'private')['remaining'],2)
        with connection.cursor() as cursor:
            cursor.execute('PRAGMA foreign_key_check')
            self.assertEqual(cursor.fetchall(),[])
