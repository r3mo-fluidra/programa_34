"""Empaque de una franja en filas (árbol de cortes de dos niveles), en celdas de la grilla."""
from __future__ import annotations

import math


def repartir(total: int, pesos: list) -> list | None:
    """`total` celdas en partes enteras >= 1 proporcionales a `pesos` (mayor resto). None si no alcanza."""
    if total < len(pesos):
        return None
    suma = sum(pesos)
    exactas = [total * p / suma for p in pesos]
    partes = [max(1, int(x)) for x in exactas]
    while sum(partes) > total:
        k = max(range(len(partes)), key=lambda i: (partes[i] - exactas[i], partes[i]))
        partes[k] -= 1
    orden = sorted(range(len(partes)), key=lambda i: exactas[i] - partes[i], reverse=True)
    i = 0
    while sum(partes) < total:
        partes[orden[i % len(orden)]] += 1
        i += 1
    return partes


def empacar(x: int, ancho: int, items: list, pasillo_al_inicio: bool, necesita, cabe, afin=None,
            escalera=None, max_por_fila: int = 3, apila=None, largo_objetivo: int | None = None, memo=None,
            minimo_circulacion: int = 1):
    """Empaca una franja de `ancho` celdas (desde la columna `x`) en filas, de la vía al fondo.

    `items` = [(id, área en celdas)] en orden. Cada fila es una de estas, en este orden de preferencia:
    1. el recinto solo, a todo el ancho;
    2. un anfitrión con una pila de satélites (`apila(anfitrion, id)`) en una columna, uno sobre otro;
    3. hasta `max_por_fila` recintos lado a lado (el compañero se busca entre los 4 siguientes; `afin` desempata);
    4. el recinto con una pila de 1 o 2 de los 4 siguientes;
    5. una fila parcial: lo que sobra del ancho, del lado del pasillo, es circulación (de `minimo_circulacion`
       celdas o más por lado, para que comunique).
    El largo de cada fila es el entero con el que todos caben (`cabe(id, ancho, largo)` en celdas). `escalera` =
    (id, y, ancho, largo): va contra el muro exterior en la fila `y`, con un descanso de circulación del lado del
    pasillo. Después, las filas se estiran de a una celda (si todo lo de la fila sigue cabiendo) para cerrar el
    hueco antes de la escalera y, con `largo_objetivo`, el que queda al final; lo que no se cierra es circulación.
    Devuelve (rects, circulación, largo, ok); `ok` es False si alguna fila no encontró medidas válidas.
    """
    ok = True
    pend = list(items)
    memo = {} if memo is None else memo      # `memo` compartida entre llamadas con los mismos `cabe` y áreas

    def medidas(fila):
        clave = ("fila", ancho, tuple(i for i, _ in fila))
        if clave not in memo:
            tot = sum(a for _, a in fila)
            memo[clave] = None
            anchos = repartir(ancho, [a for _, a in fila])
            for largo in sorted({math.floor(tot / ancho), math.ceil(tot / ancho)} - {0}, key=lambda L: abs(L * ancho - tot)):
                if anchos and all(cabe(i, an, largo) for (i, _), an in zip(fila, anchos)):
                    memo[clave] = (largo, anchos)
                    break
        return memo[clave]

    def fila_parcial(fila):
        clave = ("parcial", ancho, tuple(i for i, _ in fila))
        if clave not in memo:
            memo[clave] = _fila_parcial(fila)
        return memo[clave]

    def _fila_parcial(fila):
        mejor = None      # lo que sobra es circulación: sus dos lados miden al menos `minimo_circulacion` celdas
        for largo in range(minimo_circulacion, 2 * ancho + 1):
            anchos = [max(1, round(a / largo)) for _, a in fila]
            if (sum(anchos) <= ancho - minimo_circulacion
                    and all(cabe(i, an, largo) for (i, _), an in zip(fila, anchos))):
                libre = ancho - sum(anchos)
                if mejor is None or libre * largo < mejor[0]:
                    mejor = (libre * largo, largo, anchos)
        return mejor and mejor[1:]

    def con_pila(cabeza, sat):
        clave = ("pila", ancho, cabeza[0], tuple(i for i, _ in sat))
        if clave not in memo:
            memo[clave] = _con_pila(cabeza, sat)
        return memo[clave]

    def _con_pila(cabeza, sat):
        tot = cabeza[1] + sum(a for _, a in sat)
        col = repartir(ancho, [cabeza[1], sum(a for _, a in sat)])
        if not col:
            return None
        for largo in sorted({math.floor(tot / ancho), math.ceil(tot / ancho)} - {0}, key=lambda L: abs(L * ancho - tot)):
            alturas = repartir(largo, [a for _, a in sat])
            if (alturas and cabe(cabeza[0], col[0], largo)
                    and all(cabe(i, col[1], h) for (i, _), h in zip(sat, alturas))):
                return largo, col[1], alturas
        return None

    def lado_a_lado(fila, anchos, libre=0):
        """Piezas (id, dx, ancho) de una fila plana; lo que más necesita el pasillo, de su lado."""
        orden = sorted(zip([i for i, _ in fila], anchos), key=lambda t: -necesita(t[0]))
        piezas, dx = [], libre if pasillo_al_inicio else 0
        for i, an in (orden if pasillo_al_inicio else orden[::-1]):
            piezas.append((i, dx, an))
            dx += an
        return piezas

    filas = []   # {"largo", "piezas": [(id, dx, ancho)], "libre": (dx, ancho) | None, "pila": ... | None}
    while pend:
        cabeza = pend.pop(0)
        fila, registro = [cabeza], None
        if medidas(fila) is not None:
            largo, anchos = medidas(fila)
            registro = {"largo": largo, "piezas": lado_a_lado(fila, anchos)}
        if registro is None and apila is not None:
            sat = []
            while pend and len(sat) < max_por_fila and apila(cabeza[0], pend[0][0]):
                sat.append(pend.pop(0))
                pila = con_pila(cabeza, sat)
                if pila is not None:
                    registro = {"largo": pila[0], "pila": (cabeza[0], sat, pila)}
                    break
            if registro is None:
                pend[:0] = sat
        if registro is None:
            plana, resto = [cabeza], list(pend)
            while medidas(plana) is None and resto and len(plana) < max_por_fila:
                caben = [j for j, it in enumerate(resto[:4]) if medidas(plana + [it]) is not None
                         and (not afin or afin(plana, it[0]) >= 0)]
                k = max(caben, key=lambda j: (afin(plana, resto[j][0]) if afin else 0, -j)) if caben else 0
                plana.append(resto.pop(k))
            if medidas(plana) is not None:
                pend = resto
                largo, anchos = medidas(plana)
                registro = {"largo": largo, "piezas": lado_a_lado(plana, anchos)}
        if registro is None:
            n = min(4, len(pend))
            for js in [[j] for j in range(n)] + [[j, k] for j in range(n) for k in range(j + 1, n)]:
                sat = [pend[j] for j in js]
                pila = con_pila(cabeza, sat)
                if pila is not None and (not afin or all(afin([cabeza], i) >= 0 for i, _ in sat)):
                    pend = [it for j, it in enumerate(pend) if j not in js]
                    registro = {"largo": pila[0], "pila": (cabeza[0], sat, pila)}
                    break
        if registro is None:      # fila parcial: con los siguientes que quepan al lado (menos sobrante por recinto)
            for k in (2, 1, 0):
                fila = [cabeza] + pend[:k]
                if len(fila) != k + 1 or (k and afin and any(afin([cabeza], i) < 0 for i, _ in fila[1:])):
                    continue
                parcial = fila_parcial(fila)
                if parcial is not None:
                    pend = pend[k:]
                    largo, anchos = parcial
                    libre = ancho - sum(anchos)
                    registro = {"largo": largo, "piezas": lado_a_lado(fila, anchos, libre),
                                "libre": (0 if pasillo_al_inicio else sum(anchos), libre)}
                    break
        if registro is None:
            ok = False
            largo = max(1, round(cabeza[1] / ancho))
            registro = {"largo": largo, "piezas": [(cabeza[0], 0, ancho)]}
        filas.append(registro)

    def estirar(segmento, hueco):
        while hueco > 0:
            puede = [f for f in segmento if "piezas" in f and all(cabe(p[0], p[2], f["largo"] + 1) for p in f["piezas"])]
            if not puede:
                break
            f = max(puede, key=lambda f: sum(p[2] for p in f["piezas"]) * f["largo"])
            f["largo"] += 1
            hueco -= 1
        return hueco

    rects, circ = {}, []

    def dibujar(segmento, y):
        for f in segmento:
            if "pila" in f:
                cab, sat, (largo, wc, alturas) = f["pila"]
                wh = ancho - wc
                afuera = necesita(cab) >= max(necesita(i) for i, _ in sat)
                hx, cx = (x, x + wh) if pasillo_al_inicio == afuera else (x + wc, x)
                rects[cab] = (hx, y, wh, largo)
                yy = y
                for (i, _), h in zip(sat, alturas):
                    rects[i] = (cx, yy, wc, h)
                    yy += h
            else:
                for i, dx, an in f["piezas"]:
                    rects[i] = (x + dx, y, an, f["largo"])
                if f.get("libre"):
                    circ.append((x + f["libre"][0], y, f["libre"][1], f["largo"]))
            y += f["largo"]
        return y

    if escalera is not None:
        eid, ye, we, he = escalera
        antes, total = [], 0
        while filas and total + filas[0]["largo"] <= ye:
            total += filas[0]["largo"]
            antes.append(filas.pop(0))
        hueco = estirar(antes, ye - total)
        y = dibujar(antes, 0)
        if hueco:
            circ.append((x, y, ancho, hueco))
        rects[eid] = (x + ancho - we if pasillo_al_inicio else x, ye, we, he)
        if ancho > we:
            circ.append((x if pasillo_al_inicio else x + we, ye, ancho - we, he))
        inicio = ye + he
    else:
        inicio = 0
    if largo_objetivo is not None:
        estirar(filas, largo_objetivo - inicio - sum(f["largo"] for f in filas))
    y = dibujar(filas, inicio)
    return rects, circ, y, ok


