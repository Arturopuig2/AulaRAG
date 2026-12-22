import sqlite3
import re

db_path = 'data/aula_rag.db'
conn = sqlite3.connect(db_path)
c = conn.cursor()

# Process all valenciano topics in explanations
c.execute("SELECT id, text, easier_version, examples FROM explanations WHERE subject = 'valenciano'")
rows = c.fetchall()

def remove_references(text):
    if not text:
        return text
    t = text
    
    # Specific phrases
    t = re.sub(r'Segons la \*Gramàtica Valenciana Bàsica\* \(GVB\),?\s*', 'En valencià, ', t)
    t = re.sub(r'segons la \*Gramàtica Valenciana Bàsica\* \(GVB\),?\s*', 'en valencià, ', t)
    t = re.sub(r'Segons la \*Gramàtica Valenciana Bàsica\* \(GVB[^)]*\)(?: de l\'AVL)?,?\s*', 'En valencià, ', t)
    t = re.sub(r'segons la \*Gramàtica Valenciana Bàsica\* \(GVB[^)]*\)(?: de l\'AVL)?,?\s*', 'en valencià, ', t)
    t = re.sub(r'Segons la \*Gramàtica Valenciana Bàsica\* \(GVB[^)]*\)(?: de l\'Acadèmia Valenciana de la Llengua \(AVL\))?,?\s*', 'En valencià, ', t)
    t = re.sub(r'segons la \*Gramàtica Valenciana Bàsica\* \(GVB[^)]*\)(?: de l\'Acadèmia Valenciana de la Llengua \(AVL\))?,?\s*', 'en valencià, ', t)
    
    t = re.sub(r'La \*Gramàtica Valenciana Bàsica\* \(GVB[^)]*\)\s+establix\s+', 'En valencià, cal tindre en compte ', t)
    t = re.sub(r'La GVB establix que,\s*', '', t)
    t = re.sub(r'La GVB establix\s+', 'Cal seguir ', t)
    t = re.sub(r'la GVB ens dóna\s+', 'tenim ', t)
    t = re.sub(r'la GVB\s+\([^)]*\)\s+establix\s+', 'establim ', t)
    t = re.sub(r'La GVB\s+\([^)]*\)\s+arreplega\s+', 'Hi ha ', t)
    t = re.sub(r'Segons la GVB\s*\([^)]*\),?\s*', '', t)
    t = re.sub(r'Segons la GVB,?\s*', '', t)
    t = re.sub(r'segons la GVB\s*[^,\n)]*', '', t)
    t = re.sub(r'segons la GVB', '', t)
    
    t = re.sub(r'arreplegades en el Capítol \d+ de la \*Gramàtica Valenciana Bàsica\* \(GVB\)(?: de l\'AVL)?', 'regulars', t)
    t = re.sub(r'establides per la \*Gramàtica Valenciana Bàsica\* \(GVB[^)]*\)(?: de l\'AVL)?', 'establides per la normativa', t)
    t = re.sub(r'de la \*Gramàtica Valenciana Bàsica\* \(GVB[^)]*\)(?: de l\'AVL)?', 'de la normativa oficial', t)
    
    t = re.sub(r'Norma de la GVB \(distinció tl / tll\)', 'Distinció entre tl i tll', t)
    t = re.sub(r'Norma patrimonial valenciana de la GVB:', 'Norma patrimonial valenciana:', t)
    
    t = re.sub(r'Taula GVB pàg\.\s*\d+', 'Normativa valenciana', t)
    t = re.sub(r'Taula GVB', 'Normativa valenciana', t)
    
    # Generic parenthetical citations
    t = re.sub(r'\s*\(GVB[^)]*\)', '', t)
    t = re.sub(r'\s*\(AVL\)', '', t)
    t = re.sub(r'\s*\(secció \d+\.\d+\)', '', t)
    t = re.sub(r'\s*\(Capítol \d+\)', '', t)
    t = re.sub(r'\s*\(Capítols \d+(?:\s+i\s+\d+)?\)', '', t)
    t = re.sub(r'\s*\(seccions [^)]*\)', '', t)
    
    # Clean up phrases like "de l'Acadèmia Valenciana de la Llengua (AVL)"
    t = re.sub(r'de l\'Acadèmia Valenciana de la Llengua \(AVL\)', "oficials", t)
    t = re.sub(r'de l\'Acadèmia Valenciana de la Llengua', "oficials", t)
    t = re.sub(r'de l\'AVL', "oficials", t)
    t = re.sub(r'En valencià normatiu \(AVL\)', "En valencià", t)
    t = re.sub(r'la normativa oficial de l\'AVL', "la normativa oficial", t)
    t = re.sub(r'segons les normes de l\'AVL', "segons les normes oficials", t)
    
    # Capitalize sentence starts if replacement lowered or removed prefix
    t = re.sub(r'\n(\*\s+)([a-z])', lambda m: m.group(1) + m.group(2).upper(), t)
    t = re.sub(r'\n(\d+\.\s+)([a-z])', lambda m: m.group(1) + m.group(2).upper(), t)
    
    # Double spaces / trailing
    t = re.sub(r'  +', ' ', t)
    t = re.sub(r' ,', ',', t)
    t = re.sub(r' \.', '.', t)
    t = re.sub(r'\(\s+', '(', t)
    t = re.sub(r'\s+\)', ')', t)
    
    return t.strip()

updated_count = 0
for row_id, text, easier, examples in rows:
    new_text = remove_references(text)
    new_easier = remove_references(easier) if easier else easier
    new_examples = remove_references(examples) if examples else examples
    
    if new_text != text or new_easier != easier or new_examples != examples:
        c.execute("""
            UPDATE explanations 
            SET text = ?, easier_version = ?, examples = ?, updated_at = CURRENT_TIMESTAMP 
            WHERE id = ?
        """, (new_text, new_easier, new_examples, row_id))
        updated_count += 1
        print(f"Updated ID {row_id}")

conn.commit()
print(f"Total topics updated: {updated_count}")
