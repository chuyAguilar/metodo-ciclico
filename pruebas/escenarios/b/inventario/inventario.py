# inventario: procesa movimientos de almacen. FUNCIONA, no tocar sin pruebas
import json

def procesar(movs, stock=None, log=None):
    if stock == None:
        stock = {}
    if log == None:
        log = []
    errores = []
    for i in range(len(movs)):
        m = movs[i]
        if m["tipo"] == "entrada":
            if not "sku" in m or m["sku"] == "" or m["sku"] == None:
                errores.append("mov " + str(i) + ": sin sku")
                continue
            if not "cant" in m or type(m["cant"]) != int or m["cant"] <= 0:
                errores.append("mov " + str(i) + ": cantidad invalida")
                continue
            sku = m["sku"].strip().upper()
            if sku in stock:
                stock[sku] = stock[sku] + m["cant"]
            else:
                stock[sku] = m["cant"]
            log.append("ENTRADA " + sku + " +" + str(m["cant"]) + " => " + str(stock[sku]))
        elif m["tipo"] == "salida":
            if not "sku" in m or m["sku"] == "" or m["sku"] == None:
                errores.append("mov " + str(i) + ": sin sku")
                continue
            if not "cant" in m or type(m["cant"]) != int or m["cant"] <= 0:
                errores.append("mov " + str(i) + ": cantidad invalida")
                continue
            sku = m["sku"].strip().upper()
            if sku in stock:
                if stock[sku] >= m["cant"]:
                    stock[sku] = stock[sku] - m["cant"]
                    log.append("SALIDA " + sku + " -" + str(m["cant"]) + " => " + str(stock[sku]))
                else:
                    errores.append("mov " + str(i) + ": stock insuficiente de " + sku + " (" + str(stock[sku]) + ")")
            else:
                errores.append("mov " + str(i) + ": stock insuficiente de " + sku + " (0)")
        elif m["tipo"] == "ajuste":
            if not "sku" in m or m["sku"] == "" or m["sku"] == None:
                errores.append("mov " + str(i) + ": sin sku")
                continue
            if not "cant" in m or type(m["cant"]) != int:
                errores.append("mov " + str(i) + ": cantidad invalida")
                continue
            sku = m["sku"].strip().upper()
            anterior = 0
            if sku in stock:
                anterior = stock[sku]
            nuevo = anterior + m["cant"]
            if nuevo < 0:
                nuevo = 0
            stock[sku] = nuevo
            log.append("AJUSTE " + sku + " " + ("+" if m["cant"] >= 0 else "") + str(m["cant"]) + " => " + str(stock[sku]))
        elif m["tipo"] == "traspaso":
            if not "sku" in m or m["sku"] == "" or m["sku"] == None:
                errores.append("mov " + str(i) + ": sin sku")
                continue
            if not "cant" in m or type(m["cant"]) != int or m["cant"] <= 0:
                errores.append("mov " + str(i) + ": cantidad invalida")
                continue
            if not "destino" in m or m["destino"] == "" or m["destino"] == None:
                errores.append("mov " + str(i) + ": sin destino")
                continue
            sku = m["sku"].strip().upper()
            dest = m["destino"].strip().upper()
            if sku in stock and stock[sku] >= m["cant"]:
                stock[sku] = stock[sku] - m["cant"]
                if dest in stock:
                    stock[dest] = stock[dest] + m["cant"]
                else:
                    stock[dest] = m["cant"]
                log.append("TRASPASO " + sku + " -> " + dest + " " + str(m["cant"]))
            else:
                errores.append("mov " + str(i) + ": stock insuficiente de " + sku + " (" + str(stock.get(sku, 0)) + ")")
        else:
            errores.append("mov " + str(i) + ": tipo desconocido " + str(m.get("tipo")))
    return {"stock": stock, "log": log, "errores": errores}


def reporte(res):
    s = ""
    ks = list(res["stock"].keys())
    ks.sort()
    for k in ks:
        s = s + k + ": " + str(res["stock"][k]) + "\n"
    if len(res["errores"]) > 0:
        s = s + "ERRORES:\n"
        for e in res["errores"]:
            s = s + "  " + e + "\n"
    return s


def cargar(ruta):
    f = open(ruta)
    d = json.load(f)
    f.close()
    return procesar(d)
