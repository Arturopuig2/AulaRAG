"""
AulaRAG Multi-Agent Architecture
================================
Implements specialized pedagogical agents per subject:
1. AgenteLengua (Spanish Language & RAE Grammar Expert)
2. AgenteValenciano (Valencian Language & Grammar Expert)
3. AgenteMatematicas (Math & Logical Reasoning Expert)
4. AgenteIngles (English Language & Vocabulary Expert)
5. AgenteAuditor (Quality & Orthographic Auditor)
6. RouterAgent (Directs student queries to the appropriate agent)
"""

import json
import os
import re
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
AGENTS_DIR = os.path.join(BASE_DIR, "agents")

def get_didactic_course_rules(grade: int = None) -> str:
    """Retorna las reglas didácticas de adaptación pedagógica desde agents/agente_didactico/reglas.txt según el curso (1º a 6º de Primaria)."""
    if not grade:
        return ""

    rules_path = os.path.join(AGENTS_DIR, "agente_didactico", "reglas.txt")
    if not os.path.exists(rules_path):
        return ""

    with open(rules_path, "r", encoding="utf-8") as f:
        content = f.read()

    if grade in [1, 2]:
        m = re.search(r'\[NIVEL_INICIAL_1_2\]\s*(.*?)(?=\n\s*\[|\Z)', content, re.DOTALL)
        return f"\n{m.group(1).strip()}\n" if m else ""
    elif grade in [3, 4]:
        m = re.search(r'\[NIVEL_INTERMEDIO_3_4\]\s*(.*?)(?=\n\s*\[|\Z)', content, re.DOTALL)
        return f"\n{m.group(1).strip()}\n" if m else ""
    elif grade in [5, 6]:
        m = re.search(r'\[NIVEL_AVANZADO_5_6\]\s*(.*?)(?=\n\s*\[|\Z)', content, re.DOTALL)
        return f"\n{m.group(1).strip()}\n" if m else ""

    return ""


class BaseAgent:
    def __init__(self, name: str, role_description: str, subject_code: str):
        self.name = name
        self.role_description = role_description
        self.subject_code = subject_code

    def get_system_prompt(self, base_rules: str, subject_rules: str, grade: int = None) -> str:
        course_rules = get_didactic_course_rules(grade)
        return f"""*** AGENTE ESPECIALISTA: {self.name.upper()} ***
Rol: {self.role_description}

{base_rules}

### REGLAS ESPECÍFICAS DE {self.name.upper()}:
{subject_rules}
{course_rules}
"""

class AgenteLengua(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Lengua Castellana",
            role_description="Experto en gramática RAE, ortografía estricta, acentuación y sintaxis para educación primaria.",
            subject_code="lengua"
        )

class AgenteValenciano(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Llengua Valenciana",
            role_description="Expert didàctic en llengua valenciana, ortografia, accentuació (oberta/tancada), pronoms febles i gramàtica de primària fonamentat en la Gramàtica Valenciana Bàsica (GVB) de l'AVL.",
            subject_code="valenciano"
        )

class AgenteMatematicas(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Matemáticas",
            role_description="Experto didáctico en razonamiento lógico, descomposición paso a paso y resolución de problemas.",
            subject_code="matematicas"
        )

class AgenteIngles(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Inglés (Primary English)",
            role_description="Tutor pedagógico experto en Inglés Primaria. COMBINA SIEMPRE Inglés y Español en todas las explicaciones ya que los alumnos son muy pequeños y se están iniciando en la lengua inglesa. Explica cada palabra o regla en inglés seguida inmediatamente de su apoyo/traducción en español.",
            subject_code="ingles"
        )

