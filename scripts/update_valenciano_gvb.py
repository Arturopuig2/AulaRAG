import sqlite3
import re

db_path = 'data/aula_rag.db'
conn = sqlite3.connect(db_path)
c = conn.cursor()

# 1. Update specific topics first
specific_updates = {
    616: """### Concepte

Els possessius són paraules que indiquen de qui és una cosa o a qui pertany. Segons la *Gramàtica Valenciana Bàsica* (GVB, Capítol 21) de l'AVL, concorden en gènere i nombre amb la cosa posseïda.

### Explicació i regles

Els possessius ens ajuden a saber qui és el propietari d'un objecte, un animal o la relació amb una persona.

*   **Si la cosa és meua (1a persona, un sol posseïdor):**
    *   *Este és el meu cotxe.* (masculí singular)
    *   *Esta és la meua pilota.* (femení singular)
    *   *Estos són els meus llibres.* (masculí plural)
    *   *Estes són les meues joguines.* (femení plural)

*   **Si la cosa és teua (2a persona, un sol posseïdor):**
    *   *Este és el teu gos.* (masculí singular)
    *   *Esta és la teua motxilla.* (femení singular)
    *   *Estos són els teus colors.* (masculí plural)
    *   *Estes són les teues sabates.* (femení plural)

*   **Si la cosa és d'ell o d'ella (3a persona, un sol posseïdor):**
    *   *Este és el seu llapis.* (masculí singular)
    *   *Esta és la seua goma.* (femení singular)
    *   *Estos són els seus amics.* (masculí plural)
    *   *Estes són les seues flors.* (femení plural)

*   **Si la cosa és de tots nosaltres (1a persona, diversos posseïdors):**
    *   *Este és el nostre pati.* (masculí singular)
    *   *Esta és la nostra classe.* (femení singular)
    *   *Estos són els nostres jocs.* (masculí plural)
    *   *Estes són les nostres mestres.* (femení plural)

*   **Si la cosa és de tots vosaltres (2a persona, diversos posseïdors):**
    *   *Este és el vostre llibre.* (masculí singular)
    *   *Esta és la vostra taula.* (femení singular)
    *   *Estos són els vostres dibuixos.* (masculí plural)
    *   *Estes són les vostres cadires.* (femení plural)

*   **Si la cosa és d'ells o d'elles (3a persona, diversos posseïdors):**
    *   *Este és el seu gat.* (masculí singular)
    *   *Esta és la seua casa.* (femení singular)
    *   *Estos són els seus pares.* (masculí plural)
    *   *Estes són les seues bicicletes.* (femení plural)""",

    680: """### Concepte

El verb és una paraula que expressa accions, estats o processos. Cada forma verbal està constituïda per dos elements bàsics: l'arrel (o lexema), que conté el significat lèxic fonamental, i la desinència (o morfema flexiu), que aporta la informació gramatical de persona, nombre, temps i mode.

### Explicació i regles

Segons la *Gramàtica Valenciana Bàsica* (GVB, Capítol 39), els verbs s'estructuren en dos components principals:

*   **1. L'arrel del verb:**
    *   És la part que aporta el significat bàsic de l'acció o estat i generalment es manté fixa en els verbs regulars.
    *   Per a obtindre l'arrel d'un verb, prenem el seu infinitiu (-ar, -er, -re, -ir) i en suprimim la terminació de la conjugació:
        *   *cantar* → arrel: **cant-**
        *   *batre* → arrel: **bat-**
        *   *dormir* → arrel: **dorm-**
        *   *parlar* → arrel: **parl-**
        *   *estudiar* → arrel: **estudi-**

*   **2. La desinència del verb:**
    *   És la part que s'afig al final de l'arrel per a flexionar el verb.
    *   Aporta tota la informació gramatical necessària:
        *   **Persona:** 1a (jo, nosaltres), 2a (tu, vosaltres) o 3a (ell/ella, ells/elles).
        *   **Nombre:** singular (una persona) o plural (més d'una).
        *   **Temps:** present (ara), passat (abans) o futur (després).
        *   **Mode:** indicatiu (fets reals), subjuntiu (desitjos, dubtes) o imperatiu (ordres).
    *   **Exemples de desinències en valencià:**
        *   En el verb *cante*, l'arrel és **cant-** i la desinència és **-e**. Ens indica 1a persona del singular (jo) en present d'indicatiu.
        *   En el verb *cantaves*, l'arrel és **cant-** i la desinència és **-aves**. Ens indica 2a persona del singular (tu) en pretèrit imperfet.
        *   En el verb *cantarem*, l'arrel és **cant-** i la desinència és **-arem**. Ens indica 1a persona del plural (nosaltres) en futur.

*   **3. Combinació d'arrel i desinència en l'oració:**
    *   L'arrel aporta la idea de l'acció i la desinència situa qui la fa i quan es produïx.
    *   Exemple amb el verb *parlar* (arrel: **parl-**):
        *   *Jo parle:* desinència **-e** (1a persona singular, present).
        *   *Tu parles:* desinència **-es** (2a persona singular, present).
        *   *Nosaltres parlàvem:* desinència **-àvem** (1a persona plural, passat).
        *   *Ells parlaran:* desinència **-aran** (3a persona plural, futur).""",

    690: """### Concepte

Els pronoms febles són formes àtones que acompanyen el verb. Segons la *Gramàtica Valenciana Bàsica* (GVB, Capítols 26 i 27) de l'AVL, estos pronoms s'enllacen amb el verb mitjançant l'apostrofació o el guionet, i quan es combinen entre ells adopten formes específiques genuïnes del valencià estàndard.

### Explicació i regles

La GVB establix les regles següents per a l'enllaç i la combinació dels pronoms febles:

*   **1. Apostrofació davant del verb (pronoms proclítics, GVB 26.4):**
    *   Davant de verbs que comencen per vocal o *h* muda, s'apostrofen els pronoms febles:
        *   *em → m'* (*m'escolta*), *et → t'* (*t'avisa*), *es → s'* (*s'apaga*).
        *   *el → l'* (*l'obri*), *la → l'* (*l'agafa* davant de vocal o *h*, excepte davant de *i, u* àtones: *la imita, la universitat*).
        *   *en → n'* (*n'arriben dos*).

*   **2. Enllaç darrere del verb (pronoms enclítics, GVB 26.4):**
    *   Darrere de verb acabat en consonant o diftong: s'unixen amb un guionet:
        *   *Doneu-me el llibre*, *Voleu-vos asseure?*, *Sent-ho bé*.
    *   Darrere de verb acabat en vocal (que no siga diftong): s'apostrofa la forma reduïda:
        *   *Mira'm*, *Porta'l*, *Obrí'ls*, *Dóna'ns-el*.

*   **3. Combinacions dobles genuïnes en valencià (Taula GVB pàg. 192):**
    *   **Complement Indirecte (*li*) + Complement Directe (*el, la, els, les, ho*):**
        *   *li + el = li'l* davant de consonant (*li'l porte*) o *li l'* davant de vocal (*li l'envie*). Darrere del verb: *-li'l* (*dóna-li'l*).
        *   *li + la = li la* (*li la done*). Darrere del verb: *-li-la* (*dóna-li-la*).
        *   *li + els = li'ls* (*li'ls compre*). Darrere del verb: *-li'ls* (*torna-li'ls*).
        *   *li + les = li les* (*li les prepare*). Darrere del verb: *-li-les* (*prepara-li-les*).
        *   *li + ho = li ho* (*li ho recorde*). Darrere del verb: *-li-ho* (*dis-li-ho*).
        *   *li + en = li'n* (*li'n regale dos*). Darrere del verb: *-li'n* (*regala-li'n*).
    *   **Combinacions amb CI plural (*els*):**
        *   *els el, els la, els els, els les, els ho, els en, els hi* (*els el porte*, *els la demane*).
    *   **Prohibició normativa expressa:**
        *   En valencià és completament incorrecte emprar les formes orientals *l'hi, la hi, els hi, les hi* en compte de les formes normatives pròpies *li'l, li la, li'ls, li les*.
        *   La combinació *l'hi* o *la hi* només és vàlida quan combina un CD determinat amb el pronom locatiu *hi* (*porta el llibre a la biblioteca → porta-l'hi*; *porta la bossa a classe → porta-la-hi*), mai per a indicar persona (CI).""",

    944: """### Concepte

L'accent diacrític és un accent gràfic que s'utilitza per a distingir parelles de paraules que tenen la mateixa grafia (s'escriuen igual) però tenen significats diferents i solen pertànyer a categories gramaticals diferents. Segons la *Gramàtica Valenciana Bàsica* (GVB, Secció 7.7) de l'Acadèmia Valenciana de la Llengua (AVL), en valencià es mantenen oficialment 25 parelles de paraules amb accent diacrític.

### Explicació i regles

La GVB establix que, com a norma general, els monosíl·labs no porten accent. L'accent diacrític és una excepció a esta norma per a evitar confusions i mantindre la claredat del text.

A continuació es presenten les principals parelles diacrítiques oficials de l'AVL (GVB 7.7):

*   **bé / be:**
    *   **bé** (adverbi de manera o substantiu 'riquesa', 'bondat'): *Ho has fet molt bé.* / *Lluitarem pel bé comú.*
    *   **be** (substantiu 'corder' o nom de la lletra 'b'): *El be pastura al prat.* / *S'escriu amb be alta.*
*   **bóta / bota:**
    *   **bóta** (substantiu 'recipient per a guardar vi'): *Vam omplir la bóta de vi.*
    *   **bota** (substantiu 'calcer alt' o forma del verb *botar*): *Posa't les botes d'aigua.* / *El xiquet bota molt alt.*
*   **déu / deu:**
    *   **déu** (substantiu 'divinitat'): *Els antics grecs creien en molts déus.*
    *   **deu** (numeral 10, font d'aigua o forma del verb *deure*): *Tinc deu anys.* / *Em deu un favor.* / *Una deu d'aigua clara.*
*   **dóna / dona:**
    *   **dóna** (forma del verb *donar*): *Dóna-li este llibre a la mestra.*
    *   **dona** (substantiu 'persona de sexe femení'): *Aquella dona és una científica reconeguda.*
*   **és / es:**
    *   **és** (forma del verb *ser*): *El meu germà és mestre.*
    *   **es** (pronom feble): *Joan es renta les mans.*
*   **féu / feu:**
    *   **féu** (passat simple del verb *fer*): *Ell féu tots els deures ahir.*
    *   **feu** (present o imperatiu del verb *fer*, o 'domini feudal'): *Feu silenci a la biblioteca.*
*   **fóra / fora:**
    *   **fóra** (forma de subjuntiu/condicional del verb *ser*): *Si jo fóra tu, aniria a la festa.*
    *   **fora** (adverbi de lloc 'exterior'): *El gos s'ha quedat fora de casa.*
*   **mà / ma:**
    *   **mà** (substantiu 'extremitat del braç'): *Agafa'm fort de la mà.*
    *   **ma** (possessiu àton femení): *Ma mare ha arribat de treballar.*
*   **més / mes:**
    *   **més** (adverbi o quantitatiu): *Vull llegir més pàgines.*
    *   **mes** (substantiu 'part de l'any' o conjunció 'però'): *El mes de maig té 31 dies.*
*   **mèu / meu:**
    *   **mèu** (substantiu 'crit o miol del gat'): *El gat va fer un mèu estrany.*
    *   **meu** (possessiu tònic masculí): *Este és el meu quadern.*
*   **mòlt / molt:**
    *   **mòlt** (participi del verb *moldre*): *M'agrada l'olor del café mòlt.*
    *   **molt** (adverbi o quantitatiu): *Fa molt de fred este matí.*
*   **món / mon:**
    *   **món** (substantiu 'univers, planeta Terra'): *Viatjarem per tot el món.*
    *   **mon** (possessiu àton masculí): *Mon pare és mestre d'escola.*
*   **móra / mora:**
    *   **móra** (substantiu 'fruita de la barça o de la morera'): *Hem collit un cistell ple de móres.*
    *   **mora** (adjectiu/substantiu 'sarraí'): *Una llegenda de l'època mora.*
*   **nét / net:**
    *   **nét, néta** (substantiu 'fill o filla del fill'): *El meu avi té un nét molt menut.*
    *   **net, neta** (adjectiu 'sense brutícia'): *La classe ha quedat ben neta.*
*   **nós / nos:**
    *   **nós** (pronom personal majestàtic): *Nós, el rei Jaume I.*
    *   **nos** (pronom feble àton): *Porteu-nos el joc, per favor.*
*   **ós / os:**
    *   **ós, óssa** (substantiu 'animal mamífer plantígrad'): *L'ós bru viu als Pirineus.*
    *   **os, ossos** (substantiu 'peça dura de l'esquelet'): *El gos rosega un os.*
*   **pèl / pel:**
    *   **pèl** (substantiu 'filament que naix en la pell'): *El gat té el pèl molt suau.*
    *   **pel** (contracció de la preposició *per* + l'article *el*): *Passegem pel parc.*
*   **què / que:**
    *   **què** (pronom interrogatiu o relatiu precedit de preposició): *Què mengem hui?* / *La casa de què em vas parlar.*
    *   **que** (conjunció o pronom relatiu àton): *Vull que vingues.* / *El xiquet que corre és el meu amic.*
*   **rés / res:**
    *   **rés** (substantiu 'oració religiosa'): *Estaven en silenci durant el rés.*
    *   **res** (pronom indefinit negatiu): *No queda res dins de la caixa.*
*   **sé / se:**
    *   **sé** (forma del verb *saber*): *Jo sé la resposta correcta.*
    *   **se** (pronom feble àton): *Carles se'n va a classe.*
*   **sí / si:**
    *   **sí** (adverbi d'afirmació): *Sí, farem l'excursió demà.*
    *   **si** (conjunció condicional o nota musical): *Si plou, agafarem el paraigua.* / *La nota si.*
*   **sóc / soc:**
    *   **sóc** (forma del verb *ser*): *Jo sóc estudiant de cinqué.*
    *   **soc** (substantiu 'tros de soca' o 'mercat tradicional'): *Cremàrem un soc de fusta.*
*   **sòl / sol:**
    *   **sòl** (substantiu 'superfície terrestre, terreny'): *El sòl d'este camp és fèrtil.*
    *   **sol** (substantiu 'astre rei', adjectiu 'sense companyia' o nota musical): *El sol il·lumina el dia.* / *Estic sol a l'habitació.*
*   **són / son:**
    *   **són** (forma del verb *ser*): *Ells són els meus companys.*
    *   **son** (substantiu 'acte de dormir, ganes de dormir' o possessiu àton): *Tinc molta son.* / *Son pare treballa a l'hort.*
*   **té / te:**
    *   **té** (forma del verb *tindre*): *Marta té tres llibres nous.*
    *   **te** (pronom feble, infusió d'herbes o nom de la lletra 't'): *Te'l donaré demà.* / *Prenem un te calent.*
*   **ús / us:**
    *   **ús** (substantiu 'acció o efecte d'usar'): *Farem un bon ús del diccionari.*
    *   **us** (pronom feble): *Us convide a la meua festa.*
*   **véns, vénen / vens, venen:**
    *   **véns, vénen** (formes del verb *vindre*): *Ells vénen de València hui.*
    *   **vens, venen** (formes del verb *vendre*): *A la botiga venen fruita fresca.*
*   **vós / vos:**
    *   **vós** (pronom personal de respecte o cortesia): *Com esteu vós, senyor batle?*
    *   **vos** (pronom feble): *Vos he portat un regal.*

*   **Paraules compostes i derivades amb accent diacrític (GVB 7.8):**
    *   Els derivats i compostos mantenen l'accent diacrític de la paraula base, tant si s'escriuen units com amb guionet.
    *   Exemples: *besnét, repèl, subsòl, mà-llarg, pèl-roig, pèl-blanc*.""",

    956: """### Concepte

Les preposicions són paraules invariables (no tenen gènere, nombre ni persona) que servixen per a enllaçar i relacionar unes paraules amb altres dins d'una oració, formant un grup o sintagma preposicional. Segons la *Gramàtica Valenciana Bàsica* (GVB, Capítols 30 i 31) de l'AVL, es classifiquen principalment en preposicions àtones i tòniques.

### Explicació i regles

Segons la GVB, les preposicions establixen relacions de lloc, temps, manera, causa, finalitat, possessió, instrument o matèria entre els elements oracionals:

*   **1. Preposicions àtones (sense accent propi):**
    *   Són *a, amb, de, en, per* i *per a*. Es recolzen en la paraula següent.
    *   **a:** Indica direcció, lloc o temps puntual (*Anem a Gandia*, *Arribarem a les cinc*).
    *   **amb:** Indica companyia, instrument o manera (*Vaig amb Maria*, *Escric amb bolígraf*).
    *   **de:** Indica procedència, matèria o possessió (*Vinc d'Alcoi*, *Taula de fusta*, *El llibre de Pau*). S'apostrofa davant de vocal o *h* muda (*d'aigua, d'hora*).
    *   **en:** Indica situació en un lloc o en el temps (*Estic en classe*, *En primavera fa bon temps*).
    *   **per:** Indica causa, mitjà, pas o agent (*Ho fa per amistat*, *Viatgem per tren*, *El pont fou construït pels romans*).
    *   **per a:** Indica destinatari, finalitat o termini (*Este regal és per a ma mare*, *Una eina per a obrir caixes*, *Ho vull per a demà*).

*   **2. Distinció fonamental entre *per* i *per a* (GVB 30.7 i 30.8):**
    *   **per:** Expressa motiu, causa (*Tanquen per reformes*), mitjà (*Enviar per correu*) o acció voluntària davant d'infinitiu (*Estudia molt per aprendre*).
    *   **per a:** Expressa destinatari (*Un paquet per a tu*), finalitat sense voluntat activa (*Un got per a beure aigua*) o data límit (*El treball és per a dilluns*).

*   **3. Preposicions tòniques (amb accent propi):**
    *   Tenen un significat més precís i no es contrauen mai amb l'article.
    *   **baix / davall de:** Indiquen posició inferior (*El gat s'amaga baix la taula* o *davall de la taula*). En valencià general es preferix *baix* o *davall de* abans que formes arcaiques o alienes com *sota*.
    *   **contra:** Indica oposició o contacte (*Lluitem contra la contaminació*, *Xocà contra el mur*).
    *   **entre:** Indica posició intermèdia o col·laboració (*Entre la taula i la paret*, *Ho farem entre tots*).
    *   **des de:** Indica punt de partida en l'espai o en el temps (*Viatgem des de Castelló*, *Espere des de les nou*).
    *   **fins a:** Indica el límit en l'espai o en el temps (*Caminàrem fins a la platja*, *Estudiarem fins a les sis*). Davant de noms o determinants s'usa *fins a*.
    *   **segons:** Indica conformitat (*Segons la mestra, demà farem un dibuix*).
    *   **sense:** Indica mancança o privació (*Café sense sucre*).
    *   **sobre:** Indica posició superior o tema (*Deixa el llibre sobre la taula*, *Parlem sobre ciència*).

*   **4. Contraccions de les preposicions (GVB 10):**
    *   Les preposicions *a, de* i *per* es fusionen amb els articles masculins *el* i *els*:
        *   *a + el = al* (*Vaig al pati*) / *a + els =熟als* (*Done caramels als xiquets*).
        *   *de + el = del* (*El gos del veí*) / *de + els = dels* (*Els llibres dels alumnes*).
        *   *per + el = pel* (*Passege pel camí*) / *per + els = pels* (*Corre pels carrers*).
    *   La contracció es desfà si l'article s'apostrofa davant de vocal o *h* muda: *a l'amic, de l'estiu, per l'avinguda*.
    *   La preposició *en* **mai** es contrau en la llengua formal estàndard (*en el jardí*, *en els ulls*)."""
}

