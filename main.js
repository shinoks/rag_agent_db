const API_URL = 'http://localhost:8001';
let currentChunksOffset = null;
let currentEditingId = null;

// -----------------------------------------------------------------------------------------
// Tester Agenta (RAG with Ollama)
// -----------------------------------------------------------------------------------------
async function askAgent() {
    const input = document.getElementById('chat-input');
    const query = input.value.trim();
    if (!query) return;

    const chatWindow = document.getElementById('chat-window');

    // Add user message
    const userMsg = document.createElement('div');
    userMsg.style.alignSelf = 'flex-end';
    userMsg.style.background = 'var(--primary)';
    userMsg.style.padding = '0.75rem';
    userMsg.style.borderRadius = '0.5rem';
    userMsg.style.maxWidth = '80%';
    userMsg.innerText = query;
    chatWindow.appendChild(userMsg);

    input.value = '';
    chatWindow.scrollTop = chatWindow.scrollHeight;

    // Add loading message
    const aiMsg = document.createElement('div');
    aiMsg.style.alignSelf = 'flex-start';
    aiMsg.style.background = '#1e293b';
    aiMsg.style.padding = '0.75rem';
    aiMsg.style.borderRadius = '0.5rem';
    aiMsg.style.maxWidth = '80%';
    aiMsg.innerText = 'Agent myśli...';
    chatWindow.appendChild(aiMsg);

    try {
        const res = await fetch(`${API_URL}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query })
        });
        const data = await res.json();

        if (res.ok) {
            aiMsg.innerText = data.answer;
            renderSources(data.sources);
        } else {
            aiMsg.innerText = 'Błąd: ' + (data.detail || 'Wystąpił nieoczekiwany błąd.');
        }
    } catch (e) {
        aiMsg.innerText = 'Błąd połączenia z serwerem.';
    } finally {
        chatWindow.scrollTop = chatWindow.scrollHeight;
    }
}

function renderSources(sources) {
    const area = document.getElementById('sources-area');
    const list = document.getElementById('sources-list');

    if (!sources || sources.length === 0) {
        area.style.display = 'none';
        return;
    }

    area.style.display = 'block';
    list.innerHTML = sources.map(s => `
        <div class="chunk-card" style="margin-bottom:0.5rem; padding:0.75rem; font-size:0.85rem;">
            <div class="chunk-meta">Źródło: ${s.metadata.source_file}</div>
            <div class="chunk-content">${s.content}</div>
        </div>
    `).join('');
}

// Add enter key support for chat
document.getElementById('chat-input')?.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') askAgent();
});

// Routing
function showTab(tab, event) {
    document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));
    if (event) event.target.classList.add('active');

    document.getElementById('tab-files').style.display = tab === 'files' ? 'block' : 'none';
    document.getElementById('tab-chunks').style.display = tab === 'chunks' ? 'block' : 'none';
    document.getElementById('tab-tester').style.display = tab === 'tester' ? 'block' : 'none';

    if (tab === 'files') loadFiles();
    if (tab === 'chunks') {
        currentChunksOffset = null;
        document.getElementById('chunk-list').innerHTML = '';
        loadChunks();
    }
}

// File Management
async function loadFiles() {
    const res = await fetch(`${API_URL}/files`);
    const files = await res.json();
    const tbody = document.getElementById('file-list');
    tbody.innerHTML = files.map(f => `
        <tr>
            <td>${f.name}</td>
            <td>${(f.size / 1024).toFixed(1)} KB</td>
            <td>${new Date(f.modified * 1000).toLocaleString()}</td>
        </tr>
    `).join('');
}

async function scanFiles(event) {
    const btn = event.target;
    btn.disabled = true;
    btn.innerText = 'Skanowanie...';
    try {
        const res = await fetch(`${API_URL}/scan`, { method: 'POST' });
        const data = await res.json();
        alert('Sukces: ' + data.message);
        loadFiles();
    } catch (e) {
        alert('Błąd: ' + e);
    } finally {
        btn.disabled = false;
        btn.innerText = '🔄 Skanuj i Synchronizuj';
    }
}

// Chunk Management
async function loadChunks(append = false) {
    let url = `${API_URL}/chunks?limit=20`;
    if (currentChunksOffset) url += `&offset=${currentChunksOffset}`;

    const res = await fetch(url);
    const data = await res.json();
    currentChunksOffset = data.next_offset;

    const list = document.getElementById('chunk-list');
    const html = data.chunks.map(c => `
        <div class="chunk-card" data-id="${c.id}">
            <div class="chunk-meta">ID: ${c.id} | Źródło: ${c.metadata.source_file || 'Nieznane'}</div>
            <div class="chunk-content">${c.content}</div>
            <div style="display:flex; gap:0.5rem; margin-top:0.5rem;">
                <button class="btn btn-primary" onclick="openEditModal('${c.id}')" style="padding:0.3rem 0.6rem; font-size:0.8rem;">Edytuj</button>
                <button class="btn btn-danger" onclick="deleteChunk('${c.id}')" style="padding:0.3rem 0.6rem; font-size:0.8rem;">Usuń</button>
            </div>
        </div>
    `).join('');

    if (append) list.innerHTML += html;
    else list.innerHTML = html;

    document.getElementById('load-more').innerText = 'Załaduj więcej';
    document.getElementById('load-more').style.display = currentChunksOffset ? 'block' : 'none';
}

async function deleteChunk(id) {
    if (!confirm('Czy na pewno chcesz usunąć ten fragment?')) return;
    await fetch(`${API_URL}/chunks/${id}`, { method: 'DELETE' });
    document.querySelector(`.chunk-card[data-id="${id}"]`).remove();
}

function openEditModal(id) {
    const card = document.querySelector(`.chunk-card[data-id="${id}"]`);
    const content = card.querySelector('.chunk-content').innerText;
    currentEditingId = id;
    document.getElementById('edit-content').value = content;
    document.getElementById('edit-modal').style.display = 'flex';
}

function closeModal() {
    document.getElementById('edit-modal').style.display = 'none';
}

async function saveChunk() {
    const content = document.getElementById('edit-content').value;
    const card = document.querySelector(`.chunk-card[data-id="${currentEditingId}"]`);

    // We assume metadata stays same for now in this simple UI
    const res = await fetch(`${API_URL}/chunks/${currentEditingId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content, metadata: {} })
    });

    if (res.ok) {
        card.querySelector('.chunk-content').innerText = content;
        closeModal();
    }
}

// Upload Handling
const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');

dropZone.onclick = () => fileInput.click();

fileInput.onchange = (e) => handleFiles(e.target.files);

dropZone.ondragover = (e) => { e.preventDefault(); dropZone.classList.add('active'); };
dropZone.ondragleave = () => dropZone.classList.remove('active');
dropZone.ondrop = (e) => {
    e.preventDefault();
    dropZone.classList.remove('active');
    handleFiles(e.dataTransfer.files);
};

async function handleFiles(files) {
    for (const file of files) {
        const formData = new FormData();
        formData.append('file', file);
        await fetch(`${API_URL}/upload`, { method: 'POST', body: formData });
    }
    loadFiles();
}

// Init
loadFiles();
