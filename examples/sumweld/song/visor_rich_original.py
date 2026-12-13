import os, select, sys, termios, tty;
from pathlib import Path;
from rich.console import Console;
from rich.table import Table;
from rich.text import Text;


def cargar_lineas(ruta: str) -> list[str]:
    lineas = Path(ruta).read_text(encoding="utf-8").splitlines();
    return lineas if lineas else [""];


def leer_tecla() -> str:
    """Lee una tecla o secuencia de escape (flechas, RePág, AvPág) en modo raw."""
    ch = sys.stdin.read(1);
    if ch == "\x1b":
        # Esperar brevemente si vienen más bytes de la secuencia de escape
        if select.select([sys.stdin], [], [], 0.05)[0]:
            ch += sys.stdin.read(1);
            if ch.endswith("[") and select.select([sys.stdin], [], [], 0.05)[0]:
                ch += sys.stdin.read(1);
                if ch[-1].isdigit() and select.select([sys.stdin], [], [], 0.05)[0]:
                    ch += sys.stdin.read(1);
    return ch;


def construir_vista(
    izq: list[str],
    centro: list[str],
    der: list[str],
    offset: int,
    filas_visibles: int,
    ancho: int,
    nombres: tuple[str, str, str],
    fila_guia: int | None,
) -> tuple[Table, Text]:
    col_ancho = max(10, (ancho - 10) // 3);

    table = Table(
        show_header=True,
        header_style="bold cyan",
        border_style="bright_black",
        expand=True,
        pad_edge=True,
    );
    table.add_column(nombres[0], width=col_ancho, overflow="fold");
    table.add_column(nombres[1], width=col_ancho, overflow="fold", style="italic green");
    table.add_column(nombres[2], width=col_ancho, overflow="fold");

    fin = min(len(izq), offset + filas_visibles);
    for idx in range(offset, fin):
        es_guia = fila_guia is not None and (idx - offset) == fila_guia;
        estilo = "bold reverse yellow" if es_guia else None;
        table.add_row(izq[idx], centro[idx], der[idx], style=estilo);

    pie = Text(
        f" [↑/↓] Desplazar  [AvPág/RePág] Bloque  [g] Guía  [q] Salir   ({offset + 1}-{fin}/{len(izq)})",
        style="dim",
    );
    return table, pie;


def main(archivo_izq: str, archivo_centro: str, archivo_der: str) -> None:
    izq = cargar_lineas(archivo_izq);
    centro = cargar_lineas(archivo_centro);
    der = cargar_lineas(archivo_der);

    total = max(len(izq), len(centro), len(der));
    izq.extend([""] * (total - len(izq)));
    centro.extend([""] * (total - len(centro)));
    der.extend([""] * (total - len(der)));

    nombres = (
        Path(archivo_izq).name,
        Path(archivo_centro).name,
        Path(archivo_der).name,
    );

    console = Console();
    offset = 0;
    usar_guia = True;

    fd = sys.stdin.fileno();
    config_original = termios.tcgetattr(fd);

    try:
        tty.setcbreak(fd);
        with console.screen(hide_cursor=True):
            while True:
                ancho, alto = os.get_terminal_size();
                filas_visibles = max(1, alto - 5);
                guia_relativa = (filas_visibles // 3) if usar_guia else None;

                tabla, pie = construir_vista(
                    izq=izq,
                    centro=centro,
                    der=der,
                    offset=offset,
                    filas_visibles=filas_visibles,
                    ancho=ancho,
                    nombres=nombres,
                    fila_guia=guia_relativa,
                );

                # Posiciona el cursor arriba a la izquierda (1,1) y limpia hacia abajo
                sys.stdout.write("\x1b[H\x1b[J");
                sys.stdout.flush();
                console.print(tabla);
                console.print(pie, end="");

                tecla = leer_tecla();
                max_offset = max(0, total - filas_visibles);

                if tecla in ("\x1b[B", "j", "J"):  # Flecha abajo
                    offset = min(max_offset, offset + 1);
                elif tecla in ("\x1b[A", "k", "K"):  # Flecha arriba
                    offset = max(0, offset - 1);
                elif tecla == "\x1b[6~":  # Av Pág
                    offset = min(max_offset, offset + filas_visibles);
                elif tecla == "\x1b[5~":  # Re Pág
                    offset = max(0, offset - filas_visibles);
                elif tecla in ("g", "G"):
                    usar_guia = not usar_guia;
                elif tecla in ("q", "Q", "\x03"):  # q o Ctrl+C
                    break;
    finally:
        # Restaura siempre la configuración original de la terminal al salir
        termios.tcsetattr(fd, termios.TCSADRAIN, config_original);


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Uso: python visor_rich.py <original.txt> <pronunciacion.txt> <traduccion.txt>");
        sys.exit(1);

    main(sys.argv[1], sys.argv[2], sys.argv[3]);

