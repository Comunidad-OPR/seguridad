"""Listas cortas para reconocer nombres frecuentes en México. No están todos, y por eso siempre se avisa. OPR Solutions, licencia MIT."""

PILA = set("""aaron abel abigail abraham abril ada adela adolfo adrian adriana agustin aida alan alba alberto aldo alejandra alejandro
alexa alexis alfonso alfredo alicia alma alonso alondra alvaro amalia amanda amelia america ana anabel andrea andres angel angela
angelica angelina aniceto anita antonia antonio araceli ariadna ariana ariel armando arturo aurelio aurora axel azucena barbara beatriz
belen benito benjamin bernardo berta bertha beto blanca brandon brayan brenda bruno camila camilo carla carlos carlota carmela carmen
carolina catalina cecilia cecy celia cesar chayo chuy cinthia clara claudia clemente concepcion conchita cristian cristina cristobal cuauhtemoc cynthia
dafne dalia damian daniel daniela dario david debora delia denise diana diego dolores domingo dulce edgar edith eduardo efrain elena
eleazar elia elias elisa elizabeth eloisa elsa elvira emilia emiliano emilio emma enrique eric erick erika ernesto esmeralda esperanza esteban
estela esther eugenia eugenio eva evelyn fabian fabiola fatima federico felipe felix fermin fernanda fernando fidel flor florencia francisca
francisco frida gabriel gabriela gael genaro gerardo german gilberto gisela gloria gonzalo graciela gregorio griselda guadalupe guillermina
guillermo gustavo hector heriberto hilda homero horacio hortensia hugo humberto ignacio ileana iliana imelda ines irene iris irma irving
isaac isabel isaias isela ismael israel itzel ivan ivette ivonne jacinto jacobo jaime janet javier jazmin jennifer jeronimo jessica
jesus jimena joaquin joel jonathan jorge jose josefa josefina josue juan juana juanita julia julian juliana julieta julio karen karina
karla katia kevin lalo laura leonardo leonel leonor leopoldo leticia lidia liliana linda lola lorena lorenzo lourdes lucas lucero lucia
luciano lucio luis luisa lupe lupita luz macario magdalena manuel manuela marcela marcelo marco marcos margarita maria mariana mariano
maribel maricela mariela mario marisela marisol marta martha martin martina mateo matias mauricio mauro maximiliano mayra melissa memo
mercedes micaela miguel milagros mireya miriam moises monica monserrat montserrat nadia nahum nancy natalia nayeli nestor nicolas noe noemi
nora norberto norma octavio ofelia olga oliver olivia omar oscar osvaldo oswaldo pablo pamela pancho paola paty patricia patricio paula
paulina paulo pedro pepe perla pilar priscila rafael ramiro ramon raquel raul rebeca regina renata rene rey reyna ricardo rigoberto rita
roberto rocio rodolfo rodrigo rogelio roman romina rosa rosalba rosalia rosario roxana ruben ruth salma salvador samanta samuel sandra
santiago santos sara saul sebastian selene sergio silvia simon sofia soledad sonia susana tadeo tania teodoro teresa tomas tona trinidad ulises
uriel valentin valentina valeria vanessa vera veronica vicente victor victoria violeta virginia viviana wendy ximena xochitl yadira yahir
yazmin yesenia yolanda zaira zoe""".split())

APELLIDOS = set("""acosta aguilar aguirre alanis alarcon alcantara almeida alvarado alvarez amador anaya andrade aranda arellano arias armenta
arredondo arriaga arroyo avalos avila ayala baez balderas ballesteros banuelos barajas barragan barrera barrios bautista becerra beltran
benavides benitez bermudez bernal bravo briones bustamante bustos caballero cabrera calderon camacho campos cantu cardenas cardona carranza
carrasco carrillo casas casillas castaneda castellanos castillo castro cavazos cazares ceballos cedillo cepeda cerda cervantes cervera chapa
chavez cisneros contreras cordero cordova corona coronado correa cortes cortez cruz cuellar cuevas davila delgado diaz dominguez duarte
duran elizondo enriquez escalante escamilla escobar escobedo esparza espinosa espinoza esquivel estrada farias fernandez fierro figueroa
flores fonseca franco fuentes galindo gallardo gallegos galvan gamez garcia garibay garza gaytan godinez gomez gongora gonzales gonzalez
gracia granados guajardo guerra guerrero gutierrez guzman hernandez herrera hidalgo hinojosa huerta hurtado ibarra iglesias islas jaimes
jaramillo jasso jimenez juarez lara leal leija leon leyva linares lira llamas loera lopez lozano lucero lugo luna macias madrigal maldonado
manriquez marin marquez marroquin martinez mata mejia melendez mena mendez mendoza meraz mercado meza miranda molina mondragon montalvo
montano montes montoya mora morales moran moreno mota munguia muniz munoz murillo najera naranjo nava navarrete navarro nieto noriega nunez
ocampo ochoa ojeda olivares olvera ontiveros ordaz orozco ortega ortiz osorio pacheco padilla palacios palma palomino paredes parra patino
pedraza pena peralta perales perez pineda pinto ponce porras portillo prado preciado puente pulido quezada quintana quintero quiroga quiroz
ramirez ramos rangel razo renteria resendiz reyes reyna reynoso rincon rios rivas rivera robledo robles rocha rodriguez rojas roman romero
romo rosales rosas rubio ruelas ruiz saenz salas salazar salcedo saldana saldivar salgado salinas sanchez sandoval santana santiago santillan
santos sauceda segovia segura sepulveda serna serrano sierra silva solano solis soria sosa sotelo soto suarez tamayo tamez tapia tejeda tello
terrazas tellez tijerina toledo torres tovar trejo trevino trujillo urbina uribe valadez valdes valdez valdivia valencia valenzuela valle
vallejo valles vargas vazquez vasquez vega vela velasco velazquez velez venegas vera verdugo vergara viera villa villalobos villanueva
villareal villarreal villasenor villegas yanez zamora zamudio zapata zaragoza zarate zavala zepeda zuniga""".split())

# Nombres que también son palabras de todos los días: solo se toman como nombre si van con mayúscula y no son un producto.
COMUNES = set("""abril alba angel aurora azucena blanca blanco bravo caballero campos casas centro clara concepcion consuelo cordero corona cruz
dalia delgado dolores domingo dulce esmeralda esperanza estrella flor flores franco fuentes gloria gracia guerra guerrero hidalgo iglesias
iris islas jazmin leal leon linda llamas lucero luna luz mar marina mata mercado mercedes milagros mora moreno naranjo norte oriente palma
pastor paz perla pilar pinto poniente ponce prado puente reina rey reyes reyna rincon rios rivera robles rocio romero rosa rosario rosas
rubio salas santos segura serrano sierra sol soledad sur torres trinidad valle vela vera victoria villa violeta zapata""".split())

# Lo que a veces viene en la columna Cliente y no es nadie.
GENERICOS = set("""cliente clientes mostrador general publico contado credito varios varias otro otros otra otras ninguno ninguna nadie particular
pendiente nuevo nueva frecuente mayoreo menudeo tienda local negocio empresa anonimo nombre efectivo tarjeta transferencia cancelado
total subtotal proveedor internet online web whatsapp facebook instagram si no na""".split())
