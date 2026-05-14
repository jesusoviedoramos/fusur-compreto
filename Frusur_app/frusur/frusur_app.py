import customtkinter as ctk          # Librería de interfaz gráfica moderna
from pymongo import MongoClient       # Conexión a la base de datos MongoDB
from datetime import datetime         # Manejo de fechas
import hashlib                        # Para cifrar contraseñas (SHA-256)
from tkinter import ttk, messagebox  # Tabla (Treeview) y ventanas de diálogo
import tkinter as tk

client = MongoClient("mongodb://localhost:27017")
db = client["frusur_db"]  

VERDE    = "#2ecc71"   # exito, ganancias, stock OK
ROJO     = "#e74c3c"   # errores, perdidas, stock negativo
AMARILLO = "#f39c12"   # advertencias, stock bajo
AZUL     = "#3498db"   # información, ventas
ACCENT   = "#2ecc71"   # color principal de botones y elementos destacados

def formatear(num):
    """Convierte un número como 1500000 en '1.500.000' para mejor lectura."""
    return f"{num:,.0f}".replace(",", ".")

def hashear(texto):
    """Cifra una contraseña usando SHA-256.
    Nunca se guarda la contraseña real en la base de datos, solo su hash."""
    return hashlib.sha256(texto.encode()).hexdigest()

# logica del negocio
def calcular_stock(fruta):
    """Calcula el stock actual de una fruta."""
    entradas = db.recepciones.aggregate([
        {"$match": {"producto": fruta}},
        {"$group": {"_id": None, "total": {"$sum": "$cantidad"}}}
    ])
    total_entrada = next((e["total"] for e in entradas), 0)  # 0 si no hay entradas

    salidas = db.ventas.aggregate([
        {"$match": {"producto": fruta}},
        {"$group": {"_id": None, "total": {"$sum": "$cantidad"}}}
    ])
    total_salida = next((s["total"] for s in salidas), 0)  # 0 si no hay salidas

    return total_entrada - total_salida

def precio_promedio_compra(fruta):
    """Calcula el precio promedio ponderado de compra de una fruta.
    Promedio ponderado = total pagado / total kg comprados.
    Retorna 0 si no hay datos de compra."""
    res = next(db.recepciones.aggregate([
        {"$match": {"producto": fruta}},
        {"$group": {"_id": None,
                    "total_kg": {"$sum": "$cantidad"},
                    "total_pago": {"$sum": "$total"}}}
    ]), None)
    if res and res["total_kg"] > 0:
        return res["total_pago"] / res["total_kg"]
    return 0

def frutas_en_stock():
    """Retorna una lista de tuplas (fruta, stock) solo para frutas con stock > 0.
    Se usa para mostrar opciones válidas al registrar una venta."""
    todas = list(set(db.recepciones.distinct("producto") + db.ventas.distinct("producto")))
    return [(f, calcular_stock(f)) for f in sorted(todas) if calcular_stock(f) > 0]

def inicializar_usuarios():
    """Crea el usuario administrador por defecto si no existe ningún usuario.
    Se ejecuta una sola vez al iniciar el sistema por primera vez."""
    if db.usuarios.count_documents({}) == 0:
        db.usuarios.insert_one({
            "usuario": "jesus",
            "password": hashear("jeshu123"),  # Contraseña cifrada
            "rol": "admin"
        })

# ventana de login
class LoginWindow(ctk.CTk):
    """Ventana de inicio de sesión.
    Muestra un formulario de usuario y contraseña.
    Permite hasta 3 intentos antes de cerrar el sistema.
    Si el login es exitoso, guarda el usuario en self.usuario_autenticado."""

    def __init__(self):
        super().__init__()
        self.title("Frusur — Iniciar sesión")
        self.geometry("420x520")
        self.resizable(False, False)             # tamaño fijo para el login
        ctk.set_appearance_mode("dark")          # modo oscuro por defecto
        ctk.set_default_color_theme("green")     # tema verde para los botones
        self.usuario_autenticado = None          # se llena si el login es exitoso
        self._build()
        self.eval('tk::PlaceWindow . center')    # centra la ventana en la pantalla

    def _build(self):
        """Construye todos los elementos visuales de la ventana de login."""

        # Icono y título del sistema
        ctk.CTkLabel(self, text="🍓", font=("Arial", 52)).pack(pady=(50, 0))
        ctk.CTkLabel(self, text="FRUSUR",
                     font=ctk.CTkFont(size=32, weight="bold")).pack()
        ctk.CTkLabel(self, text="Sistema de gestión de frutas",
                     font=ctk.CTkFont(size=13), text_color="gray").pack(pady=(0, 30))

        # Tarjeta del formulario
        frame = ctk.CTkFrame(self, corner_radius=15)
        frame.pack(padx=40, fill="x")

        # Campo de usuario
        ctk.CTkLabel(frame, text="Usuario", anchor="w").pack(padx=20, pady=(20, 0), fill="x")
        self.entry_usuario = ctk.CTkEntry(
            frame, placeholder_text="Ingrese su usuario", height=40, corner_radius=8)
        self.entry_usuario.pack(padx=20, pady=(4, 12), fill="x")

        # Campo de contraseña (show="●" oculta los caracteres)
        ctk.CTkLabel(frame, text="Contraseña", anchor="w").pack(padx=20, fill="x")
        self.entry_password = ctk.CTkEntry(
            frame, placeholder_text="Ingrese su contraseña",
            show="●", height=40, corner_radius=8)
        self.entry_password.pack(padx=20, pady=(4, 20), fill="x")
        # Permite iniciar sesión presionando Enter
        self.entry_password.bind("<Return>", lambda e: self._login())

        # Etiqueta para mensajes de error
        self.label_error = ctk.CTkLabel(
            frame, text="", text_color=ROJO, font=ctk.CTkFont(size=12))
        self.label_error.pack(pady=(0, 8))

        # Botón de ingreso
        ctk.CTkButton(
            frame, text="Ingresar", height=42, corner_radius=8,
            fg_color=ACCENT, hover_color="#27ae60",
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._login
        ).pack(padx=20, pady=(0, 20), fill="x")

        self.intentos = 0  # Contador de intentos fallidos

    def _login(self):
        """Verifica las credenciales contra la base de datos.
        Si son correctas, guarda el usuario y cierra la ventana.
        Si son incorrectas, muestra el error y cuenta el intento."""
        usuario  = self.entry_usuario.get().strip()
        password = self.entry_password.get()

        # Busca un usuario con ese nombre y contraseña (hasheada) en MongoDB
        u = db.usuarios.find_one({"usuario": usuario, "password": hashear(password)})

        if u:
            # Login exitoso: guarda el usuario y cierra esta ventana
            self.usuario_autenticado = u
            self.destroy()
        else:
            # Login fallido: incrementa el contador y muestra mensaje
            self.intentos += 1
            restantes = 3 - self.intentos
            if restantes <= 0:
                messagebox.showerror("Acceso bloqueado", "Demasiados intentos fallidos.")
                self.destroy()  # Cierra el sistema tras agotar los intentos
            else:
                self.label_error.configure(
                    text=f"❌ Usuario o contraseña incorrectos. Intentos restantes: {restantes}")
            self.entry_password.delete(0, "end")  # Limpia el campo de contraseña

