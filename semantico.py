"""
Etapa 3: Análisis Semántico.
Construye la Tabla de Símbolos, verifica reglas de ámbito y tipos,
y anota el atributo `tipo_dato` en los nodos del AST.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

# Ajusta el nombre del módulo al nombre real de tu archivo de nodos AST
from ast_nodos import (
    Asignacion,
    Bloque,
    DefFunc,
    DefVar,
    Identificador,
    Literal,
    LlamadaFunc,
    Mientras,
    NodoAST,
    OpBinaria,
    OpUnaria,
    Parametro,
    Programa,
    Retorna,
    SentenciaLlamada,
    Si,
)

TIPO_ERROR = "error"
TIPOS_NUMERICOS = {"int", "float"}
MAPA_LITERALES = {
    "entero": "int",
    "real": "float",
    "cadena": "string",
    "caracter": "char",
}


@dataclass
class Simbolo:
    nombre: str
    tipo: str
    categoria: str  # "variable", "parametro", "funcion"
    ambito: str     # "global" o nombre de la función
    linea: int
    columna: int
    parametros: List[str] = field(default_factory=list)  # Solo para funciones


class TablaSimbolos:
    """Tabla de símbolos con soporte para ámbitos anidados y registro histórico."""

    def __init__(self):
        self.ambitos: List[Dict[str, Simbolo]] = [{}]
        self.nombres_ambito: List[str] = ["global"]
        self.historial: List[Simbolo] = []

    @property
    def ambito_actual(self) -> str:
        return self.nombres_ambito[-1]

    def entrar_ambito(self, nombre: str):
        self.ambitos.append({})
        self.nombres_ambito.append(nombre)

    def salir_ambito(self):
        if len(self.ambitos) > 1:
            self.ambitos.pop()
            self.nombres_ambito.pop()

    def declarar(self, simbolo: Simbolo) -> bool:
        """Inserta un símbolo en el ámbito actual. Devuelve False si ya existe ahí."""
        actual = self.ambitos[-1]
        if simbolo.nombre in actual:
            return False
        actual[simbolo.nombre] = simbolo
        self.historial.append(simbolo)
        return True

    def buscar(self, nombre: str) -> Optional[Simbolo]:
        """Busca desde el ámbito más interno hacia el global."""
        for ambito in reversed(self.ambitos):
            if nombre in ambito:
                return ambito[nombre]
        return None

    def buscar_en_actual(self, nombre: str) -> Optional[Simbolo]:
        return self.ambitos[-1].get(nombre)


def formatear_tabla_simbolos(tabla: TablaSimbolos) -> str:
    encabezado = (
        f"{'#':<4} | {'Nombre':<15} | {'Categoría':<10} | {'Tipo':<8} | "
        f"{'Ámbito':<12} | {'Parámetros':<18} | {'Posición'}"
    )
    linea_sep = "-" * len(encabezado)
    filas = [encabezado, linea_sep]

    for i, sim in enumerate(tabla.historial, start=1):
        params = f"({', '.join(sim.parametros)})" if sim.categoria == "funcion" else "-"
        pos = f"L{sim.linea}:C{sim.columna}"
        filas.append(
            f"{i:<4} | {sim.nombre:<15} | {sim.categoria:<10} | {sim.tipo:<8} | "
            f"{sim.ambito:<12} | {params:<18} | {pos}"
        )
    return "\n".join(filas)


class AnalizadorSemantico:
    def __init__(self, promocion_int_a_float: bool = False):
        """
        promocion_int_a_float:
          - False (por defecto): tipos estrictos (int solo con int, float solo con float).
          - True: permite usar int donde se espera float y mezclar int con float -> float.
        """
        self.tabla = TablaSimbolos()
        self.errores: List[str] = []
        self.funcion_actual: Optional[DefFunc] = None
        self.tiene_return: bool = False
        self.promocion_int_a_float = promocion_int_a_float

    def _error(self, linea: int, columna: int, mensaje: str):
        self.errores.append(f"Error semántico [L{linea}:C{columna}]: {mensaje}")

    def _tipos_compatibles(self, esperado: str, actual: str) -> bool:
        if esperado == TIPO_ERROR or actual == TIPO_ERROR:
            return True  # Evita errores en cascada
        if esperado == actual:
            return True
        if self.promocion_int_a_float and esperado == "float" and actual == "int":
            return True
        return False

    def _tipo_aritmetico_resultante(self, t_izq: str, t_der: str) -> Optional[str]:
        if t_izq == TIPO_ERROR or t_der == TIPO_ERROR:
            return TIPO_ERROR
        if t_izq not in TIPOS_NUMERICOS or t_der not in TIPOS_NUMERICOS:
            return None
        if t_izq == t_der:
            return t_izq
        if self.promocion_int_a_float:
            return "float"
        return None

    # ------------------------------------------------------------------
    # Punto de entrada
    # ------------------------------------------------------------------
    def analizar(self, programa: Programa) -> bool:
        # Paso 1: Registrar firmas de funciones globales (permite llamarlas sin prototipos)
        for defn in programa.definiciones:
            if isinstance(defn, DefFunc):
                self._registrar_firma_funcion(defn)

        # Paso 2: Analizar variables globales y cuerpos de funciones
        for defn in programa.definiciones:
            if isinstance(defn, DefVar):
                self._analizar_def_var(defn)
            elif isinstance(defn, DefFunc):
                self._analizar_def_func(defn)

        return len(self.errores) == 0

    # ------------------------------------------------------------------
    # Declaraciones
    # ------------------------------------------------------------------
    def _registrar_firma_funcion(self, nodo: DefFunc):
        tipos_params = []
        for param in nodo.parametros:
            if param.tipo == "void":
                self._error(
                    param.linea,
                    param.columna,
                    f"El parámetro '{param.nombre}' no puede ser de tipo 'void'.",
                )
            tipos_params.append(param.tipo)

        sim = Simbolo(
            nombre=nodo.nombre,
            tipo=nodo.tipo_retorno,
            categoria="funcion",
            ambito="global",
            linea=nodo.linea,
            columna=nodo.columna,
            parametros=tipos_params,
        )
        if not self.tabla.declarar(sim):
            previo = self.tabla.buscar_en_actual(nodo.nombre)
            self._error(
                nodo.linea,
                nodo.columna,
                f"La función '{nodo.nombre}' ya fue declarada en L{previo.linea}:C{previo.columna}.",
            )
        nodo.tipo_dato = nodo.tipo_retorno

    def _analizar_def_var(self, nodo: DefVar):
        if nodo.tipo == "void":
            self._error(
                nodo.linea,
                nodo.columna,
                "No se pueden declarar variables de tipo 'void'.",
            )
            nodo.tipo_dato = TIPO_ERROR
            return

        nodo.tipo_dato = nodo.tipo
        for tok in nodo.variables:
            nombre = tok.lexema
            linea = getattr(tok, "linea", nodo.linea)
            columna = getattr(tok, "columna", nodo.columna)

            sim = Simbolo(
                nombre=nombre,
                tipo=nodo.tipo,
                categoria="variable",
                ambito=self.tabla.ambito_actual,
                linea=linea,
                columna=columna,
            )
            if not self.tabla.declarar(sim):
                previo = self.tabla.buscar_en_actual(nombre)
                self._error(
                    linea,
                    columna,
                    f"Identificador '{nombre}' redeclarado en el ámbito '{self.tabla.ambito_actual}' "
                    f"(declaración previa en L{previo.linea}:C{previo.columna}).",
                )

    def _analizar_def_func(self, nodo: DefFunc):
        self.funcion_actual = nodo
        self.tiene_return = False
        self.tabla.entrar_ambito(nodo.nombre)

        for param in nodo.parametros:
            param.tipo_dato = param.tipo
            sim = Simbolo(
                nombre=param.nombre,
                tipo=param.tipo,
                categoria="parametro",
                ambito=nodo.nombre,
                linea=param.linea,
                columna=param.columna,
            )
            if not self.tabla.declarar(sim):
                previo = self.tabla.buscar_en_actual(param.nombre)
                self._error(
                    param.linea,
                    param.columna,
                    f"Parámetro '{param.nombre}' duplicado en función '{nodo.nombre}' "
                    f"(previo en L{previo.linea}:C{previo.columna}).",
                )

        for elemento in nodo.cuerpo:
            self._analizar_sentencia(elemento)

        if nodo.tipo_retorno != "void" and not self.tiene_return:
            self._error(
                nodo.linea,
                nodo.columna,
                f"La función '{nodo.nombre}' de tipo '{nodo.tipo_retorno}' no contiene ninguna sentencia 'return'.",
            )

        self.tabla.salir_ambito()
        self.funcion_actual = None

    # ------------------------------------------------------------------
    # Sentencias
    # ------------------------------------------------------------------
    def _analizar_sentencia(self, nodo: NodoAST):
        if nodo is None:
            return

        if isinstance(nodo, DefVar):
            self._analizar_def_var(nodo)

        elif isinstance(nodo, Bloque):
            for sent in nodo.sentencias:
                self._analizar_sentencia(sent)

        elif isinstance(nodo, Asignacion):
            sim = self.tabla.buscar(nodo.identificador)
            tipo_expr = self._analizar_expresion(nodo.expresion)

            if sim is None:
                self._error(
                    nodo.linea,
                    nodo.columna,
                    f"Variable '{nodo.identificador}' no declarada.",
                )
                nodo.tipo_dato = TIPO_ERROR
                return

            if sim.categoria == "funcion":
                self._error(
                    nodo.linea,
                    nodo.columna,
                    f"No se puede asignar un valor a la función '{nodo.identificador}'.",
                )
                nodo.tipo_dato = TIPO_ERROR
                return

            if not self._tipos_compatibles(sim.tipo, tipo_expr):
                self._error(
                    nodo.linea,
                    nodo.columna,
                    f"Incompatibilidad de tipos en asignación a '{nodo.identificador}': "
                    f"se esperaba '{sim.tipo}', se obtuvo '{tipo_expr}'.",
                )
                nodo.tipo_dato = TIPO_ERROR
            else:
                nodo.tipo_dato = sim.tipo

        elif isinstance(nodo, Si):
            tipo_cond = self._analizar_expresion(nodo.condicion)
            if tipo_cond not in (TIPO_ERROR, "int", "float", "char"):
                self._error(
                    nodo.condicion.linea,
                    nodo.condicion.columna,
                    f"La condición del 'if' no puede ser de tipo '{tipo_cond}'.",
                )
            self._analizar_sentencia(nodo.entonces)
            if nodo.sino is not None:
                self._analizar_sentencia(nodo.sino)

        elif isinstance(nodo, Mientras):
            tipo_cond = self._analizar_expresion(nodo.condicion)
            if tipo_cond not in (TIPO_ERROR, "int", "float", "char"):
                self._error(
                    nodo.condicion.linea,
                    nodo.condicion.columna,
                    f"La condición del 'while' no puede ser de tipo '{tipo_cond}'.",
                )
            self._analizar_sentencia(nodo.cuerpo)

        elif isinstance(nodo, Retorna):
            self.tiene_return = True
            tipo_esperado = self.funcion_actual.tipo_retorno if self.funcion_actual else "void"

            if nodo.expresion is None:
                if tipo_esperado != "void":
                    self._error(
                        nodo.linea,
                        nodo.columna,
                        f"La función '{self.funcion_actual.nombre}' debe retornar un valor de tipo '{tipo_esperado}'.",
                    )
                    nodo.tipo_dato = TIPO_ERROR
                else:
                    nodo.tipo_dato = "void"
            else:
                tipo_expr = self._analizar_expresion(nodo.expresion)
                if tipo_esperado == "void":
                    self._error(
                        nodo.linea,
                        nodo.columna,
                        f"La función 'void' '{self.funcion_actual.nombre}' no debe retornar un valor.",
                    )
                    nodo.tipo_dato = TIPO_ERROR
                elif not self._tipos_compatibles(tipo_esperado, tipo_expr):
                    self._error(
                        nodo.linea,
                        nodo.columna,
                        f"Tipo de retorno inválido en '{self.funcion_actual.nombre}': "
                        f"se esperaba '{tipo_esperado}', se obtuvo '{tipo_expr}'.",
                    )
                    nodo.tipo_dato = TIPO_ERROR
                else:
                    nodo.tipo_dato = tipo_esperado

        elif isinstance(nodo, SentenciaLlamada):
            nodo.tipo_dato = self._analizar_expresion(nodo.llamada)

    # ------------------------------------------------------------------
    # Expresiones (retornan su tipo resultante y anotan nodo.tipo_dato)
    # ------------------------------------------------------------------
    def _analizar_expresion(self, nodo: NodoAST) -> str:
        if isinstance(nodo, Literal):
            tipo = MAPA_LITERALES.get(nodo.tipo_literal, TIPO_ERROR)
            nodo.tipo_dato = tipo
            return tipo

        if isinstance(nodo, Identificador):
            sim = self.tabla.buscar(nodo.nombre)
            if sim is None:
                self._error(
                    nodo.linea,
                    nodo.columna,
                    f"Identificador '{nodo.nombre}' no declarado.",
                )
                nodo.tipo_dato = TIPO_ERROR
                return TIPO_ERROR
            if sim.categoria == "funcion":
                self._error(
                    nodo.linea,
                    nodo.columna,
                    f"'{nodo.nombre}' es una función y se está usando como variable.",
                )
                nodo.tipo_dato = TIPO_ERROR
                return TIPO_ERROR
            nodo.tipo_dato = sim.tipo
            return sim.tipo

        if isinstance(nodo, LlamadaFunc):
            sim = self.tabla.buscar(nodo.nombre)
            tipos_args = [self._analizar_expresion(arg) for arg in nodo.argumentos]

            if sim is None:
                self._error(
                    nodo.linea,
                    nodo.columna,
                    f"Función '{nodo.nombre}' no declarada.",
                )
                nodo.tipo_dato = TIPO_ERROR
                return TIPO_ERROR

            if sim.categoria != "funcion":
                self._error(
                    nodo.linea,
                    nodo.columna,
                    f"'{nodo.nombre}' es una {sim.categoria}, no una función.",
                )
                nodo.tipo_dato = TIPO_ERROR
                return TIPO_ERROR

            if len(tipos_args) != len(sim.parametros):
                self._error(
                    nodo.linea,
                    nodo.columna,
                    f"Llamada a '{nodo.nombre}' con {len(tipos_args)} argumento(s), "
                    f"pero se esperaban {len(sim.parametros)}.",
                )
                nodo.tipo_dato = TIPO_ERROR
                return TIPO_ERROR

            error_arg = False
            for idx, (t_esp, t_act) in enumerate(zip(sim.parametros, tipos_args), start=1):
                if not self._tipos_compatibles(t_esp, t_act):
                    arg_nodo = nodo.argumentos[idx - 1]
                    self._error(
                        arg_nodo.linea,
                        arg_nodo.columna,
                        f"Argumento {idx} en llamada a '{nodo.nombre}': "
                        f"se esperaba '{t_esp}', se obtuvo '{t_act}'.",
                    )
                    error_arg = True

            nodo.tipo_dato = TIPO_ERROR if error_arg else sim.tipo
            return nodo.tipo_dato

        if isinstance(nodo, OpUnaria):
            t_op = self._analizar_expresion(nodo.operando)
            if t_op == TIPO_ERROR:
                nodo.tipo_dato = TIPO_ERROR
                return TIPO_ERROR

            if nodo.operador in ("+", "-"):
                if t_op not in TIPOS_NUMERICOS:
                    self._error(
                        nodo.linea,
                        nodo.columna,
                        f"El operador unario '{nodo.operador}' requiere un operando numérico, no '{t_op}'.",
                    )
                    nodo.tipo_dato = TIPO_ERROR
                    return TIPO_ERROR
                nodo.tipo_dato = t_op
                return t_op

            if nodo.operador == "!":
                if t_op not in ("int", "float", "char"):
                    self._error(
                        nodo.linea,
                        nodo.columna,
                        f"El operador lógico '!' no aplica sobre tipo '{t_op}'.",
                    )
                    nodo.tipo_dato = TIPO_ERROR
                    return TIPO_ERROR
                nodo.tipo_dato = "int"
                return "int"

            nodo.tipo_dato = t_op
            return t_op

        if isinstance(nodo, OpBinaria):
            t_izq = self._analizar_expresion(nodo.izquierda)
            t_der = self._analizar_expresion(nodo.derecha)
            op = nodo.operador

            if t_izq == TIPO_ERROR or t_der == TIPO_ERROR:
                nodo.tipo_dato = TIPO_ERROR
                return TIPO_ERROR

            # Aritméticos
            if op in ("+", "-", "*", "/"):
                res = self._tipo_aritmetico_resultante(t_izq, t_der)
                if res is None:
                    self._error(
                        nodo.linea,
                        nodo.columna,
                        f"Operación '{op}' inválida entre tipos '{t_izq}' y '{t_der}'.",
                    )
                    nodo.tipo_dato = TIPO_ERROR
                    return TIPO_ERROR
                nodo.tipo_dato = res
                return res

            # Relacionales
            if op in ("<", "<=", ">", ">="):
                ambos_char = t_izq == "char" and t_der == "char"
                res_num = self._tipo_aritmetico_resultante(t_izq, t_der)
                if not ambos_char and res_num is None:
                    self._error(
                        nodo.linea,
                        nodo.columna,
                        f"Comparación '{op}' inválida entre tipos '{t_izq}' y '{t_der}'.",
                    )
                    nodo.tipo_dato = TIPO_ERROR
                    return TIPO_ERROR
                nodo.tipo_dato = "int"
                return "int"

            # Igualdad
            if op in ("==", "!="):
                if t_izq == "void" or t_der == "void" or not (
                    self._tipos_compatibles(t_izq, t_der)
                    or self._tipos_compatibles(t_der, t_izq)
                ):
                    self._error(
                        nodo.linea,
                        nodo.columna,
                        f"Operador '{op}' inválido entre tipos '{t_izq}' y '{t_der}'.",
                    )
                    nodo.tipo_dato = TIPO_ERROR
                    return TIPO_ERROR
                nodo.tipo_dato = "int"
                return "int"

            # Lógicos
            if op in ("&&", "||"):
                if t_izq not in ("int", "float", "char") or t_der not in ("int", "float", "char"):
                    self._error(
                        nodo.linea,
                        nodo.columna,
                        f"Operador lógico '{op}' inválido entre tipos '{t_izq}' y '{t_der}'.",
                    )
                    nodo.tipo_dato = TIPO_ERROR
                    return TIPO_ERROR
                nodo.tipo_dato = "int"
                return "int"

        return TIPO_ERROR