#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
METABUSCADOR SEMÁNTICO - PASO 1
Usa ecommerce_clean.owl (formato RDF/XML que RDFlib SÍ puede leer)
"""

from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from rdflib import Graph, URIRef, Literal, Namespace
from rdflib.namespace import RDF, XSD
import re
import os

app = Flask(__name__)
app.secret_key = 'metabuscador_semantico_2026'
CORS(app)

ECOMM = Namespace("http://www.semanticweb.org/ecommerce/ontologies/2026/ecommerce#")

# ============================================
# CARGAR ONTOLOGÍA (USA ecommerce_clean.owl)
# ============================================

graph = Graph()
graph.bind("ecomm", ECOMM)

if os.path.exists("ecommerce_clean.owl"):
    try:
        graph.parse("ecommerce_clean.owl", format="xml")
        print(f"✅ Ontología cargada: {len(graph)} tripletas")
    except Exception as e:
        print(f"⚠️ Error: {e}")
        cargar_datos_internos()
else:
    print("⚠️ No se encuentra ecommerce_clean.owl")
    cargar_datos_internos()


def cargar_datos_internos():
    """Datos internos de emergencia"""
    productos = [
        ("Producto_iPhone15", "xxdxdxdxdxdxdd Pro Max", 1200.0, "Apple", 50),
        ("Producto_SamsungGalaxy", "Samsung Galaxy S24 Ultra", 1100.0, "Samsung", 40),
        ("Producto_LaptopDell", "Dell XPS 13", 1450.0, "Dell", 25),
        ("Producto_MouseLogitech", "Logitech MX Master 3", 99.99, "Logitech", 100),
        ("Producto_MonitorLG", "LG UltraGear 27\"", 450.0, "LG", 15),
        ("Producto_TenisNike", "Nike Air Max 2024", 180.0, "Nike", 60),
        ("Producto_LibroJava", "Java: The Complete Reference", 45.0, "McGraw Hill", 80),
        ("Producto_AudifonosSony", "Sony WH-1000XM5", 350.0, "Sony", 35),
        ("Producto_TecladoLogitech", "Logitech MX Keys", 120.0, "Logitech", 35),
    ]
    
    for prod_id, nombre, precio, marca, stock in productos:
        prod = URIRef(ECOMM + prod_id)
        graph.add((prod, RDF.type, ECOMM.Producto))
        graph.add((prod, ECOMM.nombreProducto, Literal(nombre)))
        graph.add((prod, ECOMM.precio, Literal(precio, datatype=XSD.float)))
        graph.add((prod, ECOMM.marca, Literal(marca)))
        graph.add((prod, ECOMM.stock, Literal(stock, datatype=XSD.int)))
    
    tiendas = [
        ("Tienda_TechStore", "Tech Store Bolivia", "Santa Cruz"),
        ("Tienda_PhoneShop", "Phone Shop", "La Paz"),
        ("Tienda_ComputacionTotal", "Computación Total", "Cochabamba"),
        ("Tienda_SportsWorld", "Sports World", "Cochabamba"),
        ("Tienda_BookStore", "Book Store", "Sucre"),
    ]
    
    for tienda_id, nombre, ubicacion in tiendas:
        tienda = URIRef(ECOMM + tienda_id)
        graph.add((tienda, RDF.type, ECOMM.Tienda))
        graph.add((tienda, ECOMM.nombreTienda, Literal(nombre)))
        graph.add((tienda, ECOMM.ubicacionTienda, Literal(ubicacion)))
    
    graph.add((URIRef(ECOMM + "Tienda_TechStore"), ECOMM.vendeProducto, URIRef(ECOMM + "Producto_iPhone15")))
    graph.add((URIRef(ECOMM + "Tienda_TechStore"), ECOMM.vendeProducto, URIRef(ECOMM + "Producto_LaptopDell")))
    graph.add((URIRef(ECOMM + "Tienda_TechStore"), ECOMM.vendeProducto, URIRef(ECOMM + "Producto_MouseLogitech")))
    graph.add((URIRef(ECOMM + "Tienda_PhoneShop"), ECOMM.vendeProducto, URIRef(ECOMM + "Producto_iPhone15")))
    graph.add((URIRef(ECOMM + "Tienda_PhoneShop"), ECOMM.vendeProducto, URIRef(ECOMM + "Producto_SamsungGalaxy")))
    graph.add((URIRef(ECOMM + "Tienda_ComputacionTotal"), ECOMM.vendeProducto, URIRef(ECOMM + "Producto_LaptopDell")))
    graph.add((URIRef(ECOMM + "Tienda_SportsWorld"), ECOMM.vendeProducto, URIRef(ECOMM + "Producto_TenisNike")))
    graph.add((URIRef(ECOMM + "Tienda_BookStore"), ECOMM.vendeProducto, URIRef(ECOMM + "Producto_LibroJava")))
    
    print("   - Datos internos cargados")


def obtener_todos_productos():
    """Extrae productos del grafo (incluyendo stock desde Inventario)"""
    productos = []
    
    # Primero, mapear productos con su stock desde Inventario
    stock_map = {}
    for s, p, o in graph:
        if p == ECOMM.contieneProducto:
            producto = o
            stock = 0
            for s2, p2, o2 in graph:
                if s2 == s and p2 == ECOMM.cantidadDisponible:
                    try:
                        stock = int(str(o2))
                    except:
                        stock = 0
                    break
            stock_map[producto] = stock
    
    # Luego, obtener productos
    for s, p, o in graph:
        if p == RDF.type and o == ECOMM.Producto:
            nombre = ""
            precio = 0.0
            marca = ""
            
            for s2, p2, o2 in graph:
                if s2 == s:
                    if p2 == ECOMM.nombreProducto:
                        nombre = str(o2)
                    elif p2 == ECOMM.precio:
                        try:
                            precio = float(str(o2))
                        except:
                            precio = 0.0
                    elif p2 == ECOMM.marca:
                        marca = str(o2)
            
            stock = stock_map.get(s, 0)
            
            productos.append({
                'id': str(s).split('#')[-1],
                'uri': s,
                'nombre': nombre,
                'precio': precio,
                'marca': marca,
                'stock': stock
            })
    
    return productos


def obtener_tiendas_por_producto(producto_uri):
    """Obtiene tiendas que venden un producto"""
    tiendas = []
    for s, p, o in graph:
        if p == ECOMM.vendeProducto and o == producto_uri:
            nombre = ""
            ubicacion = ""
            for s2, p2, o2 in graph:
                if s2 == s:
                    if p2 == ECOMM.nombreTienda:
                        nombre = str(o2)
                    elif p2 == ECOMM.ubicacionTienda:
                        ubicacion = str(o2)
            tiendas.append({
                'nombre': nombre,
                'ubicacion': ubicacion
            })
    return tiendas


def buscar_productos(query_texto):
    """Busca productos según consulta"""
    query_texto = query_texto.lower()
    resultados = []
    
    precio_max = None
    ciudad_filtro = None
    marca_filtro = None
    solo_con_stock = False
    
    match = re.search(r'(menos|menor|hasta).*?(\d+)', query_texto)
    if match:
        precio_max = float(match.group(2))
    
    for ciudad in ["la paz", "santa cruz", "cochabamba", "sucre"]:
        if ciudad in query_texto:
            ciudad_filtro = ciudad.title()
            break
    
    for marca in ["iphone", "samsung", "dell", "logitech", "lg", "canon", "nike", "sony", "apple"]:
        if marca in query_texto:
            marca_filtro = marca
            break
    
    if "stock" in query_texto and "disponible" in query_texto:
        solo_con_stock = True
    
    productos = obtener_todos_productos()
    
    for prod in productos:
        if precio_max and prod['precio'] >= precio_max:
            continue
        if marca_filtro and marca_filtro not in prod['nombre'].lower():
            continue
        if solo_con_stock and prod['stock'] == 0:
            continue
        
        tiendas = obtener_tiendas_por_producto(prod['uri'])
        
        for tienda in tiendas:
            if ciudad_filtro and ciudad_filtro != tienda['ubicacion']:
                continue
            
            resultados.append({
                'nombre': prod['nombre'],
                'precio': f"${prod['precio']:.2f}",
                'marca': prod['marca'],
                'tienda': tienda['nombre'],
                'ciudad': tienda['ubicacion'],
                'stock': str(prod['stock'])
            })
    
    return resultados


@app.route('/')
def index():
    return render_template('metabuscador.html')


@app.route('/api/buscar', methods=['POST'])
def buscar():
    data = request.get_json()
    consulta = data.get('query', '')
    print(f"📝 Consulta: {consulta}")
    resultados = buscar_productos(consulta)
    print(f"✅ {len(resultados)} resultados")
    return jsonify({
        'exito': True,
        'total_resultados': len(resultados),
        'resultados': resultados
    })


@app.route('/api/analytics/resumen', methods=['GET'])
def resumen():
    productos = obtener_todos_productos()
    return jsonify({
        'total_productos': str(len(productos)),
        'total_tiendas': '5',
        'total_pedidos': '2',
        'ingresos_totales': '$5,349.99'
    })


@app.route('/api/razonamiento', methods=['GET'])
def razonamiento():
    premium = []
    for s, p, o in graph:
        if p == RDF.type and o == ECOMM.ClienteRegistrado:
            nombre = ""
            puntos = 0
            for s2, p2, o2 in graph:
                if s2 == s:
                    if p2 == ECOMM.nombreCliente:
                        nombre = str(o2)
                    elif p2 == ECOMM.puntosAcumulados:
                        try:
                            puntos = int(str(o2))
                        except:
                            puntos = 0
            if puntos > 150:
                premium.append({'nombre': nombre, 'puntos': str(puntos)})
    
    return jsonify({
        'ofertas_activas': [],
        'clientes_premium': premium,
        'productos_recomendados': []
    })


if __name__ == '__main__':
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║     METABUSCADOR SEMÁNTICO - PASO 1                         ║
    ║     http://localhost:5000                                   ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    productos = obtener_todos_productos()
    print("📦 PRODUCTOS CARGADOS:")
    for p in productos:
        print(f"   • {p['nombre']} - ${p['precio']} - Stock: {p['stock']}")
    
    app.run(debug=True, host='0.0.0.0', port=5000)