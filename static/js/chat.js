document.addEventListener('DOMContentLoaded', () => {
    if (window.marked && typeof window.marked.setOptions === 'function') {
        window.marked.setOptions({ breaks: true, gfm: true });
    }

    const chatMessages = document.getElementById('chat-messages');
    const subjectButtons = document.querySelectorAll('.subject-btn');
    const subjectTitle = document.getElementById('current-subject-title');

    // Syllabus Filter UI Elements
    const syllabusFilters = document.getElementById('syllabus-filters');
    const filterCurso = document.getElementById('filter-curso');
    const filterBloque = document.getElementById('filter-bloque');
    const filterContenido = document.getElementById('filter-contenido');
    const groupBloque = document.getElementById('group-bloque');
    const btnEstudiar = document.getElementById('btn-estudiar');
    let temarioDataLengua = [];
    let temarioDataMatematicas = [];
    let temarioDataValenciano = [];
    let temarioDataIngles = [];
    let currentTemarioData = [];

    // Helper to sanitize markdown text before rendering
    function cleanMarkdownText(str) {
        if (!str) return str;
        // Strip lesson header titles (e.g. ### LECCIÓN TEÓRICA DE MATEMÁTICAS...)
        str = str.replace(/^#{1,6}\s*(?:LECCI[ÓO]N|LECCI[ÒO]|TEOR[ÍI]A)\s*(?:TE[ÓO]RICA|TE[ÒO]RICA)?\s*(?:DE\s+[^\n:]+)?:?[^\n]*\n*/gmi, '');
        // Strip residual brackets
        str = str.replace(/\[\s*(?:INCORRECTE|CORRECTE|INCORRECTO|CORRECTO)\s*\]/gi, '');

        // Clean LaTeX formulas and symbols ($...$, \text{}, \frac{}{}, \times, etc.)
        str = str.replace(/\\+text\{([^}]+)\}/g, '$1');
        while (str.includes('\\frac') || str.includes('frac{')) {
            const newStr = str.replace(/\\+frac\{([^{}]+)\}\{([^{}]+)\}/g, (m, num, den) => {
                const numStr = (num.includes(' ') || num.includes('+') || num.includes('-')) ? `(${num.trim()})` : num.trim();
                const denStr = (den.includes(' ') || den.includes('+') || den.includes('-')) ? `(${den.trim()})` : den.trim();
                return `${numStr} / ${denStr}`;
            });
            if (newStr === str) break;
            str = newStr;
        }
        str = str.replace(/\\+rightarrow\b/g, '->');
        str = str.replace(/\\+leftarrow\b/g, '<-');
        str = str.replace(/\\+times\b/g, 'x');
        str = str.replace(/\\+cdot\b/g, '·');
        str = str.replace(/\\+div\b/g, ':');
        str = str.replace(/\\+le\b/g, '<=');
        str = str.replace(/\\+ge\b/g, '>=');
        str = str.replace(/\\+neq\b/g, '!=');
        str = str.replace(/\\+approx\b/g, '≈');
        // Remove $$...$$ and $...$ delimiters
        str = str.replace(/\$\$([^$]+)\$\$/g, '$1');
        str = str.replace(/\$([^$\n]+)\$/g, '$1');

        // Convert ---### or --- ### into double newline headers
        str = str.replace(/---+\s*(#{1,6}\s*)/g, '\n\n$1');
        // Ensure headings are properly isolated on new lines (skipping preceding # to avoid corrupting ## or ###)
        str = str.replace(/([^\n#])\s*(#{1,6}\s+)/g, '$1\n\n$2');
        return str.trim();
    }

    // Helper to verify if a content field actually contains meaningful text/data
    function hasUsableContent(val) {
        if (!val || typeof val !== 'string') return false;
        const trimmed = val.trim();
        if (!trimmed) return false;
        if (trimmed === '[]' || trimmed === '{}' || trimmed === '""' || trimmed === 'null' || trimmed === 'undefined') {
            return false;
        }
        try {
            const parsed = JSON.parse(trimmed);
            if (Array.isArray(parsed)) {
                return parsed.some(item => typeof item === 'string' ? item.trim().length > 0 : Boolean(item));
            }
            if (typeof parsed === 'object' && parsed !== null) {
                return Object.keys(parsed).length > 0;
            }
        } catch (e) {
            // Plain text string, not JSON
        }
        return true;
    }

    // Helper to generate Theory / Easier / Examples action buttons respecting:
    // 1) Content availability (never shows button if no content is in DB) & admin visibility switches
    // 2) Single-click rule (never shows button again if already clicked/displayed for this topic)
    function getTheoryActionButtonsHtml(btnElParam = false) {
        const exp = window._currentExpData;
        if (!exp) return '';

        const hasTheory = hasUsableContent(exp.content) && (exp.show_theory !== false);
        const hasEasier = hasUsableContent(exp.easier_version) && (exp.show_easier !== false);
        const hasExamples = hasUsableContent(exp.examples) && (exp.show_examples !== false);

        const fnParam = btnElParam ? ', this' : '';
        const theoryBtnHtml = (!window._hasTheoryAppeared && hasTheory)
            ? `<button class="theory-btn btn-theory" onclick="window.handleTheoryAction('theory'${fnParam})">📖 Teoría</button>`
            : '';
        const easierBtnHtml = (!window._hasEasierAppeared && hasEasier)
            ? `<button class="theory-btn btn-easier" onclick="window.handleTheoryAction('easier'${fnParam})">💡 Más fácil</button>`
            : '';
        const exampleBtnHtml = (!window._hasExampleAppeared && hasExamples)
            ? `<button class="theory-btn btn-example" onclick="window.handleTheoryAction('example'${fnParam})">📝 Ejemplo</button>`
            : '';

        if (!theoryBtnHtml && !easierBtnHtml && !exampleBtnHtml) {
            return '';
        }

        return `
        <div class="theory-action-buttons">
            ${theoryBtnHtml}
            ${easierBtnHtml}
            ${exampleBtnHtml}
        </div>`;
    }

    // Store chat history HTML per subject
    const chatHistoriesHTML = {};

    // Fetch Syllabus Data
    async function loadTemario(subject, endpoint) {
        try {
            const resp = await fetch(endpoint);
            if (resp.ok) {
                const data = await resp.json();
                if (subject === 'lengua') {
                    temarioDataLengua = data.temario || [];
                } else if (subject === 'matematicas') {
                    temarioDataMatematicas = data.temario || [];
                } else if (subject === 'valenciano') {
                    temarioDataValenciano = data.temario || [];
                } else if (subject === 'ingles') {
                    temarioDataIngles = data.temario || [];
                }

                // If current active subject was just loaded, refresh filters
                if (currentSubject === subject) {
                    if (subject === 'lengua') currentTemarioData = temarioDataLengua;
                    else if (subject === 'matematicas') currentTemarioData = temarioDataMatematicas;
                    else if (subject === 'valenciano') currentTemarioData = temarioDataValenciano;
                    else if (subject === 'ingles') currentTemarioData = temarioDataIngles;

                    const savedCourse = filterCurso ? filterCurso.value : "";
                    populateCursos(savedCourse);
                }
            }
        } catch (e) {
            console.error(`Error loading temario for ${subject}:`, e);
        }
    }
    console.log("Cargando temarios...");
    loadTemario('lengua', '/api/temario/lengua');
    loadTemario('matematicas', '/api/temario/matematicas');
    loadTemario('valenciano', '/api/temario/valenciano');
    loadTemario('ingles', '/api/temario/ingles');

    let audioEnabled = false;



    // Subject theme colors matching app icons
    const themes = {
        'matematicas': { title: 'Pizarra', color: 'var(--color-blue)', name: 'Mates' },
        'lengua': { title: 'Pizarra', color: 'var(--color-orange)', name: 'Lengua' },
        'valenciano': { title: 'Pizarra', color: 'var(--color-green)', name: 'Valencià' },
        'ingles': { title: 'Pizarra', color: 'var(--color-purple)', name: 'Inglés' }
    };

    let currentSubject = 'matematicas';
    let currentExerciseIndex = 0;
    let totalExercisesInSeries = 3;
    let userStars = parseInt(localStorage.getItem('aula_stars') || '0');

    // Initialize active subject color on load
    if (themes[currentSubject]) {
        document.documentElement.style.setProperty('--active-subject-color', themes[currentSubject].color);
    }

    // ── Corner Subject App Launcher Configuration ──────────────────────────────
    const SUBJECT_APPS = {
        'valenciano': {
            icon: '/static/img/icono_valencia_2022.webp',
            url: 'https://valencia.webapp.aulaitbook.com/',
            name: 'Aula Valencià',
            alt: 'icono_valencia_2022'
        },
        'lengua': {
            icon: '/static/img/icono_lengua_2022.webp',
            url: 'https://lengua.webapp.aulaitbook.com/',
            name: 'Aula Lengua',
            alt: 'icono_lengua_2022'
        },
        'matematicas': {
            icon: '/static/img/icono_mates_2023.webp',
            url: 'https://mates.webapp.aulaitbook.com/',
            name: 'Aula Mates',
            alt: 'icono_mates_2023'
        },
        'ingles': {
            icon: '/static/img/icono_ingles_2022.webp',
            url: 'https://english.webapp.aulaitbook.com/',
            name: 'Aula English',
            alt: 'icono_ingles_2022'
        }
    };

    function updateAppLauncher(subject) {
        const appData = SUBJECT_APPS[subject];
        if (!appData) return;

        const launcherLink = document.getElementById('subject-app-link');
        const launcherIcon = document.getElementById('subject-app-icon');
        const launcherName = document.getElementById('subject-app-name');
        const launcherUrl = document.getElementById('subject-app-url');
        const launcherContainer = document.getElementById('sidebar-app-launcher');

        if (launcherLink) {
            launcherLink.href = appData.url;
            launcherLink.setAttribute('aria-label', `Abrir ${appData.name}`);
            launcherLink.title = `Abrir ${appData.name} (${appData.url})`;
        }
        if (launcherIcon) {
            launcherIcon.src = appData.icon;
            launcherIcon.alt = appData.alt;
        }
        if (launcherName) {
            launcherName.textContent = appData.name;
        }
        if (launcherUrl) {
            launcherUrl.textContent = "Abrir app ↗";
        }
        if (launcherContainer) {
            launcherContainer.classList.remove('launcher-animate');
            void launcherContainer.offsetWidth; // Trigger reflow for animation
            launcherContainer.classList.add('launcher-animate');
        }
    }

    // Initialize corner app launcher on load
    updateAppLauncher(currentSubject);

    // ── Difficulty progression rule: basica → normal → avanzada ────
    const DIFFICULTY_ORDER = ['basica', 'normal', 'avanzada'];
    const DIFFICULTY_NEXT_LABEL = { basica: '🟡 Nivel Medio', normal: '🔴 Nivel Avanzado', avanzada: '🟢 Nivel Básico' };
    let currentDifficultyIndex = 0;

    // Session state: persist the active topic labels across all turns
    let activeSessionCurso = "";
    let activeSessionBloque = "";
    let activeSessionContenido = "";

    // Handle Subject switching
    subjectButtons.forEach(btn => {
        btn.addEventListener('click', (e) => {
            const btnTarget = e.currentTarget || btn;
            const nextSubject = btnTarget.dataset.subject;
            if (nextSubject) {
                updateAppLauncher(nextSubject);
            }
            if (!nextSubject || currentSubject === nextSubject) return;

            // Preserve currently selected course before changing subject (default to "0" / 1º Primaria)
            const savedCourseIdx = (filterCurso && filterCurso.value !== "") ? filterCurso.value : "0";

            subjectButtons.forEach(b => b.classList.remove('active'));
            btnTarget.classList.add('active');

            // Reset active session topic filters except for course
            activeSessionBloque = "";
            activeSessionContenido = "";
            window._hasTheoryAppeared = false;
            window._hasEasierAppeared = false;
            window._hasExampleAppeared = false;
            window._isTheoryActive = false;
            window._isEasierActive = false;
            window._isExampleActive = false;
            window._currentExpData = null;

            // Save current subject's chat history
            chatHistoriesHTML[currentSubject] = chatMessages.innerHTML;

            // Switch subject
            currentSubject = nextSubject;

            // Update UI
            if (themes[currentSubject]) {
                if (subjectTitle) {
                    subjectTitle.textContent = themes[currentSubject].title;
                    subjectTitle.style.color = themes[currentSubject].color;
                }
                document.documentElement.style.setProperty('--active-subject-color', themes[currentSubject].color);
            }
            updateAppLauncher(currentSubject);

            // Set current temario data
            if (currentSubject === 'lengua') {
                currentTemarioData = temarioDataLengua;
            } else if (currentSubject === 'matematicas') {
                currentTemarioData = temarioDataMatematicas;
            } else if (currentSubject === 'valenciano') {
                currentTemarioData = temarioDataValenciano;
            } else if (currentSubject === 'ingles') {
                currentTemarioData = temarioDataIngles;
            }

            // Populate courses preserving the selected course index
            populateCursos(savedCourseIdx);

            // Restore or initialize chat history for the new subject
            if (chatHistoriesHTML[currentSubject]) {
                chatMessages.innerHTML = chatHistoriesHTML[currentSubject];
            } else {
                let welcomeText = "¡Hola! ¿Qué quieres repasar hoy? 😊";
                if (currentSubject === 'valenciano') {
                    welcomeText = "Hola! Què repassem hui? 😊";
                }

                chatMessages.innerHTML = `
                    <div class="message assistant">
                        <div class="bubble" id="welcome-message">
                            ${welcomeText}
                        </div>
                    </div>`;
            }

            // Update Action Button Text
            if (currentSubject === 'valenciano') {
                if (btnEstudiar) btnEstudiar.textContent = "Anem!";
            } else if (currentSubject === 'ingles') {
                if (btnEstudiar) btnEstudiar.textContent = "Let's go!";
            } else {
                if (btnEstudiar) btnEstudiar.textContent = "¡Vamos!";
            }

            smartScrollToBottom();
        });
    });

    window._currentTopicUserMsg = null;
    let currentScrollAnim = null;
    let scrollLocked = false;

    function customSmoothScrollTo(element, targetY, duration = 450, force = false, onComplete = null) {
        const startY = element.scrollTop;
        const distance = targetY - startY;

        if (Math.abs(distance) < 4) {
            element.scrollTop = targetY;
            if (typeof onComplete === 'function') onComplete();
            return;
        }

        if (currentScrollAnim) cancelAnimationFrame(currentScrollAnim);

        let startTime = null;

        function easeOutQuint(t) {
            return 1 - Math.pow(1 - t, 5);
        }

        function animation(currentTime) {
            if (!startTime) startTime = currentTime;
            const timeElapsed = currentTime - startTime;
            const progress = Math.min(timeElapsed / duration, 1);
            const easeProgress = easeOutQuint(progress);

            element.scrollTop = startY + (distance * easeProgress);

            if (timeElapsed < duration) {
                currentScrollAnim = requestAnimationFrame(animation);
            } else {
                element.scrollTop = targetY;
                currentScrollAnim = null;
                if (typeof onComplete === 'function') {
                    onComplete();
                }
            }
        }

        currentScrollAnim = requestAnimationFrame(animation);
    }

    // Eliminar spacer residual de versiones anteriores si existe
    const _oldSpacer = document.getElementById('__chat_scroll_spacer__');
    if (_oldSpacer) _oldSpacer.remove();

    function scrollToCurrentTopic(smooth = true, onComplete = null) {
        if (window._currentTopicUserMsg && document.body.contains(window._currentTopicUserMsg)) {
            // Garantizar que hay suficiente padding-bottom para que el elemento pueda
            // llegar al top del contenedor. El padding-bottom es siempre el último
            // espacio del contenedor, sin importar cuántos mensajes se añadan después.
            const neededPadding = chatMessages.clientHeight;
            const currentPadding = parseInt(chatMessages.style.paddingBottom) || 0;
            if (currentPadding < neededPadding) {
                chatMessages.style.paddingBottom = neededPadding + 'px';
            }

            // Calcular offsetTop acumulando hasta chatMessages
            let offsetTop = 0;
            let el = window._currentTopicUserMsg;
            while (el && el !== chatMessages) {
                offsetTop += el.offsetTop;
                el = el.offsetParent;
            }
            const targetPos = Math.max(0, offsetTop - 10);

            scrollLocked = true;
            if (smooth) {
                customSmoothScrollTo(chatMessages, targetPos, 500, true, () => {
                    scrollLocked = false;
                    if (typeof onComplete === 'function') onComplete();
                });
            } else {
                chatMessages.scrollTop = targetPos;
                scrollLocked = false;
                if (typeof onComplete === 'function') onComplete();
            }
        } else {
            if (typeof onComplete === 'function') onComplete();
        }
    }

    function smartScrollToBottom() {
        if (scrollLocked) return;
        if (window._currentTopicUserMsg && document.body.contains(window._currentTopicUserMsg)) {
            return; // scrollToCurrentTopic tiene el control
        } else {
            chatMessages.style.paddingBottom = ''; // Restaurar padding CSS original
            customSmoothScrollTo(chatMessages, chatMessages.scrollHeight, 450);
        }
    }

    console.log("Setup inicial completado");

    // --- SYLLABUS FILTERS LOGIC ---
    function updateActiveCourseButton(selectedIndex) {
        const grid = document.getElementById('course-buttons-grid');
        if (!grid) return;
        const selectedStr = selectedIndex !== null && selectedIndex !== undefined ? String(selectedIndex) : "";
        const buttons = grid.querySelectorAll('.course-btn');
        buttons.forEach(btn => {
            if (selectedStr !== "" && btn.getAttribute('data-index') === selectedStr) {
                btn.classList.add('active');
            } else {
                btn.classList.remove('active');
            }
        });
    }

    function populateCursos(preserveIndex) {
        const grid = document.getElementById('course-buttons-grid');
        if (filterCurso) filterCurso.innerHTML = '<option value="">Selecciona Curso...</option>';
        if (grid) grid.innerHTML = '';

        const dataToUse = (currentTemarioData && currentTemarioData.length > 0)
            ? currentTemarioData
            : [
                { curso: "1º de Primaria" },
                { curso: "2º de Primaria" },
                { curso: "3º de Primaria" },
                { curso: "4º de Primaria" },
                { curso: "5º de Primaria" },
                { curso: "6º de Primaria" }
            ];

        dataToUse.forEach((cursoObj, index) => {
            if (filterCurso) {
                const opt = document.createElement('option');
                opt.value = index;
                opt.textContent = cursoObj.curso || `${index + 1}º de Primaria`;
                filterCurso.appendChild(opt);
            }

            if (grid) {
                const btn = document.createElement('button');
                btn.type = 'button';
                btn.className = 'course-btn';

                const match = (cursoObj.curso || '').match(/\d+/);
                const num = match ? match[0] : (index + 1);

                btn.textContent = num;
                btn.title = cursoObj.curso || `${index + 1}º de Primaria`;
                btn.setAttribute('data-index', String(index));

                btn.addEventListener('click', () => {
                    if (!filterCurso) return;
                    filterCurso.value = String(index);
                    filterCurso.dispatchEvent(new Event('change'));
                });

                grid.appendChild(btn);
            }
        });

        const targetIdx = (preserveIndex !== undefined && preserveIndex !== null && preserveIndex !== "")
            ? String(preserveIndex)
            : "0";

        if (filterCurso) filterCurso.value = targetIdx;
        updateActiveCourseButton(targetIdx);

        if (targetIdx !== "") {
            if (filterCurso) filterCurso.dispatchEvent(new Event('change'));
        } else {
            if (filterBloque) {
                filterBloque.innerHTML = '<option value="">Selecciona Bloque</option>';
                filterBloque.disabled = true;
            }
            if (filterContenido) {
                filterContenido.innerHTML = '<option value="">Selecciona Contenido</option>';
                filterContenido.disabled = true;
            }
            if (btnEstudiar) btnEstudiar.disabled = true;
        }
    }

    const verifyToggleBtn = document.getElementById('btn-verify-toggle');

    function updateVerifyToggleButton(expData) {
        if (!verifyToggleBtn) return;
        if (!expData || !expData.id) {
            verifyToggleBtn.disabled = true;
            verifyToggleBtn.classList.remove('is-verified', 'not-verified');
            verifyToggleBtn.innerHTML = '⏳ Sin contenido';
            return;
        }
        verifyToggleBtn.disabled = false;
        if (expData.is_verified) {
            verifyToggleBtn.classList.add('is-verified');
            verifyToggleBtn.classList.remove('not-verified');
            verifyToggleBtn.innerHTML = '✅ Verificado';
        } else {
            verifyToggleBtn.classList.add('not-verified');
            verifyToggleBtn.classList.remove('is-verified');
            verifyToggleBtn.innerHTML = '⚠️ Sin verificar';
        }
    }

    if (verifyToggleBtn) {
        verifyToggleBtn.addEventListener('click', async () => {
            const expData = window._currentExpData;
            if (!expData || !expData.id) return;

            const nextVerified = !Boolean(expData.is_verified);
            verifyToggleBtn.disabled = true;
            verifyToggleBtn.innerHTML = '⏳ Guardando...';

            try {
                const headers = { 'Content-Type': 'application/json' };
                if (typeof getCookie === 'function' && getCookie('access_token')) {
                    headers['Authorization'] = 'Bearer ' + getCookie('access_token');
                }
                const res = await fetch('/admin/verify-toggle', {
                    method: 'POST',
                    headers,
                    body: JSON.stringify({
                        id: expData.id,
                        is_verified: nextVerified,
                        type: 'explanation'
                    })
                });
                if (res.ok) {
                    const data = await res.json();
                    expData.is_verified = Boolean(data.verified);
                    updateVerifyToggleButton(expData);
                } else {
                    updateVerifyToggleButton(expData);
                }
            } catch (err) {
                console.error('Error toggling verification:', err);
                updateVerifyToggleButton(expData);
            }
        });
    }

    filterContenido.addEventListener('change', async (e) => {
        btnEstudiar.disabled = (e.target.value === "");
        if (e.target.value === "") {
            window._currentExpData = null;
            updateVerifyToggleButton(null);
            return;
        }
        if (typeof currentUserData !== 'undefined' && currentUserData.is_admin) {
            const cursoIdx = filterCurso.value;
            const bloqueName = filterBloque.value;
            const contenidoIdx = e.target.value;
            if (cursoIdx !== "" && bloqueName !== "" && contenidoIdx !== "") {
                const cursoStr = currentTemarioData[cursoIdx].curso;
                let bloqueStr = bloqueName.charAt(0).toUpperCase() + bloqueName.slice(1);
                if (currentSubject === 'valenciano' && bloqueName === 'gramatica') {
                    bloqueStr = 'Gramàtica';
                }
                const contenidoStr = currentTemarioData[cursoIdx].bloques[bloqueName][contenidoIdx];
                const gradeMatch = cursoStr.match(/\d+/);
                const grade = gradeMatch ? parseInt(gradeMatch[0]) : 0;
                try {
                    const expParams = new URLSearchParams({ subject: currentSubject, grade, bloque: bloqueStr, contenido: contenidoStr });
                    const expResp = await fetch(`/explanations/get?${expParams}`);
                    if (expResp.ok) {
                        const expData = await expResp.json();
                        window._currentExpData = expData;
                        updateVerifyToggleButton(expData);
                    } else {
                        window._currentExpData = null;
                        updateVerifyToggleButton(null);
                    }
                } catch (err) {
                    console.error(err);
                }
            }
        }
    });

    // Initial course buttons creation and default selection of Course 1 (index 0)
    populateCursos("0");

    if (filterCurso) {
        filterCurso.addEventListener('change', (e) => {
            const cursoIdx = e.target.value;
            updateActiveCourseButton(cursoIdx);
            if (filterBloque) filterBloque.innerHTML = '<option value="">Selecciona Bloque</option>';
            if (filterContenido) filterContenido.innerHTML = '<option value="">Selecciona Contenido</option>';
            if (filterContenido) filterContenido.disabled = true;
            if (btnEstudiar) btnEstudiar.disabled = true;

            if (cursoIdx === "") {
                if (filterBloque) filterBloque.disabled = true;
                return;
            }

            const cursoObj = currentTemarioData[cursoIdx];
            if (cursoObj && cursoObj.bloques) {
                const bloqueNames = Object.keys(cursoObj.bloques);
                bloqueNames.forEach(bloqueName => {
                    if (filterBloque) {
                        const opt = document.createElement('option');
                        opt.value = bloqueName;
                        let label = bloqueName.charAt(0).toUpperCase() + bloqueName.slice(1);
                        if (currentSubject === 'valenciano' && bloqueName === 'gramatica') {
                            label = 'Gramàtica';
                        }
                        opt.textContent = label;
                        filterBloque.appendChild(opt);
                    }
                });

                // If there's only 1 block, select it automatically and hide the selector
                if (bloqueNames.length === 1) {
                    if (filterBloque) filterBloque.value = bloqueNames[0];
                    if (groupBloque) groupBloque.style.display = 'none';
                    if (filterBloque) filterBloque.dispatchEvent(new Event('change'));
                } else {
                    if (groupBloque) groupBloque.style.display = 'block';
                    if (filterBloque) filterBloque.disabled = false;
                }
            }
        });
    }

    filterBloque.addEventListener('change', (e) => {
        const cursoIdx = filterCurso.value;
        const bloqueName = e.target.value;
        filterContenido.innerHTML = '<option value="">Selecciona Contenido...</option>';
        btnEstudiar.disabled = true;

        if (bloqueName === "") {
            filterContenido.disabled = true;
            return;
        }

        const cursoObj = currentTemarioData[cursoIdx];
        if (cursoObj && cursoObj.bloques && cursoObj.bloques[bloqueName]) {
            const contenidos = cursoObj.bloques[bloqueName];
            contenidos.forEach((contenido, idx) => {
                const opt = document.createElement('option');
                opt.value = idx;
                opt.textContent = contenido;
                filterContenido.appendChild(opt);
            });
            filterContenido.disabled = false;
        }
    });

    btnEstudiar.addEventListener('click', async () => {
        const cursoIdx = filterCurso.value;
        const bloqueName = filterBloque.value;
        const contenidoIdx = filterContenido.value;

        if (cursoIdx === "" || bloqueName === "" || contenidoIdx === "") return;

        const cursoStr = currentTemarioData[cursoIdx].curso;
        let bloqueStr = bloqueName.charAt(0).toUpperCase() + bloqueName.slice(1);
        if (currentSubject === 'valenciano' && bloqueName === 'gramatica') {
            bloqueStr = 'Gramàtica';
        }
        const contenidoStr = currentTemarioData[cursoIdx].bloques[bloqueName][contenidoIdx];

        // Save active session labels so every subsequent turn uses them
        activeSessionCurso = cursoStr;
        activeSessionBloque = bloqueStr;
        activeSessionContenido = contenidoStr;
        currentExerciseIndex = 0;
        window._lastQuestionId = 0;
        window._isEasierActive = false;
        window._isExampleActive = false;

        // Show user message
        let generatedMessage = (currentSubject === 'valenciano')
            ? `Vull repassar: ${contenidoStr}`
            : `Quiero repasar: ${contenidoStr}`;
        const userMsgId = 'topic-msg-' + Date.now();
        addMessage(generatedMessage, 'user', false, false, false, null, null, false, null, true);

        // Assign unique ID to the last added user message and lock scroll focus to it
        const lastUserMsg = chatMessages.querySelector('.message.user:last-child');
        if (lastUserMsg) {
            lastUserMsg.id = userMsgId;
            window._currentTopicUserMsg = lastUserMsg;
        }

        window._hasTheoryAppeared = false;
        window._hasEasierAppeared = false;
        window._hasExampleAppeared = false;
        window._isTheoryActive = false;
        window._isEasierActive = false;
        window._isExampleActive = false;
        window._currentExpData = null;

        // Clean any existing action buttons from previous topics in the chat
        document.querySelectorAll('.theory-action-buttons').forEach(el => el.remove());

        // ── TOPIC INITIAL CARD (Media + Action Buttons) ─────────────────
        let videoUrl = null;
        let visualUrl = null;
        try {
            const gradeMatch = cursoStr.match(/\d+/);
            const grade = gradeMatch ? parseInt(gradeMatch[0]) : 0;
            const expParams = new URLSearchParams({ subject: currentSubject, grade, bloque: bloqueStr, contenido: contenidoStr });
            const expResp = await fetch(`/explanations/get?${expParams}`);
            if (expResp.ok) {
                const expData = await expResp.json();
                window._currentExpData = expData;
                updateVerifyToggleButton(expData);
                videoUrl = expData.video_url || null;
                visualUrl = expData.visual_url || null;
            } else {
                updateVerifyToggleButton(null);
            }
        } catch (e) {
            console.error(e);
            updateVerifyToggleButton(null);
        }

        const hasVideo = videoUrl && videoUrl.trim();
        const hasTheory = window._currentExpData && hasUsableContent(window._currentExpData.content) && (window._currentExpData.show_theory !== false);
        const hasEasier = window._currentExpData && hasUsableContent(window._currentExpData.easier_version) && (window._currentExpData.show_easier !== false);
        const hasExamples = window._currentExpData && hasUsableContent(window._currentExpData.examples) && (window._currentExpData.show_examples !== false);

        if (hasVideo) {
            addMessage('', 'assistant', true, false, true, visualUrl, null, false, videoUrl, true);
            scrollToCurrentTopic(true);
        } else if (hasTheory) {
            window._hasTheoryAppeared = true;
            window._isTheoryActive = true;
            window._isEasierActive = false;
            window._isExampleActive = false;
            addMessageWithTypewriter(window._currentExpData.content, visualUrl, null);
        } else if (hasEasier || hasExamples || visualUrl) {
            addMessage('', 'assistant', true, false, true, visualUrl, null, false, null, true);
            scrollToCurrentTopic(true);
        } else {
            const notFoundMsg = (currentSubject === 'valenciano')
                ? "Aquest tema encara no té una explicació teòrica guardada."
                : "Este tema aún no dispone de una explicación teórica guardada.";
            addMessage(notFoundMsg, 'assistant', false, false, false, null, null, true, null, true);
            scrollToCurrentTopic(true);
        }
    });



    // Helper to send message to backend
    async function sendMessageToBackend(messageText, isHidden = false, resetHistory = false, exerciseNum = 0) {
        // Clear DB state to ensure we always prioritize the AI's natural flow
        window.currentDBQuestion = null;

        // Show loading indicator
        const loadingId = addLoadingIndicator();

        try {
            const prefixedMessage = `[Contexto: asignatura actual es ${themes[currentSubject].name}] ${messageText}`;

            const formData = new URLSearchParams();
            formData.append('message', prefixedMessage);
            formData.append('subject', currentSubject);

            if (resetHistory) {
                formData.append('reset_history', 'true');
            }
            if (exerciseNum > 0) {
                formData.append('exercise_num', exerciseNum);
            }

            let courseLevel = "";
            let bloqueStr = "";
            let contenidoStr = "";

            // Use persisted session labels if available, otherwise fall back to UI dropdowns
            if (activeSessionCurso) {
                courseLevel = activeSessionCurso;
                bloqueStr = activeSessionBloque;
                contenidoStr = activeSessionContenido;
            } else if (filterCurso.value !== "") {
                const cursoIdx = filterCurso.value;
                courseLevel = currentTemarioData[cursoIdx].curso;
                if (filterBloque.value !== "") {
                    bloqueStr = filterBloque.value;
                    if (filterContenido.value !== "") {
                        const contentIdx = filterContenido.value;
                        contenidoStr = currentTemarioData[cursoIdx].bloques[bloqueStr][contentIdx];
                    }
                }
            }

            formData.append('course_level', courseLevel);
            formData.append('bloque', bloqueStr);
            formData.append('contenido', contenidoStr);

            await streamChatResponse(formData, loadingId);
        } catch (error) {
            console.error('Error in sendMessage:', error);
            removeMessage(loadingId);
            const errorMsg = (currentSubject === 'valenciano')
                ? 'Error de connexió. Torna a intentar-ho.'
                : 'Error de conexión. Vuelve a intentarlo.';
            addMessage(errorMsg, 'assistant');
        }
    }

    async function streamChatResponse(formData, loadingIdToReplace = null) {
        if (loadingIdToReplace) {
            removeMessage(loadingIdToReplace);
        }

        const msgEl = document.createElement('div');
        const messageId = 'msg-' + Date.now();
        msgEl.id = messageId;
        msgEl.className = 'message assistant';

        const contentEl = document.createElement('div');
        contentEl.className = 'bubble';
        contentEl.innerHTML = '<span class="typing-dot">.</span><span class="typing-dot">.</span><span class="typing-dot">.</span>';
        msgEl.appendChild(contentEl);
        chatMessages.appendChild(msgEl);
        smartScrollToBottom();

        let accumulatedText = "";
        try {
            const response = await fetch('/chat/stream', {
                method: 'POST',
                body: formData,
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded'
                }
            });

            if (!response.ok) {
                contentEl.innerHTML = "Oops, ha ocurrido un error al conectar con el servidor.";
                return;
            }

            const reader = response.body.getReader();
            const decoder = new TextDecoder('utf-8');
            let buffer = "";

            while (true) {
                const { done, value } = await reader.read();
                if (done) break;

                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split('\n\n');
                buffer = lines.pop() || "";

                for (const line of lines) {
                    const trimmed = line.trim();
                    if (trimmed.startsWith('data: ')) {
                        try {
                            const jsonStr = trimmed.slice(6);
                            const payload = JSON.parse(jsonStr);
                            if (payload.text) {
                                accumulatedText += payload.text;
                                let mediaHtml = '';
                                if ((payload.video_url || window._currentStreamVideoUrl) && !window._isEasierActive && !window._isExampleActive) {
                                    const vVidUrl = payload.video_url || window._currentStreamVideoUrl;
                                    window._currentStreamVideoUrl = vVidUrl;
                                    mediaHtml += renderVideoMediaHtml(vVidUrl);
                                }
                                if (payload.visual_url || window._currentStreamVisualUrl) {
                                    const vUrl = payload.visual_url || window._currentStreamVisualUrl;
                                    window._currentStreamVisualUrl = vUrl;
                                    mediaHtml += `<div class="message-media"><img src="${vUrl}" alt="Ilustración del libro" class="chat-img" onclick="window.open('${vUrl}')"></div>`;
                                }
                                const safeText = cleanMarkdownText(accumulatedText);
                                contentEl.innerHTML = mediaHtml + marked.parse(safeText);
                                smartScrollToBottom();
                            } else if (payload.done) {
                                const rawFinal = payload.full_text || accumulatedText;
                                const finalMarkdown = cleanMarkdownText(rawFinal);
                                let mediaHtml = '';
                                if ((payload.video_url || window._currentStreamVideoUrl) && !window._isEasierActive && !window._isExampleActive) {
                                    const vidUrl = payload.video_url || window._currentStreamVideoUrl;
                                    mediaHtml += renderVideoMediaHtml(vidUrl);
                                }
                                if (payload.visual_url || window._currentStreamVisualUrl) {
                                    const vUrl = payload.visual_url || window._currentStreamVisualUrl;
                                    mediaHtml += `<div class="message-media"><img src="${vUrl}" alt="Ilustración del libro" class="chat-img" onclick="window.open('${vUrl}')"></div>`;
                                }

                                const actionButtonsHtml = getTheoryActionButtonsHtml(false);
                                if (actionButtonsHtml) {
                                    document.querySelectorAll('.theory-action-buttons').forEach(el => el.remove());
                                }

                                contentEl.innerHTML = mediaHtml + marked.parse(finalMarkdown) + actionButtonsHtml;
                                window._currentStreamVisualUrl = null;
                                window._currentStreamVideoUrl = null;
                                if (audioEnabled && window.speechSynthesis) {
                                    speakText(finalMarkdown.replace(/<[^>]*>/g, ''));
                                }
                            } else if (payload.error) {
                                contentEl.innerHTML = `Oops: ${payload.error}`;
                            }
                        } catch (e) {
                            console.error("SSE JSON Error", e);
                        }
                    }
                }
            }
        } catch (err) {
            console.error("Streaming error", err);
            contentEl.innerHTML = "Error al recibir la respuesta en tiempo real.";
        }
    }



function renderVideoMediaHtml(videoUrl) {
    if (!videoUrl || !videoUrl.trim()) return '';
    const url = videoUrl.trim();
    let embedHtml = '';
    
    // YouTube, Vimeo, HeyGen & direct video formats
    const ytReg = /(?:https?:\/\/)?(?:www\.)?(?:youtube\.com\/(?:[^\/]+\/.+\/|(?:v|e(?:mbed)?)\/|.*[?&]v=)|youtu\.be\/)([^"&?\/\s]{11})/i;
    const vimeoReg = /(?:https?:\/\/)?(?:www\.)?(?:vimeo\.com\/)(\d+)/i;
    const heygenReg = /(?:https?:\/\/)?(?:app|share)\.heygen\.com\/(?:videos\/|embeds\/|share\/)?(?:[^\/\s]+-)?([a-f0-9]{32})/i;

    const ytMatch = url.match(ytReg);
    const vimeoMatch = url.match(vimeoReg);
    const heygenMatch = url.match(heygenReg);

    if (ytMatch && ytMatch[1]) {
        const embedUrl = `https://www.youtube-nocookie.com/embed/${ytMatch[1]}`;
        embedHtml = `<div class="message-media video-container"><iframe src="${embedUrl}" title="Vídeo explicativo" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe></div>`;
    } else if (vimeoMatch && vimeoMatch[1]) {
        const embedUrl = `https://player.vimeo.com/video/${vimeoMatch[1]}`;
        embedHtml = `<div class="message-media video-container"><iframe src="${embedUrl}" title="Vídeo explicativo Vimeo" frameborder="0" allow="autoplay; fullscreen; picture-in-picture" allowfullscreen></iframe></div>`;
    } else if (heygenMatch && heygenMatch[1]) {
        const embedUrl = `https://app.heygen.com/embeds/${heygenMatch[1]}`;
        embedHtml = `<div class="message-media video-container"><iframe src="${embedUrl}" title="Vídeo Avatar HeyGen" frameborder="0" allow="autoplay; fullscreen; encrypted-media" allowfullscreen></iframe></div>`;
    } else if (url.includes('heygen.com')) {
        const embedUrl = url.includes('/embeds/') ? url : url.replace('/videos/', '/embeds/');
        embedHtml = `<div class="message-media video-container"><iframe src="${embedUrl}" title="Vídeo Avatar HeyGen" frameborder="0" allow="autoplay; fullscreen; encrypted-media" allowfullscreen></iframe></div>`;
    } else {
        // Direct Video File inside Chat Bubble with click-to-play and Fullscreen
        embedHtml = `<div class="message-media video-container">
            <video controls preload="metadata" playsinline style="width: 100%; cursor: pointer; border-radius: 14px; display: block;" onclick="if(this.paused){this.play();}else{this.pause();}">
                <source src="${url}">
                Tu navegador no soporta reproducción de vídeo.
            </video>
        </div>`;
    }
    return embedHtml;
}

    function addMessageWithTypewriter(rawMarkdownText, visualUrl = null, videoUrl = null) {
        const msgEl = document.createElement('div');
        const messageId = 'msg-' + Date.now();
        msgEl.id = messageId;
        msgEl.className = 'message assistant';

        const contentEl = document.createElement('div');
        contentEl.className = 'bubble';
        msgEl.appendChild(contentEl);
        chatMessages.appendChild(msgEl);

        let mediaHtml = '';
        if (videoUrl && !window._isTheoryActive && !window._isEasierActive && !window._isExampleActive) {
            mediaHtml += renderVideoMediaHtml(videoUrl);
        }
        if (visualUrl) {
            mediaHtml += `<div class="message-media"><img src="${visualUrl}" alt="Ilustración del libro" class="chat-img" onclick="window.open('${visualUrl}')"></div>`;
        }

        const rawText = rawMarkdownText || '';
        let displayedLength = 0;
        let animId = null;

        function renderStep() {
            if (displayedLength < rawText.length) {
                const diff = rawText.length - displayedLength;
                const step = diff > 80 ? 4 : (diff > 30 ? 2 : 1);
                displayedLength = Math.min(displayedLength + step, rawText.length);

                const currentSlice = rawText.slice(0, displayedLength);
                const safeMarkdown = cleanMarkdownText(currentSlice);
                contentEl.innerHTML = mediaHtml + marked.parse(safeMarkdown) + '<span class="chat-cursor">▌</span>';

                animId = requestAnimationFrame(renderStep);
            } else {
                if (animId) cancelAnimationFrame(animId);
                const safeFinal = cleanMarkdownText(rawText);
                const actionButtonsHtml = getTheoryActionButtonsHtml(false);
                if (actionButtonsHtml) {
                    document.querySelectorAll('.theory-action-buttons').forEach(el => el.remove());
                }
                contentEl.innerHTML = mediaHtml + marked.parse(safeFinal) + actionButtonsHtml;
                if (audioEnabled && window.speechSynthesis) {
                    speakText(safeFinal.replace(/<[^>]*>/g, ''));
                }
            }
        }

        // FIRST smooth scroll to top, THEN start typing only after scroll completes
        scrollToCurrentTopic(true, () => {
            animId = requestAnimationFrame(renderStep);
        });
    }

    function addMessage(text, sender, isHTML = false, isHidden = false, preventAudio = false, visualUrl = null, audioUrl = null, preventTheoryButtons = false, videoUrl = null, preventScroll = false) {
        if (isHidden) return; // Do not render anything if it's a hidden message

        const msgEl = document.createElement('div');
        const messageId = 'msg-' + Date.now();
        msgEl.id = messageId;
        msgEl.className = `message ${sender}`;

        const contentEl = document.createElement('div');
        contentEl.className = 'bubble';

        // Add Media if present (Video FIRST, Illustration SECOND)
        let mediaHtml = '';
        if (!videoUrl && text && !window._isEasierActive && !window._isExampleActive) {
            const ytMatch = text.match(/(?:https?:\/\/)?(?:www\.)?(?:youtube\.com\/(?:[^\/]+\/.+\/|(?:v|e(?:mbed)?)\/|.*[?&]v=)|youtu\.be\/)([^"&?\/\s]{11})/i);
            if (ytMatch) {
                videoUrl = ytMatch[0];
            }
        }
        if (videoUrl && !window._isEasierActive && !window._isExampleActive) {
            mediaHtml += renderVideoMediaHtml(videoUrl);
        }
        if (visualUrl) {
            mediaHtml += `<div class="message-media"><img src="${visualUrl}" alt="Ejercicio visual" class="chat-img" onclick="window.open('${visualUrl}')"></div>`;
        }
        if (audioUrl) {
            mediaHtml += `<div class="message-audio"><audio controls src="${audioUrl}" class="chat-audio"></audio></div>`;
        }

        // Parse custom interactive buttons: [BOTON: text]
        let formattedText = text;
        let foundStatus = null;

        // Detect and REMOVE Exercise Number (e.g. Ejercicio 1/3) for progress bar
        const exerciseRegex = /Ejercicio\s+(\d+)\/(\d+):?/gi;
        const exerciseMatch = formattedText.match(exerciseRegex);
        if (exerciseMatch) {
            // Keep progress bar logic but remove text
            const parts = exerciseRegex.exec(formattedText);
            if (parts) {
                const current = parseInt(parts[1]);
                const total = parseInt(parts[2]);
                const percent = (current / total) * 100;
                if (progressBar) {
                    progressBar.style.width = `${percent}%`;
                }
            }
            formattedText = formattedText.replace(exerciseRegex, '').trim();
        }


        // Remove Exercise Identifier [ID: PMAT1N0001]
        const exerciseIdRegex = /\[ID:\s*([^\]]+)\]/gi;
        formattedText = formattedText.replace(exerciseIdRegex, '');


        // Parse custom interactive buttons: [BOTON: text]
        let interactiveButtonsHtml = '';

        if (formattedText.includes('[BOTON:')) {
            // Extract the hidden correct answer key FIRST (before removing it from text)
            const correctAnswerMatch = formattedText.match(/\[RESPUESTA_CORRECTA:\s*([^\]]+)\]/i);
            if (correctAnswerMatch) {
                window.currentCorrectAnswer = correctAnswerMatch[1].trim();
                // Remove the hidden tag from the displayed text
                formattedText = formattedText.replace(/\[RESPUESTA_CORRECTA:[^\]]+\]/gi, '').trim();
            }

            // Extract all button matches
            const buttonRegex = /\[BOTON:\s*([^\]]+)\]/g;
            let match;
            const buttons = [];

            while ((match = buttonRegex.exec(formattedText)) !== null) {
                buttons.push(match[1].trim());
            }

            // Remove the raw syntax from the message text
            formattedText = formattedText.replace(buttonRegex, '').trim();

            // Generate HTML for the interactive buttons container
            if (buttons.length > 0) {
                // Safeguard: Disable all PREVIOUS interactive buttons in the chat to avoid duplication and clutter
                document.querySelectorAll('.interactive-btn').forEach(btn => {
                    btn.disabled = true;
                    btn.style.opacity = '0.6';
                    btn.style.pointerEvents = 'none';
                });

                interactiveButtonsHtml = '<div class="interactive-options">';
                buttons.forEach(btnText => {
                    interactiveButtonsHtml += `<button class="interactive-btn" onclick="window.handleInteractiveChoice('${btnText.replace(/'/g, "\\'")}', this)">${btnText}</button>`;
                });
                interactiveButtonsHtml += '</div>';
            }
        }

        // Always convert markdown-like bold text **text** to HTML just in case marked missed it
        formattedText = formattedText.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');

        // No longer using stylized labels for Explicación to reduce repetition

        // Convert any "quoted text" to bold (as requested by user)
        // CRITICAL FIX: Skip this if the text looks like an SVG attribute (e.g. fill="purple" or width="200")
        // We use a negative lookbehind/lookahead strategy or simply avoid common SVG keywords
        formattedText = formattedText.replace(/(?<![=a-zA-Z])"([^"<>]+)"(?![=a-zA-Z])/g, '<strong>$1</strong>');

        // Process assistant markdown text through Marked if available
        if (!isHTML && sender === 'assistant' && window.marked && typeof window.marked.parse === 'function') {
            const clean = cleanMarkdownText(formattedText);
            formattedText = window.marked.parse(clean);
        } else if (!isHTML) {
            // Convert newlines to <br>
            formattedText = formattedText.replace(/\n/g, '<br>');
        }

        // Remove edge `<br>` tags that might be left over from removals
        formattedText = formattedText.replace(/^(<br>\s*)+|(<br>\s*)+$/g, '').trim();

        // Check if the resulting bubble would be completely empty visually
        // Remove HTML tags temporarily to check if there is actual text
        const tempCheck = document.createElement('div');
        tempCheck.innerHTML = formattedText;
        const textContent = tempCheck.textContent || tempCheck.innerText || '';

        let theoryActionButtonsHtml = '';
        if (sender === 'assistant' && !interactiveButtonsHtml && !preventTheoryButtons && !formattedText.includes('theory-action-buttons')) {
            theoryActionButtonsHtml = getTheoryActionButtonsHtml(true);
            if (theoryActionButtonsHtml) {
                document.querySelectorAll('.theory-action-buttons').forEach(el => el.remove());
            }
        }

        if (!mediaHtml && !textContent.trim() && !interactiveButtonsHtml && !theoryActionButtonsHtml) {
            return;
        }

        contentEl.innerHTML = mediaHtml + formattedText + interactiveButtonsHtml + theoryActionButtonsHtml;
        msgEl.appendChild(contentEl);
        chatMessages.appendChild(msgEl);

        // Smart scroll (align to topic top if active, or scroll to bottom)
        if (!preventScroll) {
            smartScrollToBottom();
        }

        // Speak the message if audio is enabled and it's from the assistant
        if (sender === 'assistant' && !isHidden && !preventAudio) {
            // The incoming text is already parsed as HTML by marked.js, so we first strip all HTML tags
            let tempDiv = document.createElement("div");
            tempDiv.innerHTML = text;
            let cleanText = tempDiv.textContent || tempDiv.innerText || "";

            // Now clean out the proprietary bracket syntax that remains in the plain text
            cleanText = cleanText.replace(/\[BOTON:.*?\]/gi, ''); // Remove button tags
            cleanText = cleanText.replace(/\[CORRECTO\]/gi, ''); // Remove grading tags
            cleanText = cleanText.replace(/\[INCORRECTO\]/gi, '');
            cleanText = cleanText.replace(/\[CORRECT\]/gi, '');
            cleanText = cleanText.replace(/\[INCORRECT\]/gi, '');
            speakText(cleanText.trim());
        }
    }

    // Process the full response text for audio before splitting it into visual bubbles
    function playAudioForResponse(rawText) {
        if (!audioEnabled || !window.speechSynthesis) return;
        let tempDiv = document.createElement("div");
        // Parse markdown to HTML first, so characters like ** doesn't get spoken
        tempDiv.innerHTML = marked.parse(rawText);
        let cleanText = tempDiv.textContent || tempDiv.innerText || "";
        cleanText = cleanText.replace(/\[BOTON:.*?\]/gi, '');
        cleanText = cleanText.replace(/\[CORRECTO\]/gi, '');
        cleanText = cleanText.replace(/\[INCORRECTO\]/gi, '');
        cleanText = cleanText.replace(/\[CORRECT\]/gi, '');
        cleanText = cleanText.replace(/\[INCORRECT\]/gi, '');
        speakText(cleanText.trim());
    }

    // Speak helper using Web Speech API
    function speakText(text) {
        if (!audioEnabled || !window.speechSynthesis) return;

        window.speechSynthesis.cancel(); // Stop whatever is currently playing

        if (!text) return;

        const utterance = new SpeechSynthesisUtterance(text);

        // Select language based on subject
        if (currentSubject === 'ingles') {
            utterance.lang = 'en-GB';
        } else if (currentSubject === 'valenciano') {
            utterance.lang = 'ca-ES'; // Catalan/Valencian usually works
        } else {
            utterance.lang = 'es-ES';
        }

        // Try to pick a natural voice
        const voices = window.speechSynthesis.getVoices();
        // Find a male voice from all voices first (prioritizing the requested ones)
        const maleNames = ["Diego", "Jorge", "Jordi", "Daniel", "Arthur", "Pablo"];
        const boyVoice = voices.find(v => maleNames.some(name => v.name.includes(name)));

        if (boyVoice) {
            utterance.voice = boyVoice;
            // Also override the lang if we picked a specific voice to match its internal lang
            utterance.lang = boyVoice.lang;
        } else {
            // Fallback: filter by language prefix and pick the best available
            const targetVoices = voices.filter(v => v.lang.startsWith(utterance.lang.substring(0, 2)));
            if (targetVoices.length > 0) {
                utterance.voice = targetVoices[0];
                const premium = targetVoices.find(v =>
                    (v.name.includes("Premium") || v.name.includes("Enhanced") || v.name.includes("Google")) &&
                    !v.name.includes("Monica") && !v.name.includes("Victoria") && !v.name.includes("Paulina")
                );
                if (premium) utterance.voice = premium;
            }
        }

        utterance.rate = 1.0;
        utterance.pitch = 1.1; // Slightly higher pitch for a friendlier/teacher tone

        window.speechSynthesis.speak(utterance);
    }

    function addLoadingIndicator(preventScroll = false) {
        const id = 'loading-' + Date.now();
        const msgDiv = document.createElement('div');
        msgDiv.className = 'message assistant';
        msgDiv.id = id;

        msgDiv.innerHTML = `
            <div class="bubble typing-indicator">
                <div class="dot"></div>
                <div class="dot"></div>
                <div class="dot"></div>
            </div>
        `;

        chatMessages.appendChild(msgDiv);
        if (!preventScroll) {
            smartScrollToBottom();
        }

        return id;
    }

    function removeMessage(id) {
        const el = document.getElementById(id);
        if (el) el.remove();
    }




    // Function to play the magical star animation
    function playSuccessAnimation() {
        const star = document.createElement('div');
        star.className = 'success-star';
        // Use an SVG to allow for perfectly soft, rounded corners while keeping it solid yellow
        star.innerHTML = `<svg viewBox="0 0 24 24" width="100" height="100" fill="#FFD700" stroke="#F59E0B" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"><path d="M12 17.27L18.18 21l-1.64-7.03L22 9.24l-7.19-.61L12 2 9.19 8.63 2 9.24l5.46 4.73L5.82 21z"/></svg>`;
        document.body.appendChild(star);

        // Play success sound
        const audio = new Audio('/static/audio/acierto.mp3');
        audio.play().catch(e => console.log('Audio autoplay prevented:', e));

        // Remove from DOM after animation completes (1.65 seconds)
        setTimeout(() => {
            star.remove();
        }, 1650);
    }

    window.handleTheoryAction = function(action, btnEl) {
        // Remove ALL existing theory action buttons from DOM as soon as any action is clicked
        document.querySelectorAll('.theory-action-buttons').forEach(el => el.remove());

        if (action === 'theory') {
            window._hasTheoryAppeared = true;
            window._isTheoryActive = true;
            window._isEasierActive = false;
            window._isExampleActive = false;
            const userMsg = (currentSubject === 'valenciano') 
                ? "Vull veure la teoria d'aquest tema." 
                : "Quiero ver la teoría de este tema.";
            addMessage(userMsg, 'user', false, false, false, null, null, false, null, true);
            const lastUserMsg = chatMessages.querySelector('.message.user:last-child');
            if (lastUserMsg) {
                window._currentTopicUserMsg = lastUserMsg;
                scrollToCurrentTopic(true);
            }

            const loadingId = addLoadingIndicator(true);
            let staticFound = false;
            (async () => {
                try {
                    const gradeMatch = (activeSessionCurso || '').match(/\d+/);
                    const grade = gradeMatch ? parseInt(gradeMatch[0]) : 0;
                    const expParams = new URLSearchParams({ 
                        subject: currentSubject, 
                        grade: grade, 
                        bloque: activeSessionBloque || '', 
                        contenido: activeSessionContenido || '' 
                    });
                    const expResp = await fetch(`/explanations/get?${expParams}`);
                    if (expResp.ok) {
                        const expData = await expResp.json();
                        window._currentExpData = expData;
                        if (hasUsableContent(expData.content)) {
                            removeMessage(loadingId);
                            addMessageWithTypewriter(expData.content, expData.visual_url, null);
                            staticFound = true;
                        }
                    }
                } catch (e) {
                    console.error(e);
                }

                if (!staticFound) {
                    removeMessage(loadingId);
                    const notFoundMsg = (currentSubject === 'valenciano')
                        ? "Aquest tema encara no té una explicació teòrica guardada."
                        : "Este tema aún no dispone de una explicación teórica guardada.";
                    addMessage(notFoundMsg, 'assistant', false, false, false, null, null, true);
                }
            })();
        } else if (action === 'easier') {
            window._hasEasierAppeared = true;
            window._isTheoryActive = false;
            window._isEasierActive = true;
            window._isExampleActive = false;
            const userMsg = (currentSubject === 'valenciano') 
                ? "Pots explicar-ho de forma més fàcil?" 
                : "¿Me lo puedes explicar más fácil?";
            addMessage(userMsg, 'user', false, false, false, null, null, false, null, true);
            const lastUserMsg = chatMessages.querySelector('.message.user:last-child');
            if (lastUserMsg) {
                window._currentTopicUserMsg = lastUserMsg;
                scrollToCurrentTopic(true);
            }
            
            const loadingId = addLoadingIndicator(true);
            let staticFound = false;
            (async () => {
                try {
                    const gradeMatch = (activeSessionCurso || '').match(/\d+/);
                    const grade = gradeMatch ? parseInt(gradeMatch[0]) : 0;
                    const expParams = new URLSearchParams({ 
                        subject: currentSubject, 
                        grade: grade, 
                        bloque: activeSessionBloque || '', 
                        contenido: activeSessionContenido || '' 
                    });
                    const expResp = await fetch(`/explanations/get?${expParams}`);
                    if (expResp.ok) {
                        const expData = await expResp.json();
                        window._currentExpData = expData;
                        if (hasUsableContent(expData.easier_version)) {
                            removeMessage(loadingId);
                            addMessageWithTypewriter(expData.easier_version.trim(), expData.easier_visual_url || expData.visual_url, null);
                            staticFound = true;
                        }
                    }
                } catch (e) {
                    console.error(e);
                }

                if (!staticFound) {
                    removeMessage(loadingId);
                    const notFoundMsg = (currentSubject === 'valenciano')
                        ? "Aquest tema encara no té una versió adaptada ('Més fàcil') guardada."
                        : "Este tema aún no dispone de una versión adaptada ('Más fácil') guardada.";
                    addMessage(notFoundMsg, 'assistant', false, false, false, null, null, true);
                }
            })();
        } else if (action === 'example') {
            window._hasExampleAppeared = true;
            window._isTheoryActive = false;
            window._isEasierActive = false;
            window._isExampleActive = true;
            const userMsg = (currentSubject === 'valenciano') 
                ? "Dona'm un altre exemple pràctic." 
                : "Dame algún ejemplo.";
            addMessage(userMsg, 'user', false, false, false, null, null, false, null, true);
            const lastUserMsg = chatMessages.querySelector('.message.user:last-child');
            if (lastUserMsg) {
                window._currentTopicUserMsg = lastUserMsg;
                scrollToCurrentTopic(true);
            }

            const loadingId = addLoadingIndicator(true);
            let staticFound = false;
            (async () => {
                try {
                    const gradeMatch = (activeSessionCurso || '').match(/\d+/);
                    const grade = gradeMatch ? parseInt(gradeMatch[0]) : 0;
                    const expParams = new URLSearchParams({ 
                        subject: currentSubject, 
                        grade: grade, 
                        bloque: activeSessionBloque || '', 
                        contenido: activeSessionContenido || '' 
                    });
                    const expResp = await fetch(`/explanations/get?${expParams}`);
                    if (expResp.ok) {
                        const expData = await expResp.json();
                        window._currentExpData = expData;
                        if (hasUsableContent(expData.examples)) {
                            removeMessage(loadingId);
                            let formattedEx = expData.examples.trim();
                            try {
                                const parsed = JSON.parse(formattedEx);
                                if (Array.isArray(parsed)) {
                                    formattedEx = parsed.map(ex => {
                                        if (typeof ex === 'string') {
                                            return ex.replace(/^•\s*/, '').trim();
                                        }
                                        if (ex && typeof ex === 'object') {
                                            const parts = [];
                                            if (ex.title) parts.push(`**${ex.title}**`);
                                            if (ex.enunciado) parts.push(ex.enunciado);
                                            if (Array.isArray(ex.pasos) && ex.pasos.length > 0) {
                                                parts.push(ex.pasos.map(p => `- ${p}`).join('\n'));
                                            }
                                            if (ex.resultado) parts.push(`**Resultado:** ${ex.resultado}`);
                                            if (parts.length > 0) return parts.join('\n\n');
                                            return Object.values(ex).filter(Boolean).join(' ');
                                        }
                                        return String(ex);
                                    }).filter(Boolean).join('\n\n---\n\n');
                                }
                            } catch(e){}
                            addMessageWithTypewriter(formattedEx, expData.examples_visual_url || expData.visual_url, null);
                            staticFound = true;
                        }
                    }
                } catch (e) {
                    console.error(e);
                }

                if (!staticFound) {
                    removeMessage(loadingId);
                    const notFoundMsg = (currentSubject === 'valenciano')
                        ? "Aquest tema encara no té exemples pràctics guardats."
                        : "Este tema aún no dispone de ejemplos prácticos guardados.";
                    addMessage(notFoundMsg, 'assistant', false, false, false, null, null, true);
                }
            })();
        }
    };
});
