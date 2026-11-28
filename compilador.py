#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Driver principal del compilador.
Paso actual: Etapa 1 (Léxico) + Etapa 2 (Sintáctico LR(1) con AST).
"""

import argparse
import sys

from codigo_intermedio import GeneradorTAC, formatear_cuadruplos, formatear_tac
from semantico import AnalizadorSemantico, formatear_tabla_simbolos
from lexico import Lexico, formatear_tabla_tokens
from parser_lr import ParserLR
from optimizador import OptimizadorTAC


def compilar(codigo: str, archivo_lr: str = "compilador.lr", mostrar_traza: bool = False):
    print("=" * 60)
    print("ETAPA 1: ANÁLISIS LÉXICO")
    print("=" * 60)
    lexico = Lexico(codigo)
    tokens = lexico.tokenizar()

    if lexico.errores:
        for err in lexico.errores:
            print(err)
        return False

    print(formatear_tabla_tokens(tokens))

    print("\n" + "=" * 60)
    print("ETAPA 2: ANÁLISIS SINTÁCTICO LR(1) Y AST")
    print("=" * 60)
    parser = ParserLR(archivo_lr=archivo_lr, mostrar_pasos=mostrar_traza)
    ast = parser.analizar(tokens)

    if mostrar_traza and parser.traza:
        print("--- Traza LR(1) ---")
        for linea in parser.traza:
            print(linea)
        print()

    if parser.errores or ast is None:
        for err in parser.errores:
            print(err)
        return False

    print("Cadena ACEPTADA sintácticamente.\n")
    print("--- Árbol Sintáctico Abstracto (AST) ---")
    print(ast.formatear())
    print("\n" + "=" * 60)
    print("ETAPA 3: ANÁLISIS SEMÁNTICO")
    print("=" * 60)
    semantico = AnalizadorSemantico(promocion_int_a_float=False)
    ok_sem = semantico.analizar(ast)

    print("--- Tabla de Símbolos ---")
    print(formatear_tabla_simbolos(semantico.tabla))

    if not ok_sem:
        print("\n--- Errores Semánticos ---")
        for err in semantico.errores:
            print(err)
        return False

    print("\nAnálisis semántico EXITOSO (0 errores).\n")
    print("--- AST Anotado con Tipos ---")
    print(ast.formatear())

    print("\n" + "=" * 60)
    print("ETAPA 4: CÓDIGO INTERMEDIO (TRES DIRECCIONES)")
    print("=" * 60)
    generador_tac = GeneradorTAC()
    tac = generador_tac.generar(ast)

    print("--- Código de Tres Direcciones (TAC) ---")
    print(formatear_tac(tac))

    print("\n--- Tabla de Cuádruplos ---")
    print(formatear_cuadruplos(tac))

    print("\n" + "=" * 60)
    print("ETAPA 5: OPTIMIZACIÓN DE CÓDIGO INTERMEDIO")
    print("=" * 60)
    optimizador = OptimizadorTAC()
    tac_opt = optimizador.optimizar(tac)

    print("--- Estadísticas de Optimización ---")
    print(optimizador.stats.formatear())

    print("\n--- Código de Tres Direcciones Optimizado ---")
    print(formatear_tac(tac_opt))

    print("\n--- Tabla de Cuádruplos Optimizada ---")
    print(formatear_cuadruplos(tac_opt))
    return True




def main():
    ap = argparse.ArgumentParser(description="Compilador modular (Etapas 1 y 2).")
    ap.add_argument("archivo", help="Archivo de código fuente a compilar.")
    ap.add_argument("--lr", default="compilador.lr", help="Ruta a la tabla LR(1).")
    ap.add_argument("--traza", action="store_true", help="Mostrar pasos de la pila LR(1).")
    args = ap.parse_args()

    try:
        with open(args.archivo, "r", encoding="utf-8") as f:
            codigo = f.read()
    except FileNotFoundError:
        print(f"Error: no se encontró el archivo {args.archivo!r}.")
        sys.exit(1)

    ok = compilar(codigo, archivo_lr=args.lr, mostrar_traza=args.traza)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()