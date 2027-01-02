"""Lectura de archivos desordenados y hojas de Excel, para las skills de OPR.

Este archivo se copia igual a cada skill desde comun/. Hecho por OPR Solutions, licencia MIT.
No usa internet ni manda datos a ningún lado.
"""
import csv
import io
import json
import re
import sys
import unicodedata
from datetime import date, datetime, timedelta

MESES = {m: i for i, g in enumerate(
    ["ene enero jan", "feb febrero", "mar marzo", "abr abril apr", "may mayo", "jun junio", "jul julio",
     "ago agosto aug", "sep sept septiembre", "oct octubre", "nov noviembre", "dic diciembre dec"], 1)
    for m in g.split()}


class Problema(Exception):
    """Algo que la persona puede arreglar; el texto se le puede enseñar."""


def llano(v):
    s = unicodedata.normalize("NFKD", str(v if v is not None else ""))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return re.sub(r"(\d) (kgs?|grs?|g|ml|lts?|l|oz|cm|mm|m|pzas?|pz)\b", r"\1\2", s)  # "25 kg" y "25KG" son lo mismo


def leer_tablas(ruta):
    if ruta.lower().endswith((".xlsx", ".xlsm")):
        try:
            from openpyxl import load_workbook
        except ImportError:
            raise Problema("Falta openpyxl para leer Excel. Guarda el archivo como CSV y vuelve a intentar.")
        try:
            libro = load_workbook(ruta, data_only=True)
        except Exception as e:
            raise Problema(f"No se pudo abrir el Excel ({type(e).__name__}). Puede tener contraseña o estar dañado.")
        return [(h.title, [list(f) for f in h.iter_rows(values_only=True)]) for h in libro.worksheets]
    if ruta.lower().endswith((".xls", ".numbers", ".ods", ".pdf")):
        raise Problema("Ese formato no se puede leer directo. Ábrelo y guárdalo como .xlsx o .csv.")
    crudo = open(ruta, "rb").read()
    codigos = ("utf-8-sig", "cp1252", "latin-1")
    # Excel de Mac guarda "CSV (Macintosh)": un acento suyo entre letras se reconoce por estos bytes.
    # Si hay acentos de Windows (0xC0 a 0xFF) no es de Mac. Un apóstrofo o un guion largo solos tampoco cuentan.
    if not re.search(rb"[\xc0-\xff]", crudo) and re.search(
            rb"[A-Za-z][\x87\x8e\x9c]|[aeiouAEIOU]\x96[aeiou]|[cdfrCDFR]\x92a|\x97n(?![a-z])", crudo):
        codigos = ("utf-8-sig", "mac_roman")
    for cod in codigos:
        try:
            texto = crudo.decode(cod)
            break
        except UnicodeDecodeError:
            continue
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    muestra = "\n".join(texto.splitlines()[:20])
    sep = max(",;\t|", key=muestra.count)
    return [("datos", list(csv.reader(io.StringIO(texto), delimiter=sep)))]


def leer_total(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    s = str(v or "").strip()
    negativo = s.startswith("(") or "-" in s
    s = re.sub(r"[^\d.,]", "", s)
    if not re.search(r"\d", s):
        return None
    if "," in s and "." in s:
        s = s.replace(",", "") if s.rfind(".") > s.rfind(",") else s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".") if re.fullmatch(r"\d+,\d{1,2}", s) else s.replace(",", "")
    elif s.count(".") > 1:
        s = s.replace(".", "")
    try:
        n = float(s)
    except ValueError:
        return None
    return -n if negativo else n


def orden_fechas(valores):
    """dma, mda o None si no hay forma de saber."""
    dma = mda = pares = 0
    for v in valores:
        m = re.match(r"\s*(\d{1,2})[/\-. ](\d{1,2})[/\-. ]\d{2,4}", v) if isinstance(v, str) else None
        if m:
            a, b = int(m[1]), int(m[2])
            pares += 1
            dma += a > 12
            mda += b > 12
    if not pares:
        return "dma", False
    if dma and mda:
        return "dma", True
    if mda:
        return "mda", False
    return "dma", not dma


