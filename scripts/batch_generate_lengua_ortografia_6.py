import os
import sys
import json
import asyncio
import time

# Ensure project root is in sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app.database import SessionLocal
from app.models import Explanation
from app.routers.admin import generate_explanation_section_ai, _generate_identifier

async def process_all():
    db = SessionLocal()
    try:
        exps = db.query(Explanation).filter(
            Explanation.subject == 'lengua',
            Explanation.grade == 6,
            Explanation.bloque == 'Ortografía'
        ).order_by(Explanation.id).all()

        total = len(exps)
        print(f"=== INICIANDO GENERACIÓN BATCH: Lengua 6º Primaria - Bloque Ortografía ({total} temas) ===")

        for idx, exp in enumerate(exps, 1):
            print(f"\n[{idx}/{total}] Procesando ID {exp.id}: '{exp.contenido}'...")
            t0 = time.time()

            # 1. Generar Texto de Teoría Principal con IA (agente Lengua + normativa RAE)
            text_payload = {
                "subject": "lengua",
                "grade": 6,
                "bloque": exp.bloque,
                "contenido": exp.contenido,
                "section": "text"
            }
            try:
                res_text = await generate_explanation_section_ai(text_payload)
                generated_text = res_text.get("result", "")
                if not generated_text:
                    raise ValueError("El resultado de texto generado está vacío")
            except Exception as e:
                print(f"  [ERROR] Falló generación de texto para '{exp.contenido}': {e}")
                continue

            # 2. Generar Ejemplos Prácticos con IA
            examples_payload = {
                "subject": "lengua",
                "grade": 6,
                "bloque": exp.bloque,
                "contenido": exp.contenido,
                "section": "examples"
            }
            try:
                res_ex = await generate_explanation_section_ai(examples_payload)
                generated_examples = res_ex.get("result", [])
                if not isinstance(generated_examples, list):
                    if isinstance(generated_examples, str):
                        generated_examples = [x.strip() for x in generated_examples.split("\n") if x.strip()]
                    else:
                        generated_examples = []
            except Exception as e:
                print(f"  [ERROR] Falló generación de ejemplos para '{exp.contenido}': {e}")
                generated_examples = []

            # 3. Guardar en Base de Datos
            exp.text = generated_text
            exp.examples = json.dumps(generated_examples, ensure_ascii=False)
            exp.is_verified = False  # Instrucción expresa: No considerar VERIFICADO
            
            if not exp.identifier:
                exp.identifier = _generate_identifier("E", exp.subject, exp.grade, exp.dificultad or "normal", db)

            db.commit()
            elapsed = time.time() - t0
            print(f"  ✓ Completado en {elapsed:.2f}s | Identificador: {exp.identifier} | is_verified: {exp.is_verified}")
            print(f"    - Teoría ({len(generated_text)} caracteres): {generated_text[:90].replace(chr(10), ' ')}...")
            print(f"    - Ejemplos ({len(generated_examples)} items): {generated_examples[0] if generated_examples else 'Ninguno'}")

        print(f"\n=== PROCESO BATCH FINALIZADO CON ÉXITO ===")

    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(process_all())
