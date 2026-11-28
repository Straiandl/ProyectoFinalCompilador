"""
Etapa 5: Optimización de Código Intermedio (TAC).
Aplica optimizaciones locales y de mirilla de forma iterativa hasta converger.
"""

from dataclasses import dataclass
import re
from typing import Dict, List, Optional, Set, Tuple

from codigo_intermedio import InstruccionTAC

OPS_BINARIAS = {"+", "-", "*", "/", "<", "<=", ">", ">=", "==", "!=", "&&", "||"}
OPS_UNARIAS = {"uminus", "!"}
OPS_PURAS = OPS_BINARIAS | OPS_UNARIAS | {"="}
PATRON_TEMP = re.compile(r"^t\d+$")


@dataclass
class EstadisticasOptimizacion:
    pasadas: int = 0
    plegados: int = 0
    simplificaciones_algebraicas: int = 0
    propagaciones: int = 0
    saltos_simplificados: int = 0
    codigo_muerto_eliminado: int = 0
    instrucciones_antes: int = 0
    instrucciones_despues: int = 0

    def formatear(self) -> str:
        reduccion = self.instrucciones_antes - self.instrucciones_despues
        porcentaje = (
            (reduccion / self.instrucciones_antes) * 100
            if self.instrucciones_antes > 0
            else 0.0
        )
        lineas = [
            f"Pasadas realizadas:             {self.pasadas}",
            f"Plegados de constantes:         {self.plegados}",
            f"Simplificaciones algebraicas:   {self.simplificaciones_algebraicas}",
            f"Propagaciones (const/copias):   {self.propagaciones}",
            f"Saltos condicionales reducidos: {self.saltos_simplificados}",
            f"Instrucciones muertas borradas: {self.codigo_muerto_eliminado}",
            f"Instrucciones:                  {self.instrucciones_antes} -> "
            f"{self.instrucciones_despues} (-{reduccion}, {porcentaje:.1f}%)",
        ]
        return "\n".join(lineas)


def _es_temporal(nombre: Optional[str]) -> bool:
    return bool(nombre and PATRON_TEMP.match(nombre))


def _parsear_numero(texto: Optional[str]) -> Optional[Tuple[float, str]]:
    """Devuelve (valor, 'int'|'float') si el texto es literal numérico; si no, None."""
    if texto is None:
        return None
    try:
        return (int(texto), "int")
    except ValueError:
        pass
    try:
        return (float(texto), "float")
    except ValueError:
        return None


def _formatear_numero(valor, tipo: str) -> str:
    if tipo == "int":
        return str(int(valor))
    return str(float(valor))


