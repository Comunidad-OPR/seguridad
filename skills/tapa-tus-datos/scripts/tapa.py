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
import unicodedata
from collections import Counter
from pathlib import Path

from nombres import APELLIDOS, COMUNES, GENERICOS, PILA
from opr_datos import Problema, correr, llano


def luhn(s):
    d = [int(c) for c in re.sub(r"\D", "", s)][::-1]
    return sum(x if i % 2 == 0 else (x * 2 - 9 if x > 4 else x * 2) for i, x in enumerate(d)) % 10 == 0


def digitos(*cuantos):
    return lambda s: len(re.sub(r"\D", "", s)) in cuantos


def no_es_fecha(s):
    return not re.fullmatch(r"(?:19|20)\d\d[ -]?\d\d[ -]?\d\d|\d\d[ -]\d\d[ -](?:19|20)\d\d", s.strip())


FECHA6 = r"\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])"
VALOR = r"[\"']?((?:(?<=\")[^\"\n]{3,}(?=\")|(?<=')[^'\n]{3,}(?=')|[^\s\"',;]{3,}))"
SECRETO = r"(?:contrase[ñn]a|passwords?|passwd|pwd|passphrase|pass|nip|pin|token|secret|(?:api|access|private|secret)[ _-]?key|cvv|cvc)"
LUGAR = r"(?:wi-?fi|internet|la red|red|correo|gmail|banco|cajero|cuenta|app|sistema|portal|sat|usuario|facebook|instagram|computadora|caja|alarma|puerta)"
NO_CLAVE = (r"(?!(?:muy|que|una?|para|la|lo|las|los|misma|obligatori[ao]|necesari[ao]|incorrect[ao]|correct[ao]|personal|secret[ao]|segur[ao]|"
            r"importante|diferente|distint[ao]|igual|esta|este|cuando|como|nuev[ao]|opcional|inv[aá]lid[ao]|d[eé]bil|cort[ao]|larg[ao])\b)")
EN_CALLE = r"(?:[^\n,;\[.]|\.(?!\s)|(?<=\b\w)\.|(?<=\b\w\w)\.|(?<=\b\w\w\w)\.|(?<=[Gg]ral)\.|(?<=[Pp]rof)\.)"  # un punto y seguido termina la calle, "Gral." no
NOMBRE_CALLE = rf"(?:(?:de|del|la|las|los|el)\s+)*[A-ZÁÉÍÓÚÜÑ\d]{EN_CALLE}{{1,45}}?"
NUMERO = r"(?:,?\s*(?:#|(?i:no\.?|n[uú]m\.?|n[uú]mero)(?=[\s\d]))?\s*\d{1,5}(?:\s?-?[A-Z]\b)?(?!\d)|,?\s+(?i:s/?n)\b\.?)"
COLONIA = (r"(?:,?\s*(?i:int(?:erior)?\.?|depto\.?|local)\s*[\w-]{1,6})?"
           r"(?:,?\s*(?i:col\.?|colonia|fracc\.?|fraccionamiento|barrio)\s+[^\n,;.\[]{2,40})")
# El orden importa: primero lo más específico. (nombre, patrón, comprobación, grupo que se tapa)
# Palabras que suelen ir entre la etiqueta y el número: "placas del carro: ...", "INE con folio ...".
RELLENO = (r"(?:\s*\b(?:de|del|la|las|el|su|mi|es|son|n[uú]m(?:ero)?|no|folio|elector|votar|para|cic|ocr|idmex|manejo|conducir|chofer|tipo [a-e]|carro|coche|auto|"
           r"camioneta|veh[ií]culo|unidad|mexican[oa]|federal|estatal|circulaci[oó]n|nuev[ao]s?|vigente|oficial|con)\b\.?){0,5}"
           r"\s*(?:\((?:cic|ocr|idmex)\))?[\"']?\s*[:#=]?\s*[\"'(]?\s*(?:<<)?")
PLACA = (r"(?!(?:PVC|PTR|MDF|LED|OSB) )(?:[A-Z]{3}[ -]\d{2}[ -]\d{2}|[A-Z]{3}[ -]?\d{3,4}(?:[ -]?[A-Z])?|\d{3}[ -]?(?!(?:cms|mts|pza|pzs|kgs)\b)[A-Z]{3}|[A-Z]{2}[ -]?\d{4,5}|"
         r"[A-Z]\d{2}[ -]?[A-Z]{3}|\d{2}[ -][A-Z]{2}[ -]\d{2}|\d{3}-[A-Z]{2}-\d|\d{2}-[A-Z]{2}-\d[A-Z\d]|[A-Z]{2} \d{2} \d{3})")
# Una columna de identificaciones se tapa entera. Solo en un inventario ("placas" y "precio") se exige la forma, porque ahí son cantidades.
FORMAS = {"IDENTIFICACION": r"[A-Z]{0,4}-?\d{6,18}", "INE": r"(?:IDMEX)?\d(?:[ -]?\d){8,17}", "PASAPORTE": r"[A-Z]{0,3}-?\d{6,10}", "LICENCIA": r"[A-Z]{0,3}-?\d{6,12}", "PLACAS": PLACA}

