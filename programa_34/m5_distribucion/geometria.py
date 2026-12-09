"""Rectángulos alineados a los ejes, como tuplas (x, y, ancho, largo).

Las mismas funciones sirven en celdas de la grilla (enteros, el generador) y en metros (floats, las reglas):
`EPS` absorbe el redondeo de los metros a 3 decimales en la salida.
"""
from __future__ import annotations

import math

EPS = 1e-3


def area(r) -> float:
    return r[2] * r[3]


def solape(a, b) -> bool:
    """Se solapan con área > 0 (tocarse por un borde no es solape)."""
    return (min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]) > EPS
            and min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]) > EPS)


def dentro(a, b) -> bool:
    """`a` está dentro de `b`."""
    return (a[0] >= b[0] - EPS and a[1] >= b[1] - EPS
            and a[0] + a[2] <= b[0] + b[2] + EPS and a[1] + a[3] <= b[1] + b[3] + EPS)


def muro(a, b) -> float:
    """Largo del borde que comparten (0 si no se tocan)."""
    if abs(a[0] + a[2] - b[0]) < EPS or abs(b[0] + b[2] - a[0]) < EPS:
        return max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    if abs(a[1] + a[3] - b[1]) < EPS or abs(b[1] + b[3] - a[1]) < EPS:
        return max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    return 0.0


def bordes(r, huella) -> set:
    """Bordes de la huella que toca `r`: via (y mínima), fondo (y máxima), izquierda, derecha."""
    x, y, w, h = r
    hx, hy, hw, hh = huella
    tocados = set()
    if abs(y - hy) < EPS:
        tocados.add("via")
    if abs(y + h - (hy + hh)) < EPS:
        tocados.add("fondo")
    if abs(x - hx) < EPS:
        tocados.add("izquierda")
    if abs(x + w - (hx + hw)) < EPS:
        tocados.add("derecha")
    return tocados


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


def subdividir(r, items: list, pasillo_al_inicio: bool, necesita, cabe, afin=None, max_por_fila: int = 3):
    """Subdivisión de la región `r` (en celdas) en filas: árbol de cortes de dos niveles.

    `items` = [(id, área en celdas)] en orden de la vía al fondo. Las filas cruzan la región (a lo ancho) y se
    apilan a lo largo; cada fila junta recintos lado a lado hasta que todos caben (`cabe(id, ancho, largo)`
    con medidas en celdas, sin redondear) o hasta `max_por_fila`. El largo de las filas y el ancho de cada
    recinto se reparten por mayor resto; dentro de una fila, lo que más `necesita` el pasillo va de su lado
    (`pasillo_al_inicio`: el pasillo está en el borde de coordenada mínima). Una región más ancha que larga se
    trata traspuesta (las filas corren en la otra dirección). Devuelve {id: rect} o None.
    """
    x, y, w, h = r
    traspuesta = w > h
    if traspuesta:
        x, y, w, h = y, x, h, w
    filas, pendientes = [], list(items)
    while pendientes:
        fila = [pendientes.pop(0)]
        # si no cabe sola, busca entre los 4 siguientes el compañero que la hace caber, primero uno afín
        # (`afin(a, b)`: relación en el grafo); si ninguno, el siguiente
        while not _fila_cabe(fila, w, cabe, traspuesta) and pendientes and len(fila) < max_por_fila:
            caben = [j for j, it in enumerate(pendientes[:4]) if _fila_cabe(fila + [it], w, cabe, traspuesta)]
            k = max(caben, key=lambda j: (afin(fila, pendientes[j][0]) if afin else 0, -j)) if caben else 0
            fila.append(pendientes.pop(k))
        filas.append(fila)
    largos = repartir(h, [sum(a for _, a in f) for f in filas])
    if largos is None:
        return None
    salida, yy = {}, y
    for fila, largo in zip(filas, largos):
        fila = sorted(fila, key=lambda it: -necesita(it[0]))
        if not pasillo_al_inicio:
            fila = fila[::-1]
        anchos = repartir(w, [a for _, a in fila])
        if anchos is None:
            return None
        xx = x
        for (i, _), ancho in zip(fila, anchos):
            salida[i] = (yy, xx, largo, ancho) if traspuesta else (xx, yy, ancho, largo)
            xx += ancho
        yy += largo
    return salida


