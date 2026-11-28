#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Etapa 2: Analizador Sintáctico LR(1) con construcción de AST.
Carga las 52 reglas y la tabla LR(1) desde compilador.lr y construye
el Árbol Sintáctico Abstracto en cada reducción.
"""

from ast_nodos import (
    Asignacion,
    Bloque,
    DefFunc,
    DefVar,
    Identificador,
    Literal,
    LlamadaFunc,
    Mientras,
    OpBinaria,
    OpUnaria,
    Parametro,
    Programa,
    Retorna,
    SentenciaLlamada,
    Si,
)
from lexico import TIPOS_TOKEN, Token


class ElementoPila:
    def __str__(self):
        return ""


class Terminal(ElementoPila):
    def __init__(self, token: Token):
        self.token = token
        self.tipo = token.tipo
        self.simbolo = token.lexema

    def __str__(self):
        return self.simbolo


class NoTerminal(ElementoPila):
    def __init__(self, tipo: int, simbolo: str, nodo=None):
        self.tipo = tipo
        self.simbolo = simbolo
        self.nodo = nodo

    def __str__(self):
        return self.simbolo


class Estado(ElementoPila):
    def __init__(self, estado: int):
        self.estado = estado

    def __str__(self):
        return str(self.estado)


class Pila:
    def __init__(self):
        self.items = []

    def push(self, elem: ElementoPila):
        self.items.append(elem)

    def pop(self) -> ElementoPila:
        if not self.is_empty():
            return self.items.pop()
        raise IndexError("Intento de pop en una pila vacía.")

    def top(self) -> ElementoPila:
        if not self.is_empty():
            return self.items[-1]
        raise IndexError("Intento de top en una pila vacía.")

    def is_empty(self) -> bool:
        return len(self.items) == 0

    def texto(self) -> str:
        return "[ " + " ".join(str(x) for x in self.items) + " ]"


class ErrorSintactico(Exception):
    """Error detectado durante el análisis sintáctico LR(1)."""

    def __init__(self, mensaje: str, linea: int = 0, columna: int = 0):
        self.mensaje = mensaje
        self.linea = linea
        self.columna = columna
        super().__init__(mensaje)

    def __str__(self):
        if self.linea:
            return f"Error sintáctico [L{self.linea}:C{self.columna}]: {self.mensaje}"
        return f"Error sintáctico: {self.mensaje}"


class ParserLR:
    """Parser LR(1) dirigido por tabla que construye el AST."""

    def __init__(self, archivo_lr: str = "compilador.lr", mostrar_pasos: bool = False):
        self.archivo_lr = archivo_lr
        self.mostrar_pasos = mostrar_pasos
        self.id_reglas = []
        self.longitudes_reglas = []
        self.nombres_reglas = []
        self.tabla = []
        self.columnas = 0
        self.errores = []
        self.traza = []
        self._cargar_tabla()

    def _cargar_tabla(self):
        with open(self.archivo_lr, "r", encoding="utf-8-sig") as archivo:
            lineas = [linea.strip() for linea in archivo if linea.strip()]

        indice = 0
        cantidad_reglas = int(lineas[indice].split()[0])
        indice += 1

        for _ in range(cantidad_reglas):
            partes = lineas[indice].split()
            indice += 1
            self.id_reglas.append(int(partes[0]))
            self.longitudes_reglas.append(int(partes[1]))
            self.nombres_reglas.append(partes[2])

        dimensiones = lineas[indice].split()
        indice += 1
        filas = int(dimensiones[0])
        self.columnas = int(dimensiones[1])

        for _ in range(filas):
            fila = [int(valor) for valor in lineas[indice].split()]
            indice += 1
            self.tabla.append(fila)

    def _construir_nodo(self, num_regla: int, s):
        """Acciones semánticas de construcción de AST para las reglas R1..R52."""
        # R1 <programa> ::= <Definiciones>
        if num_regla == 1:
            return Programa(s[0].nodo)

        # R2 <Definiciones> ::= \e
        if num_regla == 2:
            return []

        # R3 <Definiciones> ::= <Definicion> <Definiciones>
        if num_regla == 3:
            return [s[0].nodo] + s[1].nodo

        # R4 <Definicion> ::= <DefVar> | R5 <Definicion> ::= <DefFunc>
        if num_regla in (4, 5):
            return s[0].nodo

        # R6 <DefVar> ::= tipo identificador <ListaVar> ;
        if num_regla == 6:
            tipo_tok = s[0].token
            id_tok = s[1].token
            variables = [id_tok] + s[2].nodo
            return DefVar(tipo_tok.lexema, variables, tipo_tok.linea, tipo_tok.columna)

        # R7 <ListaVar> ::= \e
        if num_regla == 7:
            return []

        # R8 <ListaVar> ::= , identificador <ListaVar>
        if num_regla == 8:
            return [s[1].token] + s[2].nodo

        # R9 <DefFunc> ::= tipo identificador ( <Parametros> ) <BloqFunc>
        if num_regla == 9:
            tipo_tok = s[0].token
            id_tok = s[1].token
            return DefFunc(
                tipo_tok.lexema,
                id_tok.lexema,
                s[3].nodo,
                s[5].nodo,
                tipo_tok.linea,
                tipo_tok.columna,
            )

        # R10 <Parametros> ::= \e
        if num_regla == 10:
            return []

        # R11 <Parametros> ::= tipo identificador <ListaParam>
        if num_regla == 11:
            t_tok, id_tok = s[0].token, s[1].token
            return [Parametro(t_tok.lexema, id_tok.lexema, t_tok.linea, t_tok.columna)] + s[2].nodo

        # R12 <ListaParam> ::= \e
        if num_regla == 12:
            return []

        # R13 <ListaParam> ::= , tipo identificador <ListaParam>
        if num_regla == 13:
            t_tok, id_tok = s[1].token, s[2].token
            return [Parametro(t_tok.lexema, id_tok.lexema, t_tok.linea, t_tok.columna)] + s[3].nodo

        # R14 <BloqFunc> ::= { <DefLocales> }
        if num_regla == 14:
            return s[1].nodo

        # R15 <DefLocales> ::= \e
        if num_regla == 15:
            return []

        # R16 <DefLocales> ::= <DefLocal> <DefLocales>
        if num_regla == 16:
            return [s[0].nodo] + s[1].nodo

        # R17 <DefLocal> ::= <DefVar> | R18 <DefLocal> ::= <Sentencia>
        if num_regla in (17, 18):
            return s[0].nodo

        # R19 <Sentencias> ::= \e
        if num_regla == 19:
            return []

        # R20 <Sentencias> ::= <Sentencia> <Sentencias>
        if num_regla == 20:
            return [s[0].nodo] + s[1].nodo

        # R21 <Sentencia> ::= identificador = <Expresion> ;
        if num_regla == 21:
            id_tok = s[0].token
            return Asignacion(id_tok.lexema, s[2].nodo, id_tok.linea, id_tok.columna)

        # R22 <Sentencia> ::= if ( <Expresion> ) <SentenciaBloque> <Otro>
        if num_regla == 22:
            if_tok = s[0].token
            return Si(s[2].nodo, s[4].nodo, s[5].nodo, if_tok.linea, if_tok.columna)

        # R23 <Sentencia> ::= while ( <Expresion> ) <Bloque>
        if num_regla == 23:
            w_tok = s[0].token
            return Mientras(s[2].nodo, s[4].nodo, w_tok.linea, w_tok.columna)

        # R24 <Sentencia> ::= return <ValorRegresa> ;
        if num_regla == 24:
            r_tok = s[0].token
            return Retorna(s[1].nodo, r_tok.linea, r_tok.columna)

        # R25 <Sentencia> ::= <LlamadaFunc> ;
        if num_regla == 25:
            llamada = s[0].nodo
            return SentenciaLlamada(llamada, llamada.linea, llamada.columna)

        # R26 <Otro> ::= \e
        if num_regla == 26:
            return None

        # R27 <Otro> ::= else <SentenciaBloque>
        if num_regla == 27:
            return s[1].nodo

        # R28 <Bloque> ::= { <Sentencias> }
        if num_regla == 28:
            llave_tok = s[0].token
            return Bloque(s[1].nodo, llave_tok.linea, llave_tok.columna)

        # R29 <ValorRegresa> ::= \e
        if num_regla == 29:
            return None

        # R30 <ValorRegresa> ::= <Expresion>
        if num_regla == 30:
            return s[0].nodo

        # R31 <Argumentos> ::= \e
        if num_regla == 31:
            return []

        # R32 <Argumentos> ::= <Expresion> <ListaArgumentos>
        if num_regla == 32:
            return [s[0].nodo] + s[1].nodo

        # R33 <ListaArgumentos> ::= \e
        if num_regla == 33:
            return []

        # R34 <ListaArgumentos> ::= , <Expresion> <ListaArgumentos>
        if num_regla == 34:
            return [s[1].token if False else s[1].nodo] + s[2].nodo

        # R35 <Termino> ::= <LlamadaFunc>
        if num_regla == 35:
            return s[0].nodo

        # R36 <Termino> ::= identificador
        if num_regla == 36:
            tok = s[0].token
            return Identificador(tok.lexema, tok.linea, tok.columna)

        # R37..R39 <Termino> ::= entero | real | cadena
        if num_regla == 37:
            tok = s[0].token
            return Literal("entero", tok.lexema, tok.linea, tok.columna)
        if num_regla == 38:
            tok = s[0].token
            return Literal("real", tok.lexema, tok.linea, tok.columna)
        if num_regla == 39:
            tok = s[0].token
            return Literal("cadena", tok.lexema, tok.linea, tok.columna)

        # R40 <LlamadaFunc> ::= identificador ( <Argumentos> )
        if num_regla == 40:
            tok = s[0].token
            return LlamadaFunc(tok.lexema, s[2].nodo, tok.linea, tok.columna)

        # R41 <SentenciaBloque> ::= <Sentencia> | R42 <SentenciaBloque> ::= <Bloque>
        if num_regla in (41, 42):
            return s[0].nodo

        # R43 <Expresion> ::= ( <Expresion> )
        if num_regla == 43:
            return s[1].nodo

        # R44 <Expresion> ::= opSuma <Expresion> | R45 <Expresion> ::= opNot <Expresion>
        if num_regla in (44, 45):
            op_tok = s[0].token
            return OpUnaria(op_tok.lexema, s[1].nodo, op_tok.linea, op_tok.columna)

        # R46..R51 <Expresion> ::= <Expresion> op <Expresion>
        if num_regla in (46, 47, 48, 49, 50, 51):
            op_tok = s[1].token
            return OpBinaria(op_tok.lexema, s[0].nodo, s[2].nodo, op_tok.linea, op_tok.columna)

        # R52 <Expresion> ::= <Termino>
        if num_regla == 52:
            return s[0].nodo

        raise ValueError(f"Regla no soportada: R{num_regla}")

    def analizar(self, tokens):
        """Ejecuta el análisis LR(1) y devuelve el nodo raíz Programa (o None si hay error)."""
        self.errores = []
        self.traza = []

        if not tokens:
            self.errores.append(ErrorSintactico("La lista de tokens está vacía."))
            return None

        pila = Pila()
        pila.push(Terminal(Token(TIPOS_TOKEN["$"], "$", 0, 0, "$")))
        pila.push(Estado(0))

        posicion = 0
        paso = 1
        max_pasos = 100000

        while paso <= max_pasos:
            token = tokens[posicion]
            estado = pila.top().estado
            accion = self.tabla[estado][token.tipo]

            if self.mostrar_pasos:
                self.traza.append(
                    f"Paso {paso:>3} | Pila: {pila.texto()} | Entrada: {token.lexema!r} ({token.nombre}) | Acción: {accion}"
                )

            if accion == -1:
                # La pila termina como [ $, Estado(0), NoTerminal(programa), Estado(1) ]
                return pila.items[-2].nodo

            if accion > 0:
                pila.push(Terminal(token))
                pila.push(Estado(accion))
                posicion += 1

            elif accion <= -2:
                indice_regla = abs(accion) - 2
                num_regla = indice_regla + 1
                longitud = self.longitudes_reglas[indice_regla]
                id_no_terminal = self.id_reglas[indice_regla]
                nombre_no_terminal = self.nombres_reglas[indice_regla]

                simbolos = []
                for _ in range(longitud):
                    pila.pop()  # Estado
                    simbolos.append(pila.pop())  # Terminal o NoTerminal
                simbolos.reverse()

                nodo = self._construir_nodo(num_regla, simbolos)

                estado_anterior = pila.top().estado
                nuevo_estado = self.tabla[estado_anterior][id_no_terminal]
                if nuevo_estado <= 0:
                    self.errores.append(
                        ErrorSintactico(
                            f"Transición GOTO inválida para <{nombre_no_terminal}> desde estado {estado_anterior}.",
                            token.linea,
                            token.columna,
                        )
                    )
                    return None

                pila.push(NoTerminal(id_no_terminal, nombre_no_terminal, nodo=nodo))
                pila.push(Estado(nuevo_estado))

            else:
                self.errores.append(
                    ErrorSintactico(
                        f"Token inesperado {token.lexema!r} ({token.nombre}).",
                        token.linea,
                        token.columna,
                    )
                )
                return None

            paso += 1

        self.errores.append(ErrorSintactico("Se excedió el límite de pasos del parser."))
        return None