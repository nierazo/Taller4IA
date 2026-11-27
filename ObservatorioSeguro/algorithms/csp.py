"""Puntos 1–3. Retroceso, consistencia de arcos y heurísticas."""
from collections import deque
from models.csp import SearchTrace, copy_domains


def backtracking_search(csp, domains=None, select_variable=None,
                        order_values=None, trace=None):
    """Punto 1: retorna {tarea: franja} o None si no hay solución.

    Entradas: csp representa el problema; domains contiene los dominios vigentes,
    reducidos por AC-3 cuando corresponde.
    csp.variables contiene los identificadores de las tareas, en orden.
    domains es {tarea: [franjas enteras]}; assignment es {tarea: franja}.
    El bloque por completar define expand(assignment).

    Tips:
    - choose(csp, assignment, domains) retorna una tarea pendiente;
      ordered(csp, x, assignment, domains) retorna sus valores en orden.
    - consistent(x, valor, assignment) retorna si el candidato es compatible
      con la asignación parcial; es el comprobador suministrado para este bloque.
    - search(nueva_asignacion) es la llamada recursiva suministrada. Recibe
      una asignación independiente y retorna una solución completa o None.
    """
    trace = trace if trace is not None else SearchTrace(False)
    domains = copy_domains(csp.domains if domains is None else domains)
    choose = select_variable or (lambda p, a, d: next(x for x in p.variables if x not in a))
    ordering = order_values or (lambda p, x, a, d: list(d[x]))

    # Registra las decisiones y los cambios de la búsqueda.
    def snapshot(assignment):
        return {x: [assignment[x]] if x in assignment else list(domains[x])
                for x in csp.variables}

    def ordered(problem, variable, assignment, current_domains):
        values = ordering(problem, variable, assignment, current_domains)
        trace.record('select', f'Elegir {variable}. Orden de valores: {values}.',
                     assignment, snapshot(assignment) if trace.enabled else domains, variable)
        return values

    def consistent(variable, value, assignment):
        current = snapshot(assignment) if trace.enabled else domains
        trace.attempt(assignment, current, variable, value)
        valid = csp.consistent(variable, value, assignment)
        if valid and trace.enabled:
            child = {**assignment, variable: value}
            trace.record('assign', f'Asignar {variable} a la franja {value}.',
                         child, snapshot(child), variable, value)
        elif not valid:
            trace.record('reject', 'El valor entra en conflicto con una tarea asignada.',
                         assignment, current, variable, value)
        return valid

    def search(assignment):
        result = expand(assignment)
        if result is None and len(assignment) < len(csp.variables):
            trace.fail(assignment, snapshot(assignment) if trace.enabled else domains)
            if assignment and trace.enabled:
                variable = next(reversed(assignment))
                parent = {x: v for x, v in assignment.items() if x != variable}
                trace.restore(parent, snapshot(parent), variable)
        return result

    # TODO: Add your code here
    def expand(assignment):
        if len(assignment) == len(csp.variables):
            return assignment

        variable = choose(csp, assignment, domains)
        for value in ordered(csp, variable, assignment, domains):
            if consistent(variable, value, assignment):
                new_assignment = {**assignment, variable: value}
                result = search(new_assignment)
                if result is not None:
                    return result
    # FIN DEL BLOQUE DEL ESTUDIANTE

    return search({})


def revise(csp, x, y, domains):
    """Punto 2: revisa X→Y modificando domains[x].

    Retorna True únicamente si cambia ese dominio; False en caso contrario.

    Tips:
    - x e y son identificadores de tareas; domains[x] y domains[y] son listas.
    - csp.compatible(x, valor_x, y, valor_y) comprueba las restricciones
      entre ese par de tareas, respetando la dirección de las precedencias.
    - Si elimina elementos mientras recorre una lista, itere sobre una copia.
    """
    # TODO: Add your code here
    cambio = False
    # recorro una copia porque voy a borrar de domains[x]
    for valor_x in list(domains[x]):
        tiene_soporte = False
        for valor_y in domains[y]:
            if csp.compatible(x, valor_x, y, valor_y):
                tiene_soporte = True
                break
        if not tiene_soporte:
            domains[x].remove(valor_x)
            cambio = True
    return cambio
    # FIN DEL BLOQUE DEL ESTUDIANTE


