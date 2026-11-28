#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Etapa 1: Analizador Léxico.
Reconoce los 24 símbolos terminales (0-23) definidos para la tabla LR(1)
en compilador.lr / compilador.inf, incluyendo los tipos int, float, char y void.
"""

TIPOS_TOKEN = {
    "identificador": 0,
    "entero": 1,
    "real": 2,
    "cadena": 3,
    "tipo": 4,
    "opSuma": 5,
    "opMul": 6,
    "opRelac": 7,
    "opOr": 8,
    "opAnd": 9,
    "opNot": 10,
    "opIgualdad": 11,
    ";": 12,
    ",": 13,
    "(": 14,
    ")": 15,
    "{": 16,
    "}": 17,
    "=": 18,
    "if": 19,
    "while": 20,
    "return": 21,
    "else": 22,
    "$": 23,
}

PALABRAS_RESERVADAS = {
    "if": ("if", TIPOS_TOKEN["if"]),
    "while": ("while", TIPOS_TOKEN["while"]),
    "return": ("return", TIPOS_TOKEN["return"]),
    "else": ("else", TIPOS_TOKEN["else"]),
}

TIPOS_DATOS = {"int", "float", "char", "void"}

OPERADORES_DOS = {
    "||": ("opOr", TIPOS_TOKEN["opOr"]),
    "&&": ("opAnd", TIPOS_TOKEN["opAnd"]),
    "==": ("opIgualdad", TIPOS_TOKEN["opIgualdad"]),
    "!=": ("opIgualdad", TIPOS_TOKEN["opIgualdad"]),
    "<=": ("opRelac", TIPOS_TOKEN["opRelac"]),
    ">=": ("opRelac", TIPOS_TOKEN["opRelac"]),
}

OPERADORES_UNO = {
    "+": ("opSuma", TIPOS_TOKEN["opSuma"]),
    "-": ("opSuma", TIPOS_TOKEN["opSuma"]),
    "*": ("opMul", TIPOS_TOKEN["opMul"]),
    "/": ("opMul", TIPOS_TOKEN["opMul"]),
    "<": ("opRelac", TIPOS_TOKEN["opRelac"]),
    ">": ("opRelac", TIPOS_TOKEN["opRelac"]),
    "!": ("opNot", TIPOS_TOKEN["opNot"]),
    "=": ("=", TIPOS_TOKEN["="]),
}

DELIMITADORES = {
    ";": (";", TIPOS_TOKEN[";"]),
    ",": (",", TIPOS_TOKEN[","]),
    "(": ("(", TIPOS_TOKEN["("]),
    ")": (")", TIPOS_TOKEN[")"]),
    "{": ("{", TIPOS_TOKEN["{"]),
    "}": ("}", TIPOS_TOKEN["}"]),
}


class Token:
    """Representa un token producido por el analizador léxico."""

    def __init__(self, tipo: int, lexema: str, linea: int, columna: int, nombre: str):
        self.tipo = tipo
        self.lexema = lexema
        self.linea = linea
        self.columna = columna
        self.nombre = nombre

    def __str__(self):
        return (
            f"{self.nombre:<15} | "
            f"{self.lexema!r:<18} | "
            f"tipo={self.tipo:<2} | "
            f"L{self.linea}:C{self.columna}"
        )


class ErrorLexico(Exception):
    """Error detectado durante el análisis léxico."""

    def __init__(self, mensaje: str, linea: int, columna: int):
        self.mensaje = mensaje
        self.linea = linea
        self.columna = columna
        super().__init__(mensaje)

    def __str__(self):
        return f"Error léxico [L{self.linea}:C{self.columna}]: {self.mensaje}"


class Lexico:
    """Analizador léxico basado en lectura carácter por carácter."""

    def __init__(self, cadena: str = ""):
        self.cadena = cadena
        self.pos = 0
        self.linea = 1
        self.columna = 1
        self.errores = []

    @classmethod
    def desde_archivo(cls, nombre_archivo: str):
        with open(nombre_archivo, "r", encoding="utf-8") as archivo:
            return cls(archivo.read())

    def _actual(self):
        if self.pos >= len(self.cadena):
            return None
        return self.cadena[self.pos]

    def _mirar(self, n: int = 1) -> str:
        return self.cadena[self.pos:self.pos + n]

    def _avanzar(self):
        if self.pos >= len(self.cadena):
            return
        c = self.cadena[self.pos]
        self.pos += 1
        if c == "\n":
            self.linea += 1
            self.columna = 1
        else:
            self.columna += 1

    def _error(self, mensaje: str, linea=None, columna=None):
        self.errores.append(
            ErrorLexico(
                mensaje,
                self.linea if linea is None else linea,
                self.columna if columna is None else columna,
            )
        )

    def _omitir_comentario_linea(self):
        while self._actual() is not None and self._actual() != "\n":
            self._avanzar()

    def _omitir_comentario_bloque(self):
        linea, columna = self.linea, self.columna
        self._avanzar()  # /
        self._avanzar()  # *
        while self._actual() is not None:
            if self._mirar(2) == "*/":
                self._avanzar()
                self._avanzar()
                return
            self._avanzar()
        self._error("Comentario de bloque sin cerrar.", linea, columna)

    def _identificador(self):
        linea, columna, inicio = self.linea, self.columna, self.pos
        while True:
            c = self._actual()
            if c is not None and (c.isalnum() or c == "_"):
                self._avanzar()
            else:
                break

        lexema = self.cadena[inicio:self.pos]
        if lexema in PALABRAS_RESERVADAS:
            nombre, tipo = PALABRAS_RESERVADAS[lexema]
        elif lexema in TIPOS_DATOS:
            nombre, tipo = "tipo", TIPOS_TOKEN["tipo"]
        else:
            nombre, tipo = "identificador", TIPOS_TOKEN["identificador"]
        return Token(tipo, lexema, linea, columna, nombre)

    def _numero(self):
        linea, columna, inicio = self.linea, self.columna, self.pos
        while self._actual() is not None and self._actual().isdigit():
            self._avanzar()

        es_real = False
        if self._actual() == ".":
            if len(self._mirar(2)) == 2 and self._mirar(2)[1].isdigit():
                es_real = True
                self._avanzar()
                while self._actual() is not None and self._actual().isdigit():
                    self._avanzar()
            else:
                self._error(
                    "Número mal formado: se esperaba un dígito después del punto.",
                    linea,
                    columna,
                )
                self._avanzar()
                return None

        c = self._actual()
        if c is not None and (c.isalpha() or c == "_"):
            while self._actual() is not None and (self._actual().isalnum() or self._actual() == "_"):
                self._avanzar()
            lexema = self.cadena[inicio:self.pos]
            self._error(f"Token numérico mal formado: {lexema!r}", linea, columna)
            return None

        lexema = self.cadena[inicio:self.pos]
        if es_real:
            return Token(TIPOS_TOKEN["real"], lexema, linea, columna, "real")
        return Token(TIPOS_TOKEN["entero"], lexema, linea, columna, "entero")

    def _cadena(self):
        linea, columna = self.linea, self.columna
        self._avanzar()  # comilla inicial
        caracteres = []
        while True:
            c = self._actual()
            if c is None:
                self._error("Cadena sin cerrar.", linea, columna)
                return None
            if c == '"':
                self._avanzar()
                return Token(TIPOS_TOKEN["cadena"], "".join(caracteres), linea, columna, "cadena")
            if c == "\n":
                self._error("Cadena sin cerrar antes del final de línea.", linea, columna)
                return None
            if c == "\\" and len(self._mirar(2)) == 2:
                self._avanzar()
                siguiente = self._actual()
                escapes = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}
                caracteres.append(escapes.get(siguiente, siguiente))
                self._avanzar()
                continue
            caracteres.append(c)
            self._avanzar()

    def _operador(self):
        linea, columna = self.linea, self.columna
        dos = self._mirar(2)
        if dos in OPERADORES_DOS:
            nombre, tipo = OPERADORES_DOS[dos]
            self._avanzar()
            self._avanzar()
            return Token(tipo, dos, linea, columna, nombre)

        uno = self._actual()
        if uno in OPERADORES_UNO:
            nombre, tipo = OPERADORES_UNO[uno]
            self._avanzar()
            return Token(tipo, uno, linea, columna, nombre)
        return None

    def _delimitador(self):
        linea, columna = self.linea, self.columna
        c = self._actual()
        if c not in DELIMITADORES:
            return None
        nombre, tipo = DELIMITADORES[c]
        self._avanzar()
        return Token(tipo, c, linea, columna, nombre)

    def tokenizar(self):
        tokens = []
        while self.pos < len(self.cadena):
            c = self._actual()
            if c.isspace():
                self._avanzar()
                continue

            if self._mirar(2) == "//":
                self._omitir_comentario_linea()
                continue
            if self._mirar(2) == "/*":
                self._omitir_comentario_bloque()
                continue

            token = None
            if c.isalpha() or c == "_":
                token = self._identificador()
            elif c.isdigit():
                token = self._numero()
            elif c == '"':
                token = self._cadena()
            elif c in "+-*/<>=!&|":
                token = self._operador()
                if token is None:
                    self._error(f"Operador no reconocido: {c!r}")
                    self._avanzar()
            elif c in DELIMITADORES:
                token = self._delimitador()
            elif c == "$":
                linea, columna = self.linea, self.columna
                self._avanzar()
                token = Token(TIPOS_TOKEN["$"], "$", linea, columna, "$")
            else:
                self._error(f"Carácter no reconocido: {c!r}")
                self._avanzar()

            if token is not None:
                tokens.append(token)

        if not tokens or tokens[-1].tipo != TIPOS_TOKEN["$"]:
            tokens.append(Token(TIPOS_TOKEN["$"], "$", self.linea, self.columna, "$"))
        return tokens


def formatear_tabla_tokens(tokens) -> str:
    """Devuelve una tabla legible con todos los tokens reconocidos."""
    encabezado = f"{'#':<4} | {'Token':<15} | {'Lexema':<18} | {'Tipo':<4} | {'Posición'}"
    separador = "-" * len(encabezado)
    filas = [encabezado, separador]
    for i, t in enumerate(tokens, start=1):
        filas.append(
            f"{i:<4} | {t.nombre:<15} | {t.lexema!r:<18} | {t.tipo:<4} | L{t.linea}:C{t.columna}"
        )
    return "\n".join(filas)