# -*- coding: utf-8 -*-
import os
import sys
import json
import time
import sqlite3
from datetime import datetime
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv("/Users/arturo/Desktop/Aula_RAG/AulaRAG/.env", override=True)
api_key = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

sys.path.insert(0, "/Users/arturo/Desktop/Aula_RAG/AulaRAG")
from app.multi_agent_system import AgenteAuditor

# Load file cache
with open("/Users/arturo/Desktop/Aula_RAG/AulaRAG/data/gemini_file_cache.json", "r", encoding="utf-8") as f:
    cache = json.load(f)

def get_block_pdf(bloque: str, contenido: str) -> str:
    b = bloque.lower()
    c = contenido.lower()
    if "geometr" in b or any(w in c for w in ["ángulo", "angulo", "recta", "triáng", "triang", "cuadril", "polígon", "poligon", "circunf", "círcul", "figura", "cuerpo", "volumen", "plano", "simetr", "traslac"]):
        return cache.get("matematicas_ayuda_matematicas_02_geometria.pdf")
    elif "medida" in b or any(w in c for w in ["longitud", "metro", "kilo", "litro", "peso", "masa", "capacidad", "tiempo", "hora", "dinero", "euro", "moneda"]):
        return cache.get("matematicas_ayuda_matematicas_03_medida_trigonometria.pdf")
    elif "estadíst" in b or "probabil" in b or any(w in c for w in ["gráfico", "grafico", "azar", "frecuencia", "media", "mediana", "moda", "seguro", "imposible"]):
        return cache.get("matematicas_ayuda_matematicas_05_estadistica_probabilidad.pdf")
    elif any(w in c for w in ["álgebra", "algebra", "ecuaci", "incógnita", "patrón", "patron", "serie", "secuencia"]):
        return cache.get("matematicas_ayuda_matematicas_04_algebra.pdf")
    else:
        return cache.get("matematicas_ayuda_matematicas_01_numeros.pdf")

conn = sqlite3.connect("/Users/arturo/Desktop/Aula_RAG/AulaRAG/data/aula_rag.db")
cursor = conn.cursor()

query = """
SELECT id, grade, bloque, contenido 
FROM explanations 
WHERE subject = 'matematicas' 
  AND (
      text NOT LIKE '%### Concepto%' 
      OR text LIKE '%En esta lección del bloque%' 
      OR text LIKE '%En nuestro sistema de numeración decimal, diez unidades forman una%'
      OR text LIKE '%#### 1. ¿Qué es la Longitud?%'
      OR text LIKE '%#### 1. Orientación Espacial%'
      OR text LIKE '%# Calcular contornos%'
      OR text LIKE '%## Circunferencias y rectas%'
  )
ORDER BY grade, bloque, id
"""

cursor.execute(query)
topics = cursor.fetchall()
total = len(topics)
print(f"Total topics to improve: {total}")

