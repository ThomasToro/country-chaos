from app.contagio import repositorio
from app.comun import conexiones

CASTIGO_CLIMA= 0.35
CASTIGO_VECTOR=0.95
ALTITUD_MAXIMA_MOSQUITOS=1800
UMBRAL_FRIO=17
UMBRAL_CALIDO=24
REDUCCION_MUERTES_URBANO=0.35
ESCALA_RAPIDEZ=0.25
INFECTADOS_INICIALES_PACIENTE_CERO=10
CLIMA_FAVORABLE={
    "virus":"frio",
    "bacteria":"calido",
    "hongo":"calido",
    "parasito":"calido"
}

TABLA = {
    "virus": {
        "infectividad": 60,
        "transmision_aire": 70,
        "transmision_agua": 10,
        "transmision_vector": 20,
        "transmision_contacto": 50,
        "resistencia_ambiental": 20,
        "resistencia_cura": 10,
        "letalidad": 20,
        "rapidez_sintomas": 80,
        "visibilidad": 40,
        "velocidad_mutacion": 90
    },
    "bacteria": {
        "infectividad": 50,
        "transmision_aire": 25,
        "transmision_agua": 65,
        "transmision_vector": 10,
        "transmision_contacto": 55,
        "resistencia_ambiental": 40,
        "resistencia_cura": 30,
        "letalidad": 35,
        "rapidez_sintomas": 50,
        "visibilidad": 50,
        "velocidad_mutacion": 50
    },
    "hongo": {
        "infectividad": 35,
        "transmision_aire": 55,
        "transmision_agua": 15,
        "transmision_vector": 5,
        "transmision_contacto": 40,
        "resistencia_ambiental": 75,
        "resistencia_cura": 60,
        "letalidad": 25,
        "rapidez_sintomas": 20,
        "visibilidad": 20,
        "velocidad_mutacion": 20
    },
    "parasito": {
        "infectividad": 30,
        "transmision_aire": 5,
        "transmision_agua": 35,
        "transmision_vector": 80,
        "transmision_contacto": 25,
        "resistencia_ambiental": 30,
        "resistencia_cura": 45,
        "letalidad": 15,
        "rapidez_sintomas": 10,
        "visibilidad": 10,
        "velocidad_mutacion": 25
    }
}

estado=None

def clima_ciudad(ciudad):
    if ciudad["temperatura_c"] < UMBRAL_FRIO:
        return "frio"
    elif ciudad["temperatura_c"] < UMBRAL_CALIDO:
        return "templado"
    else:
        return "calido"

def factor_clima(ciudad,agente,atributos):
    if CLIMA_FAVORABLE[agente]== clima_ciudad(ciudad):
        castigo=0 

    elif clima_ciudad(ciudad)=="templado":
        castigo=CASTIGO_CLIMA/2

    else:
        castigo= CASTIGO_CLIMA

    castigo_final= castigo*(1-atributos["resistencia_ambiental"]/100)

    return 1-castigo_final

def factor_vector(ciudad,atributos):
    if ciudad["altitud_m"]<ALTITUD_MAXIMA_MOSQUITOS:
        castigo=0
    else:
        castigo= CASTIGO_VECTOR

    castigo_final= castigo*(1-(atributos["resistencia_ambiental"]/100))
        
    return 1-castigo_final


def iniciar_partida(agente, ciudad_inicial):

    global estado

    resultado = repositorio.obtener_ciudades()

    ciudades={}

    for ciudad in resultado:
        if ciudad["nombre"]==ciudad_inicial:
            ciudad["sanos"]=(ciudad["poblacion"]-INFECTADOS_INICIALES_PACIENTE_CERO)
            ciudad["infectados"]=INFECTADOS_INICIALES_PACIENTE_CERO
            ciudad["muertos"]=0
        else:
            ciudad["sanos"]=ciudad["poblacion"]
            ciudad["infectados"]=0 
            ciudad["muertos"]=0

        ciudades[ciudad["nombre"]] = ciudad

    estado={
        "dia":0,
        "agente":agente,
        "atributos":TABLA[agente].copy(),
        "ciudades":ciudades
    }

if __name__ == "__main__":
    conexiones.abrir_conexiones()
    iniciar_partida("parasito", "Bogotá")
    atributos = estado["atributos"]
    for nombre in ["Bogotá", "Leticia"]:
        ciudad = estado["ciudades"][nombre]
        print(nombre, clima_ciudad(ciudad), factor_clima(ciudad, "parasito", atributos), factor_vector(ciudad, atributos))
    conexiones.cerrar_conexiones()
    








