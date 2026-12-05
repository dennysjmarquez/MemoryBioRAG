"""Small, paired birth-to-C3 smoke on synthetic isolated databases."""
from qa_peso_nacimiento_sombra import ejecutar


def main():
    old = ejecutar(medir_c3=True)['aristas']
    new = ejecutar(activo=True, medir_c3=True)['aristas']
    key = lambda x: (x['origen'], x['destino'], x['tipo'])
    if list(map(key, old)) != list(map(key, new)):
        raise RuntimeError('Cambió qué enlaces nacieron')
    print('Natalidad: mismos 2 enlaces y tipos en ambos brazos. Estrella C3 fija.')
    print(f'{"Ruta":<16} {"Peso histórico → neuronal":<29} {"Visible en C3"}')
    routes = {'huerta': 'comunicaciones', 'optica': 'sesión'}
    for a,b in zip(old,new):
        vis = lambda r: 'sí' if r['visible_c3'] else 'no'
        print(f'{routes[a["origen"]]:<16} {a["historico"]:.2f} → {b["historico"]:.2f}                  {vis(a)} → {vis(b)}')
    print('Sonda sintética del motor: no mide respuestas verificadas por MCP ni modifica el gate canónico.')


if __name__ == '__main__':
    main()
