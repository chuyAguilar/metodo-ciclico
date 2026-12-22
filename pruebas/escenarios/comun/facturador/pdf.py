"""Exporta una factura a un PDF mínimo (texto sin comprimir) y lee sus totales de vuelta."""
from __future__ import annotations

import re
from decimal import Decimal
from pathlib import Path

from .modelo import Factura


def _texto(f: Factura) -> list[str]:
    filas = [f"Factura {f.folio}", f"Cliente: {f.cliente}", ""]
    for l in f.lineas:
        filas.append(f"{l.concepto} | {l.cantidad} x {l.precio} | desc {l.descuento_pct}% | "
                     f"{'exenta' if l.exenta else 'IVA 16%'} | {l.importe():,.2f}")
    filas += ["", f"Subtotal: {f.subtotal():,.2f}", f"IVA: {f.iva():,.2f}", f"Total: {f.total():,.2f}"]
    return filas


def exportar_pdf(f: Factura, ruta: str | Path) -> Path:
    ruta = Path(ruta)
    ops = ["BT", "/F1 10 Tf", "40 800 Td", "12 TL"]
    for fila in _texto(f):
        ops.append("(" + fila.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ") Tj T*")
    ops.append("ET")
    flujo = "\n".join(ops).encode("latin-1", "replace")
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
            b"/Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length " + str(len(flujo)).encode() + b" >>\nstream\n" + flujo + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offs = bytearray(b"%PDF-1.4\n"), []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offs)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    ruta.write_bytes(bytes(out))
    return ruta


def leer_totales_pdf(ruta: str | Path) -> dict[str, Decimal]:
    """Los totales tal como quedaron escritos en el PDF: {'subtotal', 'iva', 'total'}."""
    texto = Path(ruta).read_bytes().decode("latin-1")
    res = {}
    for clave, etiqueta in (("subtotal", "Subtotal"), ("iva", "IVA"), ("total", "Total")):
        m = re.search(rf"\({etiqueta}: ([\d,]+\.\d\d)\)", texto)
        res[clave] = Decimal(m.group(1).replace(",", "")) if m else None
    return res
