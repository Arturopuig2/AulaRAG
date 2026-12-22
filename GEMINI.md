# Reglas y Memoria del Proyecto AulaRAG

## 1. Solución al error "403 Forbidden: not allowed by policy" en Gemini
- **Causa raíz:** Este error NO es un problema de saldo ni de la cuenta de Google del usuario. Ocurre cuando el servidor `uvicorn` o scripts de Python se inician dentro del entorno de sandbox de la terminal del asistente, donde el proxy local de red intercepta y bloquea las llamadas salientes a `generativelanguage.googleapis.com`.
- **Solución obligatoria:**
  1. Si se inicia el servidor o se prueba la API mediante herramientas del asistente, ejecutar SIEMPRE con `BypassSandbox: true` y `IsDaemon: true`.
  2. Recordar al usuario que su script oficial para arrancar el servidor en su terminal de macOS es `./run.sh`.
  3. La clave de API actual en `.env` (`AIzaSyDQ...`) y su modelo (`gemini-2.5-flash`) están verificados y funcionan al 100%.

## 2. Rigor Fonético y Ortográfico RAE (Educación Primaria)
- **La letra G, GU y J:**
  - **Sonido suave (/g/):** GA, GO, GU y GUE, GUI (con U muda) son SIEMPRE sonido suave. NUNCA decir que son sonido fuerte. Con diéresis: GÜE, GÜI (cuando la U se pronuncia).
  - **Sonido fuerte (/x/):** GE, GI y JA, JE, JI, JO, JU son sonido fuerte (igual que la J).
- **La letra R y el dígrafo RR:**
  - **Sonido suave (/ɾ/):** entre vocales (*pera, caro*), al final de sílaba o de palabra (*árbol, comer*), y en grupos trabados (*brazo, tren*).
  - **Sonido fuerte (/r/):** al principio de palabra (*rana*), entre vocales con doble RR (*perro*), y tras consonantes L, N, S con una sola R (*alrededor, sonrisa, Israel*). NUNCA escribir RR al principio ni tras consonante.

## 3. Estructura Obligatoria de Lecciones Teóricas
- Toda explicación teórica (tanto Estándar como Versión Fácil) debe estructurarse ÚNICAMENTE en dos encabezados:
  1. `### Concepto`
  2. `### Explicación y Reglas`
- PROHIBIDO añadir apartados de resumen (`### Resumen`, `### En resumen`), conclusiones o preguntas tipo test.
- El `AgenteAuditor` en `app/multi_agent_system.py` audita y limpia automáticamente estas desviaciones.

## 4. Visibilidad de Contenidos en Pizarra / Chat
- El modelo `Explanation` incluye los selectores booleanos `show_theory`, `show_easier`, `show_examples`.
- Si alguno está desmarcado (`false`), el botón correspondiente en la pizarra digital o el chat (`📖 Teoría`, `💡 Más fácil`, `📝 Ejemplo`) no se mostrará al alumno.

## 5. Agente Especialista en Valencià y Gramàtica Valenciana Bàsica (GVB)
- **Documento oficial de referencia:** *Gramàtica Valenciana Bàsica* (GVB), publicada por la Acadèmia Valenciana de la Llengua (AVL, 2016).
- **Archivo de referencia:** `data/source_files/valenciano/GVB_Gramatica_Valenciana_Basica.pdf`.
- **Reglas del agente:** `agents/agente_valenciano/reglas.txt` y `agents/agente_valenciano/SKILL.md`.
- Toda explicación teórica, ejemplo o consulta de Valencià debe seguir de forma estricta las directrices ortológicas, ortográficas (dièresi, apòstrof, guionet, acentuación diacrítica oficial) y morfosintácticas (pronombres débiles, posesivos, demostrativos, conjugación verbal) establecidas por la GVB de la AVL.

## 6. Agente Especialista en Inglés y Manual de Gramática Nivel Elementary
- **Documento oficial de referencia:** *Gramática de Inglés Nivel Elementary* (43 páginas).
- **Archivo de referencia:** `data/source_files/ingles/Gramatica_Ingles_Elementary.pdf`.
- **Reglas del agente:** `agents/agente_ingles/reglas.txt` y `agents/agente_ingles/SKILL.md`.
- Toda explicación teórica, ejemplo o contenido de Lengua Inglesa debe seguir de forma rigurosa las directrices pedagógicas y gramaticales de este manual de nivel elemental (morfología de sustantivos, pronombres, determinantes y cuantificadores, adjetivos y comparativos/superlativos, adverbios, orden oracional, tiempos verbales Present Simple/Continuous, Past Simple/Continuous, Present Perfect, verbos modales, preposiciones y voz pasiva elemental).
- Metodología bilingüe obligatoria: explicaciones en castellano para facilitar la comprensión en Primaria, con términos, patrones y oraciones en inglés en negrita o cursiva, siempre seguidos de su traducción o apoyo en español entre paréntesis.

## 7. Agente Especialista en Matemáticas y Manual "Ayuda a tus hijos con las matemáticas"
- **Documento oficial de referencia:** *Ayuda a tus hijos con las matemáticas* (Carol Vorderman / DK, 256 páginas).
- **Archivos de referencia:** `data/source_files/matematicas/ayuda-a-tus-hijos-con-las-matematicas.pdf` y sus 5 bloques RAG:
  1. `ayuda_matematicas_01_numeros.pdf`
  2. `ayuda_matematicas_02_geometria.pdf`
  3. `ayuda_matematicas_03_medida_trigonometria.pdf`
  4. `ayuda_matematicas_04_algebra.pdf`
  5. `ayuda_matematicas_05_estadistica_probabilidad.pdf`
- **Reglas del agente:** `agents/agente_matematicas/reglas.txt` y `agents/agente_matematicas/SKILL.md`.
- Toda explicación teórica, ejemplo o procedimiento de Matemáticas debe seguir la metodología visual e intuitiva del manual (recta numérica para sumas/restas y negativos; matrices y rejilla para productos; reparto y agrupamiento para división; modelo de barras para fracciones y porcentajes; tabla de valor posicional; escala de probabilidad y regla de Laplace).
- Prohibición estricta de código LaTeX ($...$, \times, \div, \frac{}{}) en favor de texto plano didáctico y Markdown estándar.
- Estructura obligatoria única: `### Concepto` y `### Explicación y Reglas`.



