"""Laboratory policy and stress case; never changes the frozen reader or source DB."""
from argparse import Namespace
from contextlib import closing
from dataclasses import dataclass, replace
from pathlib import Path
import hashlib
import json
import shutil
import sqlite3
from tempfile import TemporaryDirectory

from scripts.experimentos import ensayo_nodo_sinaptico as lab


@dataclass(frozen=True)
class Life:
    last_use: int
    sessions: frozenset = frozenset()
    retired: bool = False

    def state(self, day):
        age = day - self.last_use
        if self.retired or age >= 60:
            return 'retirada'
        if age >= 30 or len(self.sessions) < 2:
            return 'observacion'
        return 'activa'

    def use(self, day, session, *, used, confirmed, ordinary):
        if (self.state(day) == 'retirada' or day < self.last_use or not session
                or session in self.sessions or not (used and confirmed) or ordinary):
            return self
        return replace(self, last_use=day, sessions=self.sessions | {session})


def choose(matches):
    """Matches have already passed all three query-side signals and target checks."""
    destinations = {target for _, target in matches}
    return next(iter(destinations)) if len(destinations) == 1 else None


def main():
    route = Life(0)
    def use(r, day, session, **overrides):
        return r.use(day, session, **(dict(used=True, confirmed=True, ordinary=False) | overrides))
    assert use(route, 1, 'a', used=False) == route
    assert use(route, 1, 'a', confirmed=False) == route
    assert use(route, 1, 'a', ordinary=True) == route
    route = use(route, 1, 'a')
    assert use(route, 2, 'a') == route and route.state(2) == 'observacion'
    route = use(route, 2, 'b')
    assert route.state(31) == 'activa' and route.state(32) == 'observacion'
    assert route.state(62) == 'retirada' and use(route, 62, 'c') == route
    assert replace(route, retired=True).state(2) == 'retirada'
    assert choose([('a','X'),('b','X')]) == 'X'
    assert choose([('a','X'),('b','Y')]) is None and choose([('b','Y')]) == 'Y'
    print('Política: promoción, replay, decaimiento, retiro y competencia OK')

    original = lab.DB
    fingerprint = hashlib.sha256(original.read_bytes()).digest()
    target = 'inventario_llanura_imán'
    q = 'En Llanura, para detectar faltantes de repuestos, ¿qué usamos para separar las piezas por atracción?'
    with TemporaryDirectory(prefix='cierre-rutas-') as tmp:
        seed = Path(tmp) / 'seed.db'
        shutil.copyfile(original, seed)
        with closing(sqlite3.connect(seed)) as db, db:
            row = db.execute('SELECT huella FROM lab_route WHERE destino=?', (target,)).fetchone()
            footprint = json.loads(row[0])['captura']
            assert not lab.contains(q, footprint['equivalencias_observadas'][0]['antes'])
            assert lab.match_captured(q, footprint)
            db.executemany('INSERT INTO largo_plazo(concepto,contenido,sinonimos,sustantivos_clave) VALUES (?,?,?,?)',
                [(f'auditoria_{i}_llanura_faltantes_de_repuestos',
                  'En Llanura, para detectar faltantes de repuestos, separar las piezas por atracción. '
                  f'Ficha competidora {i}: registra la consulta, no identifica ningún instrumento.',
                  'llanura, detectar faltantes de repuestos, separar las piezas por atracción',
                  'llanura,faltantes,repuestos,atracción') for i in range(8)])
        payloads = []
        for name, enabled in [('apagado',False),('encendido',True),('retirado',True),('competencia',True),('sin_puente',True)]:
            path = Path(tmp) / f'{name}.db'
            shutil.copyfile(seed,path)
            assert path.read_bytes() == seed.read_bytes()
            if name in {'retirado','competencia','sin_puente'}:
                with closing(sqlite3.connect(path)) as db, db:
                    if name == 'retirado':
                        db.execute('UPDATE lab_route SET retirada=1 WHERE destino=?',(target,))
                    elif name == 'competencia':
                        db.execute('INSERT INTO lab_route(nombre,destino,huella) SELECT ?,?,huella FROM lab_route WHERE destino=?',('rival_sintetica','inventario_llanura_espejo',target))
                    else:
                        h = json.loads(row[0]); h['captura']['senales']['intencion'] = [footprint['equivalencias_observadas'][0]['antes']]
                        db.execute('UPDATE lab_route SET huella=? WHERE destino=?',(json.dumps(h),target))
            lab.DB = path
            payloads.append(lab.search(Namespace(query=q,pregunta=q,parafrasis=[],sinonimos=[],sustantivos=[],sesion=name,rutas=enabled)))
        assert all(p['resultados']==payloads[0]['resultados'] for p in payloads)
        assert all(r['concepto']!=target for r in payloads[0]['resultados'])
        assert [x['concepto'] for x in payloads[1]['aporte_ruta']]==[target]
        assert not any(payloads[i]['aporte_ruta'] for i in (0,2,3,4))
        print('Rescate sintético: top 5 idéntico; aportes apagado/encendido/retirado/competencia/sin puente:',
              [len(p['aporte_ruta']) for p in payloads])
    assert hashlib.sha256(original.read_bytes()).digest()==fingerprint


if __name__ == '__main__':
    main()