def ac3(csp, domains):
    """Punto 2: reduce domains; retorna False si detecta un dominio vacío.

    Un retorno True indica consistencia de arcos, no garantiza una solución.

    Tips:
    - Cada arco es un par (x, y) de identificadores de tareas.
      csp.neighbors[x] contiene los vecinos de x.
    - revise(csp, x, y, domains) retorna si modificó domains[x].
    """
    # TODO: Add your code here
    # al inicio van todos los arcos (x, y) en las dos direcciones
    cola = deque()
    for x in csp.variables:
        for y in csp.neighbors[x]:
            cola.append((x, y))

    while cola:
        x, y = cola.popleft()
        if revise(csp, x, y, domains):
            if len(domains[x]) == 0:
                return False
            # x perdió valores, entonces se vuelven a revisar los arcos que llegan a x
            for z in csp.neighbors[x]:
                if z != y and (z, x) not in cola:
                    cola.append((z, x))
    return True
    # FIN DEL BLOQUE DEL ESTUDIANTE


def select_unassigned_variable(csp, assignment, domains):
    """Punto 3: retorna el identificador de la variable elegida por MRV y grado.

    Tips:
    - csp.consistent(x, valor, assignment) comprueba si un candidato es
      compatible con la asignación parcial. Los dominios deben conservarse.
    - csp.neighbors[x] contiene sus vecinos; csp.variables conserva el orden
      original para los desempates.
    """
    # TODO: Add your code here
    mejor = None
    mejor_restantes = None
    mejor_grado = None
    for x in csp.variables:
        if x in assignment:
            continue
        # MRV: cuantos valores siguen siendo compatibles con lo ya asignado
        restantes = 0
        for valor in domains[x]:
            if csp.consistent(x, valor, assignment):
                restantes += 1
        # grado: vecinos que todavia no tienen franja
        grado = 0
        for vecino in csp.neighbors[x]:
            if vecino not in assignment:
                grado += 1
        # con < y > estrictos se queda la primera variable en caso de empate
        if mejor is None or restantes < mejor_restantes or (
                restantes == mejor_restantes and grado > mejor_grado):
            mejor = x
            mejor_restantes = restantes
            mejor_grado = grado
    return mejor
    # FIN DEL BLOQUE DEL ESTUDIANTE


def order_domain_values(csp, variable, assignment, domains):
    """Punto 3: retorna los valores compatibles ordenados por LCV.

    Retorne una lista nueva sin modificar domains y conserve el orden original
    en los empates.

    Tips:
    - Use valores de domains compatibles con assignment, tanto para los
      candidatos como para los vecinos pendientes; compruébelos con
      csp.consistent(x, valor, assignment).
    - csp.compatible(variable, valor, vecino, valor_vecino) comprueba cada par
      sin modificar los dominios.
    """
    # TODO: Add your code here
    candidatos = []
    for valor in domains[variable]:
        if csp.consistent(variable, valor, assignment):
            candidatos.append(valor)

    pendientes = []
    for vecino in csp.neighbors[variable]:
        if vecino not in assignment:
            pendientes.append(vecino)

    # para cada candidato cuento cuantos valores les quitaria a los vecinos pendientes
    descartes = {}
    for valor in candidatos:
        total = 0
        for vecino in pendientes:
            for valor_vecino in domains[vecino]:
                # solo cuentan los valores del vecino que aun eran posibles
                if csp.consistent(vecino, valor_vecino, assignment) and \
                        not csp.compatible(variable, valor, vecino, valor_vecino):
                    total += 1
        descartes[valor] = total

    # sorted es estable, asi que en los empates se conserva el orden original
    return sorted(candidatos, key=lambda valor: descartes[valor])
    # FIN DEL BLOQUE DEL ESTUDIANTE
