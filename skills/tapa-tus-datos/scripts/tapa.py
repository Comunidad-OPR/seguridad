#!/usr/bin/env python3
"""Hace una copia de un archivo con los datos personales tapados. Hecho por OPR Solutions, licencia MIT.

Lee Excel, CSV, Word, texto y PDF con texto. No cambia el original, no usa internet y nunca
escribe en pantalla los datos que encontró.
"""
import argparse
import csv
import io
import re
import sys
from collections import Counter
from pathlib import Path

from opr_datos import Problema, correr, llano


def luhn(s):
    d = [int(c) for c in re.sub(r"\D", "", s)][::-1]
    return sum(x if i % 2 == 0 else (x * 2 - 9 if x > 4 else x * 2) for i, x in enumerate(d)) % 10 == 0


FECHA6 = r"\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])"
# El orden importa: primero lo más específico. (nombre, patrón, comprobación, grupo que se tapa)
PATRONES = [
    ("CLAVE", r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", None, 0),
    ("CLAVE", r"\b(?:sk|pk|rk)[-_](?:live|test|ant|proj)[-_][\w-]{10,}|\bAKIA[0-9A-Z]{16}\b|\bAIza[\w-]{30,}|"
              r"\bgh[pousr]_\w{30,}|\bAPP_USR-[\w-]{20,}|\bxox[abp]-[\w-]{10,}|\beyJ[\w-]{15,}\.[\w-]{10,}\.[\w-]*", None, 0),
    ("CLAVE", r"(?i)\b(?:contraseña|contrasena|password|passwd|pwd|clave de acceso|clave|nip|pin|token|api[ _-]?key|cvv|cvc)"
              r"\b(?:\s+(?:es|de\s+\w+\s+es))?\s*[:=]?\s*[\"']?((?=[^\s\"',;]*[\d!@#$%&*_])[^\s\"',;]{3,})", None, 1),
    ("CORREO", r"[\w.+%-]+@[\w-]+(?:\.[\w-]+)+", None, 0),
    ("CURP", rf"(?i)\b[A-Z]{{4}}{FECHA6}[HMX][A-Z]{{5}}[A-Z\d]\d\b", None, 0),
    ("CLAVE DE ELECTOR", r"(?i)\b[A-Z]{6}\d{8}[HM]\d{3}\b", None, 0),
    ("RFC", rf"(?i)(?<![A-ZÑ&\d])[A-ZÑ&]{{3,4}}[ -]?{FECHA6}[ -]?[A-Z\d]{{2}}[A\d](?![A-Z\d])", None, 0),
    ("CUENTA CLABE", r"(?<!\d)\d(?:[ -]?\d){17}(?!\d)", None, 0),
    ("CUENTA", r"(?i)\b(?:cuenta|cta\.?|clabe)\s*(?:n[uú]m(?:ero)?\.?|no\.?)?\s*:?\s*(\d(?:[ -]?\d){7,16})(?!\d)", None, 1),
    ("SEGURO SOCIAL", r"(?i)\b(?:nss|imss|seguro social)\b\D{0,12}(\d(?:[ -]?\d){10})(?!\d)", None, 1),
    ("TARJETA", r"(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)", luhn, 0),
    ("TELEFONO", r"(?<![\d$.,\w-])(?:\+?52[ .-]?(?:1[ .-]?)?)?\(?\d{2,3}\)?[ .-]?\d{3,4}[ .-]?\d{4}(?![\d\w]|[.,]\d)",
     lambda s: len(re.sub(r"\D", "", s)) in (10, 12, 13), 0),
    ("DIRECCION", r"(?i)\b(?:calle|av\.|avenida|blvd\.?|boulevard|privada|calzada|carretera)\s+[^\n,;]{2,50}?\s+(?:#|no\.?|núm\.?|num\.?)?\s*"
                  r"\d{1,5}\b(?:,?\s*(?:col\.?|colonia|fracc\.?)\s+[^\n,;.]{2,40})?", None, 0),
]
COLUMNAS = {
    "TELEFONO": r"\b(tel|telefono|celular|cel|whatsapp|movil)\b", "CORREO": r"\b(correo|email|e mail|mail)\b",
    "RFC": r"\brfc\b", "CURP": r"\bcurp\b", "DIRECCION": r"\b(direccion|domicilio|calle|colonia)\b",
    "CUENTA": r"\b(clabe|cuenta|tarjeta|iban)\b", "CLAVE": r"\b(contrasena|password|clave de acceso|nip|pin|token)\b",
    "NACIMIENTO": r"\b(nacimiento|cumpleanos)\b", "SEGURO SOCIAL": r"\b(nss|imss|seguro social)\b",
}
NOMBRES = r"\b(cliente|nombre|paciente|alumno|socio|contacto|empleado|comprador|receptor|razon social|titular)\b"
NO_NOMBRE = r"\b(producto|id|numero|no|tipo|articulo|archivo)\b"


class Tapador:
    def __init__(self, nombres=(), dejar=()):
        self.vistos, self.cuenta, self.por_tipo = {}, Counter(), Counter()
        self.dejar = {llano(d) for d in dejar}
        self.nombres = []
        for n in nombres:
            self.agrega(n)

    def codigo(self, tipo, valor):
        """El mismo dato siempre recibe el mismo código, para que las cuentas sigan saliendo."""
        k = (tipo, llano(valor) if tipo in ("CLIENTE", "DIRECCION") else re.sub(r"\W", "", str(valor)).lower())
        if k not in self.vistos:
            self.por_tipo[tipo] += 1
            self.vistos[k] = (f"[{tipo} {self.por_tipo[tipo]}]", str(valor).strip())
        self.cuenta[tipo] += 1
        return self.vistos[k][0]

    def agrega(self, nombre):
        nombre = str(nombre or "").strip()
        if len(llano(nombre)) >= 3 and llano(nombre) not in self.dejar and nombre not in self.nombres:
            self.nombres.append(nombre)
            self.nombres.sort(key=len, reverse=True)

    def texto(self, s):
        for tipo, patron, vale, g in PATRONES:
            def cambia(m):
                v = m.group(g)
                if (vale and not vale(v)) or v.startswith("[") or llano(v) in self.dejar:
                    return m.group(0)
                a = m.start(g) - m.start()
                b = a + len(v)
                return m.group(0)[:a] + self.codigo(tipo, v) + m.group(0)[b:]
            s = re.sub(patron, cambia, s, flags=re.S)
        for n in self.nombres:
            s = re.sub(rf"(?i)(?<!\w){re.escape(n)}(?!\w)", lambda m: self.codigo("CLIENTE", m.group(0)), s)
        return s

    def celda(self, v, tipo):
        if v in (None, "") or isinstance(v, bool):
            return v
        if tipo and (llano(v) not in self.dejar):
            return self.codigo(tipo, v) if llano(v) else v
        if isinstance(v, str):
            return self.texto(v)
        if isinstance(v, int) and 10 ** 9 <= v < 10 ** 19:  # teléfonos y cuentas guardados como número
            nuevo = self.texto(str(v))
            return v if nuevo == str(v) else nuevo
        return v


def tipos(fila):
    enc = [llano(c) if isinstance(c, str) else "" for c in fila]
    r = {}
    for j, e in enumerate(enc):
        t = next((t for t, p in COLUMNAS.items() if re.search(p, e)), None)
        if not t and re.search(NOMBRES, e) and not re.search(NO_NOMBRE, e):
            t = "CLIENTE"
        if t:
            r[j] = t
    return r


def tabla(filas, tapa):
    """Tapa una tabla en su lugar. Busca los encabezados en los primeros 25 renglones."""
    llenas = [sum(c not in (None, "") for c in f) for f in filas[:25]]
    ini = next((i for i, f in enumerate(filas[:25]) if llenas[i] >= 2 and tipos(f)
                and all(isinstance(c, str) or c is None for c in f) and max(len(str(c or "")) for c in f) < 45), None)
    cols = tipos(filas[ini]) if ini is not None else {}
    for f in filas[ini + 1:] if ini is not None else []:
        for j, t in cols.items():
            if t == "CLIENTE" and j < len(f) and isinstance(f[j], str) and len(f[j].split()) > 1:
                tapa.agrega(f[j])
    for i, f in enumerate(filas):
        for j, v in enumerate(f):
            if i != ini:
                f[j] = tapa.celda(v, cols.get(j) if ini is not None and i > ini else None)
    return filas


def procesar(origen, destino, tapa, ext):
    if ext in (".xlsx", ".xlsm"):
        from openpyxl import Workbook, load_workbook
        viejo, nuevo = load_workbook(origen, data_only=True), Workbook()
        nuevo.remove(nuevo.active)  # libro nuevo: no arrastra comentarios, autores ni datos guardados
        ocultas = sum(h.sheet_state != "visible" for h in viejo.worksheets)
        for h in viejo.worksheets:
            n = nuevo.create_sheet(tapa.texto(h.title).replace("[", "(").replace("]", ")")[:31])
            for i, fila in enumerate(tabla([[c for c in f] for f in h.iter_rows(values_only=True)], tapa), 1):
                for j, v in enumerate(fila, 1):
                    if v is not None:
                        n.cell(i, j, v).number_format = h.cell(i, j).number_format
        nuevo.save(destino.with_suffix(".xlsx"))
        return destino.with_suffix(".xlsx"), [f"El archivo tenía hojas ocultas ({ocultas}). También se taparon y en la copia ya se ven."] if ocultas else []
    if ext in (".csv", ".txt", ".md", ".tsv", ".vcf", ".json", ".env"):
        crudo = origen.read_bytes()
        for cod in ("utf-8-sig", "cp1252", "latin-1"):
            try:
                t = crudo.decode(cod)
                break
            except UnicodeDecodeError:
                continue
        if ext in (".csv", ".tsv"):
            muestra = "\n".join(t.splitlines()[:20])
            sep = max(",;\t|", key=muestra.count)
            s = io.StringIO()
            csv.writer(s, delimiter=sep).writerows(tabla(list(csv.reader(io.StringIO(t), delimiter=sep)), tapa))
            t = s.getvalue()
        else:
            t = tapa.texto(t)
        destino.write_text(t, encoding="utf-8-sig" if ext == ".csv" else "utf-8", newline="")
        return destino, []
    if ext == ".docx":
        try:
            from docx import Document
        except ImportError:
            raise Problema("Falta python-docx para leer Word. Copia el texto a un archivo .txt y vuelve a intentar.")
        d, partes = Document(origen), []
        for b in d.element.body.iter():
            if b.tag.endswith("}p"):
                partes.append("".join(x.text or "" for x in b.iter() if x.tag.endswith("}t")))
        destino = destino.with_suffix(".txt")
        destino.write_text(tapa.texto("\n".join(partes)), encoding="utf-8")
        return destino, ["De Word se entrega solo el texto, sin imágenes, encabezados de página ni comentarios."]
    if ext == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            raise Problema("Falta pypdf para leer PDF. Copia el texto a un archivo .txt y vuelve a intentar.")
        paginas = [p.extract_text() or "" for p in PdfReader(origen).pages]
        if sum(len(p.strip()) for p in paginas) < 20 * len(paginas):
            raise Problema("Ese PDF es una foto o un escaneo, así que no tiene texto que tapar. Tapa los datos en la imagen.")
        destino = destino.with_suffix(".txt")
        destino.write_text(tapa.texto("\n\n".join(f"Página {i}\n{p}" for i, p in enumerate(paginas, 1))), encoding="utf-8")
        return destino, ["Del PDF se entrega solo el texto, con el número de página. Las imágenes no pasan."]
    raise Problema("Leo Excel, CSV, Word, texto y PDF con texto. Las fotos no.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archivo", type=Path)
    p.add_argument("--salida", type=Path, required=True, help="carpeta donde dejar la copia")
    p.add_argument("--nombre", action="append", default=[], help="nombre de persona o empresa que hay que tapar; se repite")
    p.add_argument("--dejar", action="append", default=[], help="dato que no se debe tapar; se repite")
    p.add_argument("--lista", action="store_true", help="guarda aparte qué código es quién, para regresarlos después")
    a = p.parse_args()

    def principal():
        if not a.archivo.exists():
            raise Problema("No encontré el archivo.")
        a.salida.mkdir(parents=True, exist_ok=True)
        t = Tapador(a.nombre, a.dejar)
        ext = ".env" if a.archivo.name.lower().startswith(".env") else a.archivo.suffix.lower()
        final = {".docx": ".txt", ".pdf": ".txt", ".env": ".txt", ".xlsm": ".xlsx"}.get(ext, ext)
        base, n = "copia-tapada", 1
        while (a.salida / (base + final)).exists():
            n += 1
            base = f"copia-tapada-{n}"
        destino = a.salida / (base + (ext if ext != ".env" else ".txt"))
        if destino.resolve() == a.archivo.resolve():
            raise Problema("La copia no puede quedar encima del original. Usa otra carpeta.")
        hecho, avisos = procesar(a.archivo, destino, t, ext)
        if a.lista and t.vistos:
            with open(a.salida / "NO-COMPARTIR-lista.csv", "w", encoding="utf-8-sig", newline="") as f:
                w = csv.writer(f)
                w.writerow(["Código", "Dato"])
                w.writerows((c, "'" + v if v[:1] in "=+-@" else v) for (k, _), (c, v) in t.vistos.items() if k != "CLAVE")
        return {"copia": str(hecho), "tapados": dict(t.cuenta), "distintos": dict(t.por_tipo),
                "encontro_claves": t.cuenta["CLAVE"] > 0, "avisos": avisos}
    return correr(principal)


if __name__ == "__main__":
    sys.exit(main())