for tid, new_text in specific_updates.items():
    c.execute("UPDATE explanations SET text = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (new_text, tid))
    print(f"Updated specific topic ID {tid}")

# 2. Global Normalizer Function
def normalize_gvb(text):
    t = text
    
    # 2.1 Remove or adapt "En resum" paragraphs (Rule 3)
    t = re.sub(r'\n+\s*\*\*En resum,?[^\n]*\*\*:[^\n]*(\n(?:\*|\d+\.)[^\n]*)*', '', t)
    t = re.sub(r'\n+\s*\*\*En resum:?\*\*[^\n]*', '', t)
    t = re.sub(r'\n+\s*En resum,?[^\n]*', '', t)
    
    # 2.2 Dues -> dos before nouns / counting (GVB 18.1 / 22.2.4)
    t = re.sub(r'\bdues\b', 'dos', t)
    t = re.sub(r'\bDues\b', 'Dos', t)
    
    # 2.3 Demonstratives: aquest -> este (GVB 20.1)
    # Be careful not to replace in citations or if preceded by d'
    t = re.sub(r'\baquestes\b', 'estes', t)
    t = re.sub(r'\bAquestes\b', 'Estes', t)
    t = re.sub(r'\baquests\b', 'estos', t)
    t = re.sub(r'\bAquests\b', 'Estos', t)
    t = re.sub(r"\bd'aquesta\b", "d'esta", t)
    t = re.sub(r"\bd'aquestes\b", "d'estes", t)
    t = re.sub(r"\bd'aquest\b", "d'este", t)
    t = re.sub(r"\bd'aquests\b", "d'estos", t)
    t = re.sub(r'\baquesta\b', 'esta', t)
    t = re.sub(r'\bAquesta\b', 'Esta', t)
    t = re.sub(r'\baquest\b', 'este', t)
    t = re.sub(r'\bAquest\b', 'Este', t)
    
    # 2.4 Inchoative verbs -eix -> -ix (GVB 39.4.4)
    # Verbs: convertir, unir, servir, dividir, produir, complir, afegir, substituir, introduir, reunir, impedir, distingir, seguir, etc.
    replacements_verbs = [
        (r'\bconverteix\b', 'convertix'),
        (r'\bConverteix\b', 'Convertix'),
        (r'\bconverteixen\b', 'convertixen'),
        (r'\bConverteixen\b', 'Convertixen'),
        (r'\buneix\b', 'unix'),
        (r'\bUneix\b', 'Unix'),
        (r'\buneixen\b', 'unixen'),
        (r'\bUneixen\b', 'Unixen'),
        (r'\bserveix\b', 'servix'),
        (r'\bServeix\b', 'Servix'),
        (r'\bserveixen\b', 'servixen'),
        (r'\bServeixen\b', 'Servixen'),
        (r'\bdivideix\b', 'dividix'),
        (r'\bDivideix\b', 'Dividix'),
        (r'\bdivideixen\b', 'dividixen'),
        (r'\bDivideixen\b', 'Dividixen'),
        (r'\bprodueix\b', 'produïx'),
        (r'\bProdueix\b', 'Produïx'),
        (r'\bprodueixen\b', 'produïxen'),
        (r'\bProdueixen\b', 'Produïxen'),
        (r'\bcompleix\b', 'complix'),
        (r'\bCompleix\b', 'Complix'),
        (r'\bcompleixen\b', 'complixen'),
        (r'\bCompleixen\b', 'Complixen'),
        (r'\bafegeix\b', 'afig'),
        (r'\bAfegeix\b', 'Afig'),
        (r'\bafegeixen\b', 'afigen'),
        (r'\bAfegeixen\b', 'Afigen'),
        (r'\bsubstitueix\b', 'substituïx'),
        (r'\bSubstitueix\b', 'Substituïx'),
        (r'\bsubstitueixen\b', 'substituïxen'),
        (r'\bSubstitueixen\b', 'Substituïxen'),
        (r'\bintrodueix\b', 'introduïx'),
        (r'\bIntrodueix\b', 'Introduïx'),
        (r'\bintrodueixen\b', 'introduïxen'),
        (r'\bIntrodueixen\b', 'Introduïxen'),
        (r'\breuneix\b', 'reunix'),
        (r'\bReuneix\b', 'Reunix'),
        (r'\breuneixen\b', 'reunixen'),
        (r'\bReuneixen\b', 'Reunixen'),
        (r'\bimpedeix\b', 'impedix'),
        (r'\bImpedeix\b', 'Impedix'),
        (r'\bimpedeixen\b', 'impedixen'),
        (r'\bdistingeix\b', 'distingix'),
        (r'\bDistingeix\b', 'Distingix'),
        (r'\bdistingeixen\b', 'distingixen'),
        (r'\bsegueix\b', 'seguix'),
        (r'\bSegueix\b', 'Seguix'),
        (r'\bsegueixen\b', 'seguixen'),
        (r'\bSegueixen\b', 'Seguixen'),
        (r'\bapareix\b', 'aparéix'),
        (r'\bApareix\b', 'Aparéix'),
        (r'\bapareixen\b', 'aparéixen'),
        (r'\bApareixen\b', 'Aparéixen'),
        (r'\badquireix\b', 'adquirix'),
        (r'\bAdquireix\b', 'Adquirix'),
        (r'\bcomparteixen\b', 'compartixen'),
        (r'\bconstrueix\b', 'construïx'),
        (r'\bcorregeix\b', 'corregix'),
        (r'\benriqueixen\b', 'enriquixen'),
        (r'\bestableix\b', 'establix'),
        (r'\bEstableix\b', 'Establix'),
        (r'\bestableixen\b', 'establixen'),
        (r'\bexisteix\b', 'existix'),
        (r'\bExisteix\b', 'Existix'),
        (r'\bexisteixen\b', 'existixen'),
        (r'\bExisteixen\b', 'Existixen'),
        (r'\bofereix\b', 'oferix'),
        (r'\bpateix\b', 'patix'),
        (r'\bposseeix\b', 'posseïx'),
        (r'\bprecedeix\b', 'precedix'),
        (r'\bprotegeix\b', 'protegix'),
        (r'\brefereix\b', 'referix'),
        (r'\brefereixen\b', 'referixen'),
        (r'\breflecteix\b', 'reflectix'),
        (r'\bsucceeix\b', 'succeïx'),
    ]
    for pat, rep in replacements_verbs:
        t = re.sub(pat, rep, t)
        
    # 2.5 Tenir / venir -> tindre / vindre (GVB 39.5)
    t = re.sub(r'\btenir\b', 'tindre', t)
    t = re.sub(r'\bTenir\b', 'Tindre', t)
    t = re.sub(r'\bvenir\b', 'vindre', t)
    t = re.sub(r'\bVenir\b', 'Vindre', t)
    
    # 2.6 Clean accidental trailing whitespace
    t = re.sub(r'[ \t]+\n', '\n', t)
    t = re.sub(r'\n{3,}', '\n\n', t)
    
    return t.strip()

c.execute("SELECT id, text FROM explanations WHERE subject = 'valenciano'")
all_topics = c.fetchall()

modified_count = 0
for tid, text in all_topics:
    normalized = normalize_gvb(text)
    if normalized != text:
        c.execute("UPDATE explanations SET text = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (normalized, tid))
        modified_count += 1

conn.commit()
print(f"Total topics normalized and committed: {modified_count}")