def leer_fecha(v, orden):
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if isinstance(v, (int, float)) and 30000 < v < 80000:
        return date(1899, 12, 30) + timedelta(days=int(v))
    s = str(v or "").strip()
    try:
        if m := re.match(r"(\d{4})[/\-.](\d{1,2})[/\-.](\d{1,2})", s):
            return date(int(m[1]), int(m[2]), int(m[3]))
        if m := re.match(r"(\d{1,2})[/\-. ](\d{1,2})[/\-. ](\d{4}|\d{2})\b", s):
            a, b, y = int(m[1]), int(m[2]), int(m[3])
            y += 2000 if y < 100 else 0
            d, mes = (a, b) if orden == "dma" else (b, a)
            return date(y, mes, d)
        p = [x for x in llano(s).split() if x not in ("de", "del")]
        mes = next((MESES[x] for x in p if x in MESES), None)
        nums = [int(x) for x in p if x.isdigit()]
        if mes and len(nums) >= 2:
            return date(nums[1] + (2000 if nums[1] < 100 else 0), mes, nums[0])
    except ValueError:
        pass
    return None


def seguro(v):
    """Evita que un texto del archivo original se convierta en fórmula."""
    return "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@") else v


PRODUCTO = ["producto", "articulo", "descripcion", "concepto", "nombre", "item", "mercancia", "servicio"]
CANTIDAD = ["cantidad", "piezas", "pzas", "pza", "cant", "unidades", "vendidas", "pedidas", "qty"]
FECHA = ["fecha", "dia", "fecha de venta", "date", "fecha de compra"]


def cargar(ruta, columnas, necesarias, forzadas=None):
    """Busca la tabla que trae las columnas necesarias y regresa sus renglones como diccionarios.

    columnas: {"producto": ["producto", "articulo"]}. Primero busca encabezados iguales y luego parecidos.
    Cada renglón trae los valores tal como vienen y "_renglon", su número en el archivo.
    """
    forzadas, mejor, vistos = forzadas or {}, None, []
    for _, filas in leer_tablas(str(ruta)):
        for i, fila in enumerate(filas[:25]):
            enc = [llano(c) for c in fila]
            if not vistos and sum(bool(e) for e in enc) >= 2:
                vistos = [str(c) for c in fila if c not in (None, "")]
            pos = {d: enc.index(llano(v)) for d, v in forzadas.items() if v and llano(v) in enc}
            for exacto in (True, False):
                for dato, nombres in columnas.items():
                    if dato in pos:
                        continue
                    for n in nombres:
                        j = next((j for j, e in enumerate(enc) if e and j not in pos.values()
                                  and (e == n if exacto else re.search(rf"\b{n}\b", e))), None)
                        if j is not None:
                            pos[dato] = j
                            break
            if set(necesarias) <= pos.keys():
                puntos = (len(pos), len(filas) - i)
                if mejor is None or puntos > mejor[0]:
                    mejor = (puntos, i, pos, filas)
                break
    if mejor is None:
        raise Problema("No encontré las columnas " + ", ".join(necesarias) + ". Encabezados que veo: "
                       + (", ".join(vistos) or "ninguno") + ".")
    _, i, pos, filas = mejor
    salida = []
    for n, f in enumerate(filas[i + 1:], i + 2):
        if any(c not in (None, "") for c in f):
            d = {k: (f[j] if j < len(f) else None) for k, j in pos.items()}
            if not any(llano(v).startswith("total") for v in d.values() if isinstance(v, str)):
                salida.append({**d, "_renglon": n})
    return salida, {k: str(filas[i][j]) for k, j in pos.items()}


