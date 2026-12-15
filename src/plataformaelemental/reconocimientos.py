from itertools import groupby

from django.db.models import Count, Q, Sum

from asistencias.models import Asistencia, SesionClase
from finanzas.models import AttendanceConsumption, Payment, Transaction
from personas.models import Organizacion
from personas.permissions import ROL_ADMIN, normalizar_codigo_rol


def organizaciones_administradas(user):
    if user.is_superuser:
        return Organizacion.objects.all()
    persona = getattr(user, "persona", None)
    if not persona:
        return Organizacion.objects.none()
    roles = persona.roles.filter(activo=True).values_list("organizacion_id", "rol__codigo")
    return Organizacion.objects.filter(pk__in=[
        org for org, codigo in roles if normalizar_codigo_rol(codigo) == ROL_ADMIN
    ])


def primeros(filas):
    filas = list(filas)
    if not filas:
        return []
    maximo = filas[0]["total"]
    return [fila for fila in filas if fila["total"] == maximo]


def ranking(registros, medida, *grupos):
    return registros.values(*grupos, "persona_id", "persona__nombres", "persona__apellidos").annotate(
        total=medida
    ).order_by(*grupos, "-total", "persona__apellidos", "persona__nombres", "persona_id")


def resumen_reconocimientos(organizaciones, periodo):
    def filtrar(registros, campo):
        return registros.filter(**{f"{campo}__{k}": v for k, v in periodo.items()})

    sesiones = filtrar(SesionClase.objects.filter(disciplina__organizacion__in=organizaciones), "fecha")
    sesiones = sesiones.exclude(estado=SesionClase.Estado.CANCELADA)
    marcas = Asistencia.objects.filter(sesion__in=sesiones)
    presentes = marcas.filter(estado=Asistencia.Estado.PRESENTE)
    pagos = filtrar(Payment.objects.filter(organizacion__in=organizaciones, revertido_en=None), "fecha_pago")
    planes = pagos.filter(plan__isnull=False, monto_total__gt=0)
    caja = filtrar(Transaction.objects.filter(organizacion__in=organizaciones), "fecha")
    grupos = ("sesion__disciplina__organizacion__nombre", "sesion__disciplina__nombre", "sesion__disciplina_id")
    por_taller = ranking(presentes, Count("pk"), *grupos)
    return {
        "premios": [
            ("Más clases asistidas", "clases", primeros(ranking(presentes, Count("pk")))),
            ("Más talleres diferentes", "talleres", primeros(ranking(presentes, Count("sesion__disciplina", distinct=True)))),
            ("Más planes pagados", "planes", primeros(ranking(planes, Count("pk")))),
        ],
        "talleres": [(org, taller, primeros(filas)) for (org, taller, _), filas in
                     groupby(por_taller, lambda f: tuple(f[c] for c in grupos))],
        "actividad": presentes.aggregate(asistencias=Count("pk"), alumnos=Count("persona", distinct=True),
                                        talleres=Count("sesion__disciplina", distinct=True)),
        "sesiones": sesiones.aggregate(
            cerradas=Count("pk", distinct=True, filter=Q(estado=SesionClase.Estado.COMPLETADA)),
            profesores=Count("profesores", distinct=True),
        ),
        "marcas": marcas.aggregate(
            ausentes=Count("pk", filter=Q(estado=Asistencia.Estado.AUSENTE)),
            justificadas=Count("pk", filter=Q(estado=Asistencia.Estado.JUSTIFICADA)),
        ),
        "deuda": AttendanceConsumption.objects.filter(asistencia__in=presentes, estado=AttendanceConsumption.Estado.DEUDA).count(),
        "pagos": pagos.aggregate(cantidad=Count("pk"), monto=Sum("monto_total", default=0)),
        "planes": planes.count(),
        "caja": caja.aggregate(ingresos=Sum("monto", filter=Q(tipo=Transaction.Tipo.INGRESO), default=0),
                              egresos=Sum("monto", filter=Q(tipo=Transaction.Tipo.EGRESO), default=0)),
    }
