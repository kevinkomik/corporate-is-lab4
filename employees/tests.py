"""Тесты моделей и REST API сотрудников и отделов."""

from django.test import TestCase
from rest_framework.test import APIClient

from .models import Employee, Department


class DepartmentModelTests(TestCase):
    def test_str_returns_name(self):
        department = Department.objects.create(name="Отдел продаж")
        self.assertEqual(str(department), "Отдел продаж")

    def test_name_is_unique(self):
        Department.objects.create(name="Бухгалтерия")
        with self.assertRaises(Exception):
            Department.objects.create(name="Бухгалтерия")

    def test_description_may_be_empty(self):
        department = Department.objects.create(name="Логистика")
        self.assertEqual(department.description, "")


class EmployeeModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.department = Department.objects.create(name="Разработка")
        cls.employee = Employee.objects.create(
            full_name="Иван Петров",
            position="Программист",
            hired_at="2026-02-01",
            department=cls.department,
        )

    def test_str_returns_full_name(self):
        self.assertEqual(str(self.employee), "Иван Петров")

    def test_employee_is_linked_to_department(self):
        self.assertEqual(self.employee.department, self.department)

    def test_department_may_be_empty(self):
        employee = Employee.objects.create(
            full_name="Без отдела", position="Стажёр", hired_at="2026-03-01"
        )
        self.assertIsNone(employee.department)

    def test_related_name_gives_department_employees(self):
        self.assertIn(self.employee, self.department.employees.all())


class EmployeeApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.department = Department.objects.create(name="Поддержка")
        cls.employee = Employee.objects.create(
            full_name="Мария Смирнова",
            position="Оператор",
            hired_at="2026-01-20",
            department=cls.department,
        )

    def setUp(self):
        self.client = APIClient()

    def test_list_returns_employees(self):
        response = self.client.get("/api/employees/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)

    def test_list_contains_department_name(self):
        """Название отдела приходит тем же запросом — клиенту не нужен второй."""
        response = self.client.get("/api/employees/")
        self.assertEqual(response.json()[0]["department_name"], "Поддержка")

    def test_detail_returns_employee(self):
        response = self.client.get(f"/api/employees/{self.employee.pk}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["full_name"], "Мария Смирнова")

    def test_create_employee(self):
        response = self.client.post(
            "/api/employees/",
            {
                "full_name": "Новый Сотрудник",
                "position": "Тестировщик",
                "hired_at": "2026-04-01",
                "department": self.department.pk,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(Employee.objects.filter(full_name="Новый Сотрудник").exists())

    def test_update_employee(self):
        response = self.client.patch(
            f"/api/employees/{self.employee.pk}/",
            {"position": "Старший оператор"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.position, "Старший оператор")

    def test_delete_employee(self):
        response = self.client.delete(f"/api/employees/{self.employee.pk}/")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Employee.objects.filter(pk=self.employee.pk).exists())

    def test_deleted_employee_is_not_found(self):
        self.employee.delete()
        response = self.client.get(f"/api/employees/{self.employee.pk}/")
        self.assertEqual(response.status_code, 404)


class DepartmentApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.department = Department.objects.create(name="Отдел продаж")

    def setUp(self):
        self.client = APIClient()

    def test_list_departments(self):
        response = self.client.get("/api/departments/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)

    def test_create_department(self):
        response = self.client.post(
            "/api/departments/", {"name": "Новый отдел", "description": "Описание"}, format="json"
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(Department.objects.filter(name="Новый отдел").exists())

    def test_employee_count_decreases_after_delete(self):
        Employee.objects.create(
            full_name="Временный", position="Тест", hired_at="2026-01-01", department=self.department
        )
        self.assertEqual(self.department.employees.count(), 1)
        Employee.objects.all().delete()
        self.assertEqual(self.department.employees.count(), 0)