def fechas(renglones, orden=None):
    """Convierte la columna fecha. Regresa los renglones con fecha, cuántos no se leyeron y si hay duda."""
    o, duda = orden_fechas([r.get("fecha") for r in renglones])
    if orden:
        o, duda = orden, False
    buenos = []
    for r in renglones:
        f = leer_fecha(r.get("fecha"), o)
        if f:
            buenos.append({**r, "fecha": f})
    return buenos, len(renglones) - len(buenos), duda


AVISO_FECHAS = ("Las fechas se pueden leer como día/mes o como mes/día. Se leyeron como día/mes; "
                "confírmalo antes de usar el resultado.")


def hoja(libro, nombre, titulo, sub, columnas, filas):
    """Agrega una hoja con el estilo de OPR. columnas: [(título, ancho, formato o None)]."""
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    h = libro.create_sheet(nombre)
    h.sheet_view.showGridLines = False
    h["A1"], h["A2"] = titulo, sub
    h["A1"].font = Font(name="Arial", size=18, bold=True, color="121316")
    h["A2"].font = Font(name="Arial", size=10, color="46443F")
    h.row_dimensions[1].height, h.row_dimensions[4].height = 30, 32
    for j, (t, ancho, _) in enumerate(columnas, 1):
        c = h.cell(4, j, t)
        c.font = Font(name="Arial", size=10, bold=True, color="F0EEEC")
        c.fill = PatternFill("solid", fgColor="121316")
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="left", indent=1)
        c.border = Border(bottom=Side(style="medium", color="C9A55C"))
        h.column_dimensions[c.column_letter].width = ancho
    for i, fila in enumerate(filas, 5):
        for j, (v, (_, _, formato)) in enumerate(zip(fila, columnas), 1):
            c = h.cell(i, j, seguro(v))
            c.font = Font(name="Arial", size=10, bold=j == 1, color="121316")
            c.alignment = Alignment(wrap_text=True, vertical="top", indent=1,
                                    horizontal="right" if isinstance(v, (int, float)) else "left")
            c.border = Border(bottom=Side(style="thin", color="D5D2CE"))
            if formato:
                c.number_format = formato
    h.freeze_panes = "B5"
    h.page_setup.orientation, h.page_setup.fitToWidth, h.page_setup.fitToHeight = "landscape", 1, 0
    h.sheet_properties.pageSetUpPr.fitToPage = True
    return h


def notas(libro, lineas):
    """Última hoja: cómo se hizo la cuenta, en palabras."""
    from openpyxl.styles import Alignment, Font
    h = libro.create_sheet("Cómo se calculó")
    h.sheet_view.showGridLines = False
    h.column_dimensions["A"].width = 100
    for i, t in enumerate(["Cómo se calculó", *lineas, "Hecho con una skill de OPR Solutions. oprsolutions.mx"], 1):
        c = h.cell(i, 1, t)
        c.font = Font(name="Arial", size=18 if i == 1 else 10, bold=i == 1, color="121316")
        c.alignment = Alignment(wrap_text=True, vertical="top")


def libro_nuevo():
    from openpyxl import Workbook
    libro = Workbook()
    libro.remove(libro.active)
    return libro


def numero(v, que):
    n = leer_total(v)
    if n is None:
        raise Problema(f"No pude leer {que}: {v!r}.")
    return n


def correr(principal):
    """Ejecuta y enseña los problemas como un texto claro, no como un error de programa."""
    try:
        print(json.dumps(principal(), ensure_ascii=False, indent=1, default=str))
        return 0
    except FileNotFoundError as e:
        error = f"No encontré el archivo {e.filename}."
    except Problema as e:
        error = str(e)
    except ValueError as e:
        if "isoformat" not in str(e):
            raise
        error = "Esa fecha no se entiende. Escríbela así: 2026-12-31."
    print(json.dumps({"error": error}, ensure_ascii=False))
    return 1