PATRONES = [(t, re.compile(p, re.S), v, g) for t, p, v, g in [
    ("CLAVE", r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", None, 0),
    ("CLAVE", r"(?i)\b[a-z][a-z0-9+.-]*://[^\s:/@]+:([^\s@/]+)@", None, 1),
    ("CLAVE", r"(?im)^[ \t]*(?:export[ \t]+)?[\w.-]*(?:password|passwd|pwd|secret|token|api_?key|access_?key|private_?key|contrasena|contraseña)[\w.-]*=[ \t]*([^\n]*[^\s])", None, 1),
    ("CLAVE", r"\b(?:sk|pk|rk)[-_](?:live|test|ant|proj)[-_][\w-]{10,}|\bAKIA[0-9A-Z]{16}\b|\bAIza[\w-]{30,}|"
              r"\bgh[pousr]_\w{30,}|\bAPP_USR-[\w-]{20,}|\bxox[abp]-[\w-]{10,}|\beyJ[\w-]{15,}\.[\w-]{10,}\.[\w-]*", None, 0),
    ("CLAVE", r"(?i)\b(?:contrase[ñn]as|claves de acceso)\s*:\s*([^\n]{3,})", None, 1),
    ("CLAVE", r"(?i)\bcontrase[ñn]a(?:\s+(?!es\b)\w+){0,3}\s*:\s*([^\n,;\"'\[]{3,}?)(?=[,;\n\"']|\.\s|\.?\s*$)", None, 1),
    ("CLAVE", rf"(?i)(?<![^\W_]){SECRETO}(?:_\w+)?(?:\s+(?:de|del|para|en)\s+[\w ]{{1,20}}?)?[\"']?\s*(?:[:=]|\bes\s*:)\s*{VALOR}", None, 1),
    ("CLAVE", rf"(?i)\bclave(?:\s+de\s+acceso|\s+(?:de|del|para)\s+(?:la\s+|el\s+)?{LUGAR})?[\"']?\s*(?:[:=]|\bes\s*:)\s*{VALOR}", None, 1),
    ("CLAVE", rf"(?i)\b{SECRETO}(?:\s+(?:de|del|para|en)\s+[\w ]{{1,20}}?)?\s+es\s+{NO_CLAVE}{VALOR}", None, 1),
    ("CLAVE", rf"(?i)\b(?:(?:mi|tu|su|nuestra)\s+clave(?:\s+(?:de|del|para)\s+\w+)?|clave\s+(?:de\s+acceso|(?:de|del|para)\s+(?:la\s+|el\s+)?{LUGAR}))\s+es\s+{NO_CLAVE}{VALOR}", None, 1),
    ("CLAVE", rf"(?i)\bclave\s+es\s+{NO_CLAVE}([^\s\"',;.]{{3,}})(?=\s*(?:[.,;\n]|$))", None, 1),
    ("CLAVE", r"(?i)(?<!\[)\b(?:contraseña|contrasena|password|passwd|pwd|clave de acceso|clave|nip|pin|token|api[ _-]?key|cvv|cvc)"
              r"\b(?:\s+(?:es|de\s+\w+\s+es))?\s*[:=]?\s*[\"']?((?=[^\s\"',;]*[\d!@#$%&*_])[^\s\"',;\[]{3,})", None, 1),
    ("INE", rf"(?i)\b(?:ine|ife|credencial|idmex|ocr|cic)(?![a-z]){RELLENO}(\d(?:[ -]?\d){{8,17}}(?:<<\d+)?)(?!\d)", None, 1),
    ("PASAPORTE", rf"(?i)\bpasaportes?\b{RELLENO}([A-Z]{{0,3}}-?\d{{6,10}})(?![\w-])", None, 1),
    ("LICENCIA", rf"(?i)\b(?:licencia\b|lic\.){RELLENO}([A-Z]{{0,4}}-?\d{{6,12}})(?![\w-])", None, 1),
    ("PLACAS", rf"(?i)\bplacas?\b{RELLENO}({PLACA})(?![\w-])", None, 1),
    ("CORREO", r"[\w.+%-]+@[\w-]+(?:\.[\w-]+)+", None, 0),
    ("CURP", rf"(?i)\b[A-Z]{{4}}{FECHA6}[HMX][A-Z]{{5}}[A-Z\d]\d\b", None, 0),
    ("CLAVE DE ELECTOR", r"(?i)\b[A-Z]{6}\d{8}[HM]\d{3}\b", None, 0),
    ("RFC", rf"(?i)(?<![A-ZÑ&\d])[A-ZÑ&]{{3,4}}[ -]?{FECHA6}[ -]?[A-Z\d]{{2}}[A\d](?![A-Z\d])", None, 0),
    ("CUENTA CLABE", r"(?<!\d)\d(?:[ -]?\d){17}(?!\d)", None, 0),
    ("CUENTA", r"(?i)\b(?:cuenta|cta\.?|clabe)\s*(?:n[uú]m(?:ero)?\.?|no\.?)?\s*:?\s*(\d(?:[ -]?\d){7,16})(?!\d)", None, 1),
    ("SEGURO SOCIAL", r"(?i)\b(?:nss|imss|seguro social)\b\D{0,12}(\d(?:[ -]?\d){10})(?!\d)", None, 1),
    ("TARJETA", r"(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)", luhn, 0),
    ("TELEFONO", r"(?<![\w+])\+\d{1,3}(?:[ .-]?\(?\d{1,4}\)?){2,6}(?![\d\w])", digitos(*range(8, 16)), 0),
    ("TELEFONO", r"(?<![\d$.,\w-])(?:\+?52[ .-]?(?:1[ .-]?)?)?\(?\d{2,3}\)?[ .-]?\d{3,4}[ .-]?\d{4}(?![\d\w]|[.,]\d)", digitos(10, 12, 13), 0),
    ("TELEFONO", r"(?<![\d$.,\w-])\(?\d{2,3}\)?(?:[ .-]?\d{2}){4}(?![\d\w]|[.,]\d)", digitos(10), 0),
    ("TELEFONO", r"(?i)\b(?:tel(?:[eé]fono)?s?|cel(?:ular)?(?:es)?|whats(?:app)?|m[oó]vil|phone|mobile|ll[aá]m[a-z]*|marc[a-z]+)\b[\"']?[\s.:#=]*[\"']?"
                 r"(?:(?:es|al|no|n[uú]mero|casa|oficina)\b[\s.:]*){0,2}(\(?\d(?:[ .()-]{0,2}\d){6,7})(?![\d\w]|[.,-]\d)", no_es_fecha, 1),
    ("DIRECCION", r"(?i)\b(?:direcci[oó]n|domicilio)(?:\s+(?:de|del)\s+\w+)?[\"']?\s*[:=]\s*[\"']?([^\n\"\[]{4,90}?)(?=[\"'\n;\[]|\.\s|$)", None, 1),
    ("DIRECCION", rf"\b(?i:calle|av\.|avenida|blvd\.?|boulevard|bulevar|privada|calzada|carretera)\s+{EN_CALLE}{{2,50}}?{NUMERO}{COLONIA}?", None, 0),
    ("DIRECCION", rf"\b(?i:avd?a?|priv\.?|cerrada|cda\.?|and\.?|andador|prol\.?|prolongaci[oó]n|callej[oó]n|circuito|camino|paseo|retorno|calz\.?|carr\.?|perif[eé]rico)"
                  rf"\s+{NOMBRE_CALLE}{NUMERO}{COLONIA}?", None, 0),
    ("DIRECCION", rf"(?<!\w)[Cc][./]\s*[A-ZÁÉÍÓÚÜÑ\d]\w*(?:\s+\w+){{0,3}}?{NUMERO}(?:{COLONIA}|(?=\s*(?:[,.;)\n]|$)))", None, 0),
    ("DIRECCION", rf"\b[A-ZÁÉÍÓÚÜÑ]\w+\.?(?:\s+(?:de|del|la|las|los|[A-ZÁÉÍÓÚÜÑ]\w*\.?)){{0,4}}{NUMERO}(?:{COLONIA}|,?\s*(?i:int|interior|depto|departamento)\.?\s*[\w-]{{1,6}})", None, 0),
]]
# Se tapa solo lo que casi seguro es contraseña: junto a estas palabras y con minúsculas y números, o con signos.
# Lo demás (modelos, folios, combinaciones sueltas) no se toca: se avisa el renglón.
TAPA_CLAVE = re.compile(r"(?i)(?<![^\W_])(?:wi[- ]?fi|internet|claves?|contrase[ñn]as?|passwords?|pass|pw|psw|nip|pin|login|user|usuario|admin|credenciales|hotspot)(?![^\W_])")
HABLA_DE_CLAVES = re.compile(TAPA_CLAVE.pattern + r"|(?i:(?<![^\W_])(?:red|token|acceso|caja fuerte|alarma|candado|port[oó]n|router|m[oó]dem|netflix|combinaci[oó]n|abren? con|para entrar|se conectan|INFINITUM\w*)(?![^\W_]))")
CLAVE_DE_COSA = re.compile(r"(?i)\bclaves?\s+(?:de\s+|del\s+)?(?:producto|prod\b|art[ií]culo|interna|cliente|elector|sat|cat[aá]logo)")
SUELTA = re.compile(r"(?<![\w@./#*\[-])(?=[^\s,;\[\]]*[^\W\d_])(?=[^\s,;\[\]]*\d)[\w!@#$%&*+?.\-]{5,}[\w!@#$%&*+?]")
NO_ES_CLAVE = re.compile(r"(?i)(?:\d+(?:[.,]\d+)?(?:ghz|mhz|mbps|mb|gb|megas|am|pm|hrs?)|.*[_-][25](?:\.4)?g(?:hz)?|www\..*|.*\.(?:com|mx)|\d+(?:er|ro|do|to|vo))")
DE_PAPEL = re.compile(r"(?i)\b(?:folio|pedido|gu[ií]a|modelo|factura|lote|sku|orden)\W{0,4}$")
COMBINACION = re.compile(r"(?i)(?:\babren? con|\bcombinaci[oó]n\b[^\n\d]{0,25}?)\s*(?<![\d$])(\d{2}(?:[- ]\d{2}){1,3}|\d{3,8})(?!\d|\s*(?:pesos|mm|cm|piezas))")
CIERRA = re.compile(r"(?i)\b(?:caja fuerte|candado|port[oó]n|alarma|clave|chapa)\b")
# Nombres que el programa no conoce: no se tapan, se avisa el renglón.
TRATO = re.compile(r"(?i)\b(?:do[ñn]a|don|se[ñn]ora?|sra?\.?|profe|doctora?|lic\.|ing\.)\s+[^\W\d_]{3,}")
MAYUSCULA = re.compile(r"(?<=[a-záéíóúñ0-9,] )[A-ZÁÉÍÓÚÑ][a-záéíóúñ]{2,}|(?<=[(\"“])[A-ZÁÉÍÓÚÑ][a-záéíóúñ]{2,}|(?<=\b[A-Z]\. )[A-ZÁÉÍÓÚÑ][a-záéíóúñ]{2,}|"
                       r"(?:^\W*|[.;:!?]\s+)[A-ZÁÉÍÓÚÑ][a-záéíóúñ]{2,}(?=\s*:|\s+(?:\w+ó\b|(?:se|me|le|nos|no|ya|ha|aún|todavía)\s|deb\w+|dice|quiere|va\b|vino))")

# Lo que parece un dato pero no se puede asegurar: no se tapa, se avisa dónde está.
DUDAS = [("posible nombre", re.compile(r"(?i)\b(?:cliente|nombre|paciente|destinatario|contacto|recibe|proveedor)\s*:\s*[^\W\d_]{2}")),
         ("posible teléfono", re.compile(r"(?<![\w.,$/-])\d{3}[ -]\d{2}[ -]?\d{2}(?![\w/-]|[.,]\d)|(?<![\w.,$/-])\d{2}(?:[ -]\d{2}){3}(?![\w/-]|[.,]\d)")),
         ("posible identificación", re.compile(r"(?i)\b(?:ine|ife|idmex|credencial|identificaci[oó]n|pasaportes?|passport|matr[ií]cula|placas?|licencia|lic\.)(?![a-z])[^\n]{0,40}?"
                                              r"\b(?:[A-Z]{1,4}[ -]?\d{2,}|\d{2,3}[ -]?[A-Z]{2,3}\b|\d(?:[ -]?\d){5,})")),
         ("posible dirección", re.compile(r"(?i)\b(?:colonia|col\.|depto\.?|fracc\.?)\s+\w")),
         ("posible nombre", re.compile(r"(?:\b(?:C\.|Sra?\.|Srita\.)|(?i:representad[oa] por))\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+")),
         ("posible correo", re.compile(r"(?i)[\w.+-]\s+@\s+[\w-]|[\w.+-]\s*(?:\(arroba\)|\[arroba\]|\barroba\b)\s*[\w-]")),
         ("posible contraseña", re.compile(r"(?i)\b(?:contrase[ñn]as?|passwords?|clave de acceso|token de acceso)\b(?![^\n]{0,40}¦)")),
         ("posible dirección", re.compile(r"\b(?i:calle|avenida|av\.?|colonia|col\.|fraccionamiento)\s+(?:(?:de|del|la|los|las)\s+)?[A-ZÁÉÍÓÚÜÑ]"))]

COLUMNAS = {
    "TELEFONO": r"\b(tels?|telefonos?|celular(es)?|cels?|whats|whatsapp|movil(es)?|phone|mobile)\b", "CORREO": r"\b(correos?|emails?|e mail|mail)\b",
    "RFC": r"\brfc\b", "CURP": r"\bcurp\b",
    "DIRECCION": r"\b(direccion(es)?|domicilios?|calles?|colonia|ubicacion|entregar en|lugar de entrega|address|street)\b",
    "CUENTA": r"\b(clabe|cuentas?|tarjetas?|iban)\b", "CLAVE": r"\b(contrasenas?|passwords?|clave de acceso|nip|pin|token)\b",
    "NACIMIENTO": r"\b(nacimiento|cumpleanos)\b",
    "INE": r"\b(ine|ife|credencial(es)?|idmex|ocr|cic)\b", "PASAPORTE": r"\b(pasaportes?|passport)\b", "LICENCIA": r"^(?!.*\b(tipo|vigencia|vence)\b).*\blicencias?\b",
    "PLACAS": r"\bplacas?\b", "IDENTIFICACION": r"\b(identificacion(es)?|matricula)\b", "SEGURO SOCIAL": r"\b(nss|imss|seguro social)\b",
}
APELLIDO = r"\b(apellidos?|last name|surname)\b"
PROVEEDOR = r"\b(proveedor(es)?|supplier|vendor)\b"
NOMBRES = (r"\b(clientes?|clientas?|nombres?|pacientes?|alumn[oa]s?|soci[oa]s?|contactos?|emplead[oa]s?|comprador(es|a)?|receptor|razon social|titular(es)?|"
           r"personas?|destinatari[oa]s?|remitente|quien|recib[ei]o?|atendio|atiende|entregado a|beneficiari[oa]s?|responsables?|huesped(es)?|invitad[oa]s?|"
           r"inquilin[oa]s?|arrendatari[oa]|arrendador|propietari[oa]s?|duen[oa]s?|tutor|padre|madre|conyuge|aval|vendedor(es|a)?|asesor(es|a)?|chofer|"
           r"repartidor(es)?|usuari[oa]s?|empresas?|maestr[oa]s?|medico|doctor|candidat[oa]s?|trabajador(es|a)?|colaborador(es)?|representante|"
           r"name|customers?|clients?|contact)\b")
NO_NOMBRE = (r"\b(productos?|id|numero|num|no|tipo|articulos?|archivo|clave|codigo|folio|cantidad|total(es)?|monto|importe|saldo|estado|estatus|status|ciudad|"
             r"municipio|fechas?|desde|dia|mes|hora|edad|genero|sexo|categoria|nivel|puntos|descuento|precio|pagos?|deuda|adeudo|ventas|compras|pedidos|visitas|"
             r"notas?|observaciones|observacion|comentarios?|servicio|platillo|sucursal|proyecto|curso|campana|marca|modelo|hoja)\b")
# Columnas donde una palabra suelta casi nunca es una persona ("Rosa", "Guadalupe").
SUAVES = r"\b(productos?|articulos?|platillos?|sabor|color|marca|modelo|categoria|ciudad|municipio|estado|sucursal|pais|zona|material|talla)\b"
INVENTARIO = r"\b(precio|existencias?|sku|stock|costo|unidad|inventario|piezas|codigo de barras|precios|cantidad(es)?|unidades|material|medidas?)\b"
CONECTAN = {"de", "del", "la", "las", "los", "el", "y", "a", "o", "en", "e", "con", "por", "para", "of", "the"}
ETIQUETAS = CONECTAN | set("""cliente clientes clienta clientas nombre nombres paciente pacientes alumno alumna alumnos socio socios contacto contactos empleado empleados
comprador receptor razon social titular persona personas destinatario destinataria remitente quien recibe recibio atendio atiende entregado beneficiario responsable huesped
invitado inquilino arrendatario arrendador propietario dueno tutor vendedor vendedora asesor chofer repartidor usuario empresa maestro medico doctor
proveedor proveedores apellido apellidos paterno materno completo completa principal telefono telefonos tel cel celular whatsapp movil fijo casa correo correos
electronico email mail rfc curp direccion domicilio calle colonia cp codigo postal ciudad municipio estado pais numero num no exterior interior ext int
cuenta clabe tarjeta contrasena password nacimiento cumpleanos edad sexo nss producto productos articulo servicio descripcion concepto cantidad precio unitario costo total subtotal
importe monto iva fecha hora dia mes ano folio id clave nota notas observaciones comentarios estatus status entrega pago saldo unidad piezas compras ventas pedido
factura sucursal ine ife placas placa pasaporte passport licencia credencial identificacion matricula conducir manejo chofer zona tipo categoria marca modelo sku existencia existencias stock name customer client phone address first last full date
enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre""".split())
TITULOS = {"sr", "sra", "srta", "don", "dona", "dr", "dra", "lic", "ing", "arq", "profe", "prof", "c", "senor", "senora", "familia", "mtro", "mtra"}
PALABRA = re.compile(r"[^\W_]+")
CODIGO = re.compile(r"\[[A-ZÑ ]+ \d+\]")
UNEN = re.compile(r"[\s.\-'’&/]{0,4}")
MAY = "A-ZÁÉÍÓÚÜÑ"
CON_ETIQUETA = re.compile(rf"\b(?i:(clientes?|nombre(?:\s+completo)?|paciente|alumn[oa]|destinatari[oa]|contacto|titular|recibe|atiende|atendi[oó]|vendedora?|remitente|"
                          rf"beneficiari[oa]|responsable|arrendatari[oa]|arrendadora?|empleado|name|customer)|(proveedor|supplier))[\"']?\s*[:=]\s*[\"']?"
                          rf"((?:[{MAY}][\w.'’&-]*)(?:[ \t]+(?:de|del|la|las|los|y|e|&|[{MAY}][\w.'’&-]*)){{0,5}}|[^\W\d_]+(?:[ \t][^\W\d_]+){{0,3}}(?=\s*(?:[,;.\"'\n]|$)))")

# Quien escribe en un chat exportado de WhatsApp, y las razones sociales.
EN_CHAT = re.compile(r"(?m)^\u200e?\[?\d{1,4}[/.-]\d{1,2}[/.-]\d{2,4},?[^\]\n]{3,18}?(?:\]| -) ~?\s?([^:\n]{2,45}):")
SOCIAL = re.compile(rf"\b([{MAY}][\w&'’.-]*(?:[ \t]+(?:de|del|la|las|los|y|e|&|[{MAY}][\w&'’-]*)){{0,6}}),?\s+(?:S\.?\s?A\.?(?!\w)|S\.?\s?de\s?R\.?\s?L|S\.?\s?C\.?(?!\w)|A\.\s?C\.)")


# Guiones largos y espacios duros que ponen Word y el celular: se vuelven normales para que el dato no se escape.
PARECIDOS = str.maketrans({c: " " for c in "\u00a0\u202f\u2007\u2009"} | {c: "-" for c in "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"})


def base(s):
    """Sin acentos y en minúsculas, letra por letra, para que las posiciones no cambien."""
    return "".join((unicodedata.normalize("NFD", c)[0].lower() or c)[0] for c in s)


def palabras(v):
    return [m.group() for m in PALABRA.finditer(base(str(v if v is not None else "")))]


def sin_cola(v, todo=False):
    """El nombre sin el teléfono o la nota que le pegaron al lado: "Ana López 81 1234 5678", "Ana López (la de Saltillo)"."""
    return re.split(r"\s*\+?\d[\d .-]{6,}" if todo else r"\s*(?:[(|;:\[]|\+?\d[\d .-]{6,})", str(v if v is not None else ""))[0]


def lleno(v):
    return v is not None and str(v).strip() != ""


def parece_persona(v):
    """El nombre empieza con uno de los frecuentes. No sirve para asegurar que alguien NO es una persona."""
    p = palabras(v)
    while p and p[0] in TITULOS:
        p = p[1:]
    return (isinstance(v, str) and 0 < len(p) <= 6 and p[0] in PILA and not re.search(r"\d", v)
            and all(x[0].isupper() or base(x) in APELLIDOS | PILA | {"de", "del", "la", "las", "los", "y"} for x in PALABRA.findall(v))
            and (p[0] not in COMUNES or (len(p) > 1 and p[-1] in APELLIDOS)))


class Tapador:
    def __init__(self, nombres=(), dejar=(), tapar_columnas=(), dejar_columnas=()):
        self.vistos, self.cuenta, self.por_tipo = {}, Counter(), Counter()
        self.dejar = {llano(d) for d in dejar}
        self.tapar_columnas, self.dejar_columnas = ({llano(c) for c in x} for x in (tapar_columnas, dejar_columnas))
        self.indice, self.partes, self.dudas, self.lugar, self.desde = {}, {}, {}, "", 0
        self.inventario = False
        for n in nombres:
            self.agrega(n)

    def codigo(self, tipo, valor, clave=None):
        """El mismo dato siempre recibe el mismo código, para que las cuentas sigan saliendo."""
        nombre = tipo in ("CLIENTE", "PROVEEDOR", "DIRECCION", "APELLIDO", "PERSONA")
        k = (tipo, clave or (" ".join(palabras(valor)) if nombre else re.sub(r"\W", "", str(valor)).lower()))
        if k not in self.vistos:
            self.por_tipo[tipo] += 1
            self.vistos[k] = (f"[{tipo} {self.por_tipo[tipo]}]", str(valor).strip())
        self.cuenta[tipo] += 1
        return self.vistos[k][0]

    def duda(self, que):
        self.dudas.setdefault(que, {})[self.lugar] = None  # sin repetir y sin recorrer la lista

    # Primera vuelta: juntar los nombres de todo el archivo
    def agrega(self, nombre, tipo="CLIENTE", clave=None):
        p = palabras(sin_cola(nombre))
        if sum(map(len, p)) < 3 or len(p) > 9 or all(x in GENERICOS or x in CONECTAN for x in p) or llano(nombre) in self.dejar or " ".join(p) in self.dejar:
            return
        lista = self.indice.setdefault(p[0], {})
        if tuple(p) in lista:
            if clave and lista[tuple(p)][1] != clave:
                lista[tuple(p)] = ("PERSONA", " ".join(p))  # dos personas se llaman igual
            return
        clave = clave or " ".join(p)
        lista[tuple(p)] = (tipo, clave)
        q = p[1:] if p[0] in TITULOS else p
        if len(q) > 1:  # "Lupita Garza" también aparece como "Lupita" o "Sra. Garza"
            for i, x in enumerate(q):
                if (q[0] in PILA or (i and x in APELLIDOS)) and len(x) > 2 and x not in CONECTAN and x not in self.dejar:
                    pila = i == 0 or (i == 1 and x in PILA and len(q) > 2)
                    self.partes.setdefault(x, [False, set()])
                    self.partes[x][0] |= pila
                    self.partes[x][1].add((tipo, clave))
        if q != p:
            self.agrega(" ".join(q), tipo, clave)

    def junta(self, s):
        """Busca nombres en un texto: después de "Cliente:" o un nombre frecuente seguido de otra palabra con mayúscula."""
        s = s.translate(PARECIDOS)
        for tipo, patron, vale, g in PATRONES:
            s = patron.sub(lambda m: m.group(0) if (vale and not vale(m.group(g))) else m.group(0).replace(m.group(g), " ¦ "), s)
        for m in [*EN_CHAT.finditer(s), *SOCIAL.finditer(s)]:
            self.agrega(m.group(1))
        for m in CON_ETIQUETA.finditer(s):
            if (m.group(1) or "").lower().startswith("nombre") and re.match(r"[ \t]+(?:de[ \t]+)?[a-zñ]", s[m.end():]) and base(m.group(3).split()[0]) not in PILA:
                continue  # "Nombre: Pastel de chocolate"
            self.agrega(re.sub(r"\s+(?:de|del|la|las|los|y|e|&)$", "", m.group(3)), "PROVEEDOR" if m.group(2) else "CLIENTE")
        t = [(m.group(), base(m.group()), m.start(), m.end()) for m in PALABRA.finditer(s)]
        i = 0
        while i < len(t):
            w, b, a, z = t[i]
            antes = t[i - 1][1] if i and s[t[i - 1][3]:a].strip() == "" else ""
            if b not in PILA or not w[0].isupper() or antes in {"san", "santa", "calle", "colonia", "avenida", "av", "hospital", "escuela", "ciudad", "villa"}:
                i += 1
                continue
            j, fin = i + 1, i
            while j < len(t) and j - i <= 6 and re.fullmatch(r"[ \t]{1,2}", s[t[j - 1][3]:t[j][2]]):
                x, y = t[j][0], t[j][1]
                if y in ("de", "del", "la", "las", "los") and fin == j - 1 or y in ("la", "las", "los") and t[j - 1][1] == "de":
                    j += 1
                    continue
                if not x[0].isupper() or (y in ETIQUETAS and y not in APELLIDOS) or not x.isalpha() or (w.isupper() and len(w) > 1 and y not in APELLIDOS and y not in PILA):
                    break
                fin, j = j, j + 1
                if fin - i >= 5:
                    break
            if fin > i and (b not in COMUNES or t[fin][1] in APELLIDOS or t[i + 1][1] in APELLIDOS):
                self.agrega(s[a:t[fin][3]])
            i = fin + 1

    # Segunda vuelta: tapar
    def nombres(self, s, suave):
        libres = [m.span() for m in CODIGO.finditer(s)]
        t = [(m.group(), m.start(), m.end()) for m in PALABRA.finditer(s) if not any(a <= m.start() < b for a, b in libres)]
        b = [base(x[0]) for x in t]
        sale, pos, i = [], 0, 0
        while i < len(t):
            hallado = None
            for p in sorted(self.indice.get(b[i], ()), key=len, reverse=True):
                n = len(p)
                if tuple(b[i:i + n]) == p and all(UNEN.fullmatch(s[t[x][2]:t[x + 1][1]]) for x in range(i, i + n - 1)):
                    if n == 1 and (suave or (p[0] in COMUNES and not t[i][0][0].isupper())):
                        if p[0] not in COMUNES:
                            self.duda("nombre que también está en la lista de clientes")
                        continue
                    hallado = (n, *self.indice[b[i]][p])
                    break
            if not hallado and not suave and b[i] in self.partes:
                pila, quienes = self.partes[b[i]]
                titulo = i and b[i - 1] in TITULOS and len(s[t[i - 1][2]:t[i][1]]) <= 2
                if titulo or (pila and (b[i] not in COMUNES or t[i][0][0].isupper()) and not (i and b[i - 1] in ("san", "santa"))):
                    hallado = (1, *next(iter(quienes))) if len(quienes) == 1 else (1, "PERSONA", b[i])
            if hallado and llano(s[t[i][1]:t[i + hallado[0] - 1][2]]) not in self.dejar:
                n, tipo, clave = hallado
                a, z = t[i][1], t[i + n - 1][2]
                sale += [s[pos:a], self.codigo(tipo, s[a:z], clave)]
                pos, i = z, i + n
            else:
                i += 1
        return "".join(sale) + s[pos:]

    def texto(self, s, suave=False, avisa=True):
        s = s.translate(PARECIDOS)
        for tipo, patron, vale, g in PATRONES:
            def cambia(m):
                v = m.group(g)
                if (vale and not vale(v)) or v.startswith("[") or llano(v) in self.dejar:
                    return m.group(0)
                a = m.start(g) - m.start()
                return m.group(0)[:a] + self.codigo(tipo, v) + m.group(0)[a + len(v):]
            s = patron.sub(cambia, s)
        if not suave:
            s = "\n".join(self.claves_sueltas(x) for x in s.split("\n"))
        s = self.nombres(s, suave)
        if avisa:
            self.revisa(s, suave)
        return s

    def claves_sueltas(self, l):
        def cambia(m, g=0):
            v = m.group(g)
            if llano(v) in self.dejar or (not g and (NO_ES_CLAVE.fullmatch(v) or DE_PAPEL.search(l[:m.start()])
                                                     or not (re.search(r"[a-zñ]", v) and re.search(r"\d", v) or re.search(r"[!@#$%&*+?.]", v)))):
                return m.group(0)
            a = m.start(g) - m.start()
            return m.group(0)[:a] + self.codigo("CLAVE", v) + m.group(0)[a + len(v):]
        if TAPA_CLAVE.search(l) and not CLAVE_DE_COSA.search(l):
            l = SUELTA.sub(cambia, l)
        return COMBINACION.sub(lambda m: cambia(m, 1), l) if CIERRA.search(l) else l

    def revisa(self, s, suave):
        """Anota dónde quedó algo que parece un dato, sin decir cuál."""
        lineas = s.split("\n") if not self.lugar else [s]
        for i, l in enumerate(lineas, 1):
            if len(lineas) > 1 or not self.lugar:
                self.lugar, solo = f"renglón {i + self.desde}", True
            else:
                solo = False
            libre = CODIGO.sub("¦", l)
            for que, p in DUDAS:
                if any(llano(m.group()) not in self.dejar for m in p.finditer(libre)):
                    self.duda(que)
            if HABLA_DE_CLAVES.search(libre):
                self.duda("posible contraseña")
            if not suave and any(base(m.group()) in PILA and base(m.group()) not in ("abril", "sol", "mar") and (m.group()[0].isupper() or base(m.group()) not in COMUNES)
                                 and base(m.group()) not in self.dejar for m in PALABRA.finditer(libre)):
                self.duda("posible nombre")
            if not suave and (TRATO.search(libre) or any(
                    base(m.group().split()[-1]) not in ETIQUETAS and base(m.group().split()[-1]) not in self.dejar for m in MAYUSCULA.finditer(libre))):
                self.duda("posible nombre")
            if solo:
                self.lugar = ""

    def celda(self, v, tipo, suave=False, clave=None):
        if not lleno(v) or isinstance(v, bool):
            return v
        if tipo in FORMAS:
            s = str(int(v) if isinstance(v, float) and v.is_integer() else v).strip()
            cifras = re.search(r"\d", s)
            cantidad = re.fullmatch(r"\$?\s*(?:\d{1,4}(?:[.,]\d+)?|[\d.,]+(?:\s*[x×]\s*[\d.,]+)+)\s*(?:mm|cms?|mts?|m|kgs?|pzas?|pzs|piezas)?\.?", s, re.I)
            if cantidad:
                return v
            if not cifras or (self.inventario and not re.fullmatch(FORMAS[tipo], s.strip("<"), re.I)):
                if cifras:
                    self.duda("posible identificación")
                return self.texto(v, suave) if isinstance(v, str) else v
        if tipo:
            if llano(v) in self.dejar or not llano(v) or not (tipo in FORMAS and re.search(r"\d", str(v))) and re.match(r"(?:no|sin|n a|na|pendiente|ningun[oa])\b(?! \d)", llano(v)) and len(llano(v)) < 20:
                return v
            if tipo in ("CLIENTE", "PROVEEDOR"):
                p = palabras(sin_cola(v, True)) or palabras(v)
                if p and all(x in GENERICOS or x in CONECTAN for x in palabras(v)):
                    return v
                q = p[1:] if p and p[0] in TITULOS and len(p) > 1 else p
                clave = clave or " ".join(q) or None
                otro = self.indice.get(q[0], {}).get(tuple(q), (tipo,))[0] if q else tipo
                tipo = tipo if otro == "PERSONA" else otro
            return self.codigo(tipo, v, clave)
        if isinstance(v, str):
            return self.texto(v, suave)
        if isinstance(v, float) and v.is_integer() and 10 ** 9 <= v < 10 ** 15:
            v = int(v)
        if isinstance(v, int) and 10 ** 9 <= v < 10 ** 19:  # teléfonos y cuentas guardados como número
            nuevo = self.texto(str(v), avisa=False)
            return v if nuevo == str(v) else nuevo
        return v

    def tipo(self, titulo):
        """Qué guarda una columna, por su título."""
        e = llano(titulo) if isinstance(titulo, str) else ""
        if not e or e in self.dejar_columnas:
            return None
        if e in self.tapar_columnas:
            t = next((t for t, p in COLUMNAS.items() if re.search(p, e)), "CLIENTE")
            return "DATO" if t in FORMAS else t  # si la persona pide la columna, se tapa entera
        t = next((t for t, p in COLUMNAS.items() if re.search(p, e)), None)
        if t:
            return t
        de_cosa = re.search(r"\b(productos?|articulos?|archivo|hoja|platillo|servicio|curso|proyecto|campana|sucursal|marca)\b", e)
        if re.search(NO_NOMBRE, e) and (de_cosa or not e.startswith("nombre")):
            return None
        return next((t for t, p in (("APELLIDO", APELLIDO), ("PROVEEDOR", PROVEEDOR), ("CLIENTE", NOMBRES)) if re.search(p, e)), None)


def es_etiqueta(v):
    p = llano(v).split() if isinstance(v, str) else []
    return 0 < len(p) <= 7 and all(x in ETIQUETAS or (x.isdigit() and len(x) < 3) for x in p) and not all(x in CONECTAN or x.isdigit() for x in p)


def parece_dato(v):
    return parece_persona(v) or (isinstance(v, str) and any((not vale or vale(m.group(g))) for t, p, vale, g in PATRONES if t != "CLAVE" for m in p.finditer(v)))


class Tabla:
    """Averigua qué hay en cada celda: títulos en cualquier renglón, tablas una debajo de otra y formatos de "Cliente: ..."."""

    def __init__(self, filas, tapa, hoja=""):
        self.filas, self.tapa, self.hoja, self.desde, self.avisos = filas, tapa, hoja, 0, []
        self.llenas = [[j for j, c in enumerate(f) if lleno(c)] for f in filas]
        self.ancho = max((x[-1] + 1 for x in self.llenas if x), default=0)
        cols, titulos, self.plan = None, {}, []
        for i, f in enumerate(filas):
            forma = self.formato(i, cols)
            es = not forma and self.es_titulo(i, cols)
            if es:
                nuevos = {j: tapa.tipo(f[j]) for j in self.llenas[i]}
                titulos = {**titulos, **{j: llano(f[j]) for j in nuevos}}
                cols = {**(cols or {}), **nuevos}
                if len(nuevos) == 1 and all(nuevos.values()):  # "Ríos, Marta" sin comillas se parte en dos columnas
                    j, t = next(iter(nuevos.items()))
                    cols.update({x: t + "*" for x in range(j + 1, self.ancho)})
            self.plan.append((es, cols or {}, titulos, forma))
        self.hay_titulos = cols is not None
        self.ajusta()

    def etiqueta_en(self, i, j):
        return 0 <= i < len(self.filas) and j < len(self.filas[i]) and es_etiqueta(self.filas[i][j])

    def formato(self, i, cols):
        """Renglones como "Cliente | Marta Ríos": la etiqueta a la izquierda y el dato a la derecha."""
        f, ll, r = self.filas[i], self.llenas[i], {}
        for a, b in zip(ll, ll[1:]):
            t = self.tapa.tipo(f[a])
            dos = str(f[a]).rstrip().endswith(":")
            if t and (dos or es_etiqueta(f[a])) and not es_etiqueta(f[b]) and (
                    dos or parece_dato(f[b]) or (t in FORMAS and (re.fullmatch(FORMAS[t], str(f[b]).strip(), re.I) if cols else re.search(r"\d", str(f[b])))) or (not cols and (self.etiqueta_en(i + 1, a) or (self.etiqueta_en(i - 1, a) and len(ll) == 2)))):
                r[b] = t
            elif t in FORMAS and re.search(r"\d", str(f[b])) and re.search(r"[^\W\d_]", str(f[b])):
                self.tapa.lugar = f"{self.hoja}renglón {i + 1 + self.desde}, columna {letra(b)}"
                self.tapa.duda("posible identificación")
                self.tapa.lugar = ""
        return r

    def es_titulo(self, i, cols):
        f, ll = self.filas[i], self.llenas[i]
        if not ll or any(parece_dato(f[j]) for j in ll):
            return False
        tipadas, exactas = [j for j in ll if self.tapa.tipo(f[j])], [j for j in ll if es_etiqueta(f[j])]
        todas = len(exactas) == len(ll) >= 2
        forzada = [j for j in ll if isinstance(f[j], str) and llano(f[j]) in self.tapa.tapar_columnas | self.tapa.dejar_columnas]
        if not tipadas and not todas and not forzada:
            return False
        if cols is None:
            if set(tipadas) & set(exactas) or todas or forzada:
                return True
            if len(ll) == 1 and self.ancho > 1:
                return False
            return not any(sum(es_etiqueta(self.filas[k][j]) for j in self.llenas[k]) >= min(2, self.ancho) for k in range(i + 1, min(i + 11, len(self.filas))))
        con_tipo = [j for j in ll if cols.get(j)]
        if con_tipo:
            return all(es_etiqueta(f[j]) for j in con_tipo)
        return todas or (len(exactas) >= 2 and not self.llenas[i - 1])

    def datos(self, j):
        return [f[j] for f, p in zip(self.filas, self.plan) if not p[0] and j < len(f) and lleno(f[j]) and j not in p[3]]

    def ajusta(self):
        """Lo que el título no dijo: columnas llenas de nombres, y "Nombre" que en realidad es de productos."""
        self.extra, self.fuera = {}, set()
        for j in range(self.ancho):
            tit = {p[2].get(j, "") for p in self.plan}
            tipos = {p[1].get(j) for p in self.plan} - {None}
            v = [x for x in self.datos(j) if isinstance(x, str)]
            parte = sum(map(parece_persona, v)) / len(v) if v else 0
            if tit & self.tapa.dejar_columnas:
                continue
            if not tipos and len(v) >= 2 and parte >= .6 and not any(re.search(SUAVES, x) for x in tit):
                self.extra[j] = "CLIENTE"
            if tit - {""} and tit - {""} <= {"nombre", "nombres"} and tipos == {"CLIENTE"} and parte < .3:
                otros = {x for p in self.plan for x in p[2].values()}
                if any(re.search(INVENTARIO, x) for x in otros) and not any(t and k != j for p in self.plan for k, t in p[1].items()):
                    self.fuera.add(j)
                    self.avisos.append(f"{self.hoja}La columna {letra(j)} (Nombre) parece de productos y no se tapó. Si son personas, usa --tapar-columna.")
        if not self.hay_titulos and any(isinstance(c, str) and lleno(c) for f in self.filas for c in f):
            self.avisos.append(f"{self.hoja}No reconocí los títulos de las columnas. Revisa la copia completa.")

    def tipo(self, i, j):
        _, cols, titulos, forma = self.plan[i]
        if j in forma:
            return forma[j]
        t = cols.get(j) or (self.extra.get(j) if titulos.get(j) not in self.tapa.dejar_columnas else None)
        if letra(j).lower() in self.tapa.tapar_columnas:
            t = (t or "CLIENTE").rstrip("*")
            return "DATO" if t in FORMAS else t
        if j in self.fuera or letra(j).lower() in self.tapa.dejar_columnas:
            return None
        if t and t.endswith("*"):
            return t[:-1] if isinstance(self.filas[i][j], str) and re.search(r"[^\W\d_]", self.filas[i][j]) else None
        if t == "CLIENTE" and "persona" in titulos.get(j, "") and not isinstance(self.filas[i][j], str):
            return None  # "Personas: 4" es una cantidad
        return t

    def completo(self, i):
        """Nombre y apellidos en columnas separadas son la misma persona."""
        f, _, titulos = self.filas[i], *self.plan[i][1:3]
        ap = [j for j in self.llenas[i] if self.tipo(i, j) == "APELLIDO"]
        no = [j for j in self.llenas[i] if ap and self.tipo(i, j) == "CLIENTE" and re.match(r"(?:primer |segundo )?nombres?\b|first name", titulos.get(j, ""))]
        return ([" ".join(str(f[j]).strip() for j in no + x) for x in (ap, ap[:1])], set(no)) if no and ap else (["", ""], set())

    def suave(self, i, j):
        return bool(re.search(SUAVES, self.plan[i][2].get(j, "")))

    def junta(self):
        for i, f in enumerate(self.filas):
            (entero, corto), van = self.completo(i)
            if entero:
                self.tapa.agrega(entero)
                self.tapa.agrega(corto, clave=" ".join(palabras(entero)))
            for j in self.llenas[i]:
                if isinstance(f[j], str) and not self.plan[i][0]:
                    t = self.tipo(i, j)
                    if t in ("CLIENTE", "PROVEEDOR") and j not in van:
                        q = palabras(sin_cola(f[j], True))
                        self.tapa.agrega(f[j], t, " ".join(q[1:] if len(q) > 1 and q[0] in TITULOS else q))
                    if (not t and not self.suave(i, j)) or t in ("CLIENTE", "PROVEEDOR") and len(palabras(f[j])) > 4:
                        self.tapa.junta(f[j])

    def tapar(self):
        sale, sin = [], set()
        titulos = [x for p in self.plan for x in p[2].values()]
        self.tapa.inventario = any(re.search(INVENTARIO, x) for x in titulos)
        for i, f in enumerate(self.filas):
            (entero, _), van = self.completo(i)
            g = list(f)
            for j in self.llenas[i]:
                self.tapa.lugar = f"{self.hoja}renglón {i + 1 + self.desde}, columna {letra(j)}"
                if self.plan[i][0]:
                    g[j] = f[j] if not isinstance(f[j], str) or es_etiqueta(f[j]) else self.tapa.texto(f[j], True)
                    continue
                t = self.tipo(i, j)
                clave = " ".join(palabras(entero)) if j in van or (entero and t == "APELLIDO") else None
                g[j] = self.tapa.celda(f[j], t, self.suave(i, j), clave)
                if not t and isinstance(f[j], str) and re.search(r"[^\W\d_]{3}", f[j]):
                    sin.add(j)
            sale.append(g)
        self.tapa.lugar = ""
        self.sin_tapar = [letra(j) for j in sorted(sin)]
        return sale


def letra(j):
    r = ""
    j += 1
    while j:
        j, x = divmod(j - 1, 26)
        r = chr(65 + x) + r
    return r


def separador(t):
    """El que parte más renglones en el mismo número de columnas, no el que más aparece."""
    lineas = [x for x in t.splitlines()[:40] if x.strip()]

    def puntos(sep):
        c = Counter(n for n in (x.count(sep) for x in lineas) if n)
        return (max(c.values()), max(c)) if c else (0, 0)
    return max(",;\t|", key=puntos)


RAYA = re.compile(r"[\s|:-]*-{2,}[\s|:-]*")


def tablas_en(t, tapa):
    """Parte un texto donde viene una tabla pegada: títulos separados por tabulador, |, ; o coma, y abajo renglones iguales."""
    lineas, sale, suelto, i = t.split("\n"), [], 0, 0
    while i < len(lineas) - 1:
        for sep in "\t|;,":
            n, c = lineas[i].count(sep), [x for x in lineas[i].split(sep) if x.strip()]
            fin = i + 1
            if n and len(c) >= 2 and all(map(es_etiqueta, c)) and any(map(tapa.tipo, c)):
                while fin < len(lineas) and lineas[fin].count(sep) == n:
                    fin += 1
            if fin > i + 1:
                if i > suelto:
                    sale.append((suelto, "\n".join(lineas[suelto:i]), None))
                x = Tabla([[] if RAYA.fullmatch(y) else y.rstrip("\r").split(sep) for y in lineas[i:fin]], tapa)
                x.desde = i
                sale.append((i, x, (sep, lineas[i:fin])))
                suelto = i = fin
                break
        else:
            i += 1
    return sale + ([(suelto, "\n".join(lineas[suelto:]), None)] if suelto < len(lineas) else [])


def de_texto(t, tapa, antes=0):
    partes = tablas_en(t, tapa)
    for _, x, _ in partes:
        tapa.junta(x) if isinstance(x, str) else x.junta()
    sale = []
    for desde, x, tabla in partes:
        tapa.desde = antes + desde
        if tabla:
            x.desde += antes
        sale += [tapa.texto(x)] if not tabla else [tabla[0].join(map(str, f)) if f else y for f, y in zip(x.tapar(), tabla[1])]
    tapa.desde = 0
    return "\n".join(sale)


def de_tablas(tablas):
    r = [a for x in tablas for a in x.avisos]
    sin = [x.hoja + "columnas " + ", ".join(x.sin_tapar) for x in tablas if x.sin_tapar]
    return r + (["Quedaron con texto que no se tapó por columna: " + "; ".join(sin) + ". Léelas completas."] if sin else [])


def procesar(origen, destino, tapa, ext):
    if ext in (".xlsx", ".xlsm"):
        from openpyxl import Workbook, load_workbook
        viejo, nuevo = load_workbook(origen, data_only=True), Workbook()
        nuevo.remove(nuevo.active)  # libro nuevo: no arrastra comentarios, autores ni datos guardados
        ocultas = sum(h.sheet_state != "visible" for h in viejo.worksheets)
        varias = len(viejo.worksheets) > 1
        tablas = [Tabla([list(f) for f in h.iter_rows(values_only=True)], tapa, f"hoja {i}, " if varias else "") for i, h in enumerate(viejo.worksheets, 1)]
        for x in tablas:
            x.junta()
        for i, (h, x) in enumerate(zip(viejo.worksheets, tablas), 1):
            tapa.junta(h.title)
            tapa.lugar = f"nombre de la hoja {i}"
            n = nuevo.create_sheet(tapa.texto(h.title).replace("[", "(").replace("]", ")")[:31])
            for i, fila in enumerate(x.tapar(), 1):
                for j, v in enumerate(fila, 1):
                    if v is not None:
                        n.cell(i, j, v).number_format = h.cell(i, j).number_format
        nuevo.save(destino.with_suffix(".xlsx"))
        avisos = [f"El archivo tenía hojas ocultas ({ocultas}). También se taparon y en la copia ya se ven."] if ocultas else []
        return destino.with_suffix(".xlsx"), avisos + de_tablas(tablas)
    if ext in (".csv", ".txt", ".md", ".tsv", ".vcf", ".json", ".env", ".xml", ".html", ".htm", ".cfg", ".ini", ".yaml", ".yml", ".log"):
        crudo = origen.read_bytes()
        for cod in ("utf-8-sig", "cp1252", "latin-1"):
            try:
                t = crudo.decode(cod)
                break
            except UnicodeDecodeError:
                continue
        if ext in (".csv", ".tsv"):
            sep = separador(t)
            x = Tabla(list(csv.reader(io.StringIO(t), delimiter=sep)), tapa)
            x.junta()
            s = io.StringIO()
            csv.writer(s, delimiter=sep).writerows(x.tapar())
            avisos = de_tablas([x])
            t = s.getvalue()
        else:
            if ext == ".vcf":  # tarjeta de contacto: nombre, empresa y dirección vienen con su etiqueta
                t = re.sub(r"(?im)^(?:item\d+\.)?(FN|N|NICKNAME|ORG|ADR|BDAY|PHOTO|URL|IMPP|X-[\w-]+)([^:\n]*:)([^\r\n]+(?:\r?\n[ \t][^\r\n]*)*)",
                           lambda m: m[1] + m[2] + tapa.codigo({"ADR": "DIRECCION", "BDAY": "NACIMIENTO"}.get(m[1].upper(), "CLIENTE"), m[3]), t)
            t, avisos = de_texto(t, tapa), []
        destino.write_text(t, encoding="utf-8-sig" if ext == ".csv" else "utf-8", newline="")
        return destino, avisos
    if ext == ".docx":
        try:
            from docx import Document
        except ImportError:
            raise Problema("Falta python-docx para leer Word. Copia el texto a un archivo .txt y vuelve a intentar.")
        partes, tablas = [""], []

        def parrafo(b):
            return "".join({"t": x.text or "", "tab": "\t", "br": "\n"}.get(x.tag.rsplit("}", 1)[-1], "") for x in b.iter())

        def recorre(nodo):
            for b in nodo:
                que = b.tag.rsplit("}", 1)[-1] if isinstance(b.tag, str) else ""
                if que == "p":
                    partes[-1] += parrafo(b) + "\n"
                elif que == "tbl":
                    filas = [[" ".join(parrafo(p) for p in c.iter() if str(p.tag).endswith("}p")) for c in r.iter() if str(c.tag).endswith("}tc")]
                             for r in b if str(r.tag).endswith("}tr")]
                    tablas.append(Tabla(filas, tapa, f"tabla {len(tablas) + 1}, "))
                    partes.extend([tablas[-1], ""])
                else:
                    recorre(b)
        recorre(Document(origen).element.body)
        for x in partes:
            tapa.junta(x) if isinstance(x, str) else x.junta()
        destino, sale = destino.with_suffix(".txt"), ""
        for x in partes:
            sale += de_texto(x, tapa, sale.count("\n")) if isinstance(x, str) else "".join(" | ".join(map(str, f)) + "\n" for f in x.tapar())
        destino.write_text(sale, encoding="utf-8")
        return destino, de_tablas(tablas) + ["De Word se entrega solo el texto, sin imágenes, encabezados de página ni comentarios."]
    if ext == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            raise Problema("Falta pypdf para leer PDF. Copia el texto a un archivo .txt y vuelve a intentar.")
        paginas = [p.extract_text() or "" for p in PdfReader(origen).pages]
        if sum(len(p.strip()) for p in paginas) < 20 * len(paginas):
            raise Problema("Ese PDF es una foto o un escaneo, así que no tiene texto que tapar. Tapa los datos en la imagen.")
        destino = destino.with_suffix(".txt")
        destino.write_text(de_texto("\n\n".join(f"Página {i}\n{p}" for i, p in enumerate(paginas, 1)), tapa), encoding="utf-8")
        return destino, ["Del PDF se entrega solo el texto, con el número de página. Las imágenes no pasan."]
    raise Problema("Leo Excel, CSV, Word, texto, XML y PDF con texto. Ese tipo de archivo no, y las fotos tampoco.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archivo", type=Path)
    p.add_argument("--salida", type=Path, required=True, help="carpeta donde dejar la copia")
    p.add_argument("--nombre", action="append", default=[], help="nombre de persona o empresa que hay que tapar; se repite")
    p.add_argument("--dejar", action="append", default=[], help="dato que no se debe tapar; se repite")
    p.add_argument("--tapar-columna", action="append", default=[], help="título o letra de una columna que hay que tapar entera; se repite")
    p.add_argument("--dejar-columna", action="append", default=[], help="título o letra de una columna que debe verse; se repite")
    p.add_argument("--lista", action="store_true", help="guarda aparte qué código es quién, para regresarlos después")
    a = p.parse_args()

    def principal():
        if not a.archivo.exists():
            raise Problema("No encontré el archivo.")
        a.salida.mkdir(parents=True, exist_ok=True)
        t = Tapador(a.nombre, a.dejar, a.tapar_columna, a.dejar_columna)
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
            with open(a.salida / ("NO-COMPARTIR-lista" + base[len("copia-tapada"):] + ".csv"), "w", encoding="utf-8-sig", newline="") as f:
                w = csv.writer(f)
                w.writerow(["Código", "Dato"])
                w.writerows((c, "'" + v if v[:1] in "=+-@" else v) for (k, _), (c, v) in t.vistos.items() if k != "CLAVE")
        if t.cuenta["CLAVE"]:
            avisos.append("Venían claves. Si alguna tenía espacios, revisa que no haya quedado un pedazo.")
        if ext not in (".xlsx", ".xlsm", ".csv", ".tsv") and not a.nombre:
            avisos.append("No se dieron nombres con --nombre. En un texto solo se reconocen algunos nombres frecuentes: pregunta quiénes aparecen y vuelve a correrlo.")
        if any(len(d) > 200 for d in t.dudas.values()):
            avisos.append("Hay más lugares por revisar que los que se listan. Lee la copia completa.")
        if ext not in (".xlsx", ".xlsm", ".csv", ".tsv"):
            avisos.append("En notas y texto libre no reconozco todos los nombres ni todas las contraseñas: léelo completo, no solo los renglones señalados.")
        avisos.append("No se puede asegurar que se tapó todo. Una persona debe leer la copia completa antes de compartirla.")
        revisar = [{"que": q, "cuantos": len(d), "donde": list(d)[:200]} for q, d in t.dudas.items()]
        return {"revisar_antes_de_compartir": True, "por_revisar": revisar, "copia": str(hecho), "tapados": dict(t.cuenta), "distintos": dict(t.por_tipo),
                "encontro_claves": t.cuenta["CLAVE"] > 0, "avisos": avisos}
    return correr(principal)


if __name__ == "__main__":
    sys.exit(main())
