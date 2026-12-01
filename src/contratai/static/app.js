
const chat = document.querySelector('#chat');
const form = document.querySelector('#form');
const input = document.querySelector('#message');
const send = document.querySelector('#send');

// Configuración del formato Markdown.
marked.setOptions({
    breaks: true,
    gfm: true
});

// Convierte Markdown a HTML seguro.
function renderMarkdown(text) {
    const html = marked.parse(text || '');

    return DOMPurify.sanitize(html);
}

// Crea una burbuja de conversación.
function bubble(text, who = 'bot') {
    const d = document.createElement('div');
    d.className = 'bubble ' + who;

    if (who === 'bot') {
        d.innerHTML = renderMarkdown(text);
    } else {
        d.textContent = text;
    }

    chat.appendChild(d);
    chat.scrollTop = chat.scrollHeight;

    return d;
}

// Actualiza progresivamente el contenido de Gemini.
function updateAnswer(element, text) {
    element.innerHTML = renderMarkdown(text);
    chat.scrollTop = chat.scrollHeight;
}

// Agrega información del módulo al finalizar.
function addMetadata(module, retrieved) {
    const footer = document.createElement('div');
    footer.className = 'answer-metadata';

    let content = 'Módulo: ' + (module || 'General');

    if (retrieved?.length) {
        content += '\nFuentes documentales: ' +
            retrieved.map(
                item => item.fuente + ' #' + item.fragmento
            ).join(', ');
    }

    footer.textContent = content;
    chat.appendChild(footer);
    chat.scrollTop = chat.scrollHeight;
}

async function ask(q) {
    if (!q.trim() || send.disabled) return;

    bubble(q, 'user');
    input.value = '';
    send.disabled = true;

    const answer = bubble('Conectando con Gemini...');

    let fullText = '';
    let module = '';
    let retrieved = [];
    let receivedText = false;
    let buffer = '';

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ message: q })
        });

        if (!response.ok) {
            const errorData = await response.json();

            throw new Error(
                errorData.error || `Error del servidor: ${response.status}`
            );
        }

        if (!response.body) {
            throw new Error('El navegador no permite recibir streaming.');
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        while (true) {
            const { value, done } = await reader.read();

            if (done) break;

            buffer += decoder.decode(value, { stream: true });

            const lines = buffer.split('\n');
            buffer = lines.pop() || '';

            for (const line of lines) {
                if (!line.trim()) continue;

                const event = JSON.parse(line);

                if (event.type === 'meta') {
                    module = event.module || '';
                    answer.textContent = 'Gemini está escribiendo...';
                }

                if (event.type === 'chunk') {
                    if (!receivedText) {
                        receivedText = true;
                    }

                    fullText += event.text;

                    // Renderiza Markdown durante el streaming.
                    updateAnswer(answer, fullText);
                }

                if (event.type === 'done') {
                    retrieved = event.retrieved || [];
                }

                if (event.type === 'error') {
                    throw new Error(event.message);
                }
            }
        }

        if (buffer.trim()) {
            const event = JSON.parse(buffer);

            if (event.type === 'error') {
                throw new Error(event.message);
            }

            if (event.type === 'done') {
                retrieved = event.retrieved || [];
            }
        }

        if (!receivedText) {
            throw new Error('Gemini no devolvió una respuesta.');
        }

        // Renderizado final y definitivo.
        updateAnswer(answer, fullText);

        // Información complementaria separada de la respuesta.
        addMetadata(module, retrieved);

    } catch (error) {
        answer.textContent =
            'No se pudo generar la respuesta: ' + error.message;

        console.error('Error en ContratAI:', error);

    } finally {
        send.disabled = false;
        input.focus();
        chat.scrollTop = chat.scrollHeight;
    }
}

// Envío del formulario.
form.addEventListener('submit', event => {
    event.preventDefault();
    ask(input.value);
});

// Preguntas sugeridas.
document.querySelectorAll('.examples button').forEach(button => {
    button.addEventListener('click', () => {
        ask(button.textContent);
    });
});

// Estado de conexión.
fetch('/api/health')
    .then(response => response.json())
    .then(data => {
        document.querySelector('#status').textContent =
            data.gemini_configured
                ? 'API configurada'
                : 'Falta API Key';
    })
    .catch(() => {
        document.querySelector('#status').textContent =
            'Sin conexión';
    });