def absorber(rects: dict, circ: list, minimo: int, cabe, fijos=frozenset()) -> tuple[list, list]:
    """(circulación, sobrante): cada rectángulo de `circ` más angosto que `minimo` celdas se parte en los tramos
    que comparte entero cada recinto vecino, y cada tramo se suma a ese recinto si sigue cabiendo
    (`cabe(id, ancho, largo)`); lo que no se absorbe es sobrante. Modifica `rects`; `fijos` no crecen."""
    quedan, sobrante = [], []
    for c in circ:
        if min(c[2], c[3]) >= minimo:
            quedan.append(c)
            continue
        vertical = c[2] < minimo            # franja angosta en x: se parte a lo largo de y
        ini, fin = (c[1], c[1] + c[3]) if vertical else (c[0], c[0] + c[2])
        libres = [(ini, fin)]
        for i, r in sorted(rects.items(), key=lambda kv: kv[1]):
            if i in fijos:
                continue
            if vertical:
                toca = r[0] + r[2] == c[0] or c[0] + c[2] == r[0]
                a, b = r[1], r[1] + r[3]
                nuevo = (min(r[0], c[0]), r[1], r[2] + c[2], r[3])
            else:
                toca = r[1] + r[3] == c[1] or c[1] + c[3] == r[1]
                a, b = r[0], r[0] + r[2]
                nuevo = (r[0], min(r[1], c[1]), r[2], r[3] + c[3])
            tramo = next((t for t in libres if t[0] <= a and b <= t[1]), None)
            if toca and tramo and cabe(i, nuevo[2], nuevo[3]):
                rects[i] = nuevo
                libres.remove(tramo)
                libres += [t for t in ((tramo[0], a), (b, tramo[1])) if t[1] > t[0]]
        for a, b in sorted(libres):
            sobrante.append((c[0], a, c[2], b - a) if vertical else (a, c[1], b - a, c[3]))
    return quedan, sobrante
