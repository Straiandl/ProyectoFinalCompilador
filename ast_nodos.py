#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Nodos del Árbol Sintáctico Abstracto (AST).
Sirven como estructura intermedia entre el Parser LR(1) y las etapas
semántica, de código intermedio, optimización y generación de código objetivo.
"""


class NodoAST:
    """Clase base para todos los nodos del AST."""

    def __init__(self, linea: int = 0, columna: int = 0):
        self.linea = linea
        self.columna = columna
        self.tipo_dato = None  # Anotado durante la Etapa 3 (Análisis Semántico)

    def etiqueta(self) -> str:
        return self.__class__.__name__

    def hijos(self):
        return []

    def formatear(self, prefijo: str = "", es_ultimo: bool = True, es_raiz: bool = True) -> str:
        conector = "" if es_raiz else ("└── " if es_ultimo else "├── ")
        sufijo_tipo = f"  [tipo: {self.tipo_dato}]" if self.tipo_dato else ""
        lineas = [f"{prefijo}{conector}{self.etiqueta()}{sufijo_tipo}"]

        nuevo_prefijo = prefijo if es_raiz else prefijo + ("    " if es_ultimo else "│   ")
        lista_hijos = self.hijos()
        for i, hijo in enumerate(lista_hijos):
            ultimo = i == len(lista_hijos) - 1
            if isinstance(hijo, tuple):
                nombre_rama, valor = hijo
                if isinstance(valor, NodoAST):
                    sub_conector = "└── " if ultimo else "├── "
                    lineas.append(f"{nuevo_prefijo}{sub_conector}{nombre_rama}:")
                    rama_pref = nuevo_prefijo + ("    " if ultimo else "│   ")
                    lineas.append(valor.formatear(rama_pref, es_ultimo=True, es_raiz=False))
                elif isinstance(valor, list):
                    sub_conector = "└── " if ultimo else "├── "
                    lineas.append(f"{nuevo_prefijo}{sub_conector}{nombre_rama}:")
                    rama_pref = nuevo_prefijo + ("    " if ultimo else "│   ")
                    if not valor:
                        lineas.append(f"{rama_pref}└── (vacío)")
                    else:
                        for j, elem in enumerate(valor):
                            es_ult_elem = j == len(valor) - 1
                            if isinstance(elem, NodoAST):
                                lineas.append(elem.formatear(rama_pref, es_ultimo=es_ult_elem, es_raiz=False))
                            else:
                                c_elem = "└── " if es_ult_elem else "├── "
                                lineas.append(f"{rama_pref}{c_elem}{elem}")
                else:
                    sub_conector = "└── " if ultimo else "├── "
                    lineas.append(f"{nuevo_prefijo}{sub_conector}{nombre_rama}: {valor}")
            elif isinstance(hijo, NodoAST):
                lineas.append(hijo.formatear(nuevo_prefijo, es_ultimo=ultimo, es_raiz=False))
            else:
                sub_conector = "└── " if ultimo else "├── "
                lineas.append(f"{nuevo_prefijo}{sub_conector}{hijo}")
        return "\n".join(lineas)


class Programa(NodoAST):
    def __init__(self, definiciones):
        linea = definiciones[0].linea if definiciones else 1
        columna = definiciones[0].columna if definiciones else 1
        super().__init__(linea, columna)
        self.definiciones = definiciones

    def etiqueta(self):
        return f"Programa ({len(self.definiciones)} definiciones)"

    def hijos(self):
        return self.definiciones


class DefVar(NodoAST):
    def __init__(self, tipo: str, variables, linea: int, columna: int):
        super().__init__(linea, columna)
        self.tipo = tipo
        self.variables = variables  # Lista de Token (identificadores)

    @property
    def nombres(self):
        return [tok.lexema for tok in self.variables]

    def etiqueta(self):
        return f"DefVar (tipo={self.tipo}, vars={', '.join(self.nombres)})"


class Parametro(NodoAST):
    def __init__(self, tipo: str, nombre: str, linea: int, columna: int):
        super().__init__(linea, columna)
        self.tipo = tipo
        self.nombre = nombre

    def etiqueta(self):
        return f"Parametro ({self.tipo} {self.nombre})"


class DefFunc(NodoAST):
    def __init__(self, tipo_retorno: str, nombre: str, parametros, cuerpo, linea: int, columna: int):
        super().__init__(linea, columna)
        self.tipo_retorno = tipo_retorno
        self.nombre = nombre
        self.parametros = parametros  # Lista de Parametro
        self.cuerpo = cuerpo          # Lista de DefVar / Sentencia

    def etiqueta(self):
        return f"DefFunc ({self.tipo_retorno} {self.nombre})"

    def hijos(self):
        return [
            ("Parametros", self.parametros),
            ("Cuerpo", self.cuerpo),
        ]


class Bloque(NodoAST):
    def __init__(self, sentencias, linea: int, columna: int):
        super().__init__(linea, columna)
        self.sentencias = sentencias

    def etiqueta(self):
        return f"Bloque ({len(self.sentencias)} sentencias)"

    def hijos(self):
        return self.sentencias


class Asignacion(NodoAST):
    def __init__(self, identificador: str, expresion: NodoAST, linea: int, columna: int):
        super().__init__(linea, columna)
        self.identificador = identificador
        self.expresion = expresion

    def etiqueta(self):
        return f"Asignacion ({self.identificador} = ...)"

    def hijos(self):
        return [("Valor", self.expresion)]


class Si(NodoAST):
    def __init__(self, condicion: NodoAST, entonces: NodoAST, sino, linea: int, columna: int):
        super().__init__(linea, columna)
        self.condicion = condicion
        self.entonces = entonces
        self.sino = sino  # NodoAST o None

    def etiqueta(self):
        return "If"

    def hijos(self):
        ramas = [
            ("Condicion", self.condicion),
            ("Entonces", self.entonces),
        ]
        if self.sino is not None:
            ramas.append(("Sino", self.sino))
        return ramas


class Mientras(NodoAST):
    def __init__(self, condicion: NodoAST, cuerpo: Bloque, linea: int, columna: int):
        super().__init__(linea, columna)
        self.condicion = condicion
        self.cuerpo = cuerpo

    def etiqueta(self):
        return "While"

    def hijos(self):
        return [
            ("Condicion", self.condicion),
            ("Cuerpo", self.cuerpo),
        ]


class Retorna(NodoAST):
    def __init__(self, expresion, linea: int, columna: int):
        super().__init__(linea, columna)
        self.expresion = expresion  # NodoAST o None

    def etiqueta(self):
        return "Return" if self.expresion is not None else "Return (vacío)"

    def hijos(self):
        return [("Expresion", self.expresion)] if self.expresion is not None else []


class LlamadaFunc(NodoAST):
    def __init__(self, nombre: str, argumentos, linea: int, columna: int):
        super().__init__(linea, columna)
        self.nombre = nombre
        self.argumentos = argumentos  # Lista de NodoAST

    def etiqueta(self):
        return f"LlamadaFunc ({self.nombre})"

    def hijos(self):
        return [("Argumentos", self.argumentos)] if self.argumentos else []


class SentenciaLlamada(NodoAST):
    def __init__(self, llamada: LlamadaFunc, linea: int, columna: int):
        super().__init__(linea, columna)
        self.llamada = llamada

    def etiqueta(self):
        return "SentenciaLlamada"

    def hijos(self):
        return [self.llamada]


class OpUnaria(NodoAST):
    def __init__(self, operador: str, operando: NodoAST, linea: int, columna: int):
        super().__init__(linea, columna)
        self.operador = operador
        self.operando = operando

    def etiqueta(self):
        return f"OpUnaria ({self.operador!r})"

    def hijos(self):
        return [self.operando]


class OpBinaria(NodoAST):
    def __init__(self, operador: str, izquierda: NodoAST, derecha: NodoAST, linea: int, columna: int):
        super().__init__(linea, columna)
        self.operador = operador
        self.izquierda = izquierda
        self.derecha = derecha

    def etiqueta(self):
        return f"OpBinaria ({self.operador!r})"

    def hijos(self):
        return [self.izquierda, self.derecha]


class Identificador(NodoAST):
    def __init__(self, nombre: str, linea: int, columna: int):
        super().__init__(linea, columna)
        self.nombre = nombre

    def etiqueta(self):
        return f"Identificador ({self.nombre})"


class Literal(NodoAST):
    def __init__(self, tipo_literal: str, valor: str, linea: int, columna: int):
        super().__init__(linea, columna)
        self.tipo_literal = tipo_literal  # "entero", "real", "cadena"
        self.valor = valor

    def etiqueta(self):
        return f"Literal ({self.tipo_literal}: {self.valor!r})"