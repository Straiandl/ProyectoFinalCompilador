"""
Etapa 4: Generación de Código Intermedio (Código de Tres Direcciones / Cuádruplos).
Recorre el AST validado y anotado para producir una lista lineal de instrucciones TAC.
"""

from dataclasses import dataclass
from typing import List, Optional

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
    Programa,
    Retorna,
    SentenciaLlamada,
    Si,
)


@dataclass
class InstruccionTAC:
    op: str
    arg1: Optional[str] = None
    arg2: Optional[str] = None
    resultado: Optional[str] = None

    def a_texto(self) -> str:
        if self.op == "global":
            return f"global {self.resultado} ({self.arg1})"
        if self.op == "local":
            return f"    local {self.resultado} ({self.arg1})"
        if self.op == "formal":
            return f"    formal {self.resultado} ({self.arg1})"
        if self.op == "func_begin":
            return f"\nfunc_begin {self.resultado}:"
        if self.op == "func_end":
            return f"func_end {self.resultado}"
        if self.op == "label":
            return f"{self.resultado}:"
        if self.op == "goto":
            return f"    goto {self.resultado}"
        if self.op == "if_false":
            return f"    ifFalse {self.arg1} goto {self.resultado}"
        if self.op == "param":
            return f"    param {self.arg1}"
        if self.op == "call":
            if self.resultado:
                return f"    {self.resultado} = call {self.arg1}, {self.arg2}"
            return f"    call {self.arg1}, {self.arg2}"
        if self.op == "return":
            if self.arg1 is not None:
                return f"    return {self.arg1}"
            return "    return"
        if self.op == "=":
            return f"    {self.resultado} = {self.arg1}"
        if self.op == "uminus":
            return f"    {self.resultado} = -{self.arg1}"
        if self.op == "!":
            return f"    {self.resultado} = !{self.arg1}"

        # Operadores binarios (+, -, *, /, <, <=, >, >=, ==, !=, &&, ||)
        return f"    {self.resultado} = {self.arg1} {self.op} {self.arg2}"


