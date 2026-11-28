# Documentación Técnica del Proyecto

## Compilador Modular para un Subconjunto de C

Especificación de la Gramática LR(1), Arquitectura de Cinco Etapas, Tabla de Símbolos, Árbol Sintáctico Abstracto (AST), Código Intermedio (TAC) y Resultados de Pruebas.

| Característica | Detalle |
|---|---|
| **Lenguaje fuente** | Subconjunto tipado de C (`int`, `float`, `char`, `void`) |
| **Implementación** | Python 3 (biblioteca estándar) |
| **Analizador sintáctico** | LR(1) dirigido por tabla (52 reglas, 95 estados) |
| **Alcance** | Etapas 1 a 5 (Léxico a Optimización TAC) |

> **Resumen ejecutivo:** Este documento presenta el diseño, la implementación y la validación de un compilador modular estructurado en cinco fases secuenciales: análisis léxico, análisis sintáctico LR(1) con construcción de Árbol Sintáctico Abstracto (AST), análisis semántico con tabla de símbolos, generación de código intermedio en formato de tres direcciones (TAC) y cuádruplos, y optimización iterativa del código intermedio.

## Contenido

1. [Introducción y Arquitectura del Compilador](#1-introducción-y-arquitectura-del-compilador)
2. [Especificación Léxica y Gramática LR(1)](#2-especificación-léxica-y-gramática-lr1)
3. [Explicación de las Etapas del Compilador](#3-explicación-de-las-etapas-del-compilador)
4. [Tabla de Símbolos](#4-tabla-de-símbolos)
5. [Árbol Sintáctico Abstracto (AST)](#5-árbol-sintáctico-abstracto-ast)
6. [Código Intermedio (TAC) y Tabla de Cuádruplos](#6-código-intermedio-tac-y-tabla-de-cuádruplos)
7. [Pruebas y Resultados](#7-pruebas-y-resultados)

---

## 1. Introducción y Arquitectura del Compilador

El proyecto implementa un compilador modular capaz de procesar programas escritos en un subconjunto del lenguaje C con soporte para declaraciones globales y locales, funciones con parámetros, recursividad, sentencias condicionales (`if` / `if-else`), ciclos (`while`) y expresiones aritméticas, relacionales, de igualdad y lógicas. Su arquitectura separa cada responsabilidad en un módulo independiente, facilitando la depuración, la trazabilidad de errores con línea y columna exactas, y la incorporación de pruebas automatizadas.

| Módulo / Archivo | Etapa | Responsabilidad principal |
|---|---|---|
| `lexico.py` | Etapa 1 | Escaneo carácter por carácter, reconocimiento de los 24 terminales (0–23), omisión de comentarios y reporte de errores léxicos. |
| `ast_nodos.py` | Etapas 2 y 3 | Jerarquía de nodos del AST, soporte para anotación de tipos (`tipo_dato`) e impresión formateada del árbol. |
| `parser_lr.py` | Etapa 2 | Parser ascendente LR(1) con pila polimórfica que carga `compilador.lr` y construye el AST en cada reducción (R1–R52). |
| `semantico.py` | Etapa 3 | Gestión de la Tabla de Símbolos por ámbitos, verificación estricta de tipos, firmas de funciones, sentencias `return` y anotación del AST. |
| `codigo_intermedio.py` | Etapa 4 | Traducción del AST anotado a instrucciones de Código de Tres Direcciones (TAC) y su tabla equivalente de Cuádruplos. |
| `optimizador.py` | Etapa 5 | Optimización iterativa de TAC (plegado, simplificación algebraica, propagación, mirilla de saltos y eliminación de código muerto) con estadísticas. |
| `compilador.py` | Orquestador | Interfaz de línea de comandos (CLI) que ejecuta secuencialmente las 5 etapas y presenta los resultados de cada fase. |

El flujo de compilación es estrictamente secuencial: si una etapa detecta uno o más errores, el proceso se detiene inmediatamente y despliega los diagnósticos correspondientes con la ubicación `Línea:Columna` en el archivo fuente.

| Fase | Etapa | Entrada | Salida generada |
|---|---|---|---|
| 1 | Análisis Léxico | Código fuente (texto plano) | Flujo de tokens tipados con lexema y posición L:C |
| 2 | Análisis Sintáctico LR(1) | Flujo de tokens + tabla `compilador.lr` | Árbol Sintáctico Abstracto (AST) y traza opcional de pila |
| 3 | Análisis Semántico | AST sin anotar | Tabla de Símbolos completa y AST anotado con `[tipo: ...]` |
| 4 | Código Intermedio | AST validado y anotado | Listado de Código de Tres Direcciones (TAC) y Tabla de Cuádruplos |
| 5 | Optimización de TAC | Lista de instrucciones TAC | TAC y Cuádruplos optimizados + reporte estadístico de reducción |

---

## 2. Especificación Léxica y Gramática LR(1)

La gramática del lenguaje está definida en `compilador.xlsx` y compilada en la tabla de análisis `compilador.lr`. Comprende **24 símbolos terminales** (IDs 0–23), **22 símbolos no terminales** (IDs 24–45), **52 reglas de producción** (R1–R52) y **95 estados LR(1)**.

### 2.1 Tabla de Símbolos Terminales (Tokens 0–23)

| ID | Token | Lexemas / Patrón | Descripción |
|---|---|---|---|
| 0 | `identificador` | `[a-zA-Z_][a-zA-Z0-9_]*` | Nombres de variables, parámetros y funciones |
| 1 | `entero` | `[0-9]+` | Constantes numéricas enteras |
| 2 | `real` | `[0-9]+\.[0-9]+` | Constantes numéricas de punto flotante |
| 3 | `cadena` | `"..."` | Literales de cadena con soporte para secuencias de escape |
| 4 | `tipo` | `int`, `float`, `char`, `void` | Palabras reservadas de tipo de dato |
| 5 | `opSuma` | `+`, `-` | Operadores aritméticos aditivos y signo unario |
| 6 | `opMul` | `*`, `/` | Operadores aritméticos multiplicativos |
| 7 | `opRelac` | `<`, `<=`, `>`, `>=` | Operadores relacionales de orden |
| 8 | `opOr` | `\|\|` | Disyunción lógica |
| 9 | `opAnd` | `&&` | Conjunción lógica |
| 10 | `opNot` | `!` | Negación lógica unaria |
| 11 | `opIgualdad` | `==`, `!=` | Operadores relacionales de igualdad y desigualdad |
| 12–17 | Delimitadores | `;` (12), `,` (13), `(` (14), `)` (15), `{` (16), `}` (17) | Puntuación y agrupamiento de bloques y parámetros |
| 18 | `=` | `=` | Operador de asignación |
| 19–22 | Control | `if` (19), `while` (20), `return` (21), `else` (22) | Palabras reservadas de control de flujo |
| 23 | `$` | `$` | Marcador de fin de cadena de entrada |

### 2.2 Reglas de Producción de la Gramática (R1–R52)

Cada reducción ejecutada por el parser LR(1) invoca la acción semántica asociada para construir el nodo o lista correspondiente del Árbol Sintáctico Abstracto:

| Regla | Producción gramatical | Construcción en AST |
|---|---|---|
| R1 | `<programa> ::= <Definiciones>` | Nodo raíz `Programa` |
| R2 | `<Definiciones> ::= ε` | Lista vacía `[]` |
| R3 | `<Definiciones> ::= <Definicion> <Definiciones>` | Concatenación de definiciones |
| R4–R5 | `<Definicion> ::= <DefVar> \| <DefFunc>` | Propagación del nodo hijo |
| R6 | `<DefVar> ::= tipo identificador <ListaVar> ;` | Nodo `DefVar` |
| R7 | `<ListaVar> ::= ε` | Lista vacía `[]` |
| R8 | `<ListaVar> ::= , identificador <ListaVar>` | Lista adicional de identificadores |
| R9 | `<DefFunc> ::= tipo identificador ( <Parametros> ) <BloqFunc>` | Nodo `DefFunc` |
| R10 | `<Parametros> ::= ε` | Lista vacía `[]` |
| R11 | `<Parametros> ::= tipo identificador <ListaParam>` | Lista de nodos `Parametro` |
| R12 | `<ListaParam> ::= ε` | Lista vacía `[]` |
| R13 | `<ListaParam> ::= , tipo identificador <ListaParam>` | Concatenación de `Parametro` |
| R14 | `<BloqFunc> ::= { <DefLocales> }` | Lista de definiciones/sentencias locales |
| R15–R16 | `<DefLocales> ::= ε \| <DefLocal> <DefLocales>` | Lista de elementos del cuerpo |
| R17–R18 | `<DefLocal> ::= <DefVar> \| <Sentencia>` | Propagación del nodo hijo |
| R19–R20 | `<Sentencias> ::= ε \| <Sentencia> <Sentencias>` | Lista de sentencias de bloque |
| R21 | `<Sentencia> ::= identificador = <Expresion> ;` | Nodo `Asignacion` |
| R22 | `<Sentencia> ::= if ( <Expresion> ) <SentenciaBloque> <Otro>` | Nodo `Si` |
| R23 | `<Sentencia> ::= while ( <Expresion> ) <Bloque>` | Nodo `Mientras` |
| R24 | `<Sentencia> ::= return <ValorRegresa> ;` | Nodo `Retorna` |
| R25 | `<Sentencia> ::= <LlamadaFunc> ;` | Nodo `SentenciaLlamada` |
| R26–R27 | `<Otro> ::= ε \| else <SentenciaBloque>` | `None` o rama `else` |
| R28 | `<Bloque> ::= { <Sentencias> }` | Nodo `Bloque` |
| R29–R30 | `<ValorRegresa> ::= ε \| <Expresion>` | `None` o expresión de retorno |
| R31–R32 | `<Argumentos> ::= ε \| <Expresion> <ListaArgumentos>` | Lista de argumentos de llamada |
| R33–R34 | `<ListaArgumentos> ::= ε \| , <Expresion> <ListaArgumentos>` | Concatenación de argumentos |
| R35–R36 | `<Termino> ::= <LlamadaFunc> \| identificador` | `LlamadaFunc` o `Identificador` |
| R37–R39 | `<Termino> ::= entero \| real \| cadena` | Nodo `Literal` |
| R40 | `<LlamadaFunc> ::= identificador ( <Argumentos> )` | Nodo `LlamadaFunc` |
| R41–R42 | `<SentenciaBloque> ::= <Sentencia> \| <Bloque>` | Propagación del nodo hijo |
| R43 | `<Expresion> ::= ( <Expresion> )` | Desempaquetado de paréntesis |
| R44–R45 | `<Expresion> ::= opSuma <Expresion> \| opNot <Expresion>` | Nodo `OpUnaria` |
| R46–R51 | `<Expresion> ::= <Expresion> opBinario <Expresion>` | Nodo `OpBinaria` (`opMul`, `opSuma`, `opRelac`, `opIgualdad`, `opAnd`, `opOr`) |
| R52 | `<Expresion> ::= <Termino>` | Propagación de término |

---

## 3. Explicación de las Etapas del Compilador

### 3.1 Etapa 1: Análisis Léxico (`lexico.py`)

El analizador léxico recorre la cadena de entrada carácter por carácter manteniendo contadores precisos de línea y columna. Descarta espacios en blanco y comentarios de línea (`//...`) o de bloque (`/* ... */`), clasifica palabras reservadas, tipos de datos (`int`, `float`, `char`, `void`), identificadores, constantes enteras, reales y cadenas, así como operadores de uno y dos caracteres (dando prioridad a los compuestos como `<=`, `==`, `&&` y `||`). Ante entradas inválidas (números mal formados, cadenas sin cerrar o caracteres no reconocidos) registra objetos `ErrorLexico` sin perder la sincronización y añade el marcador de fin de entrada `$` al concluir.

### 3.2 Etapa 2: Análisis Sintáctico LR(1) y AST (`parser_lr.py`, `ast_nodos.py`)

El analizador sintáctico implementa un algoritmo ascendente LR(1) dirigido por la tabla cargada desde `compilador.lr`. Utiliza una pila polimórfica (`Pila`) compuesta por instancias de `Terminal`, `NoTerminal` y `Estado`. En cada paso consulta la celda `tabla[estado][token.tipo]`:

- **Desplazamiento** (`acción > 0`): apila el terminal actual y el nuevo estado, avanzando al siguiente token.
- **Reducción** (`acción ≤ −2`): identifica la regla `indice_regla = abs(acción) − 2`, extrae de la pila `2 × longitud` elementos, invoca `_construir_nodo` para ensamblar el subárbol AST correspondiente y realiza la transición GOTO con el no terminal producido.
- **Aceptación** (`acción == −1`): retorna el nodo raíz `Programa` almacenado en la pila.
- **Error** (`acción == 0`): reporta un `ErrorSintactico` señalando el token inesperado y su posición exacta.

### 3.3 Etapa 3: Análisis Semántico (`semantico.py`)

El analizador semántico recorre el AST en dos pasadas. En la primera registra las firmas de todas las funciones globales (permitiendo llamadas mutuas y recursivas sin prototipos previos). En la segunda valida variables globales y cuerpos de funciones aplicando tipado estricto (configurable mediante el parámetro `promocion_int_a_float`). Entre sus comprobaciones se incluyen:

- Detección de identificadores redeclarados dentro del mismo ámbito y uso de variables o funciones no declaradas.
- Prohibición de variables o parámetros de tipo `void`, y distinción entre funciones y variables en asignaciones y expresiones.
- Validación estricta de compatibilidad de tipos en asignaciones, operaciones aritméticas, comparaciones relacionales/igualdad y expresiones lógicas.
- Comprobación de aridad y tipo en cada argumento de una llamada a función, así como coherencia entre el tipo de retorno declarado y las sentencias `return` (incluyendo ausencia de `return` en funciones no `void`).
- Propagación del tipo calculado mediante la anotación del atributo `tipo_dato` en cada nodo del AST, evitando errores en cascada mediante el tipo centinela `error`.

### 3.4 Etapa 4: Generación de Código Intermedio (`codigo_intermedio.py`)

A partir del AST validado, `GeneradorTAC` produce una representación lineal independiente de la máquina en Código de Tres Direcciones (TAC), donde cada instrucción se almacena como un cuádruplo `InstruccionTAC(op, arg1, arg2, resultado)`. Este diseño permite visualizar simultáneamente el código legible tipo ensamblador de alto nivel y la tabla tabular de cuádruplos.

El generador crea variables temporales secuenciales (`t1`, `t2`, ...) para descomponer expresiones anidadas, emite etiquetas únicas (`L1`, `L2`, ...) con instrucciones `ifFalse` y `goto` para traducir estructuras `if`, `if-else` y `while`, y evalúa todos los argumentos de una invocación antes de emitir la secuencia `param` y `call` para evitar colisiones en llamadas anidadas.

### 3.5 Etapa 5: Optimización de Código Intermedio (`optimizador.py`)

El optimizador ejecuta pasadas iterativas sobre la lista de instrucciones TAC hasta alcanzar un punto fijo (convergencia sin cambios adicionales, con límite de 20 pasadas). En cada iteración aplica cinco transformaciones preservando estrictamente la semántica del programa:

1. **Plegado de constantes:** evalúa en tiempo de compilación operaciones unarias y binarias sobre literales numéricos (protegiendo contra división por cero y respetando truncamiento entero estilo C).
2. **Simplificación algebraica:** reduce identidades y elementos absorbentes (`x + 0 → x`, `x − 0 → x`, `x − x → 0`, `x * 1 → x`, `x * 0 → 0`, `x / 1 → x`).
3. **Propagación de constantes y copias:** sustituye valores conocidos dentro de cada bloque básico. Reinicia el entorno al cruzar fronteras de bloque (`func_begin`, `label`, `goto`, `if_false`, `return`) e invalida variables globales tras cualquier instrucción `call`.
4. **Simplificación de saltos y mirilla:** convierte saltos condicionales de condición constante (`ifFalse 0` a `goto`; elimina `ifFalse 1`) y borra saltos redundantes dirigidos a la etiqueta inmediatamente siguiente.
5. **Eliminación de código muerto e inalcanzable:** descarta asignaciones triviales (`x = x`), código posterior a `goto` o `return` antes de la siguiente etiqueta, etiquetas huérfanas, temporales no leídos y variables locales sin uso dentro de cada función (respetando globales y parámetros formales).

---

## 4. Tabla de Símbolos

La Tabla de Símbolos (`TablaSimbolos` en `semantico.py`) administra una pila de diccionarios para soportar ámbitos anidados (`global` en la base y un ámbito nuevo al ingresar a cada `DefFunc`) junto con un registro histórico completo (`historial`) que permite imprimir todos los símbolos declarados al concluir la Etapa 3. Cada entrada (`Simbolo`) guarda: nombre, tipo de dato, categoría (`variable`, `parametro` o `funcion`), ámbito, lista de tipos de parámetros (para funciones) y posición L:C.

Tabla de Símbolos real generada al compilar `prueba_estres.c` (16 símbolos, 0 errores semánticos):

| # | Nombre | Categoría | Tipo | Ámbito | Parámetros | Posición |
|---|---|---|---|---|---|---|
| 1 | `actualizarGlobal` | funcion | void | global | (int) | L4:C1 |
| 2 | `factorial` | funcion | int | global | (int) | L9:C1 |
| 3 | `escalar` | funcion | float | global | (float) | L19:C1 |
| 4 | `main` | funcion | int | global | () | L25:C1 |
| 5 | `totalGlobal` | variable | int | global | - | L1:C5 |
| 6 | `factor` | variable | float | global | - | L2:C7 |
| 7 | `incremento` | parametro | int | actualizarGlobal | - | L4:C23 |
| 8 | `n` | parametro | int | factorial | - | L9:C15 |
| 9 | `res` | variable | int | factorial | - | L10:C9 |
| 10 | `valor` | parametro | float | escalar | - | L19:C15 |
| 11 | `ajuste` | variable | float | escalar | - | L20:C11 |
| 12 | `i` | variable | int | main | - | L26:C9 |
| 13 | `suma` | variable | int | main | - | L27:C9 |
| 14 | `f` | variable | int | main | - | L28:C9 |
| 15 | `bandera` | variable | int | main | - | L29:C9 |
| 16 | `resultadoFloat` | variable | float | main | - | L30:C11 |

---

## 5. Árbol Sintáctico Abstracto (AST)

El AST abstrae la estructura jerárquica del código fuente eliminando símbolos auxiliares de puntuación y reflejando directamente la precedencia de operadores. Tras la Etapa 3, cada nodo muestra su tipo inferido y validado mediante el sufijo `[tipo: ...]`.

### 5.1 AST Anotado de `prueba.c`

En la sentencia `a = 2 + 3 * 4;` se comprueba que la tabla LR(1) respeta la precedencia multiplicativa anidando `OpBinaria ('*')` como hijo derecho de `OpBinaria ('+')`:

```text
Programa (3 definiciones)
├── DefVar (tipo=int, vars=a) [tipo: int]
├── DefVar (tipo=char, vars=c) [tipo: char]
└── DefFunc (int main) [tipo: int]
    ├── Parametros:
    │   └── (vacío)
    └── Cuerpo:
        ├── Asignacion (a = ...) [tipo: int]
        │   └── Valor:
        │       └── OpBinaria ('+') [tipo: int]
        │           ├── Literal (entero: '2') [tipo: int]
        │           └── OpBinaria ('*') [tipo: int]
        │               ├── Literal (entero: '3') [tipo: int]
        │               └── Literal (entero: '4') [tipo: int]
        └── Return [tipo: int]
            └── Expresion:
                └── Identificador (a) [tipo: int]
```

### 5.2 Extracto del AST Anotado de `prueba_estres.c`

Este fragmento muestra cómo se estructuran y tipan la recursividad en `factorial`, las operaciones de punto flotante en `escalar` y las condiciones compuestas dentro del ciclo `while` en `main`:

```text
├── DefFunc (int factorial) [tipo: int]
│   ├── Parametros:
│   │   └── Parametro (int n) [tipo: int]
│   └── Cuerpo:
│       ├── DefVar (tipo=int, vars=res) [tipo: int]
│       ├── If
│       │   ├── Condicion:
│       │   │   └── OpBinaria ('<=') [tipo: int]
│       │   │       ├── Identificador (n) [tipo: int]
│       │   │       └── Literal (entero: '1') [tipo: int]
│       │   ├── Entonces:
│       │   │   └── Bloque (1 sentencias)
│       │   │       └── Asignacion (res = ...) [tipo: int]
│       │   │           └── Valor:
│       │   │               └── Literal (entero: '1') [tipo: int]
│       │   └── Sino:
│       │       └── Bloque (1 sentencias)
│       │           └── Asignacion (res = ...) [tipo: int]
│       │               └── Valor:
│       │                   └── OpBinaria ('*') [tipo: int]
│       │                       ├── Identificador (n) [tipo: int]
│       │                       └── LlamadaFunc (factorial) [tipo: int]
│       │                           └── Argumentos:
│       │                               └── OpBinaria ('-') [tipo: int]
│       │                                   ├── Identificador (n) [tipo: int]
│       │                                   └── Literal (entero: '1') [tipo: int]
│       └── Return [tipo: int]
│           └── Expresion:
│               └── Identificador (res) [tipo: int]
├── DefFunc (float escalar) [tipo: float]
│   ├── Parametros:
│   │   └── Parametro (float valor) [tipo: float]
│   └── Cuerpo:
│       ├── DefVar (tipo=float, vars=ajuste) [tipo: float]
│       ├── Asignacion (ajuste = ...) [tipo: float]
│       │   └── Valor:
│       │       └── OpBinaria ('*') [tipo: float]
│       │           ├── Literal (real: '2.0') [tipo: float]
│       │           └── Literal (real: '1.5') [tipo: float]
│       └── Return [tipo: float]
│           └── Expresion:
│               └── OpBinaria ('+') [tipo: float]
│                   ├── OpBinaria ('*') [tipo: float]
│                   │   ├── Identificador (valor) [tipo: float]
│                   │   └── Identificador (ajuste) [tipo: float]
│                   └── Literal (real: '0.0') [tipo: float]
```

---

## 6. Código Intermedio (TAC) y Tabla de Cuádruplos

En la Etapa 4 cada construcción del AST se traduce a instrucciones atómicas de tres direcciones; posteriormente la Etapa 5 compacta el código manteniendo intacto su comportamiento observable.

### 6.1 Comparativa de TAC para `prueba.c` (Etapa 4 vs. Etapa 5)

**TAC sin optimizar (8 instrucciones):**

```text
global a (int)
global c (char)
func_begin main:
    t1 = 3 * 4
    t2 = 2 + t1
    a = t2
    return a
func_end main
```

**TAC optimizado (6 instrucciones, −25.0% tras 3 pasadas; preserva la escritura en global `a`):**

```text
global a (int)
global c (char)
func_begin main:
    a = 14
    return 14
func_end main
```

### 6.2 TAC Optimizado de `prueba_opt.c` (Reducción de 41 a 14 instrucciones, −65.9%)

Todas las identidades algebraicas (`x + 0`, `y * 1`, `x * 0`, `a / 1`, `y − y`, `d − 0`), las ramas imposibles (`if (0)`), el código posterior a `return`, los saltos adyacentes a su etiqueta y las variables locales sin lectura fueron eliminados, reduciendo la función `calcular` a una sola operación:

```text
global resultado (int)
func_begin calcular:
    formal x (int)
    formal y (int)
    t8 = x + y
    return t8
func_end calcular
func_begin main:
    param 10
    param 20
    t11 = call calcular, 2
    resultado = t11
    return t11
func_end main
```

### 6.3 TAC Optimizado y Cuádruplos de `prueba_estres.c`

En el programa de prueba integral (85 instrucciones iniciales reducidas a 75, −11.8%), se evidencia la seguridad del optimizador: la función `escalar` se simplifica a `valor * 3.0`, mientras que en `main` se mantiene la lectura real de `totalGlobal` tras invocar `actualizarGlobal(5)` y se respetan los límites de bloque básico del ciclo `while` en la etiqueta `L3:`.

```text
global totalGlobal (int)
global factor (float)
func_begin actualizarGlobal:
    formal incremento (int)
    t1 = totalGlobal + incremento
    totalGlobal = t1
    return
func_end actualizarGlobal
func_begin factorial:
    formal n (int)
    local res (int)
    t2 = n <= 1
    ifFalse t2 goto L1
    res = 1
    goto L2
L1:
    t3 = n - 1
    param t3
    t4 = call factorial, 1
    t5 = n * t4
    res = t5
L2:
    return res
func_end factorial
func_begin escalar:
    formal valor (float)
    t7 = valor * 3.0
    return t7
func_end escalar
func_begin main:
    local i (int)
    local suma (int)
    local bandera (int)
    totalGlobal = 10
    param 5
    call actualizarGlobal, 1
    suma = totalGlobal
    factor = 3.5
    i = 1
    bandera = 0
L3:
    t9 = i <= 5
    t10 = !bandera
    t11 = t9 && t10
    ifFalse t11 goto L4
    t12 = i == 3
    t13 = i > 4
    t14 = t12 || t13
    ifFalse t14 goto L5
    param i
    call actualizarGlobal, 1
    goto L6
L5:
    # TODO: completar el resto del listado (el PDF original se corta aquí)
```

**Extracto de la Tabla de Cuádruplos Optimizada de `prueba_estres.c`** (instrucciones 1–29: globales y funciones auxiliares):

| # | Op | Arg1 | Arg2 | Resultado |
|---|---|---|---|---|
| 1 | `global` | int | - | `totalGlobal` |
| 2 | `global` | float | - | `factor` |
| 3 | `func_begin` | void | - | `actualizarGlobal` |
| 4 | `formal` | int | - | `incremento` |
| 5 | `+` | `totalGlobal` | `incremento` | `t1` |
| 6 | `=` | `t1` | - | `totalGlobal` |
| 7 | `return` | - | - | - |
| 8 | `func_end` | - | - | `actualizarGlobal` |
| 9 | `func_begin` | int | - | `factorial` |
| 10 | `formal` | int | - | `n` |
| 11 | `local` | int | - | `res` |
| 12 | `<=` | `n` | 1 | `t2` |
| 13 | `if_false` | `t2` | - | `L1` |
| 14 | `=` | 1 | - | `res` |
| 15 | `goto` | - | - | `L2` |
| 16 | `label` | - | - | `L1` |
| 17 | `-` | `n` | 1 | `t3` |
| 18 | `param` | `t3` | - | - |
| 19 | `call` | `factorial` | 1 | `t4` |
| 20 | `*` | `n` | `t4` | `t5` |
| 21 | `=` | `t5` | - | `res` |
| 22 | `label` | - | - | `L2` |
| 23 | `return` | `res` | - | - |
| 24 | `func_end` | - | - | `factorial` |
| 25 | `func_begin` | float | - | `escalar` |
| 26 | `formal` | float | - | `valor` |
| 27 | `*` | `valor` | 3.0 | `t7` |
| 28 | `return` | `t7` | - | - |
| 29 | `func_end` | - | - | `escalar` |

---

## 7. Pruebas y Resultados

Se diseñaron y ejecutaron cuatro archivos de prueba progresivos mediante el comando `python compilador.py <archivo.c>` (con soporte opcional para la bandera `--traza` para inspeccionar paso a paso la pila LR(1)). La siguiente tabla consolida los resultados obtenidos:

| Archivo | Escenario validado | Tokens | Semántico | TAC (Antes → Desp.) | Reducción |
|---|---|---|---|---|---|
| `prueba.c` | Declaraciones `int` / `char`, precedencia y plegado de constantes | 24 | 0 errores | 8 → 6 | −25.0% |
| `prueba_errores.c` | Detección de 6 errores semánticos de ámbito, tipos y firmas | Válido | 6 errores | Detenido | - |
| `prueba_opt.c` | Simplificación algebraica, ramas constantes, mirilla y locales muertas | Válido | 0 errores | 41 → 14 | −65.9% |
| `prueba_estres.c` | Recursividad, `while`, `if/else`, `float`, lógica y globales tras `call` | 221 | 0 errores | 85 → 75 | −11.8% |

### 7.1 Caso 1: Programa Base (`prueba.c`)

```c
int a;
char c;
int main() {
    a = 2 + 3 * 4;
    return a;
}
```

**Resultado:** Generó 24 tokens (incluyendo `$`), fue aceptado por el parser LR(1) respetando la precedencia de `*` sobre `+`, registró 3 símbolos sin errores y en la Etapa 5 aplicó 3 pasadas (2 plegados de constantes, 4 propagaciones y 2 temporales eliminados), pasando de 8 a 6 instrucciones (−25.0%).

### 7.2 Caso 2: Validación de Errores Semánticos (`prueba_errores.c`)

```c
int a;
int a;
int sumar(int x, float y) {
    return x;
}
int main() {
    float f;
    z = 10;
    a = 3.5;
    a = sumar(1);
    a = sumar(1, 2);
    return f;
}
```

**Resultado:** Superó las etapas léxica y sintáctica y detuvo la compilación en la Etapa 3 reportando exactamente los 6 errores semánticos esperados con línea y columna:

1. Redeclaración de `a` en ámbito global.
2. Uso de variable no declarada `z`.
3. Asignación incompatible de `float` a `int` en `a = 3.5`.
4. Número incorrecto de argumentos en `sumar(1)`.
5. Tipo de argumento inválido en `sumar(1, 2)`.
6. Tipo de retorno incompatible en `return f`.

### 7.3 Caso 3: Simplificación Algebraica y Código Muerto (`prueba_opt.c`)

```c
int resultado;
int calcular(int x, int y) {
    int a; int b; int c; int d; int e;
    a = x + 0;
    b = y * 1;
    c = x * 0;
    d = a / 1;
    e = y - y;
    d = d - 0;
    if (2 < 5) { d = d + b + c + e; }
    if (0) { d = 999; }
    return d;
    d = 123;
}
int main() {
    resultado = calcular(10, 20);
    return resultado;
}
```

**Resultado:** Activó las cinco técnicas del optimizador. En la primera versión del módulo redujo de 41 a 28 instrucciones (−31.7%, con 1 plegado, 8 simplificaciones algebraicas, 16 propagaciones, 2 saltos reducidos y 12 instrucciones muertas borradas). Al incorporar la regla de mirilla sobre saltos adyacentes y la eliminación de variables locales no leídas, la reducción alcanzó de 41 a 14 instrucciones (−65.9%).

### 7.4 Caso 4: Prueba Integral de Estrés (`prueba_estres.c`)

```c
int totalGlobal;
float factor;
void actualizarGlobal(int incremento) {
    totalGlobal = totalGlobal + incremento;
    return;
}
int factorial(int n) {
    int res;
    if (n <= 1) { res = 1; } else { res = n * factorial(n - 1); }
    return res;
}
float escalar(float valor) {
    float ajuste;
    ajuste = 2.0 * 1.5;
    return valor * ajuste + 0.0;
}
int main() {
    int i; int suma; int f; int bandera; float resultadoFloat;
    totalGlobal = 10;
    actualizarGlobal(5);
    suma = totalGlobal;
    factor = 3.5; i = 1; bandera = 0;
    while (i <= 5 && !bandera) {
        if (i == 3 || i > 4) { actualizarGlobal(i * 1); }
        else { suma = suma + i + 0; }
        i = i + 1;
    }
    f = factorial(4);
    totalGlobal = totalGlobal + (-f);
    resultadoFloat = escalar(factor);
    if (resultadoFloat > 5.0) { actualizarGlobal(1); }
    return totalGlobal + suma;
}
```

**Resultado:** Procesó 221 tokens, aceptó el árbol sintáctico con recursividad y estructuras anidadas, construyó la Tabla de Símbolos de 16 entradas con 0 errores y ejecutó 2 pasadas de optimización (1 plegado, 3 simplificaciones algebraicas, 7 propagaciones y 10 instrucciones muertas eliminadas), reduciendo de 85 a 75 instrucciones (−11.8%) sin alterar el comportamiento de variables globales ni de los ciclos.
