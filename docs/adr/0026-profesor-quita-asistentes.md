# ADR-0026 · El profesor puede quitar asistentes de sus sesiones

- Estado: aceptada
- Fecha: 2026-11-23
- Decisor: Álvaro

Un profesor que agrega por error a un alumno necesita corregir la lista de su
clase. Esta decisión amplía la gestión de asistencia propia del
[ADR 0019](0019-asistencia-propia-del-profesor.md).

La capacidad de gestionar asistencia propia permite quitar asistentes de
sesiones asignadas. El servidor comprueba la sesión y limita la eliminación a
esa asistencia. La operación queda auditada y elimina el consumo asociado.
El pago y la matrícula se conservan.

Administración conserva la liberación y la reversa. Las asistencias con
historial de liberación requieren intervención administrativa porque la
eliminación de la asistencia también eliminaría ese historial.

Se conserva una sola capacidad para agregar y quitar asistentes. Conceder
administración de sesiones daría acceso a cambios de estado y otras operaciones
fuera del alcance docente. Revisar la decisión si una organización necesita
habilitar el alta de asistentes sin permitir correcciones de la lista.
