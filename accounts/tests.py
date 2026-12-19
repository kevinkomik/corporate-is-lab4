"""Тесты своей модели пользователя."""

from django.contrib.auth import get_user_model
from django.test import TestCase

from employees.models import Employee, Department

User = get_user_model()


class UserModelTests(TestCase):
    def test_create_user(self):
        user = User.objects.create_user(username="worker", password="secret12345")
        self.assertEqual(user.username, "worker")
        self.assertTrue(user.check_password("secret12345"))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_create_superuser(self):
        admin = User.objects.create_superuser(
            username="admin", password="admin12345", email="admin@example.com"
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)

    def test_user_can_be_linked_to_employee(self):
        """Учётка привязывается к карточке сотрудника — видно, из какого он отдела."""
        department = Department.objects.create(name="Разработка")
        employee = Employee.objects.create(
            full_name="Иван Петров",
            position="Программист",
            hired_at="2026-02-01",
            department=department,
        )
        user = User.objects.create_user(username="petrov", password="secret12345")
        user.employee = employee
        user.save()

        user.refresh_from_db()
        self.assertEqual(user.employee, employee)
        self.assertEqual(user.employee.department.name, "Разработка")

    def test_employee_link_is_optional(self):
        user = User.objects.create_user(username="nobody", password="secret12345")
        self.assertIsNone(user.employee)

    def test_two_users_cannot_share_one_employee(self):
        employee = Employee.objects.create(
            full_name="Один Сотрудник", position="Тест", hired_at="2026-01-01"
        )
        first = User.objects.create_user(username="first", password="secret12345")
        first.employee = employee
        first.save()

        second = User.objects.create_user(username="second", password="secret12345")
        second.employee = employee
        with self.assertRaises(Exception):
            second.save()

    def test_deleting_employee_unlinks_user(self):
        """Связь стоит на SET_NULL: удаление сотрудника не должно ломать учётку."""
        employee = Employee.objects.create(
            full_name="Увольняемый", position="Тест", hired_at="2026-01-01"
        )
        user = User.objects.create_user(username="leaver", password="secret12345")
        user.employee = employee
        user.save()

        employee.delete()
        user.refresh_from_db()
        self.assertIsNone(user.employee)
