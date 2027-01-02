<picture><source media="(max-width: 600px)" srcset="arte/seguridad-portada-cel.webp"><img src="arte/seguridad-portada.webp" width="100%" alt="Seguridad, plugin gratis de OPR con 3 skills y 2 agentes. Lo que hay que ver antes de compartir, instalar o pagar."></picture>

<p align="center">
  <a href="#instálalo-en-claude"><img src="arte/boton-descargar-oro.webp" height="52" alt="Instalar en Claude"></a>
  <a href="#las-3-skills"><img src="arte/boton-que-trae.webp" height="52" alt="Ver qué trae"></a>
</p>

<p align="center">Gratis. No necesitas cuenta de GitHub ni saber programar.</p>
<p align="center"><sub>Proyecto independiente de OPR Solutions. No está afiliado a Anthropic ni a OpenAI, ni respaldado por ellos.</sub></p>

Lo que se comparte ya no regresa, y lo que se instala o se paga con prisa después cuesta trabajo quitarlo. Este plugin revisa antes: un archivo que vas a mandar, una skill que te bajaste o un bot que te quieren vender.

Un **plugin** es un paquete: lo instalas una vez y te llegan sus 3 skills y sus 2 agentes juntos. Trae 2 programas: uno tapa datos y otro revisa lo que te bajaste. No se conectan a internet.

## Las 3 skills

Una skill es una tarea que la IA ya sabe hacer bien. Las usas en el chat de Claude y cada una tiene su página, por si nada más quieres esa.

| Skill | Para qué sirve |
|---|---|
| [**Tapa tus datos**](https://github.com/Comunidad-OPR/tapa-tus-datos) | Te ayuda a tapar los datos de tus clientes antes de compartir un archivo |
| [**Revisa antes de instalar**](https://github.com/Comunidad-OPR/revisa-antes-de-instalar) | Qué hace de verdad una skill o un plugin que te bajaste |
| [**Prueba tu agente**](https://github.com/Comunidad-OPR/prueba-tu-agente) | Qué preguntarle a un bot antes de pagarlo, y cómo calificarlo |

## Los 2 agentes

<picture><source media="(max-width: 600px)" srcset="arte/seguridad-agentes-cel.webp"><img src="arte/seguridad-agentes.webp" width="100%" alt="Guardian encontró una contraseña y dice que no mandes la carpeta todavía. Revisor encontró que estás cobrando 200 pesos de más."></picture>

Un agente revisa una carpeta o un documento completo y te entrega lo que encontró. Tú lo revisas, porque ninguno manda mensajes, compra ni borra.

**[guardian](agents/guardian.md).** Revisa una carpeta antes de que la compartas: contraseñas, datos personales, hojas ocultas. Si quieres, te prepara una copia aparte sin lo que encontró.

```
Usa el agente guardian. Le voy a mandar esta carpeta a una agencia, ¿puedo?
```

**[revisor](agents/revisor.md).** Revisa con ojos nuevos una cotización o un documento antes de mandarlo, y rehace las cuentas.

```
Usa el agente revisor con esta cotización, y compárala con mi lista de precios.
```

**Qué necesitas para los agentes:** Claude Cowork o Claude Code. En el chat normal de Claude y en ChatGPT no corren, aunque las skills sí. Claude Code pide un plan de paga, y Cowork depende de tu plan.

## Instálalo en Claude

<picture><source media="(max-width: 600px)" srcset="arte/seguridad-instala-cel.webp"><img src="arte/seguridad-instala.webp" width="100%" alt="Tres pasos: descarga el ZIP, prende Code execution and file creation y súbelo en Plugins, Add, Upload plugin."></picture>

1. [Descarga el ZIP](https://github.com/Comunidad-OPR/seguridad/releases/latest/download/opr-seguridad.zip) y no lo descomprimas.
2. Entra a [claude.ai](https://claude.ai) desde tu computadora. En **Settings > Capabilities**, prende **Code execution and file creation** (en algunas cuentas se llama **Create and edit files**).
3. Abre **Plugins > Add > Upload plugin** y sube el ZIP. Si tu menú dice **Customize**, entra ahí a **Plugins**. Escribe `/` para ver lo que llegó.

Luego abre un chat, sube tus archivos y pide lo que necesitas, por ejemplo:

```
Usa la skill revisa-antes-de-instalar. ¿Puedo instalar esto?
```

<details>
<summary><b>Si usas Claude Code</b></summary>

```
/plugin marketplace add Comunidad-OPR/seguridad
/plugin install opr-seguridad@comunidad-opr-seguridad
```
</details>

<details>
<summary><b>Si usas ChatGPT</b></summary>

Ahí se usa una skill a la vez. Entra a la página de la que quieras, baja su ZIP y súbelo al chat; cada página dice qué escribir.
</details>

## Los otros plugins

- [Clientes](https://github.com/Comunidad-OPR/clientes), con 5 skills y 2 agentes. Que regresen, que les contestes bien y que tu marca se vea tuya.
- [Números](https://github.com/Comunidad-OPR/numeros), con 4 skills y 2 agentes. Qué pedir, qué te deja cada cosa y qué revisar antes de firmar.

No los hemos probado en una cuenta gratis de Claude. Las skills usan lo que Claude dice que viene en ese plan.

¿Quieres que GitHub te avise cuando lo mejoremos? Con tu cuenta, arriba a la derecha toca **Watch > Custom > Releases**. Y si te sirvió, déjale una **estrella**.

---

<p align="center">Hecho por <a href="https://oprsolutions.mx">OPR Solutions</a> para su comunidad · <a href="https://instagram.com/soyoswaldoopr">@soyoswaldoopr</a><br>Tecnología clara para crecer.</p>
