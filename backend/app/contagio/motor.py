from app.contagio import repositorio
from app.comun import conexiones
import random


CASTIGO_CLIMA= 0.35
CASTIGO_VECTOR=0.95
ALTITUD_MAXIMA_MOSQUITOS=1800
UMBRAL_FRIO=17
UMBRAL_CALIDO=24
REDUCCION_MUERTES_URBANO=0.35
ESCALA_RAPIDEZ=0.25
INFECTADOS_INICIALES_PACIENTE_CERO=10
PROBABILIDAD_P_BROTE=0.01
ATRIBUTO_POR_RUTA={
    "vuelo":"transmision_aire",
    "carretera":"transmision_contacto",
    "fluvial_maritimo":"transmision_agua"

}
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


# Redondea x de forma aleatoria: devuelve la parte entera, y le suma 1
# con una probabilidad igual a la parte decimal.
# Ej: 0.3 da 0 el 70% de las veces y 1 el 30%; 7.8 da 8 el 80% de las veces.
# En promedio da el mismo valor que x, pero evita que las cantidades pequeñas
# (como 0.3 contagios con 1 solo infectado) se queden siempre en 0 y la
# ciudad se congele.
def redondear_aleatorio(x):
    numero=int(x)

    if random.random()< (x-numero):

        numero+=1
    return numero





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


def iniciar_partida(partida_id, agente, ciudad_inicial):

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
        "ciudades":ciudades,
        "hubo_muerte":False,
        "ciudades_infectadas":{ciudad_inicial},
        "tipos_ruta_usados":set(),
        "ciudades_aniquiladas":set(), #set es una lista sin repetidos
        "muertes_totales":0,
        "eventos_dia":{},
        "resultado":None,
        "partida_id":partida_id

    }

    return estado

def contagio_entre_ciudades(rutas):

    for ruta in rutas:
        origen = estado["ciudades"][ruta["origen"]]     # el diccionario de la ciudad de origen
        destino = estado["ciudades"][ruta["destino"]] #destino

        if origen["infectados"] == 0 or destino["infectados"]> 0:
            continue

        #calcular porcentaje infectados que llegan llegan
        fraccion_infectada= origen["infectados"] / (origen["sanos"] + origen["infectados"])

        #vale 0.7 para un vuelo con el virus
        atributo_ruta= estado["atributos"][ATRIBUTO_POR_RUTA[ruta["tipo"]]] / 100

        parte_vector= estado["atributos"]["transmision_vector"] / 100 * factor_vector(destino, estado["atributos"])

        factor_ruta= atributo_ruta + parte_vector

        cant_infectados_llegan= ruta["flujo_actual"] * fraccion_infectada * factor_ruta

        #decidir si la ciudad de infecta
        prob_brote= 1 - (1 - PROBABILIDAD_P_BROTE) ** cant_infectados_llegan

        if random.random() < prob_brote:

            casos= max(1,round(cant_infectados_llegan*PROBABILIDAD_P_BROTE))

            casos = min(casos, destino["sanos"])

            destino["sanos"] -= casos
            destino["infectados"] += casos
            if ruta["destino"] not in estado["ciudades_infectadas"]:
                eventos["ciudades_infectadas_nuevas"]+=1

            if ruta["tipo"] not in estado["tipos_ruta_usados"]:
                eventos["tipos_ruta_nuevos"]+=1

            estado["ciudades_infectadas"].add(ruta["destino"])

            estado["tipos_ruta_usados"].add(ruta["tipo"])

    



