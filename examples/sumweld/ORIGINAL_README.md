# sumweld 0.1.0a1

**SUM — Compare, align, edit, unite.**

Primera versión alfa, 2026-12-10. Basada en la distribución consolidada
`ver1.3(2).zip`: sumTUI 0.8.0a34, sumUI 0.1.0a22, sumdiff 0.2.10 y
sumGUI 0.2.0a33. No modifica esos paquetes ni sus text combos. Reutiliza
el modelo de documento y el editor de sumTUI, el motor diff y la vista de
editores de sumdiff. La vista tabular alineada es propia de sumweld, como
widget de SUM, no como ventanas flotantes ni un frontend separado.

## Instalación

Con las bibliotecas SUM consolidadas ya instaladas en el mismo entorno:

```bash
python -m pip install --no-deps sumweld-0.1.0a1-py3-none-any.whl
```

Desde este ZIP, en su directorio raíz:

```bash
python -m pip install --no-deps .
```

No usar `--no-deps` si todavía no se instalaron las dependencias locales.
El backend GUI necesita además sumGUI y Pygame. No se requieren servicios
remotos ni Git. Python >=3.8 según las dependencias de la distribución.
La validación se realizó con Python 3.13.5.

## Ejemplos

```bash
sumweld examples/song/french.txt examples/song/phonetics.txt examples/song/spanish.txt
sumweld --gui examples/song/french.txt examples/song/phonetics.txt examples/song/spanish.txt
sumweld --compare examples/code/a.py examples/code/b.py examples/code/c.py
sumweld --theme DOS examples/song/french.txt examples/song/spanish.txt
```

Por defecto: modo **parallel**, alineación por número de línea (útil para
letras, traducciones, fonética). `--compare`/`--diff`: alineación de
líneas mediante diferencias respecto a una columna de referencia, con
huecos visuales para inserciones y eliminaciones. La alineación N-vías
es una aproximación anclada en una referencia, no una fusión N-vías
semántica ni un detector de conflictos de tres vías. Los huecos nunca se
escriben en los archivos.

## Controles

| Acción | Teclado / ratón |
| --- | --- |
| Seleccionar fila o columna | Flechas, clic izquierdo |
| Desplazar | Rueda, PageUp/PageDown, Home/End |
| Editar una celda de texto | Enter o clic derecho; Apply/Cancel |
| Guía de fila | G o View > Row guide |
| Cambiar vista | F4 (tabla / editores completos) |
| Siguiente columna | F6 |
| Siguiente / anterior diferencia | F7 / Shift+F7 (Compare) |
| Transferir diferencia | F8 (activa a referencia/otra), Compare > Transfer difference to... |
| Agregar documento | Ctrl+O o File > Add document |
| Cerrar columna | Alt+F3 (mínimo dos) |
| Guardar documento activo | Ctrl+S o File > Save current |
| Guardar todos | File > Save all |
| Deshacer / rehacer | Edit > Undo / Redo; en editores completos, atajos estándar SUM |
| Salir | Ctrl+Q; confirmación si hay cambios |
| Theme | View > Theme; opción global --theme |
| Referencia | Compare > Set active as reference |
| Comparar con disco | Compare > Compare with disk snapshot |

La tabla ajusta líneas largas y conserva el alto común de cada fila. La
numeración corresponde a cada archivo, no a la posición visual. Con
muchas columnas o una pantalla estrecha, se desplaza horizontalmente al
seleccionar columnas mediante flechas o F6. Para modificar varias líneas,
insertar en huecos, seleccionar texto, usar resaltado de sintaxis o ver
una línea más alta que toda la pantalla, usar F4 (editores completos).
En modo tabla la edición se realiza en un diálogo de celda, no in situ.

Las modificaciones permanecen en memoria hasta Save. Comparar con disco
agrega una columna instantánea de solo lectura, sin guardar el buffer.
Se comprueba el hash del archivo antes de sobrescribirlo; si cambió
externamente se rechaza el guardado. Es una protección básica, no un
bloqueo transaccional contra otros procesos. No se conserva aún un
historial cronológico persistente; sumBinnacle será un servicio separado.
Tampoco se implementa aún el intercambio de buffers entre procesos SUM.

## Validación y límites

```bash
python -m unittest discover -s tests -v
```

7 pruebas aprobadas sobre las fuentes reales de SUM consolidadas;
ver `TESTS.txt`. Adicionalmente, se renderizó el árbol completo del
programa y se enviaron eventos de ratón y teclado por `Application.dispatch`.
No se probó una sesión de terminal física ni una ventana Pygame real.
El backend GUI se selecciona mediante el mecanismo compartido de SUM;
no se garantiza aún la fidelidad visual de IPA en todas las fuentes GUI.
Esta alfa no incluye Git, historial temporal persistente, edición inline
de celdas, reordenación manual de columnas ni alineación semántica.
No hay salida CLI no interactiva específica en esta versión.

## Procedencia

El ejemplo de canciones conserva los tres archivos aportados por William
y el visor original `visor_rich.py` para comparación. La pronunciación
fue generada por `phonem`; no ha sido validada lingüísticamente aquí.
Los ejemplos de código son sintéticos. Los paquetes SUM existentes no
se redistribuyen en este ZIP.

GPL-2.0-or-later (ver LICENSE).

*The water must flow; the code must compile!*
