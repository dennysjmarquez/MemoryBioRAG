"""Small, paired birth-to-C3 smoke on synthetic isolated databases."""
from qa_peso_nacimiento_sombra import ejecutar


def main():
    old = ejecutar(medir_c3=True)['aristas']
    new = ejecutar(activo=True, medir_c3=True)['aristas']
    key = lambda x: (x['origen'], x['destino'], x['tipo'])
    if list(map(key, old)) != list(map(key, new)):
        raise RuntimeError('Cambió qué enlaces nacieron')
    print('Se crearon los mismos dos enlaces. Solo cambia cómo se calcula su peso; C3 no cambia.')
    print(f'{"Ruta":<16} {"Peso anterior → nuevo":<29} {"¿C3 muestra el enlace?"}')
    routes = {'huerta': 'comunicaciones', 'optica': 'sesión'}
    for a,b in zip(old,new):
        vis = lambda r: 'sí' if r['visible_c3'] else 'no'
        print(f'{routes[a["origen"]]:<16} {a["historico"]:.2f} → {b["historico"]:.2f}                  {vis(a)} → {vis(b)}')
    print('Ejemplo del motor con datos inventados. No comprueba respuestas por MCP ni cuenta para la evaluación principal.')


if __name__ == '__main__':
    main()