class AgenteAuditor:
    """Audits generated explanations to ensure 100% orthographic accuracy and format compliance."""
    @staticmethod
    def clean_latex_expressions(text: str) -> str:
        """Converts LaTeX mathematical delimiters and commands ($...$, \\text{}, \\frac{}{}, etc.) into clean human-readable Markdown text."""
        if not text or not isinstance(text, str):
            return text

        # Strip \text{...} -> ...
        text = re.sub(r"\\+text\{([^}]+)\}", r"\1", text)

        # Convert \frac{A}{B} -> (A) / (B) or A / B
        def replace_frac(m):
            num = m.group(1).strip()
            den = m.group(2).strip()
            num_str = f"({num})" if (" " in num or "+" in num or "-" in num) else num
            den_str = f"({den})" if (" " in den or "+" in den or "-" in den) else den
            return f"{num_str} / {den_str}"

        while r"\frac{" in text or "\\frac{" in text:
            new_text = re.sub(r"\\+frac\{([^{}]+)\}\{([^{}]+)\}", replace_frac, text)
            if new_text == text:
                break
            text = new_text

        # Clean LaTeX symbol commands
        text = re.sub(r"\\+rightarrow\b", "->", text)
        text = re.sub(r"\\+leftarrow\b", "<-", text)
        text = re.sub(r"\\+times\b", "x", text)
        text = re.sub(r"\\+cdot\b", "·", text)
        text = re.sub(r"\\+div\b", ":", text)
        text = re.sub(r"\\+le\b", "<=", text)
        text = re.sub(r"\\+ge\b", ">=", text)
        text = re.sub(r"\\+neq\b", "!=", text)
        text = re.sub(r"\\+approx\b", "≈", text)

        # Remove $$ ... $$ display math blocks
        text = re.sub(r"\$\$([^$]+)\$\$", r"\1", text, flags=re.DOTALL)

        # Remove inline $ ... $ blocks
        text = re.sub(r"\$([^$\n]+)\$", r"\1", text)

        return text.strip()

    @staticmethod
    def audit_and_clean(text: str, subject: str = "general") -> str:
        if not text:
            return text
        
        # Clean any raw LaTeX math formatting
        text = AgenteAuditor.clean_latex_expressions(text)

        # Clean section collisions like ---### into clean double newlines
        text = re.sub(r'---+\s*(#{1,6}\s*)', r'\n\n\1', text)
        text = re.sub(r'(#{1,6}\s*[^\n]+)', r'\n\1\n', text)
        
        # Normalize header levels: Ensure # Concepto or ## Concepto becomes ### Concepto
        text = re.sub(r'^#{1,6}\s*Concepto?\b', '### Concepto', text, flags=re.IGNORECASE | re.MULTILINE)
        text = re.sub(r'^#{1,6}\s*Explicaci[oó]n\s+y\s+Reglas\b', '### Explicación y Reglas', text, flags=re.IGNORECASE | re.MULTILINE)

        # Remove forbidden sections like "### En resumen", "### Resumen", "### Ejemplos"
        text = re.sub(r'\n#{1,6}\s*(?:En\s+resumen|Resumen|Ejemplos\s+pr[áa]cticos|Ejemplos).*?(?=\n#{1,6}\s*|\Z)', '', text, flags=re.IGNORECASE | re.DOTALL)
        
        # Remove leftover bracket tags
        text = re.sub(r'\[\s*(?:INCORRECTE|CORRECTE|INCORRECTO|CORRECTO)\s*\]', '', text, flags=re.IGNORECASE)
        
        # Strip any accidental theatrical greetings / child-talk intros
        text = re.sub(r'^\s*¡?Hola[^\n!.]*[!.]\s*', '', text, flags=re.IGNORECASE)
        text = re.sub(r'^\s*¡?Bienvenido[^\n!.]*[!.]\s*', '', text, flags=re.IGNORECASE)
        text = re.sub(r'^\s*¡?Pequeños exploradores[^\n!.]*[!.]\s*', '', text, flags=re.IGNORECASE)
        text = re.sub(r'^\s*Hoy vamos a descubrir[^\n!.]*[!.]\s*', '', text, flags=re.IGNORECASE)

        # Post-processing audit: Auto-correct common LLM phonetic hallucination (GA/GO/GU or GUE/GUI labeled as "fuerte")
        if subject.lower() in ["lengua", "spanish", "castellano"]:
            # Fix hallucinated "ga, go, gu ... sonido fuerte" -> "sonido suave"
            text = re.sub(r'(\b(?:ga|go|gu|gue|gui)\b[^.\n]*)(?:sonido\s+fuerte)', r'\1sonido suave', text, flags=re.IGNORECASE)
            text = re.sub(r'(sonido\s+fuerte)([^.\n]*\b(?:ga|go|gu|gue|gui)\b)', r'sonido suave\2', text, flags=re.IGNORECASE)
            # Fix hallucinated "sonar fuerte con la e o la i" when referring to gue/gui
            text = re.sub(r'(para que la\s+(?:letra\s+)?[\'"]?g[\'"]?\s+)(?:suene\s+fuerte|tenga un sonido fuerte|mantenga ese mismo sonido fuerte|mantenga su sonido fuerte)(\s+(?:delante de|con|cuando se junta con)\s+las vocales\s+[\'"]?[ei][\'"]?(?:\s+o\s+[\'"]?[ei][\'"]?)?)', r'\1mantenga su sonido suave\2', text, flags=re.IGNORECASE)
            text = re.sub(r'(ayudar a la\s+(?:letra\s+)?[\'"]?g[\'"]?\s+a\s+)(?:sonar|mantener su sonido)\s+fuerte', r'\1sonar suave', text, flags=re.IGNORECASE)
            text = re.sub(r'(permite que la\s+(?:letra\s+)?[\'"]?g[\'"]?\s+conserve su\s+)sonido fuerte', r'\1sonido suave', text, flags=re.IGNORECASE)
            text = re.sub(r'(mantiene este\s+)sonido fuerte', r'\1sonido suave', text, flags=re.IGNORECASE)
            text = re.sub(r'(El sonido\s+)fuerte(\s+de la G con A,\s*O,\s*U)', r'\1suave\2', text, flags=re.IGNORECASE)
            text = re.sub(r'(El sonido\s+)fuerte(\s+de la G con E,\s*I\s*\(y la U\))', r'\1suave\2', text, flags=re.IGNORECASE)
        elif subject.lower() in ["valenciano", "valencia"]:
            # Auto-correct oriental/non-GVB accents to official Valencian GVB standards (AVL)
            text = re.sub(r'\bcafè\b', 'café', text)
            text = re.sub(r'\bCafè\b', 'Café', text)
            text = re.sub(r'\banglès\b', 'anglés', text)
            text = re.sub(r'\bAnglès\b', 'Anglés', text)
            text = re.sub(r'\bfrancès\b', 'francés', text)
            text = re.sub(r'\bFrancès\b', 'Francés', text)
            text = re.sub(r'\binterès\b', 'interés', text)
            text = re.sub(r'\bInterès\b', 'Interés', text)
            text = re.sub(r'\bcòrrer\b', 'córrer', text)
            text = re.sub(r'\bCòrrer\b', 'Córrer', text)
            text = re.sub(r'\bconèixer\b', 'conéixer', text)
            text = re.sub(r'\bConèixer\b', 'Conéixer', text)
            text = re.sub(r'\bcrèixer\b', 'créixer', text)
            text = re.sub(r'\baprès\b', 'aprés', text)
            text = re.sub(r'\bcomprèn\b', 'comprén', text)
            text = re.sub(r'\bsorprès\b', 'sorprés', text)
            text = re.sub(r'\bestès\b', 'estés', text)
            text = re.sub(r'\bdepèn\b', 'depén', text)
            text = re.sub(r'\bmercès\b', 'mercés', text)
            text = re.sub(r'\bmerces\b', 'mercés', text)
            # Auto-correct non-valencian possessives to GVB standards
            text = re.sub(r'\bmeva\b', 'meua', text)
            text = re.sub(r'\bteva\b', 'teua', text)
            text = re.sub(r'\bseva\b', 'seua', text)
            text = re.sub(r'\bmeves\b', 'meues', text)
            text = re.sub(r'\bteves\b', 'teues', text)
            text = re.sub(r'\bseves\b', 'seues', text)
            # Numerals
            text = re.sub(r'\bdues-centes\b', 'dos-centes', text)
            text = re.sub(r'\bdues-cents\b', 'dos-cents', text)
            # Diacritics on verbs
            text = re.sub(r'\b(em|et|ens|us|li|els)\s+dona\b', r'\1 dóna', text)
            text = re.sub(r'\b(amics|pares|xiquets|ells)\s+venen\b', r'\1 vénen', text)
            # Finality per -> per a + inf
            for _v in [
                'jugar', 'dibuixar', 'llegir', 'estudiar', 'menjar', 'berenar', 'esmorzar',
                'arribar', 'anar', 'fer', 'aprendre', 'saber', 'parlar', 'escriure',
                'córrer', 'visitar', 'veure', 'intercanviar', 'indicar', 'descartar',
                'iniciar', 'decidir', 'crear', 'modificar', 'formar', 'marcar',
                'deduir', 'identificar', 'referir', 'evitar', 'determinar', 'resoldre',
                'treballar', 'concordar', 'reflectir', 'pintar', 'viatjar', 'penjar',
                'esborrar', 'protegir-se', 'preguntar', 'recordar', 'accentuar',
                'expressar', 'aconseguir', 'comprendre', 'entendre', 'diferenciar-la',
                'distingir', 'mostrar', 'analitzar', 'comptar'
            ]:
                text = re.sub(r'(?<!\ba\s)\bper\s+' + re.escape(_v) + r'\b', 'per a ' + _v, text)
                text = re.sub(r'\bPer\s+' + re.escape(_v) + r'\b', 'Per a ' + _v, text)
        elif subject.lower() in ["ingles", "english"]:
            # Ensure English questions in quotes, bold or code do not carry inverted question marks
            text = re.sub(r'([\"\'\*])¿([A-Za-z\s\']+\?)', r'\1\2', text)

        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