class OptimizadorTAC:
    def __init__(self, max_pasadas: int = 20):
        self.max_pasadas = max_pasadas
        self.stats = EstadisticasOptimizacion()

    def optimizar(self, instrucciones: List[InstruccionTAC]) -> List[InstruccionTAC]:
        self.stats = EstadisticasOptimizacion(instrucciones_antes=len(instrucciones))
        actual = [
            InstruccionTAC(i.op, i.arg1, i.arg2, i.resultado)
            for i in instrucciones
        ]

        globales = {i.resultado for i in actual if i.op == "global" and i.resultado}

        for _ in range(self.max_pasadas):
            hubo_cambios = False
            self.stats.pasadas += 1

            actual, c1 = self._plegado_constantes(actual)
            actual, c2 = self._simplificacion_algebraica(actual)
            actual, c3 = self._propagacion(actual, globales)
            actual, c4 = self._simplificar_saltos(actual)
            actual, c5 = self._eliminar_codigo_muerto(actual)

            hubo_cambios = c1 or c2 or c3 or c4 or c5
            if not hubo_cambios:
                break

        self.stats.instrucciones_despues = len(actual)
        return actual

    # ------------------------------------------------------------------
    # 1. Plegado de constantes
    # ------------------------------------------------------------------
    def _plegado_constantes(
        self, instrucciones: List[InstruccionTAC]
    ) -> Tuple[List[InstruccionTAC], bool]:
        cambio = False
        salida: List[InstruccionTAC] = []

        for inst in instrucciones:
            if inst.op in OPS_UNARIAS:
                num = _parsear_numero(inst.arg1)
                if num is not None:
                    val, tipo = num
                    if inst.op == "uminus":
                        nuevo = _formatear_numero(-val, tipo)
                    else:  # "!"
                        nuevo = "1" if val == 0 else "0"
                    salida.append(InstruccionTAC("=", arg1=nuevo, resultado=inst.resultado))
                    self.stats.plegados += 1
                    cambio = True
                    continue

            elif inst.op in OPS_BINARIAS:
                n1 = _parsear_numero(inst.arg1)
                n2 = _parsear_numero(inst.arg2)
                if n1 is not None and n2 is not None:
                    res = self._evaluar_binaria(inst.op, n1, n2)
                    if res is not None:
                        salida.append(InstruccionTAC("=", arg1=res, resultado=inst.resultado))
                        self.stats.plegados += 1
                        cambio = True
                        continue

            salida.append(inst)

        return salida, cambio

    def _evaluar_binaria(
        self,
        op: str,
        n1: Tuple[float, str],
        n2: Tuple[float, str],
    ) -> Optional[str]:
        v1, t1 = n1
        v2, t2 = n2
        tipo_res = "float" if ("float" in (t1, t2)) else "int"

        if op == "+":
            return _formatear_numero(v1 + v2, tipo_res)
        if op == "-":
            return _formatear_numero(v1 - v2, tipo_res)
        if op == "*":
            return _formatear_numero(v1 * v2, tipo_res)
        if op == "/":
            if v2 == 0:
                return None  # No plegar división entre cero
            if tipo_res == "int":
                # División entera truncada hacia cero (estilo C)
                return str(int(v1 / v2))
            return str(v1 / v2)
        if op == "<":
            return "1" if v1 < v2 else "0"
        if op == "<=":
            return "1" if v1 <= v2 else "0"
        if op == ">":
            return "1" if v1 > v2 else "0"
        if op == ">=":
            return "1" if v1 >= v2 else "0"
        if op == "==":
            return "1" if v1 == v2 else "0"
        if op == "!=":
            return "1" if v1 != v2 else "0"
        if op == "&&":
            return "1" if (v1 != 0 and v2 != 0) else "0"
        if op == "||":
            return "1" if (v1 != 0 or v2 != 0) else "0"
        return None

    # ------------------------------------------------------------------
    # 2. Simplificación algebraica
    # ------------------------------------------------------------------
    def _simplificacion_algebraica(
        self, instrucciones: List[InstruccionTAC]
    ) -> Tuple[List[InstruccionTAC], bool]:
        cambio = False
        salida: List[InstruccionTAC] = []

        for inst in instrucciones:
            n1 = _parsear_numero(inst.arg1)
            n2 = _parsear_numero(inst.arg2)
            v1 = n1[0] if n1 is not None else None
            v2 = n2[0] if n2 is not None else None
            reemplazo: Optional[str] = None

            if inst.op == "+":
                if v2 == 0:
                    reemplazo = inst.arg1
                elif v1 == 0:
                    reemplazo = inst.arg2
            elif inst.op == "-":
                if v2 == 0:
                    reemplazo = inst.arg1
                elif inst.arg1 == inst.arg2:
                    reemplazo = "0"
            elif inst.op == "*":
                if v2 == 1:
                    reemplazo = inst.arg1
                elif v1 == 1:
                    reemplazo = inst.arg2
                elif v1 == 0 or v2 == 0:
                    reemplazo = "0"
            elif inst.op == "/":
                if v2 == 1:
                    reemplazo = inst.arg1

            if reemplazo is not None:
                salida.append(InstruccionTAC("=", arg1=reemplazo, resultado=inst.resultado))
                self.stats.simplificaciones_algebraicas += 1
                cambio = True
            else:
                salida.append(inst)

        return salida, cambio

    # ------------------------------------------------------------------
    # 3. Propagación de constantes y copias (por bloque básico)
    # ------------------------------------------------------------------
    def _propagacion(
        self, instrucciones: List[InstruccionTAC], globales: Set[str]
    ) -> Tuple[List[InstruccionTAC], bool]:
        cambio = False
        env: Dict[str, str] = {}
        salida: List[InstruccionTAC] = []

        def invalidar(var: str):
            env.pop(var, None)
            dependientes = [k for k, v in env.items() if v == var]
            for k in dependientes:
                del env[k]

        def resolver(op_val: Optional[str]) -> Optional[str]:
            if op_val is not None and op_val in env:
                return env[op_val]
            return op_val

        for inst in instrucciones:
            op = inst.op

            # Límites de bloque básico: reiniciar entorno
            if op in ("func_begin", "func_end", "label"):
                env.clear()
                salida.append(inst)
                continue

            arg1 = inst.arg1
            arg2 = inst.arg2

            # Sustituir operandos solo en instrucciones que leen valores
            if op in OPS_BINARIAS:
                nuevo1 = resolver(arg1)
                nuevo2 = resolver(arg2)
                if nuevo1 != arg1:
                    self.stats.propagaciones += 1
                    cambio = True
                if nuevo2 != arg2:
                    self.stats.propagaciones += 1
                    cambio = True
                arg1, arg2 = nuevo1, nuevo2

            elif op in ("=", "uminus", "!", "param", "return", "if_false"):
                nuevo1 = resolver(arg1)
                if nuevo1 != arg1:
                    self.stats.propagaciones += 1
                    cambio = True
                arg1 = nuevo1

            nueva_inst = InstruccionTAC(op, arg1, arg2, inst.resultado)
            salida.append(nueva_inst)

            # Actualizar entorno según efectos de la instrucción
            if op == "call":
                # Una llamada puede modificar variables globales
                for g in globales:
                    invalidar(g)
                if inst.resultado:
                    invalidar(inst.resultado)

            elif op == "=" and inst.resultado:
                invalidar(inst.resultado)
                if arg1 is not None and arg1 != inst.resultado:
                    env[inst.resultado] = arg1

            elif op in (OPS_BINARIAS | OPS_UNARIAS) and inst.resultado:
                invalidar(inst.resultado)

            elif op in ("goto", "if_false", "return"):
                env.clear()

        return salida, cambio

    # ------------------------------------------------------------------
    # 4. Simplificación de saltos con condición constante
    # ------------------------------------------------------------------
    def _simplificar_saltos(
        self, instrucciones: List[InstruccionTAC]
    ) -> Tuple[List[InstruccionTAC], bool]:
        cambio = False
        salida: List[InstruccionTAC] = []
        total = len(instrucciones)

        for idx, inst in enumerate(instrucciones):
            if inst.op == "if_false":
                num = _parsear_numero(inst.arg1)
                if num is not None:
                    val, _ = num
                    if val == 0:
                        # Condición siempre falsa -> salto incondicional
                        salida.append(InstruccionTAC("goto", resultado=inst.resultado))
                    # Si val != 0, la condición siempre es verdadera -> nunca salta
                    self.stats.saltos_simplificados += 1
                    cambio = True
                    continue

            # Mirilla: salto hacia la etiqueta inmediatamente siguiente
            if (
                inst.op in ("goto", "if_false")
                and idx + 1 < total
                and instrucciones[idx + 1].op == "label"
                and inst.resultado == instrucciones[idx + 1].resultado
            ):
                self.stats.saltos_simplificados += 1
                cambio = True
                continue

            salida.append(inst)

        return salida, cambio

    # ------------------------------------------------------------------
    # 5. Eliminación de código muerto, inalcanzable y etiquetas sin uso
    # ------------------------------------------------------------------
    def _eliminar_codigo_muerto(
        self, instrucciones: List[InstruccionTAC]
    ) -> Tuple[List[InstruccionTAC], bool]:
        cambio = False

        # 5a. Eliminar asignaciones triviales (x = x) y código inalcanzable tras goto/return
        paso1: List[InstruccionTAC] = []
        inalcanzable = False
        for inst in instrucciones:
            if inst.op in ("label", "func_begin", "func_end", "global"):
                inalcanzable = False

            if inalcanzable:
                self.stats.codigo_muerto_eliminado += 1
                cambio = True
                continue

            if inst.op == "=" and inst.arg1 == inst.resultado:
                self.stats.codigo_muerto_eliminado += 1
                cambio = True
                continue

            paso1.append(inst)
            if inst.op in ("goto", "return"):
                inalcanzable = True

        # 5b. Agrupar por función para analizar locales, temporales y etiquetas sin colisiones
        salida: List[InstruccionTAC] = []
        bloque_func: List[InstruccionTAC] = []
        dentro_func = False

        for inst in paso1:
            if inst.op == "func_begin":
                dentro_func = True
                bloque_func = [inst]
            elif dentro_func:
                bloque_func.append(inst)
                if inst.op == "func_end":
                    limpio, hubo = self._limpiar_funcion(bloque_func)
                    salida.extend(limpio)
                    cambio = cambio or hubo
                    bloque_func = []
                    dentro_func = False
            else:
                salida.append(inst)

        if bloque_func:
            limpio, hubo = self._limpiar_funcion(bloque_func)
            salida.extend(limpio)
            cambio = cambio or hubo

        return salida, cambio

    def _limpiar_funcion(
        self, bloque_func: List[InstruccionTAC]
    ) -> Tuple[List[InstruccionTAC], bool]:
        cambio = False

        locales = {
            inst.resultado
            for inst in bloque_func
            if inst.op in ("local", "formal") and inst.resultado
        }

        leidos: Set[str] = set()
        etiquetas_usadas: Set[str] = set()

        for inst in bloque_func:
            if inst.op in OPS_BINARIAS:
                if inst.arg1:
                    leidos.add(inst.arg1)
                if inst.arg2:
                    leidos.add(inst.arg2)
            elif inst.op in ("=", "uminus", "!", "param", "return", "if_false"):
                if inst.arg1:
                    leidos.add(inst.arg1)

            if inst.op in ("goto", "if_false") and inst.resultado:
                etiquetas_usadas.add(inst.resultado)

        # Eliminar escrituras puras a temporales/locales no leídos y etiquetas huérfanas
        filtradas: List[InstruccionTAC] = []
        for inst in bloque_func:
            es_destino_local = _es_temporal(inst.resultado) or (inst.resultado in locales)
            if inst.op in OPS_PURAS and es_destino_local and inst.resultado not in leidos:
                self.stats.codigo_muerto_eliminado += 1
                cambio = True
                continue

            if inst.op == "label" and inst.resultado not in etiquetas_usadas:
                self.stats.codigo_muerto_eliminado += 1
                cambio = True
                continue

            filtradas.append(inst)

        # Eliminar declaraciones `local` cuya variable ya no se lee ni se escribe
        escritos = {
            inst.resultado
            for inst in filtradas
            if inst.op not in ("local", "formal", "func_begin", "func_end", "label", "goto", "if_false")
            and inst.resultado
        }

        final: List[InstruccionTAC] = []
        for inst in filtradas:
            if inst.op == "local" and inst.resultado not in leidos and inst.resultado not in escritos:
                self.stats.codigo_muerto_eliminado += 1
                cambio = True
                continue
            final.append(inst)

        return final, cambio