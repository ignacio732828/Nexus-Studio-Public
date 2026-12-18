# ADR-002: Precondiciones de presupuesto separadas de ejecución

- Estado: Aceptada
- Contexto: la interfaz necesita mostrar evaluaciones presupuestarias antes de que exista un ejecutor seguro; una decisión persistida puede quedar desactualizada.
- Decisión: `preconditions_met` describe una evaluación; `execution_authorized` permanece falso y la admisión rechaza. Una futura operación deberá revalidar identidad, cuenta activa, snapshot/frescura, proveedor, reserva, concurrencia y permisos inmediatamente antes de operar.
- Consecuencias: dashboard y CLI pueden informar estado sin sugerir que se permitió inferencia. No se guarda un permiso reutilizable como ticket.