class AgenteSeguridad(BaseAgent):
    """Specialized Security, Anti-Injection, and Child Safety Agent."""
    def __init__(self):
        super().__init__(
            name="AgenteSeguridad",
            role_description="Guardián de Seguridad Web, Sanitización Anti-XSS/SQLi y Protección Infantil",
            subject_code="seguridad"
        )

    def audit_input(self, text: str) -> tuple[bool, str]:
        from .security import sanitize_input_text, audit_child_safety_and_pii
        clean_text = sanitize_input_text(text)
        is_safe, final_text = audit_child_safety_and_pii(clean_text)
        return is_safe, final_text

    def audit_output(self, text: str) -> str:
        from .security import sanitize_markdown_output
        return sanitize_markdown_output(text)

class AgenteDidactico(BaseAgent):
    """Specialized Agent for Primary Course Level Adaptation (1º to 6º de Primaria)."""
    def __init__(self):
        super().__init__(
            name="AgenteDidactico",
            role_description="Especialista en Adaptación Didáctica y Complejidad Psicoevolutiva por Curso",
            subject_code="didactico"
        )

    def get_course_rules(self, grade: int) -> str:
        return get_didactic_course_rules(grade)

class RouterAgent:
    """Orchestrates agent selection based on the user's selected subject."""
    def __init__(self):
        self.agents = {
            "lengua": AgenteLengua(),
            "valenciano": AgenteValenciano(),
            "matematicas": AgenteMatematicas(),
            "ingles": AgenteIngles()
        }
        self.security_agent = AgenteSeguridad()
        self.didactic_agent = AgenteDidactico()

    def get_agent(self, subject: str) -> BaseAgent:
        norm_subj = subject.lower().strip()
        if "valenc" in norm_subj:
            return self.agents["valenciano"]
        elif "lengua" in norm_subj or "castellano" in norm_subj or "lect" in norm_subj:
            return self.agents["lengua"]
        elif "mate" in norm_subj:
            return self.agents["matematicas"]
        elif "ingl" in norm_subj or "english" in norm_subj:
            return self.agents["ingles"]
        return self.agents["lengua"]

# Global router instance
router = RouterAgent()