def _fila_cabe(fila, w, cabe, traspuesta) -> bool:
    total = sum(a for _, a in fila)
    largo = total / w
    for i, a in fila:
        ancho = w * a / total
        if not (cabe(i, largo, ancho) if traspuesta else cabe(i, ancho, largo)):
            return False
    return True


def empacar(x: int, ancho: int, items: list, pasillo_al_inicio: bool, necesita, cabe, afin=None,
            escalera=None, max_por_fila: int = 3, apila=None):
    """Empaca una franja de `ancho` celdas (desde la columna `x`) en filas de tamaño exacto, de la vía al fondo.

    `items` = [(id, área en celdas)] en orden. Cada fila junta hasta `max_por_fila` recintos lado a lado; su largo
    es el entero (piso o techo de área / ancho) con el que todos caben (`cabe(id, ancho, largo)` en celdas). El
    compañero de fila se busca entre los 4 siguientes (`afin(fila, id)` desempata). `escalera` = (id, y, ancho,
    largo): va contra el muro exterior en la fila `y`; a su lado, del lado del pasillo, queda un descanso de
    circulación, y el hueco antes de ella también es circulación. Una fila puede ser un anfitrión con una pila de
    satélites (`apila(anfitrion, id)`: los siguientes que se comunican con él) en una columna del lado exterior,
    uno sobre otro (closet y despensa junto a la entrada o la cocina). Devuelve (rects, circulación, largo, ok); `ok`
    es False si alguna fila no encontró medidas válidas (se entrega igual, para contar la falla).
    """
    rects, circ, y, ok = {}, [], 0, True
    pend = list(items)

    def medidas(fila):
        tot = sum(a for _, a in fila)
        for largo in sorted({math.floor(tot / ancho), math.ceil(tot / ancho)} - {0}, key=lambda L: abs(L * ancho - tot)):
            anchos = repartir(ancho, [a for _, a in fila])
            if anchos and all(cabe(i, an, largo) for (i, _), an in zip(fila, anchos)):
                return largo, anchos
        return None

    def poner_escalera():
        nonlocal y
        eid, ye, we, he = escalera
        if ye > y:
            circ.append((x, y, ancho, ye - y))
        y = ye
        ex = x + ancho - we if pasillo_al_inicio else x
        rects[eid] = (ex, y, we, he)
        if ancho > we:
            circ.append((x if pasillo_al_inicio else x + we, y, ancho - we, he))
        y += he

    def fila_parcial(fila):
        """(largo, anchos) de una fila que no llena el ancho (deja al menos una celda), o None."""
        mejor = None
        for largo in range(1, 2 * ancho + 1):
            anchos = [max(1, round(a / largo)) for _, a in fila]
            if sum(anchos) < ancho and all(cabe(i, an, largo) for (i, _), an in zip(fila, anchos)):
                libre = ancho - sum(anchos)
                if mejor is None or libre * largo < mejor[0]:
                    mejor = (libre * largo, largo, anchos)
        return mejor and mejor[1:]

    def con_pila(cabeza, sat):
        """(largo, ancho de la columna, largos de la pila) para cabeza + pila de satélites, o None."""
        tot = cabeza[1] + sum(a for _, a in sat)
        for largo in sorted({math.floor(tot / ancho), math.ceil(tot / ancho)} - {0}, key=lambda L: abs(L * ancho - tot)):
            col = repartir(ancho, [cabeza[1], sum(a for _, a in sat)])
            alturas = repartir(largo, [a for _, a in sat]) if col else None
            if (alturas and cabe(cabeza[0], col[0], largo)
                    and all(cabe(i, col[1], h) for (i, _), h in zip(sat, alturas))):
                return largo, col[1], alturas
        return None

    while pend:
        cabeza = pend.pop(0)
        fila, pila = [cabeza], None
        if medidas(fila) is None and apila is not None:      # anfitrión con sus satélites apilados
            sat = []
            while pend and len(sat) < max_por_fila and apila(cabeza[0], pend[0][0]):
                sat.append(pend.pop(0))
                pila = con_pila(cabeza, sat)
                if pila is not None:
                    break
            if pila is None:
                pend[:0] = sat
            else:
                fila += sat
        if pila is None and medidas(fila) is None:            # fila plana con compañeros
            plana = list(fila)
            resto = list(pend)
            while medidas(plana) is None and resto and len(plana) < max_por_fila:
                caben = [j for j, it in enumerate(resto[:4]) if medidas(plana + [it]) is not None]
                k = max(caben, key=lambda j: (afin(plana, resto[j][0]) if afin else 0, -j)) if caben else 0
                plana.append(resto.pop(k))
            if medidas(plana) is not None:
                fila, pend = plana, resto
            else:                                             # cabeza y una pila de 1 o 2 de los siguientes
                opciones = [[j] for j in range(min(4, len(pend)))]
                opciones += [[j, k] for j in range(min(4, len(pend))) for k in range(j + 1, min(4, len(pend)))]
                for js in opciones:
                    sat = [pend[j] for j in js]
                    pila = con_pila(cabeza, sat)
                    if pila is not None and (not afin or all(afin([cabeza], i) >= 0 for i, _ in sat)):
                        pend = [it for j, it in enumerate(pend) if j not in js]
                        fila += sat
                        break
                    pila = None
                if pila is None:
                    fila, pend = plana, resto
        parcial = None
        if pila is None and medidas(fila) is None:            # fila parcial: lo que sobra, hacia el pasillo, es circulación
            parcial = fila_parcial([cabeza])
            if parcial is not None:
                pend[:0] = fila[1:]
                fila = [cabeza]
        if parcial is not None:
            largo, anchos = parcial
            libre = ancho - sum(anchos)
            if escalera is not None and escalera[0] not in rects and y + largo > escalera[1]:
                poner_escalera()
            xx = x + libre if pasillo_al_inicio else x
            circ.append((x if pasillo_al_inicio else x + sum(anchos), y, libre, largo))
            for (i, _), an in zip(fila, anchos):
                rects[i] = (xx, y, an, largo)
                xx += an
            y += largo
            continue
        if pila is None:
            m = medidas(fila)
            if m is None:
                ok = False
                tot = sum(a for _, a in fila)
                m = (max(1, round(tot / ancho)), repartir(ancho, [a for _, a in fila]) or [1] * len(fila))
            largo = m[0]
        else:
            largo = pila[0]
        if escalera is not None and escalera[0] not in rects and y + largo > escalera[1]:
            poner_escalera()
        if pila is not None:
            _, wc, alturas = pila
            wh = ancho - wc
            # la pila va afuera, salvo que la cabeza necesite menos el pasillo que la pila (p. ej. exige fachada)
            afuera = necesita(cabeza[0]) >= max(necesita(i) for i, _ in fila[1:])
            hx, cx = (x, x + wh) if pasillo_al_inicio == afuera else (x + wc, x)
            rects[cabeza[0]] = (hx, y, wh, largo)
            yy = y
            for (i, _), h in zip(fila[1:], alturas):
                rects[i] = (cx, yy, wc, h)
                yy += h
            y += largo
            continue
        largo, anchos = m
        orden = sorted(zip(fila, anchos), key=lambda t: -necesita(t[0][0]))
        if not pasillo_al_inicio:
            orden = orden[::-1]
        xx = x
        for (i, _), an in orden:
            rects[i] = (xx, y, an, largo)
            xx += an
        y += largo
    if escalera is not None and escalera[0] not in rects:
        poner_escalera()
    return rects, circ, y, ok