#calcula y devuleve cunatos sanos se contagian HOY en la ciudad
def contagio_interno(ciudad,agente,atributos):
    aire= atributos["transmision_aire"] / 100
    contacto= atributos["transmision_contacto"] / 100
    agua= atributos["transmision_agua"] / 100
    vector= atributos["transmision_vector"] / 100
    urbano= ciudad["urbano_pct"] / 100
    agua_potable= ciudad["agua_potable_pct"] / 100
    resultado_factor_vector= factor_vector(ciudad, atributos)
    infectividad=atributos["infectividad"] / 100
    resultado_factor_clima=factor_clima(ciudad, agente, atributos)

    canales = aire*urbano+contacto*urbano+agua*(1-agua_potable)+vector*resultado_factor_vector
    beta= (infectividad*canales*resultado_factor_clima)

    #los nuevos contagios por dia de gente los modelamos con la formula del modelo SIR 
    nuevos_contagios = beta* ((ciudad["sanos"]*ciudad["infectados"])/(ciudad["sanos"]+ciudad["infectados"]))

    nuevos_contagios= redondear_aleatorio(nuevos_contagios)

    nuevos_contagios= min(nuevos_contagios, ciudad["sanos"])

    return nuevos_contagios

#calcula y devuelve cuantos mueren y cuantos se recuperan hoy 
def muertes_y_recuperados(ciudad,atributos):

    infectados=ciudad["infectados"]
    rapidez=atributos["rapidez_sintomas"] / 100
    escala=ESCALA_RAPIDEZ
    letalidad=atributos["letalidad"] / 100
    urbano=ciudad["urbano_pct"] / 100
    reduccion_muertes_urbano= REDUCCION_MUERTES_URBANO

    #cuantos se resuelven hoy
    resueltos= infectados*rapidez*escala
    resueltos= redondear_aleatorio(resueltos)

    #probabilidad de morir teniendo en cuenta lo urbano
    #en una ciudad urbana 100%, la letalidad baja un 35%, en urbana 0% es igual
    tasa_muerte= letalidad*(1-reduccion_muertes_urbano*urbano)

    #de los resueltos cuantos mueren y cuantos recuperan

    muertos= resueltos* tasa_muerte
    muertos= redondear_aleatorio(muertos)

    recuperados= resueltos-muertos


    return muertos, recuperados

def avanzar_dia():

    global estado
    total=0
    global eventos
    eventos={
        "primera_muerte":False,
        "ciudades_infectadas_nuevas":0,
        "tipos_ruta_nuevos":0,
        "ciudades_aniquiladas":0,
        "capital_aniquilada":False


    }

    for ciudad in estado["ciudades"].values():
        #sanos contagiados hoy en la ciudad
        nuevos= contagio_interno(ciudad, estado["agente"],estado["atributos"])

        #muertos y recuperados hoy

        muertos_hoy, recuperados_hoy = muertes_y_recuperados(ciudad,estado["atributos"])

        ciudad["sanos"]+= (-nuevos+ recuperados_hoy)
        ciudad["muertos"]+= muertos_hoy
        ciudad["infectados"]+= nuevos-recuperados_hoy-muertos_hoy

        if ciudad["sanos"]==0 and ciudad["nombre"] not in estado["ciudades_aniquiladas"]:
            estado["ciudades_aniquiladas"].add(ciudad["nombre"])
            eventos["ciudades_aniquiladas"]+=1

            if ciudad["es_capital"]:
                eventos["capital_aniquilada"] = True

    #como es este, se que tengo que mirar todos los muertos del dia de hoy
    estado["muertes_totales"]= sum (ciudad["muertos"] for ciudad in estado["ciudades"].values())


    if estado["muertes_totales"]>0 and estado["hubo_muerte"] is False:
        eventos["primera_muerte"]=True
        estado["hubo_muerte"] = True


    rutas= repositorio.obtener_rutas()
    contagio_entre_ciudades(rutas)


    estado["dia"]+=1
    estado["eventos_dia"]=eventos

    if sum (ciudad["sanos"] for ciudad in estado["ciudades"].values()) == 0:
        estado["resultado"]="ganada"

    return estado



if __name__ == "__main__":
    conexiones.abrir_conexiones()
    iniciar_partida(1,"virus", "Bogotá")
    for _ in range(30):
        avanzar_dia()
        print(estado["dia"], estado["muertes_totales"], estado["eventos_dia"])
    conexiones.cerrar_conexiones()