# app principal
class FrusurApp(ctk.CTk):
    """Ventana principal del sistema.
    Contiene un sidebar de navegación y un área de contenido que cambia
    según la sección seleccionada."""

    def __init__(self, usuario):
        super().__init__()
        self.usuario = usuario  # Documento del usuario autenticado (nombre, rol)
        self.title(f"Frusur — {usuario['usuario']} ({usuario.get('rol','?')})")
        self.geometry("1100x680")
        self.minsize(900, 600)
        ctk.set_default_color_theme("green")
        self._build()
        self._mostrar_seccion("stock")  # Muestra el stock al iniciar

    def _build(self):
        """Construye el layout principal: sidebar izquierdo + área de contenido derecha."""

        # Panel lateral izquierdo con los botones de navegación
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)  # Evita que el sidebar se redimensione

        # Logo y usuario actual
        ctk.CTkLabel(self.sidebar, text="🍓 FRUSUR",
                     font=ctk.CTkFont(size=20, weight="bold")).pack(pady=(24, 4))
        ctk.CTkLabel(self.sidebar,
                     text=f"{self.usuario['usuario']} · {self.usuario.get('rol','?')}",
                     font=ctk.CTkFont(size=11), text_color="gray").pack(pady=(0, 20))

        # Línea separadora decorativa
        ctk.CTkFrame(self.sidebar, height=1, fg_color="gray30").pack(fill="x", padx=16, pady=4)

        # Botones de navegación — cada uno llama a _mostrar_seccion con su clave
        self.nav_buttons = {}
        secciones = [
            ("📦  Stock",        "stock"),
            ("🏭  Proveedores",  "proveedores"),
            ("🤝  Compradores",  "compradores"),
            ("📥  Recepciones",  "recepciones"),
            ("💰  Ventas",       "ventas"),
            ("📊  Informes",     "informes"),
        ]
        # La sección de usuarios solo aparece si el usuario es administrador
        if self.usuario.get("rol") == "admin":
            secciones.append(("👤  Usuarios", "usuarios"))

        for texto, key in secciones:
            btn = ctk.CTkButton(
                self.sidebar, text=texto, anchor="w",
                fg_color="transparent", hover_color="#2d2d2d",
                font=ctk.CTkFont(size=13), height=40, corner_radius=8,
                command=lambda k=key: self._mostrar_seccion(k)
            )
            btn.pack(fill="x", padx=12, pady=2)
            self.nav_buttons[key] = btn  # Guarda referencia para poder resaltarlo

        # Botón de cambio de tema (abajo del sidebar)
        ctk.CTkFrame(self.sidebar, height=1, fg_color="gray30").pack(
            fill="x", padx=16, pady=8, side="bottom")
        self.btn_tema = ctk.CTkButton(
            self.sidebar, text="🌙  Modo oscuro", anchor="w",
            fg_color="transparent", hover_color="#2d2d2d",
            font=ctk.CTkFont(size=12), height=36, corner_radius=8,
            command=self._toggle_tema
        )
        self.btn_tema.pack(fill="x", padx=12, pady=(0, 16), side="bottom")

        # Frame derecho donde se renderiza el contenido de cada sección
        self.main = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main.pack(side="left", fill="both", expand=True)

    def _toggle_tema(self):
        """Alterna entre modo oscuro y claro, y actualiza el texto del botón."""
        modo = ctk.get_appearance_mode()
        if modo == "Dark":
            ctk.set_appearance_mode("light")
            self.btn_tema.configure(text="☀️  Modo claro")
        else:
            ctk.set_appearance_mode("dark")
            self.btn_tema.configure(text="🌙  Modo oscuro")

    def _highlight_nav(self, key):
        """Resalta el botón de la sección activa en verde
        y devuelve los demás a su estado normal (transparente)."""
        for k, btn in self.nav_buttons.items():
            if k == key:
                btn.configure(fg_color=ACCENT, text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color=("gray10", "gray90"))

    def _limpiar_main(self):
        """Elimina todos los widgets del área principal.
        Se llama antes de renderizar una nueva sección."""
        for w in self.main.winfo_children():
            w.destroy()

    def _mostrar_seccion(self, key):
        """Navega a la sección indicada por 'key'.
        Limpia el área principal, resalta el botón y llama a la función de la sección."""
        self._highlight_nav(key)
        self._limpiar_main()
        secciones = {
            "stock":       self._sec_stock,
            "proveedores": self._sec_proveedores,
            "compradores": self._sec_compradores,
            "recepciones": self._sec_recepciones,
            "ventas":      self._sec_ventas,
            "informes":    self._sec_informes,
            "usuarios":    self._sec_usuarios,
        }
        secciones[key]()


    def _titulo(self, texto, icono=""):
        """Renderiza el título de una sección con icono y fuente grande."""
        f = ctk.CTkFrame(self.main, fg_color="transparent")
        f.pack(fill="x", padx=24, pady=(20, 8))
        ctk.CTkLabel(f, text=f"{icono}  {texto}",
                     font=ctk.CTkFont(size=22, weight="bold")).pack(anchor="w")

    def _tabla(self, parent, columnas, datos, alto=300):
        """Crea una tabla (Treeview de tkinter) estilizada con los datos dados.
        Parámetros:
          parent   : widget contenedor
          columnas : tupla con los nombres de columnas
          datos    : lista de tuplas con las filas
          alto     : número de filas visibles"""
        frame = ctk.CTkFrame(parent)
        frame.pack(fill="both", expand=True, padx=24, pady=8)

        # Estilo visual de la tabla adaptado al tema actual
        style = ttk.Style()
        modo = ctk.get_appearance_mode()
        bg   = "#2b2b2b" if modo == "Dark" else "#f0f0f0"
        fg   = "white"   if modo == "Dark" else "black"
        style.theme_use("clam")
        style.configure("Frusur.Treeview",
                        background=bg, foreground=fg,
                        fieldbackground=bg, rowheight=30,
                        font=("Consolas", 11))
        style.configure("Frusur.Treeview.Heading",
                        background="#1a1a2e", foreground="white",
                        font=("Arial", 11, "bold"))
        style.map("Frusur.Treeview", background=[("selected", ACCENT)])

        # Treeview con scrollbar vertical
        tree = ttk.Treeview(frame, columns=columnas, show="headings",
                            style="Frusur.Treeview", height=alto)
        for col in columnas:
            tree.heading(col, text=col)
            tree.column(col, anchor="center", width=120)

        sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        # Inserta cada fila en la tabla
        for fila in datos:
            tree.insert("", "end", values=fila)

        return tree

    # seccion de stock

    def _sec_stock(self):
        """Muestra el stock de todas las frutas como tarjetas de colores.
        Verde >= 100 kg, Amarillo < 100 kg, Rojo = stock negativo.
        Cada tarjeta muestra el nombre, los kg y el precio promedio de compra."""
        self._titulo("Stock actual", "📦")

        # Obtiene todas las frutas que aparecen en recepciones o ventas
        frutas_todas = list(set(
            db.recepciones.distinct("producto") +
            db.ventas.distinct("producto")
        ))

        if not frutas_todas:
            ctk.CTkLabel(self.main, text="No hay datos registrados.",
                         text_color="gray").pack(pady=40)
            return

        # Frame con scroll para mostrar muchas tarjetas
        scroll = ctk.CTkScrollableFrame(self.main)
        scroll.pack(fill="both", expand=True, padx=24, pady=8)

        cols = 3  # Número de tarjetas por fila
        for i, fruta in enumerate(sorted(frutas_todas)):
            stock = calcular_stock(fruta)
            prom  = precio_promedio_compra(fruta)

            # Color e ícono según nivel de stock
            if stock < 0:
                color, icono = ROJO, "🔴"
            elif stock < 100:
                color, icono = AMARILLO, "🟡"
            else:
                color, icono = VERDE, "🟢"

            # Tarjeta con borde de color
            card = ctk.CTkFrame(scroll, corner_radius=12, border_width=1, border_color=color)
            card.grid(row=i//cols, column=i%cols, padx=10, pady=10, sticky="nsew")
            scroll.grid_columnconfigure(i%cols, weight=1)

            ctk.CTkLabel(card, text=f"{icono} {fruta}",
                         font=ctk.CTkFont(size=15, weight="bold")).pack(pady=(16, 4), padx=16)
            ctk.CTkLabel(card, text=f"{formatear(stock)} kg",
                         font=ctk.CTkFont(size=24, weight="bold"),
                         text_color=color).pack()
            # Precio promedio solo si hay datos de compra
            if prom > 0:
                ctk.CTkLabel(card, text=f"Prom. compra: ${formatear(prom)}/kg",
                             font=ctk.CTkFont(size=11), text_color="gray").pack(pady=(2, 14))
            else:
                ctk.CTkLabel(card, text=" ", font=ctk.CTkFont(size=11)).pack(pady=(2, 14))

    # seccion de proveedores

    def _sec_proveedores(self):
        """Muestra la lista de proveedores con sus frutas en una tabla.
        Permite agregar nuevos proveedores o frutas a uno existente,
        y eliminar una fruta específica seleccionando su fila."""
        self._titulo("Proveedores", "🏭")

        # Layout de dos columnas: tabla a la izquierda, formulario a la derecha
        paned = ctk.CTkFrame(self.main, fg_color="transparent")
        paned.pack(fill="both", expand=True, padx=24)
        paned.grid_columnconfigure(0, weight=3)
        paned.grid_columnconfigure(1, weight=2)

        # tabla de proveedores
        tabla_frame = ctk.CTkFrame(paned)
        tabla_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=4)

        def cargar_tabla():
            """Recarga los datos de la tabla desde MongoDB."""
            for item in tree.get_children():
                tree.delete(item)
            for p in db.proveedores.find():
                frutas = p.get("frutas", [p.get("fruta", "?")])
                # Una fila por fruta; el nombre solo aparece en la primera
                for i, f in enumerate(frutas):
                    nombre = p["nombre"] if i == 0 else ""
                    tree.insert("", "end", values=(nombre, f))

        # Estilo de la tabla
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Frusur.Treeview", background="#2b2b2b", foreground="white",
                        fieldbackground="#2b2b2b", rowheight=28, font=("Consolas", 11))
        style.configure("Frusur.Treeview.Heading", background="#1a1a2e",
                        foreground="white", font=("Arial", 11, "bold"))
        style.map("Frusur.Treeview", background=[("selected", ACCENT)])

        tree = ttk.Treeview(tabla_frame, columns=("Nombre", "Fruta"),
                            show="headings", style="Frusur.Treeview")
        tree.heading("Nombre", text="Nombre")
        tree.heading("Fruta",  text="Fruta")
        tree.column("Nombre", width=150)
        tree.column("Fruta",  width=150)
        tree.pack(fill="both", expand=True, padx=8, pady=8)
        cargar_tabla()

        # formulario de agregar/eliminar
        form = ctk.CTkFrame(paned)
        form.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=4)

        ctk.CTkLabel(form, text="Agregar proveedor / fruta",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(pady=(16, 8), padx=16)

        e_nombre = ctk.CTkEntry(form, placeholder_text="Nombre del proveedor",
                                height=36, corner_radius=8)
        e_nombre.pack(fill="x", padx=16, pady=4)

        e_fruta = ctk.CTkEntry(form, placeholder_text="Fruta",
                               height=36, corner_radius=8)
        e_fruta.pack(fill="x", padx=16, pady=4)

        lbl_msg = ctk.CTkLabel(form, text="", font=ctk.CTkFont(size=12))
        lbl_msg.pack(pady=4)

        def agregar():
            """Si el proveedor ya existe le agrega la fruta.
            Si no existe, crea el proveedor con esa fruta."""
            nombre = e_nombre.get().strip()
            fruta  = e_fruta.get().strip()
            if not nombre or not fruta:
                lbl_msg.configure(text="⚠ Nombre y fruta requeridos", text_color=ROJO)
                return
            existente = db.proveedores.find_one({"nombre": nombre})
            if existente:
                frutas_act = existente.get("frutas", [])
                if fruta in frutas_act:
                    lbl_msg.configure(text=f"⚠ Ya tiene '{fruta}'", text_color=AMARILLO)
                else:
                    # $push agrega la fruta a la lista sin reemplazar las existentes
                    db.proveedores.update_one({"nombre": nombre}, {"$push": {"frutas": fruta}})
                    lbl_msg.configure(text=f"✔ Fruta '{fruta}' agregada", text_color=VERDE)
            else:
                db.proveedores.insert_one({"nombre": nombre, "frutas": [fruta]})
                lbl_msg.configure(text="✔ Proveedor agregado", text_color=VERDE)
            e_nombre.delete(0, "end")
            e_fruta.delete(0, "end")
            cargar_tabla()

        def eliminar():
            """Elimina la fruta de la fila seleccionada.
            Si el proveedor queda sin frutas, lo elimina también."""
            sel = tree.selection()
            if not sel:
                lbl_msg.configure(text="⚠ Seleccione una fila", text_color=AMARILLO)
                return
            vals = tree.item(sel[0])["values"]
            nombre, fruta = vals[0], vals[1]
            if not nombre:
                lbl_msg.configure(text="⚠ Seleccione la fila del nombre", text_color=AMARILLO)
                return
            if messagebox.askyesno("Eliminar fruta", f"¿Eliminar '{fruta}' de '{nombre}'?"):
                # $pull elimina el valor específico de la lista
                db.proveedores.update_one({"nombre": nombre}, {"$pull": {"frutas": fruta}})
                # Si el proveedor quedó sin frutas, se elimina el documento
                p = db.proveedores.find_one({"nombre": nombre})
                if p and not p.get("frutas"):
                    db.proveedores.delete_one({"nombre": nombre})
                lbl_msg.configure(text="✔ Eliminado", text_color=VERDE)
                cargar_tabla()

        ctk.CTkButton(form, text="➕ Agregar", fg_color=ACCENT, hover_color="#27ae60",
                      height=38, corner_radius=8, command=agregar).pack(fill="x", padx=16, pady=4)
        ctk.CTkButton(form, text="🗑 Eliminar fruta seleccionada", fg_color=ROJO,
                      hover_color="#c0392b", height=38, corner_radius=8,
                      command=eliminar).pack(fill="x", padx=16, pady=4)

    # seccion de compradores

    def _sec_compradores(self):
        """Muestra la lista de compradores en una tabla.
        Permite agregar nuevos compradores (nombre + país) y eliminar existentes."""
        self._titulo("Compradores", "🤝")

        paned = ctk.CTkFrame(self.main, fg_color="transparent")
        paned.pack(fill="both", expand=True, padx=24)
        paned.grid_columnconfigure(0, weight=3)
        paned.grid_columnconfigure(1, weight=2)

        tabla_frame = ctk.CTkFrame(paned)
        tabla_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=4)

        def cargar_tabla():
            """Recarga los compradores desde MongoDB."""
            for item in tree.get_children():
                tree.delete(item)
            for c in db.compradores.find():
                tree.insert("", "end", values=(c["nombre"], c.get("pais", "?")))

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Frusur.Treeview", background="#2b2b2b", foreground="white",
                        fieldbackground="#2b2b2b", rowheight=28, font=("Consolas", 11))
        style.configure("Frusur.Treeview.Heading", background="#1a1a2e",
                        foreground="white", font=("Arial", 11, "bold"))
        style.map("Frusur.Treeview", background=[("selected", ACCENT)])

        tree = ttk.Treeview(tabla_frame, columns=("Nombre", "País"),
                            show="headings", style="Frusur.Treeview")
        tree.heading("Nombre", text="Nombre")
        tree.heading("País",   text="País")
        tree.pack(fill="both", expand=True, padx=8, pady=8)
        cargar_tabla()

        form = ctk.CTkFrame(paned)
        form.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=4)
        ctk.CTkLabel(form, text="Agregar comprador",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(pady=(16, 8), padx=16)

        e_nombre = ctk.CTkEntry(form, placeholder_text="Nombre", height=36, corner_radius=8)
        e_nombre.pack(fill="x", padx=16, pady=4)
        e_pais = ctk.CTkEntry(form, placeholder_text="País", height=36, corner_radius=8)
        e_pais.pack(fill="x", padx=16, pady=4)

        lbl_msg = ctk.CTkLabel(form, text="", font=ctk.CTkFont(size=12))
        lbl_msg.pack(pady=4)

        def agregar():
            """Inserta un nuevo comprador si el nombre no existe ya."""
            nombre = e_nombre.get().strip()
            pais   = e_pais.get().strip()
            if not nombre or not pais:
                lbl_msg.configure(text="⚠ Todos los campos requeridos", text_color=ROJO)
                return
            if db.compradores.find_one({"nombre": nombre}):
                lbl_msg.configure(text="⚠ Ya existe ese comprador", text_color=AMARILLO)
                return
            db.compradores.insert_one({"nombre": nombre, "pais": pais})
            lbl_msg.configure(text="✔ Comprador agregado", text_color=VERDE)
            e_nombre.delete(0, "end")
            e_pais.delete(0, "end")
            cargar_tabla()

        def eliminar():
            """Elimina el comprador seleccionado tras confirmación."""
            sel = tree.selection()
            if not sel:
                lbl_msg.configure(text="⚠ Seleccione uno", text_color=AMARILLO)
                return
            nombre = tree.item(sel[0])["values"][0]
            if messagebox.askyesno("Eliminar", f"¿Eliminar a '{nombre}'?"):
                db.compradores.delete_one({"nombre": nombre})
                lbl_msg.configure(text="✔ Eliminado", text_color=VERDE)
                cargar_tabla()

        ctk.CTkButton(form, text="➕ Agregar", fg_color=ACCENT, hover_color="#27ae60",
                      height=38, corner_radius=8, command=agregar).pack(fill="x", padx=16, pady=4)
        ctk.CTkButton(form, text="🗑 Eliminar seleccionado", fg_color=ROJO,
                      hover_color="#c0392b", height=38, corner_radius=8,
                      command=eliminar).pack(fill="x", padx=16, pady=4)

    # seccion de recepciones

    def _sec_recepciones(self):
        """Muestra el historial de recepciones y un formulario para registrar nuevas.
        Al elegir un proveedor, el combo de frutas se actualiza automáticamente con las frutas que ese proveedor tiene registradas."""
        self._titulo("Recepciones", "📥")

        paned = ctk.CTkFrame(self.main, fg_color="transparent")
        paned.pack(fill="both", expand=True, padx=24)
        paned.grid_columnconfigure(0, weight=3)
        paned.grid_columnconfigure(1, weight=2)

        # tabla de recepciones
        tabla_frame = ctk.CTkFrame(paned)
        tabla_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=4)

        def cargar_tabla():
            """Recarga las recepciones desde MongoDB, ordenadas por fecha descendente."""
            for item in tree.get_children():
                tree.delete(item)
            for r in db.recepciones.find().sort("fecha", -1):
                fecha_str = (r["fecha"].strftime("%d/%m/%Y")
                             if isinstance(r.get("fecha"), datetime) else "?")
                tree.insert("", "end", values=(
                    fecha_str,
                    r.get("proveedor", "?"),
                    r.get("producto", "?"),
                    formatear(r.get("cantidad", 0)) + " kg",
                    "$" + formatear(r.get("precio_kg", 0))
                ))

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Frusur.Treeview", background="#2b2b2b", foreground="white",
                        fieldbackground="#2b2b2b", rowheight=28, font=("Consolas", 10))
        style.configure("Frusur.Treeview.Heading", background="#1a1a2e",
                        foreground="white", font=("Arial", 10, "bold"))
        style.map("Frusur.Treeview", background=[("selected", ACCENT)])

        cols = ("Fecha", "Proveedor", "Fruta", "Kg", "Precio/kg")
        tree = ttk.Treeview(tabla_frame, columns=cols, show="headings", style="Frusur.Treeview")
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=100, anchor="center")
        tree.pack(fill="both", expand=True, padx=8, pady=8)
        cargar_tabla()

        # formulario de registro
        form = ctk.CTkFrame(paned)
        form.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=4)
        ctk.CTkLabel(form, text="Registrar recepción",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(pady=(16, 8), padx=16)

        proveedores = [p["nombre"] for p in db.proveedores.find()]

        lbl_msg = ctk.CTkLabel(form, text="", font=ctk.CTkFont(size=11), wraplength=220)
        lbl_msg.pack(pady=2)

        if not proveedores:
            lbl_msg.configure(text="⚠ No hay proveedores registrados", text_color=ROJO)
            return

        # ComboBox de proveedores
        ctk.CTkLabel(form, text="Proveedor", anchor="w").pack(fill="x", padx=16)
        combo_prov = ctk.CTkComboBox(form, values=proveedores, height=36,
                                     corner_radius=8, state="readonly")
        combo_prov.pack(fill="x", padx=16, pady=(2, 8))
        combo_prov.set(proveedores[0])

        # ComboBox de frutas (se actualiza según el proveedor elegido)
        ctk.CTkLabel(form, text="Fruta", anchor="w").pack(fill="x", padx=16)
        combo_fruta = ctk.CTkComboBox(form, values=[], height=36,
                                      corner_radius=8, state="readonly")
        combo_fruta.pack(fill="x", padx=16, pady=(2, 8))

        def actualizar_frutas(choice=None):
            """Al cambiar el proveedor, actualiza las frutas disponibles en el combo."""
            nombre = combo_prov.get()
            p = db.proveedores.find_one({"nombre": nombre})
            if p:
                frutas = p.get("frutas", [p.get("fruta", "")])
                frutas = [f for f in frutas if f]  # Elimina valores vacíos
                combo_fruta.configure(values=frutas)
                combo_fruta.set(frutas[0] if frutas else "")

        combo_prov.configure(command=actualizar_frutas)
        actualizar_frutas()  # Carga las frutas del primer proveedor al abrir

        e_kg     = ctk.CTkEntry(form, placeholder_text="Kg", height=36, corner_radius=8)
        e_kg.pack(fill="x", padx=16, pady=4)
        e_precio = ctk.CTkEntry(form, placeholder_text="Precio/kg $", height=36, corner_radius=8)
        e_precio.pack(fill="x", padx=16, pady=4)
        e_fecha  = ctk.CTkEntry(form, placeholder_text="Fecha DD/MM/AAAA", height=36, corner_radius=8)
        e_fecha.pack(fill="x", padx=16, pady=4)

        def registrar():
            """Valida los campos e inserta la recepción en MongoDB."""
            try:
                proveedor = combo_prov.get()
                fruta     = combo_fruta.get()
                cantidad  = int(e_kg.get())
                precio    = float(e_precio.get())
                fecha     = datetime.strptime(e_fecha.get().strip(), "%d/%m/%Y")
            except ValueError as err:
                lbl_msg.configure(text=f"⚠ {err}", text_color=ROJO)
                return
            db.recepciones.insert_one({
                "proveedor": proveedor, "producto": fruta,
                "cantidad":  cantidad,  "precio_kg": precio,
                "total":     cantidad * precio, "fecha": fecha
            })
            lbl_msg.configure(text="✔ Recepción registrada", text_color=VERDE)
            e_kg.delete(0, "end")
            e_precio.delete(0, "end")
            e_fecha.delete(0, "end")
            cargar_tabla()

        ctk.CTkButton(form, text="➕ Registrar", fg_color=ACCENT, hover_color="#27ae60",
                      height=38, corner_radius=8, command=registrar).pack(fill="x", padx=16, pady=8)

    # seccion de ventas

    def _sec_ventas(self):
        """Muestra el historial de ventas y un formulario para registrar nuevas.
        Al seleccionar una fruta muestra el stock disponible y el precio promedio de compra.
        Mientras se escribe el precio de venta, calcula el margen en tiempo real."""
        self._titulo("Ventas", "💰")

        paned = ctk.CTkFrame(self.main, fg_color="transparent")
        paned.pack(fill="both", expand=True, padx=24)
        paned.grid_columnconfigure(0, weight=3)
        paned.grid_columnconfigure(1, weight=2)

        # tabla de ventas
        tabla_frame = ctk.CTkFrame(paned)
        tabla_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=4)

        def cargar_tabla():
            """Recarga las ventas desde MongoDB con su margen de ganancia calculado."""
            for item in tree.get_children():
                tree.delete(item)
            for v in db.ventas.find().sort("fecha", -1):
                fecha_str = (v["fecha"].strftime("%d/%m/%Y")
                             if isinstance(v.get("fecha"), datetime) else "?")
                # Calcula el margen de cada venta para mostrarlo en la tabla
                prom = precio_promedio_compra(v.get("producto", ""))
                if prom > 0 and v.get("cantidad", 0) > 0:
                    ganancia = v.get("total", 0) - prom * v["cantidad"]
                    margen   = f"{ganancia/v['total']*100:+.1f}%" if v["total"] > 0 else "-"
                else:
                    margen = "-"
                tree.insert("", "end", values=(
                    fecha_str,
                    v.get("comprador", "?"),
                    v.get("producto", "?"),
                    formatear(v.get("cantidad", 0)) + " kg",
                    "$" + formatear(v.get("total", 0)),
                    margen
                ))

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Frusur.Treeview", background="#2b2b2b", foreground="white",
                        fieldbackground="#2b2b2b", rowheight=28, font=("Consolas", 10))
        style.configure("Frusur.Treeview.Heading", background="#1a1a2e",
                        foreground="white", font=("Arial", 10, "bold"))
        style.map("Frusur.Treeview", background=[("selected", ACCENT)])

        cols = ("Fecha", "Comprador", "Fruta", "Kg", "Total", "Margen")
        tree = ttk.Treeview(tabla_frame, columns=cols, show="headings", style="Frusur.Treeview")
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=95, anchor="center")
        tree.pack(fill="both", expand=True, padx=8, pady=8)
        cargar_tabla()

        # formulario de registro
        form = ctk.CTkFrame(paned)
        form.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=4)
        ctk.CTkLabel(form, text="Registrar venta",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(pady=(16, 8), padx=16)

        compradores = [c["nombre"] for c in db.compradores.find()]
        stock_list  = frutas_en_stock()

        lbl_msg = ctk.CTkLabel(form, text="", font=ctk.CTkFont(size=11), wraplength=220)

        if not compradores:
            lbl_msg.configure(text="⚠ No hay compradores", text_color=ROJO)
            lbl_msg.pack(); return
        if not stock_list:
            lbl_msg.configure(text="⚠ No hay stock disponible", text_color=ROJO)
            lbl_msg.pack(); return

        # ComboBox de compradores
        ctk.CTkLabel(form, text="Comprador", anchor="w").pack(fill="x", padx=16)
        combo_comp = ctk.CTkComboBox(form, values=compradores, height=36,
                                     corner_radius=8, state="readonly")
        combo_comp.pack(fill="x", padx=16, pady=(2, 8))
        combo_comp.set(compradores[0])

        # ComboBox de frutas con stock disponible
        frutas_stock = [f for f, _ in stock_list]
        ctk.CTkLabel(form, text="Fruta en stock", anchor="w").pack(fill="x", padx=16)
        combo_fruta = ctk.CTkComboBox(form, values=frutas_stock, height=36,
                                      corner_radius=8, state="readonly")
        combo_fruta.pack(fill="x", padx=16, pady=(2, 4))
        combo_fruta.set(frutas_stock[0])

        # Etiqueta informativa: stock disponible y precio promedio de compra
        lbl_stock = ctk.CTkLabel(form, text="", font=ctk.CTkFont(size=11), text_color="gray")
        lbl_stock.pack(padx=16, anchor="w")

        def actualizar_info_stock(choice=None):
            """Actualiza la etiqueta con el stock y precio promedio de la fruta seleccionada."""
            fruta = combo_fruta.get()
            stock = calcular_stock(fruta)
            prom  = precio_promedio_compra(fruta)
            texto = f"Stock: {formatear(stock)} kg"
            if prom > 0:
                texto += f"  |  Prom. compra: ${formatear(prom)}/kg"
            lbl_stock.configure(text=texto)

        combo_fruta.configure(command=actualizar_info_stock)
        actualizar_info_stock()  # Carga la info de la primera fruta al abrir

        e_kg     = ctk.CTkEntry(form, placeholder_text="Kg a vender", height=36, corner_radius=8)
        e_kg.pack(fill="x", padx=16, pady=4)
        e_precio = ctk.CTkEntry(form, placeholder_text="Precio/kg $", height=36, corner_radius=8)
        e_precio.pack(fill="x", padx=16, pady=4)

        # Etiqueta que muestra el margen estimado en tiempo real
        lbl_margen = ctk.CTkLabel(form, text="", font=ctk.CTkFont(size=11))
        lbl_margen.pack(padx=16, anchor="w")

        def actualizar_margen(*args):
            """Se llama cada vez que el usuario escribe en precio o kg.
            Calcula y muestra el margen estimado antes de confirmar la venta."""
            try:
                precio = float(e_precio.get())
                kg     = float(e_kg.get())
                fruta  = combo_fruta.get()
                prom   = precio_promedio_compra(fruta)
                if prom > 0 and precio > 0:
                    ganancia = (precio - prom) * kg
                    margen   = (precio - prom) / precio * 100
                    color    = VERDE if ganancia >= 0 else ROJO
                    lbl_margen.configure(
                        text=f"Margen estimado: {margen:+.1f}%  |  ${formatear(ganancia)}",
                        text_color=color)
            except:
                lbl_margen.configure(text="")  # Limpia si los campos están incompletos

        # Escucha cambios en los campos de precio y kg para actualizar el margen
        e_precio.bind("<KeyRelease>", actualizar_margen)
        e_kg.bind("<KeyRelease>", actualizar_margen)

        e_fecha = ctk.CTkEntry(form, placeholder_text="Fecha DD/MM/AAAA", height=36, corner_radius=8)
        e_fecha.pack(fill="x", padx=16, pady=4)

        lbl_msg.pack(pady=2)

        def registrar():
            """Valida los datos, verifica que haya stock suficiente e inserta la venta."""
            try:
                comprador = combo_comp.get()
                fruta     = combo_fruta.get()
                cantidad  = int(e_kg.get())
                precio    = float(e_precio.get())
                fecha     = datetime.strptime(e_fecha.get().strip(), "%d/%m/%Y")
            except ValueError as err:
                lbl_msg.configure(text=f"⚠ {err}", text_color=ROJO)
                return
            # Verifica que haya suficiente stock antes de insertar
            stock = calcular_stock(fruta)
            if cantidad > stock:
                lbl_msg.configure(
                    text=f"❌ Stock insuficiente ({formatear(stock)} kg)", text_color=ROJO)
                return
            db.ventas.insert_one({
                "comprador": comprador, "producto": fruta,
                "cantidad":  cantidad,  "precio_kg": precio,
                "total":     cantidad * precio, "fecha": fecha
            })
            lbl_msg.configure(text="✔ Venta registrada", text_color=VERDE)
            e_kg.delete(0, "end")
            e_precio.delete(0, "end")
            e_fecha.delete(0, "end")
            lbl_margen.configure(text="")
            cargar_tabla()
            actualizar_info_stock()  # Actualiza el stock mostrado tras la venta

        ctk.CTkButton(form, text="➕ Registrar venta", fg_color=ACCENT, hover_color="#27ae60",
                      height=38, corner_radius=8, command=registrar).pack(fill="x", padx=16, pady=6)

    # seccion de informes

    def _sec_informes(self):
        """Muestra cuatro pestañas de informes:
        - historial: resumen de totales + tablas de compras y ventas
        - rentabilidad: ganancia y margen por fruta
        - por proveedor: kg y dinero pagado a cada proveedor
        - por comprador: kg y dinero facturado por cada comprador"""
        self._titulo("Informes", "📊")

        # CTkTabview crea las pestañas en la parte superior
        tabs = ctk.CTkTabview(self.main, corner_radius=10)
        tabs.pack(fill="both", expand=True, padx=24, pady=8)

        tab_hist = tabs.add("Historial")
        tabs.add("Rentabilidad")
        tabs.add("Por proveedor")
        tabs.add("Por comprador")

        # pestaña de historial
        def build_historial(tab):
            """Construye el historial con resumen de totales arriba y tablas separadas de compras y ventas abajo."""
            compras, ventas = [], []

            for r in db.recepciones.find():
                fecha = r.get("fecha", datetime.min)
                if not isinstance(fecha, datetime): fecha = datetime.min
                compras.append((
                    fecha.strftime("%d/%m/%Y") if fecha != datetime.min else "?",
                    r.get("proveedor", "?"), r.get("producto", "?"),
                    formatear(r.get("cantidad", 0)) + " kg",
                    "$" + formatear(r.get("precio_kg", 0)),
                    "$" + formatear(r.get("total", 0))
                ))

            for v in db.ventas.find():
                fecha = v.get("fecha", datetime.min)
                if not isinstance(fecha, datetime): fecha = datetime.min
                # Calcula el margen de cada venta
                prom = precio_promedio_compra(v.get("producto", ""))
                if prom > 0 and v.get("cantidad", 0) > 0:
                    g = v.get("total", 0) - prom * v["cantidad"]
                    m = f"{g/v['total']*100:+.1f}%" if v["total"] > 0 else "-"
                else:
                    m = "-"
                ventas.append((
                    fecha.strftime("%d/%m/%Y") if fecha != datetime.min else "?",
                    v.get("comprador", "?"), v.get("producto", "?"),
                    formatear(v.get("cantidad", 0)) + " kg",
                    "$" + formatear(v.get("precio_kg", 0)),
                    "$" + formatear(v.get("total", 0)), m
                ))

            # totales generales
            total_c = sum(r.get("total", 0) for r in db.recepciones.find())
            total_v = sum(v.get("total", 0) for v in db.ventas.find())
            dif     = total_v - total_c

            # tarjetas de resumen arriba
            res = ctk.CTkFrame(tab, corner_radius=10)
            res.pack(fill="x", padx=8, pady=(8, 4))
            for txt, val, col in [
                ("Total compras", f"${formatear(total_c)}", VERDE),
                ("Total ventas",  f"${formatear(total_v)}", AZUL),
                ("Diferencia",    f"${formatear(dif)}",     VERDE if dif >= 0 else ROJO),
            ]:
                f = ctk.CTkFrame(res, fg_color="transparent")
                f.pack(side="left", expand=True, padx=16, pady=10)
                ctk.CTkLabel(f, text=txt, font=ctk.CTkFont(size=11), text_color="gray").pack()
                ctk.CTkLabel(f, text=val, font=ctk.CTkFont(size=16, weight="bold"),
                             text_color=col).pack()

            # tablas de compras y ventas
            cols_c = ("Fecha", "Proveedor", "Fruta", "Kg", "$/kg", "Total")
            cols_v = ("Fecha", "Comprador", "Fruta", "Kg", "$/kg", "Total", "Margen")
            ctk.CTkLabel(tab, text="COMPRAS", font=ctk.CTkFont(size=12, weight="bold"),
                         text_color=VERDE).pack(anchor="w", padx=8)
            self._tabla(tab, cols_c, sorted(compras, reverse=True), alto=6)
            ctk.CTkLabel(tab, text="VENTAS", font=ctk.CTkFont(size=12, weight="bold"),
                         text_color=AZUL).pack(anchor="w", padx=8, pady=(8, 0))
            self._tabla(tab, cols_v, sorted(ventas, reverse=True), alto=6)

        build_historial(tab_hist)

        # pestaña de rentabilidad
        def build_rentabilidad(tab):
            """Calcula para cada fruta: monto comprado, monto vendido, ganancia bruta y margen porcentual."""
            frutas = sorted(set(
                db.recepciones.distinct("producto") +
                db.ventas.distinct("producto")
            ))
            datos = []
            for fruta in frutas:
                rc = next(db.recepciones.aggregate([
                    {"$match": {"producto": fruta}},
                    {"$group": {"_id": None, "monto": {"$sum": "$total"}, "kg": {"$sum": "$cantidad"}}}
                ]), None)
                rv = next(db.ventas.aggregate([
                    {"$match": {"producto": fruta}},
                    {"$group": {"_id": None, "monto": {"$sum": "$total"}, "kg": {"$sum": "$cantidad"}}}
                ]), None)
                mc = rc["monto"] if rc else 0
                kc = rc["kg"]    if rc else 0
                mv = rv["monto"] if rv else 0
                kv = rv["kg"]    if rv else 0
                # Costo proporcional: precio promedio por kg * kg vendidos
                costo = (mc / kc * kv) if kc > 0 else 0
                gan   = mv - costo
                mar   = f"{gan/mv*100:.1f}%" if mv > 0 else "-"
                datos.append((fruta,
                              f"${formatear(mc)}", formatear(kc) + " kg",
                              f"${formatear(mv)}", formatear(kv) + " kg",
                              f"${formatear(gan)}", mar))
            cols = ("Fruta", "Comprado", "Kg comp", "Vendido", "Kg vend", "Ganancia", "Margen")
            self._tabla(tab, cols, datos, alto=15)

        build_rentabilidad(tabs.tab("Rentabilidad"))

        # pestaña por proveedor 
        def build_proveedores(tab):
            """Muestra el total de kg y dinero pagado agrupado por proveedor."""
            datos = []
            for r in db.recepciones.aggregate([
                {"$group": {"_id": "$proveedor",
                            "total": {"$sum": "$total"},
                            "kg":    {"$sum": "$cantidad"}}}
            ]):
                datos.append((r["_id"], formatear(r["kg"]) + " kg", f"${formatear(r['total'])}"))
            self._tabla(tab, ("Proveedor", "Total kg", "Total pagado"), datos, alto=15)

        build_proveedores(tabs.tab("Por proveedor"))

        # pestaña por comprador
        def build_compradores(tab):
            """Muestra el total de kg y dinero facturado agrupado por comprador."""
            datos = []
            for r in db.ventas.aggregate([
                {"$group": {"_id": "$comprador",
                            "total": {"$sum": "$total"},
                            "kg":    {"$sum": "$cantidad"}}}
            ]):
                datos.append((r["_id"], formatear(r["kg"]) + " kg", f"${formatear(r['total'])}"))
            self._tabla(tab, ("Comprador", "Total kg", "Total facturado"), datos, alto=15)

        build_compradores(tabs.tab("Por comprador"))

    # seccion de usuarios

    def _sec_usuarios(self):
        """Gestión de usuarios del sistema. Solo accesible para administradores.
        Permite agregar nuevos usuarios con rol (admin/operador) y eliminar existentes.
        Un usuario no puede eliminarse a sí mismo."""
        self._titulo("Gestión de usuarios", "👤")

        paned = ctk.CTkFrame(self.main, fg_color="transparent")
        paned.pack(fill="both", expand=True, padx=24)
        paned.grid_columnconfigure(0, weight=3)
        paned.grid_columnconfigure(1, weight=2)

        tabla_frame = ctk.CTkFrame(paned)
        tabla_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=4)

        def cargar_tabla():
            """Recarga los usuarios desde MongoDB."""
            for item in tree.get_children():
                tree.delete(item)
            for u in db.usuarios.find():
                tree.insert("", "end", values=(u["usuario"], u.get("rol", "?")))

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Frusur.Treeview", background="#2b2b2b", foreground="white",
                        fieldbackground="#2b2b2b", rowheight=28, font=("Consolas", 11))
        style.configure("Frusur.Treeview.Heading", background="#1a1a2e",
                        foreground="white", font=("Arial", 11, "bold"))
        style.map("Frusur.Treeview", background=[("selected", ACCENT)])

        tree = ttk.Treeview(tabla_frame, columns=("Usuario", "Rol"),
                            show="headings", style="Frusur.Treeview")
        tree.heading("Usuario", text="Usuario")
        tree.heading("Rol",     text="Rol")
        tree.pack(fill="both", expand=True, padx=8, pady=8)
        cargar_tabla()

        form = ctk.CTkFrame(paned)
        form.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=4)
        ctk.CTkLabel(form, text="Agregar usuario",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(pady=(16, 8), padx=16)

        e_user = ctk.CTkEntry(form, placeholder_text="Usuario", height=36, corner_radius=8)
        e_user.pack(fill="x", padx=16, pady=4)
        e_pwd  = ctk.CTkEntry(form, placeholder_text="Contraseña", show="●",
                              height=36, corner_radius=8)
        e_pwd.pack(fill="x", padx=16, pady=4)

        # ComboBox para elegir el rol del nuevo usuario
        ctk.CTkLabel(form, text="Rol", anchor="w").pack(fill="x", padx=16)
        combo_rol = ctk.CTkComboBox(form, values=["admin", "operador"], height=36,
                                    corner_radius=8, state="readonly")
        combo_rol.pack(fill="x", padx=16, pady=(2, 8))
        combo_rol.set("operador")  # Operador es el rol por defecto

        lbl_msg = ctk.CTkLabel(form, text="", font=ctk.CTkFont(size=12))
        lbl_msg.pack(pady=4)

        def agregar():
            """Crea un nuevo usuario si el nombre no existe ya.
            La contraseña se guarda hasheada, nunca en texto plano."""
            usuario = e_user.get().strip()
            pwd     = e_pwd.get()
            rol     = combo_rol.get()
            if not usuario or not pwd:
                lbl_msg.configure(text="⚠ Todos los campos requeridos", text_color=ROJO)
                return
            if db.usuarios.find_one({"usuario": usuario}):
                lbl_msg.configure(text="⚠ Ya existe ese usuario", text_color=AMARILLO)
                return
            db.usuarios.insert_one({
                "usuario": usuario,
                "password": hashear(pwd),  # Se guarda el hash, no la contraseña
                "rol": rol
            })
            lbl_msg.configure(text="✔ Usuario creado", text_color=VERDE)
            e_user.delete(0, "end")
            e_pwd.delete(0, "end")
            cargar_tabla()

        def eliminar():
            """Elimina el usuario seleccionado.
            Impide que el usuario activo se elimine a sí mismo."""
            sel = tree.selection()
            if not sel:
                lbl_msg.configure(text="⚠ Seleccione uno", text_color=AMARILLO)
                return
            nombre = tree.item(sel[0])["values"][0]
            # Protección: no permite auto-eliminación
            if nombre == self.usuario["usuario"]:
                lbl_msg.configure(text="⚠ No puede eliminarse a sí mismo", text_color=ROJO)
                return
            if messagebox.askyesno("Eliminar", f"¿Eliminar usuario '{nombre}'?"):
                db.usuarios.delete_one({"usuario": nombre})
                lbl_msg.configure(text="✔ Eliminado", text_color=VERDE)
                cargar_tabla()

        ctk.CTkButton(form, text="➕ Agregar", fg_color=ACCENT, hover_color="#27ae60",
                      height=38, corner_radius=8, command=agregar).pack(fill="x", padx=16, pady=4)
        ctk.CTkButton(form, text="🗑 Eliminar seleccionado", fg_color=ROJO,
                      hover_color="#c0392b", height=38, corner_radius=8,
                      command=eliminar).pack(fill="x", padx=16, pady=4)

# entrada
if __name__ == "__main__":
    # 1. Crea el usuario administrador por defecto si la base está vacía
    inicializar_usuarios()

    # 2. Abre la ventana de login y espera a que el usuario se autentique
    login_win = LoginWindow()
    login_win.mainloop()

    # 3. Si el login fue exitoso, abre la app principal con el usuario autenticado
    if login_win.usuario_autenticado:
        ctk.set_appearance_mode("dark")
        app = FrusurApp(login_win.usuario_autenticado)
        app.mainloop()