for idx, (t_id, grade, bloque, contenido) in enumerate(topics, 1):
    file_uri = get_block_pdf(bloque, contenido)
    print(f"[{idx}/{total}] (ID {t_id}) {grade}º Primaria | {bloque} | {contenido}")

    prompt = f"""Eres un docente experto en didáctica de matemáticas de Primaria y tu referencia oficial es "Ayuda a tus hijos con las matemáticas" (Carol Vorderman / DK).

Genera el contenido educativo para el siguiente tema de Educación Primaria:
- Asignatura: Matemáticas
- Curso: {grade}º de Primaria
- Bloque: {bloque}
- Tema: {contenido}

REGLAS PEDAGÓGICAS Y DE FORMATO ESTRICTAS:
1. ESTRUCTURA OBLIGATORIA DEL CAMPO 'text':
   Debe tener EXCLUSIVAMENTE estos dos encabezados de nivel 3:
   ### Concepto
   (Explicación concisa y clara del concepto matemático adaptado a {grade}º de Primaria)

   ### Explicación y Reglas
   (Explicación detallada, pasos ordenados numerados 1., 2., 3., modelos visuales canónicos de la obra como recta numérica, matrices, método de rejilla, modelo de barras para fracciones, tablas de valor posicional o escalas métricas y de probabilidad según corresponda)

   PROHIBIDO TOTALMENTE incluir '### Resumen', 'En resumen', conclusiones o preguntas/tests.

2. VERSIÓN FÁCIL ('easier_version'):
   También debe tener EXCLUSIVAMENTE los dos encabezados:
   ### Concepto
   ### Explicación y Reglas
   Con explicaciones aún más sencillas, intuitivas y ejemplos visuales cotidianos.

3. EJEMPLOS ('examples'):
   Una lista JSON de 2 o 3 ejemplos prácticos desglosados paso a paso con el formato:
   [
     {{
       "title": "Ejemplo 1...",
       "enunciado": "...",
       "pasos": ["Paso 1: ...", "Paso 2: ..."],
       "resultado": "..."
     }}
   ]

4. PROHIBICIÓN TOTAL DE LATEX:
   Nunca uses $...$, \\times, \\div, \\frac, etc. Todas las operaciones y fórmulas deben escribirse en texto plano claro y Markdown estándar (por ejemplo: 12 x 4 = 48, 3/4 de 20 = 15, Media = Suma de datos / Número de datos).

Devuelve tu respuesta ÚNICAMENTE como un objeto JSON válido con las claves: "text", "easier_version", "examples".
"""

    success = False
    retries = 3
    while retries > 0 and not success:
        try:
            contents = []
            if file_uri:
                contents.append(types.Part(file_data=types.FileData(file_uri=file_uri, mime_type="application/pdf")))
            contents.append(types.Part(text=prompt))

            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=contents,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.2
                )
            )

            data = json.loads(response.text)
            raw_text = data.get("text", "")
            if isinstance(raw_text, dict):
                c = raw_text.get("Concepto", raw_text.get("concepto", ""))
                e = raw_text.get("Explicación y Reglas", raw_text.get("Explicacion y Reglas", raw_text.get("explicacion_y_reglas", "")))
                raw_text = f"### Concepto\n\n{c}\n\n### Explicación y Reglas\n\n{e}"
            clean_text = AgenteAuditor.audit_and_clean(str(raw_text), subject="matematicas")

            raw_easier = data.get("easier_version", "")
            if isinstance(raw_easier, dict):
                c = raw_easier.get("Concepto", raw_easier.get("concepto", ""))
                e = raw_easier.get("Explicación y Reglas", raw_easier.get("Explicacion y Reglas", raw_easier.get("explicacion_y_reglas", "")))
                raw_easier = f"### Concepto\n\n{c}\n\n### Explicación y Reglas\n\n{e}"
            clean_easier = AgenteAuditor.audit_and_clean(str(raw_easier), subject="matematicas")

            examples_obj = data.get("examples", [])
            examples_str = json.dumps(examples_obj, ensure_ascii=False) if isinstance(examples_obj, list) else str(examples_obj)

            if "### Concepto" not in clean_text or "### Explicación y Reglas" not in clean_text:
                raise ValueError("Generated text missing mandatory headers")

            now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                UPDATE explanations
                SET text = ?,
                    easier_version = ?,
                    examples = ?,
                    show_theory = 1,
                    show_easier = 1,
                    show_examples = 1,
                    is_verified = 1,
                    updated_at = ?
                WHERE id = ?
            """, (clean_text, clean_easier, examples_str, now_str, t_id))
            conn.commit()
            success = True
            print(f"  -> OK (Saved {len(clean_text)} chars)")
        except Exception as e:
            retries -= 1
            print(f"  -> Error: {e}. Retrying ({retries} left)...")
            time.sleep(3)

print("Batch math improvement completed successfully!")
conn.close()
