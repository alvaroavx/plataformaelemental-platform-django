from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from asistencias.models import Asistencia, Disciplina, SesionClase
from finanzas.models import Payment, PaymentPlan
from personas.models import Organizacion, Persona, PersonaRol, Rol


class ReconocimientosTests(TestCase):
    def setUp(self):
        self.url = reverse("reconocimientos")
        self.org = Organizacion.objects.create(nombre="Gala sintética", rut="gala-test-a")
        self.otra = Organizacion.objects.create(nombre="Otra organización", rut="gala-test-b")
        self.user = get_user_model().objects.create_user("prueba_gala_admin", is_staff=True)
        titular = Persona.objects.create(nombres="Admin", apellidos="Gala", user=self.user)
        rol, _ = Rol.objects.get_or_create(codigo="ADMIN", defaults={"nombre": "Admin gala"})
        self.asignacion = PersonaRol.objects.create(persona=titular, rol=rol, organizacion=self.org)
        self.client.force_login(self.user)

    def test_alcance_y_acceso_directo(self):
        self.assertEqual(self.client.get(self.url, {"organizacion": self.otra.pk}).status_code, 403)
        self.asignacion.delete()
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_empates_talleres_planes_y_rango(self):
        fecha = date(2026, 3, 1)
        ana = Persona.objects.create(nombres="Alumna A", apellidos="Gala")
        bea = Persona.objects.create(nombres="Alumna B", apellidos="Gala")
        for org, nombre, personas, dia, estado in [
            (self.org, "Danza", [ana, bea], fecha, "completada"),
            (self.org, "Acrobacia", [ana], fecha, "completada"),
            (self.org, "Cancelado", [bea], fecha, "cancelada"),
            (self.org, "Fuera de fecha", [bea], date(2026, 3, 2), "completada"),
            (self.otra, "Otra sede", [bea], fecha, "completada"),
        ]:
            taller = Disciplina.objects.create(organizacion=org, nombre=nombre)
            sesion = SesionClase.objects.create(disciplina=taller, fecha=dia, estado=estado)
            for alumna in personas:
                Asistencia.objects.create(sesion=sesion, persona=alumna)
        plan = PaymentPlan.objects.create(organizacion=self.org, nombre="Plan gala", precio=1000)
        for persona, reversa in [(ana, None), (bea, timezone.now())]:
            Payment.objects.create(persona=persona, organizacion=self.org, plan=plan, fecha_pago=fecha,
                                   revertido_en=reversa)
        respuesta = self.client.get(self.url, {"desde": fecha, "hasta": fecha})
        self.assertEqual(respuesta.status_code, 200)
        for _, _, ganadores in respuesta.context["premios"]:
            self.assertEqual([g["persona_id"] for g in ganadores[0]["filas"]], [ana.pk])
        talleres = {taller: ganadores for _, taller, ganadores in respuesta.context["talleres"]}
        self.assertEqual(set(talleres), {"Danza", "Acrobacia"})
        self.assertEqual(len(talleres["Danza"][0]["filas"]), 2)
        self.assertEqual(respuesta.context["actividad"]["asistencias"], 3)
        invalida = self.client.get(self.url, {"desde": "2026-03-02", "hasta": fecha})
        self.assertContains(invalida, "La fecha final")
        self.assertNotContains(invalida, "Alumna A")

    def test_cinco_puestos_con_empate_en_el_quinto(self):
        from plataformaelemental.reconocimientos import cinco_lugares

        lugares = cinco_lugares([{"total": n} for n in [10, 9, 8, 7, 5, 5, 3]])
        self.assertEqual([l["total"] for l in lugares], [10, 9, 8, 7, 5])
        self.assertEqual(len(lugares[-1]["filas"]), 2)