class GeneradorTAC:
    def __init__(self):
        self.instrucciones: List[InstruccionTAC] = []
        self._cont_temp = 0
        self._cont_etiq = 0

    def _nuevo_temp(self) -> str:
        self._cont_temp += 1
        return f"t{self._cont_temp}"

    def _nueva_etiqueta(self) -> str:
        self._cont_etiq += 1
        return f"L{self._cont_etiq}"

    def _emitir(
        self,
        op: str,
        arg1: Optional[str] = None,
        arg2: Optional[str] = None,
        resultado: Optional[str] = None,
    ):
        self.instrucciones.append(InstruccionTAC(op, arg1, arg2, resultado))

    # ------------------------------------------------------------------
    # Punto de entrada
    # ------------------------------------------------------------------
    def generar(self, programa: Programa) -> List[InstruccionTAC]:
        self.instrucciones = []
        self._cont_temp = 0
        self._cont_etiq = 0

        for defn in programa.definiciones:
            if isinstance(defn, DefVar):
                for nombre in defn.nombres:
                    self._emitir("global", arg1=defn.tipo, resultado=nombre)
            elif isinstance(defn, DefFunc):
                self._generar_funcion(defn)

        return self.instrucciones

    # ------------------------------------------------------------------
    # Funciones y sentencias
    # ------------------------------------------------------------------
    def _generar_funcion(self, nodo: DefFunc):
        self._emitir("func_begin", arg1=nodo.tipo_retorno, resultado=nodo.nombre)

        for param in nodo.parametros:
            self._emitir("formal", arg1=param.tipo, resultado=param.nombre)

        for elemento in nodo.cuerpo:
            self._generar_sentencia(elemento)

        self._emitir("func_end", resultado=nodo.nombre)

    def _generar_sentencia(self, nodo: NodoAST):
        if nodo is None:
            return

        if isinstance(nodo, DefVar):
            for nombre in nodo.nombres:
                self._emitir("local", arg1=nodo.tipo, resultado=nombre)

        elif isinstance(nodo, Bloque):
            for sent in nodo.sentencias:
                self._generar_sentencia(sent)

        elif isinstance(nodo, Asignacion):
            valor = self._generar_expresion(nodo.expresion)
            self._emitir("=", arg1=valor, resultado=nodo.identificador)

        elif isinstance(nodo, Si):
            cond = self._generar_expresion(nodo.condicion)
            if nodo.sino is None:
                etiq_fin = self._nueva_etiqueta()
                self._emitir("if_false", arg1=cond, resultado=etiq_fin)
                self._generar_sentencia(nodo.entonces)
                self._emitir("label", resultado=etiq_fin)
            else:
                etiq_sino = self._nueva_etiqueta()
                etiq_fin = self._nueva_etiqueta()
                self._emitir("if_false", arg1=cond, resultado=etiq_sino)
                self._generar_sentencia(nodo.entonces)
                self._emitir("goto", resultado=etiq_fin)
                self._emitir("label", resultado=etiq_sino)
                self._generar_sentencia(nodo.sino)
                self._emitir("label", resultado=etiq_fin)

        elif isinstance(nodo, Mientras):
            etiq_inicio = self._nueva_etiqueta()
            etiq_fin = self._nueva_etiqueta()
            self._emitir("label", resultado=etiq_inicio)
            cond = self._generar_expresion(nodo.condicion)
            self._emitir("if_false", arg1=cond, resultado=etiq_fin)
            self._generar_sentencia(nodo.cuerpo)
            self._emitir("goto", resultado=etiq_inicio)
            self._emitir("label", resultado=etiq_fin)

        elif isinstance(nodo, Retorna):
            if nodo.expresion is not None:
                valor = self._generar_expresion(nodo.expresion)
                self._emitir("return", arg1=valor)
            else:
                self._emitir("return")

        elif isinstance(nodo, SentenciaLlamada):
            self._generar_llamada(nodo.llamada, guardar_resultado=False)

    # ------------------------------------------------------------------
    # Expresiones (devuelven el nombre del operando o temporal resultante)
    # ------------------------------------------------------------------
    def _generar_expresion(self, nodo: NodoAST) -> str:
        if isinstance(nodo, Literal):
            return str(nodo.valor)

        if isinstance(nodo, Identificador):
            return nodo.nombre

        if isinstance(nodo, OpUnaria):
            operando = self._generar_expresion(nodo.operando)
            if nodo.operador == "+":
                return operando
            temp = self._nuevo_temp()
            op = "uminus" if nodo.operador == "-" else nodo.operador
            self._emitir(op, arg1=operando, resultado=temp)
            return temp

        if isinstance(nodo, OpBinaria):
            izq = self._generar_expresion(nodo.izquierda)
            der = self._generar_expresion(nodo.derecha)
            temp = self._nuevo_temp()
            self._emitir(nodo.operador, arg1=izq, arg2=der, resultado=temp)
            return temp

        if isinstance(nodo, LlamadaFunc):
            return self._generar_llamada(nodo, guardar_resultado=True)

        return ""

    def _generar_llamada(self, nodo: LlamadaFunc, guardar_resultado: bool) -> str:
        valores_args = [self._generar_expresion(arg) for arg in nodo.argumentos]
        for val in valores_args:
            self._emitir("param", arg1=val)

        num_args = str(len(valores_args))
        if guardar_resultado and nodo.tipo_dato != "void":
            temp = self._nuevo_temp()
            self._emitir("call", arg1=nodo.nombre, arg2=num_args, resultado=temp)
            return temp

        self._emitir("call", arg1=nodo.nombre, arg2=num_args, resultado=None)
        return ""


def formatear_tac(instrucciones: List[InstruccionTAC]) -> str:
    return "\n".join(inst.a_texto() for inst in instrucciones).lstrip("\n")


def formatear_cuadruplos(instrucciones: List[InstruccionTAC]) -> str:
    encabezado = f"{'#':<4} | {'Op':<12} | {'Arg1':<12} | {'Arg2':<12} | {'Resultado'}"
    sep = "-" * len(encabezado)
    filas = [encabezado, sep]
    for i, inst in enumerate(instrucciones, start=1):
        filas.append(
            f"{i:<4} | {inst.op:<12} | {str(inst.arg1 or '-'):<12} | "
            f"{str(inst.arg2 or '-'):<12} | {inst.resultado or '-'}"
        )
    return "\n".join(filas)