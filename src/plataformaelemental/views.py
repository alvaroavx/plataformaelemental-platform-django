from django.contrib.auth.decorators import login_required
from django import forms
from django.core.exceptions import PermissionDenied
from django.shortcuts import render

from .context import nav_context, organizacion_desde_request, resolver_periodo
from .reconocimientos import organizaciones_administradas, resumen_reconocimientos
from .dashboard import construir_dashboard_general, construir_detalle_metrica


@login_required
def elemental_apps(request):
    context = nav_context(request)
    organizacion = organizacion_desde_request(request)
    context.update(construir_dashboard_general(request, organizacion=organizacion))
    administradas = organizaciones_administradas(request.user)
    if organizacion:
        administradas = administradas.filter(pk=organizacion.pk)
    context["ver_reconocimientos"] = request.user.is_superuser or administradas.exists()
    return render(request, "plataformaelemental/elemental_apps.html", context)


@login_required
def detalle_metrica(request, metrica):
    context = nav_context(request)
    organizacion = organizacion_desde_request(request)
    context.update(construir_detalle_metrica(request, metrica=metrica, organizacion=organizacion))
    return render(request, "plataformaelemental/detalle_metrica.html", context)


class RangoReconocimientos(forms.Form):
    desde = forms.DateField(widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}))
    hasta = forms.DateField(widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}))

    def clean(self):
        datos = super().clean()
        if datos.get("desde") and datos.get("hasta") and datos["desde"] > datos["hasta"]:
            raise forms.ValidationError("La fecha final debe ser igual o posterior a la inicial.")
        return datos


@login_required
def reconocimientos(request):
    organizaciones = organizaciones_administradas(request.user)
    seleccion = request.GET.get("organizacion", "")
    alcance = organizaciones
    if seleccion.lower() not in {"", "todos", "todas"}:
        if not seleccion.isascii() or not seleccion.isdecimal() or len(seleccion) > 18:
            raise PermissionDenied
        alcance = organizaciones.filter(pk=int(seleccion))
        if not alcance.exists():
            raise PermissionDenied
    elif not request.user.is_superuser and not organizaciones.exists():
        raise PermissionDenied

    globales = resolver_periodo(request)
    anio = globales["anio"]
    mes = globales["mes"] if "periodo_mes" in request.GET else None
    periodo = {k: v for k, v in (("year", anio), ("month", mes)) if v}
    personalizado = "desde" in request.GET or "hasta" in request.GET
    form = RangoReconocimientos(request.GET if personalizado else None)
    context = nav_context(request)
    context.update(organizaciones_global=organizaciones, rango=form, periodo_mes=str(mes or "todos"))
    if personalizado and form.is_valid():
        desde, hasta = form.cleaned_data["desde"], form.cleaned_data["hasta"]
        periodo = {"range": (desde, hasta)}
        context["periodo_descripcion_corta"] = f"{desde:%d/%m/%Y} – {hasta:%d/%m/%Y}"
    elif mes is None and anio:
        context["periodo_descripcion_corta"] = f"Año {anio}"
    if not personalizado or not form.errors:
        context.update(resumen_reconocimientos(alcance, periodo))
    return render(request, "plataformaelemental/reconocimientos.html", context)
