"""Renderizar con manage.py shell, sin consultar pagos reales."""
from datetime import date

from django.template.loader import render_to_string

from django.forms import HiddenInput

from finanzas.forms import PaymentForm
from finanzas.models import PaymentPlan
from personas.models import Organizacion, Persona
from personas.views import _estilizar_formulario_pago_profesor

form = PaymentForm(organizaciones=Organizacion.objects.none(), personas=Persona.objects.none(),
                   planes=PaymentPlan.objects.none())
form.fields["organizacion"].widget = HiddenInput()
form.fields["persona"].choices = [(1, "Valentina del Carmen Fernández González")]
_estilizar_formulario_pago_profesor(form)

pagos = [
    {"pk": i, "persona": nombre, "fecha_pago": date(2026, 12, 20 - i),
     "monto_total": monto, "get_metodo_pago_display": metodo,
     "registrado_por_id": actor, "revertido_en": i == 2}
    for i, (nombre, monto, metodo, actor) in enumerate([
        ("Valentina del Carmen Fernández González", 125000, "Transferencia", 1),
        ("Martín Soto", 35000, "Efectivo", 2),
        ("Camila Torres", 18000, "Tarjeta", 1),
        ("Isabel Rojas", 45000, "Transferencia", 1),
    ])
]
print(render_to_string("personas/mis_cobros.html", {
    "personas_pago_profesor": [1], "form_pago_profesor": form,
    "filtros_cobros": {
        "planes": [("1", "Mensual"), ("sin_plan", "Sin plan")],
        "montos": [(str(m), m) for m in sorted({p["monto_total"] for p in pagos})],
        "ordenes": [("fecha_desc", "Fecha · más recientes")],
    },
    "pagos_docente": pagos, "puede_registrar_pago_profesor": True,
    "organizacion_pago_profesor": {"nombre": "Escuela de ejemplo"},
    "request": {"user": {"pk": 1}},
}))
