/**
 * Lógica Frontend do Jogo UNO 1v1 (Jogador vs Computador — Baralho Oficial 108 Cartas)
 * Comunica-se com os endpoints JSON do Django, gerencia o Seletor de Cores para Coringa/+4
 * e anima as jogadas em tempo real com suporte otimizado para Mobile/APK.
 */

let isAnimating = false;
let soundEnabled = true;
let audioCtx = null;
let pendingWildCard = null;

const COLOR_LABELS_PT = {
    red: 'Vermelho',
    blue: 'Azul',
    green: 'Verde',
    yellow: 'Amarelo',
};

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

function playSound(type) {
    if (!soundEnabled) return;
    try {
        if (!audioCtx) {
            audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        }
        if (audioCtx.state === 'suspended') {
            audioCtx.resume();
        }
        const now = audioCtx.currentTime;
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.connect(gain);
        gain.connect(audioCtx.destination);

        if (type === 'card') {
            osc.type = 'triangle';
            osc.frequency.setValueAtTime(340, now);
            osc.frequency.exponentialRampToValueAtTime(580, now + 0.09);
            gain.gain.setValueAtTime(0.16, now);
            gain.gain.exponentialRampToValueAtTime(0.01, now + 0.1);
            osc.start(now);
            osc.stop(now + 0.1);
        } else if (type === 'action') {
            osc.type = 'sawtooth';
            osc.frequency.setValueAtTime(280, now);
            osc.frequency.exponentialRampToValueAtTime(720, now + 0.18);
            gain.gain.setValueAtTime(0.14, now);
            gain.gain.exponentialRampToValueAtTime(0.01, now + 0.19);
            osc.start(now);
            osc.stop(now + 0.19);
        } else if (type === 'wild') {
            const notes = [440, 554.37, 659.25, 880];
            notes.forEach((freq, idx) => {
                const o = audioCtx.createOscillator();
                const g = audioCtx.createGain();
                o.type = 'triangle';
                o.connect(g);
                g.connect(audioCtx.destination);
                o.frequency.setValueAtTime(freq, now + idx * 0.055);
                g.gain.setValueAtTime(0.15, now + idx * 0.055);
                g.gain.exponentialRampToValueAtTime(0.008, now + idx * 0.055 + 0.16);
                o.start(now + idx * 0.055);
                o.stop(now + idx * 0.055 + 0.16);
            });
        } else if (type === 'draw') {
            osc.type = 'sine';
            osc.frequency.setValueAtTime(240, now);
            osc.frequency.exponentialRampToValueAtTime(360, now + 0.08);
            gain.gain.setValueAtTime(0.14, now);
            gain.gain.exponentialRampToValueAtTime(0.01, now + 0.09);
            osc.start(now);
            osc.stop(now + 0.09);
        } else if (type === 'invalid') {
            osc.type = 'square';
            osc.frequency.setValueAtTime(160, now);
            osc.frequency.setValueAtTime(120, now + 0.07);
            gain.gain.setValueAtTime(0.12, now);
            gain.gain.exponentialRampToValueAtTime(0.01, now + 0.15);
            osc.start(now);
            osc.stop(now + 0.15);
        } else if (type === 'win') {
            const notes = [523.25, 659.25, 783.99, 1046.5];
            notes.forEach((freq, idx) => {
                const o = audioCtx.createOscillator();
                const g = audioCtx.createGain();
                o.type = 'triangle';
                o.connect(g);
                g.connect(audioCtx.destination);
                o.frequency.setValueAtTime(freq, now + idx * 0.1);
                g.gain.setValueAtTime(0.18, now + idx * 0.1);
                g.gain.exponentialRampToValueAtTime(0.008, now + idx * 0.1 + 0.25);
                o.start(now + idx * 0.1);
                o.stop(now + idx * 0.1 + 0.25);
            });
        } else if (type === 'lose') {
            const notes = [392.0, 349.23, 311.13, 261.63];
            notes.forEach((freq, idx) => {
                const o = audioCtx.createOscillator();
                const g = audioCtx.createGain();
                o.type = 'sawtooth';
                o.connect(g);
                g.connect(audioCtx.destination);
                o.frequency.setValueAtTime(freq, now + idx * 0.12);
                g.gain.setValueAtTime(0.12, now + idx * 0.12);
                g.gain.exponentialRampToValueAtTime(0.008, now + idx * 0.12 + 0.26);
                o.start(now + idx * 0.12);
                o.stop(now + idx * 0.12 + 0.26);
            });
        }
    } catch (e) {
        // Ignora caso o navegador bloqueie áudio antes de interação
    }
}

function createCardElement(card, options = {}) {
    const { interactive = false, animatePop = false } = options;
    const el = document.createElement('div');
    el.className = `uno-card color-${card.color}`;

    if (card.value === 'wild_draw4') {
        el.classList.add('card-wild-draw4');
    } else if (card.value === 'wild') {
        el.classList.add('card-wild');
    }

    if (animatePop) {
        el.classList.add('discard-pop');
    }

    if (interactive) {
        if (card.playable) {
            el.classList.add('is-playable');
            el.title = `Jogar ${card.display_name}`;
        } else {
            el.classList.add('not-playable');
            el.title = `${card.display_name} — Não combina com a cor atual ou símbolo do topo`;
        }
        el.addEventListener('click', () => handleCardClick(card, el));
    }

    const showSubtitle = card.type === 'action' || card.type === 'wild';
    const subtitleHtml = showSubtitle
        ? `<span class="uno-card-subtitle">${card.action_title}</span>`
        : '';

    el.innerHTML = `
        <span class="uno-card-corner top-left">${card.label}</span>
        <div class="uno-card-oval">
            <span class="uno-card-center">${card.label}</span>
        </div>
        <span class="uno-card-corner bottom-right">${card.label}</span>
        ${subtitleHtml}
    `;
    return el;
}

function renderBotHand(count) {
    const botHandEl = document.getElementById('bot-hand');
    const botCountEl = document.getElementById('bot-card-count');
    const botUnoBadge = document.getElementById('bot-uno-badge');

    botCountEl.textContent = `${count} ${count === 1 ? 'carta' : 'cartas'}`;
    botUnoBadge.style.display = count === 1 ? 'inline-block' : 'none';

    botHandEl.innerHTML = '';
    const maxVisible = window.innerWidth <= 430 ? Math.min(count, 10) : Math.min(count, 14);
    for (let i = 0; i < maxVisible; i++) {
        const back = document.createElement('div');
        back.className = 'bot-card-back';
        botHandEl.appendChild(back);
    }
}

function renderActiveColor(activeColor, activeColorName, isWildTop) {
    const tableArea = document.getElementById('table-area');
    const indicator = document.getElementById('active-color-indicator');
    const colorNameEl = document.getElementById('active-color-name');
    const wildTagEl = document.getElementById('wild-color-tag');

    const safeColor = COLOR_LABELS_PT[activeColor] ? activeColor : 'red';
    const safeName = activeColorName || COLOR_LABELS_PT[safeColor];

    tableArea.setAttribute('data-active-color', safeColor);
    indicator.className = `active-color-pill color-${safeColor}${isWildTop ? ' is-wild-top' : ''}`;
    colorNameEl.textContent = safeName;
    wildTagEl.style.display = isWildTop ? 'inline-block' : 'none';
}

function renderTopDiscard(topCard, activeColor, activeColorName, animate = true) {
    const slot = document.getElementById('discard-pile-slot');
    const activeInfo = document.getElementById('active-card-info');

    slot.innerHTML = '';
    if (topCard) {
        slot.appendChild(createCardElement(topCard, { interactive: false, animatePop: animate }));
        const isWildTop = topCard.type === 'wild' || topCard.color === 'wild';
        const resolvedColor = activeColor || (isWildTop ? 'red' : topCard.color);
        const resolvedColorName = activeColorName || COLOR_LABELS_PT[resolvedColor] || '';

        activeInfo.textContent = isWildTop
            ? `${topCard.display_name} → ${resolvedColorName}`
            : `${topCard.display_name}`;

        renderActiveColor(resolvedColor, resolvedColorName, isWildTop);
    }
}

function renderPlayerHand(cards, interactive = true) {
    const container = document.getElementById('player-hand');
    const playerCountEl = document.getElementById('player-card-count');
    const playerUnoBadge = document.getElementById('player-uno-badge');

    playerCountEl.textContent = `${cards.length} ${cards.length === 1 ? 'carta' : 'cartas'}`;
    playerUnoBadge.style.display = cards.length === 1 ? 'inline-block' : 'none';

    container.innerHTML = '';
    cards.forEach((card) => {
        const cardCopy = { ...card };
        if (!interactive) {
            cardCopy.playable = false;
        }
        container.appendChild(createCardElement(cardCopy, { interactive }));
    });
}

function renderStatsAndHistory(stats) {
    if (!stats) return;
    document.getElementById('stat-player-wins').textContent = stats.vitorias_jogador ?? 0;
    document.getElementById('stat-bot-wins').textContent = stats.vitorias_bot ?? 0;
    document.getElementById('stat-total-matches').textContent = stats.total_partidas ?? 0;
    document.getElementById('stat-win-rate').textContent = `${stats.taxa_vitoria ?? 0}%`;

    document.getElementById('top-player-wins').textContent = stats.vitorias_jogador ?? 0;
    document.getElementById('top-bot-wins').textContent = stats.vitorias_bot ?? 0;

    const historyContainer = document.getElementById('history-list');
    historyContainer.innerHTML = '';
    const items = stats.historico || [];

    if (items.length === 0) {
        historyContainer.innerHTML = `
            <div class="history-item" style="justify-content:center; color:#94a3b8;">
                Nenhuma partida finalizada ainda.
            </div>
        `;
        return;
    }

    items.forEach((item) => {
        const isPlayer = item.vencedor === 'JOGADOR';
        const row = document.createElement('div');
        row.className = 'history-item';
        row.innerHTML = `
            <div>
                <div class="history-winner ${isPlayer ? 'win-player' : 'win-bot'}">
                    ${isPlayer ? '🏆 Você venceu' : '🤖 Bot venceu'}
                </div>
                <div class="history-meta">${item.data_hora}</div>
            </div>
            <div style="text-align:right;">
                <div style="font-weight:700; color:#e2e8f0;">${item.turnos} turnos</div>
                <div class="history-meta">Restaram ${item.cartas_restantes_perdedor} cartas</div>
            </div>
        `;
        historyContainer.appendChild(row);
    });
}

function renderLog(logEntries) {
    const logEl = document.getElementById('match-log');
    logEl.innerHTML = '';
    const entries = (logEntries || []).slice().reverse();
    entries.forEach((txt) => {
        const li = document.createElement('li');
        li.textContent = txt;
        logEl.appendChild(li);
    });
}

function renderFullState(data, animateDiscard = false) {
    renderBotHand(data.bot_card_count);
    renderTopDiscard(data.top_card, data.current_color, data.current_color_name, animateDiscard);
    renderPlayerHand(data.player_hand, !isAnimating && data.status === 'playing' && data.turn === 'player');

    document.getElementById('deck-count').textContent = `${data.deck_count} no monte`;
    document.getElementById('turn-counter').textContent = data.turn_count;
    document.getElementById('status-message').textContent = data.message;

    const turnBadge = document.getElementById('turn-badge');
    if (data.status === 'finished') {
        turnBadge.className = 'turn-badge bot-turn';
        turnBadge.textContent = 'FIM DE JOGO';
    } else if (data.turn === 'player') {
        turnBadge.className = 'turn-badge player-turn';
        turnBadge.textContent = 'SUA VEZ';
    } else {
        turnBadge.className = 'turn-badge bot-turn';
        turnBadge.textContent = 'VEZ DO BOT 🤖';
    }

    // Botão de comprar carta e dica de compra
    const drawBtn = document.getElementById('draw-pile-btn');
    const drawHint = document.getElementById('draw-hint');
    const passBtn = document.getElementById('pass-turn-btn');

    const canDraw = !isAnimating && data.status === 'playing' && data.turn === 'player' && !data.has_drawn_this_turn;
    drawBtn.disabled = !canDraw;

    if (canDraw && !data.has_playable_card) {
        drawBtn.classList.add('suggest-draw');
        drawHint.textContent = 'Sem jogada! +1';
    } else {
        drawBtn.classList.remove('suggest-draw');
        drawHint.textContent = 'Comprar +1';
    }

    // Botão de passar a vez (visível caso o jogador tenha comprado uma carta jogável e prefira não jogar)
    if (!isAnimating && data.status === 'playing' && data.turn === 'player' && data.has_drawn_this_turn) {
        passBtn.style.display = 'inline-flex';
    } else {
        passBtn.style.display = 'none';
    }

    renderLog(data.log);
    renderStatsAndHistory(data.stats);

    if (data.status === 'finished' && !isAnimating) {
        showEndGameModal(data);
    }
}

function sleep(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
}

async function playEventsSequence(data) {
    const events = data.events || [];
    if (events.length === 0) {
        renderFullState(data, true);
        return;
    }

    isAnimating = true;
    const turnBadge = document.getElementById('turn-badge');
    const statusMsg = document.getElementById('status-message');

    for (let i = 0; i < events.length; i++) {
        const ev = events[i];

        if (ev.actor === 'bot') {
            turnBadge.className = 'turn-badge bot-turn';
            turnBadge.textContent = 'VEZ DO BOT 🤖';
            statusMsg.textContent = '🤖 O Bot está pensando na jogada...';
            await sleep(550);
        }

        if (ev.action === 'play_wild' || ev.action === 'play_wild_draw4') {
            playSound('wild');
        } else if (ev.action === 'play_action' || ev.action === 'play_draw2') {
            playSound('action');
        } else if (ev.action === 'draw' || ev.action === 'draw_pass' || ev.action === 'draw_playable') {
            playSound('draw');
        } else {
            playSound('card');
        }

        renderBotHand(ev.bot_card_count);
        renderTopDiscard(ev.top_card, ev.current_color, ev.current_color_name, true);
        if (ev.player_hand_snapshot) {
            renderPlayerHand(ev.player_hand_snapshot, false);
        }
        document.getElementById('deck-count').textContent = `${ev.deck_count} no monte`;
        document.getElementById('turn-counter').textContent = ev.turn_count;
        statusMsg.textContent = ev.description;

        if (i < events.length - 1) {
            await sleep(680);
        }
    }

    isAnimating = false;
    renderFullState(data, false);
}

/* ================= MODAL SELETOR DE CORES (CORINGA / +4) ================= */
function openColorPickerModal(card) {
    pendingWildCard = card;
    const modal = document.getElementById('color-picker-modal');
    const badge = document.getElementById('color-picker-badge');
    const title = document.getElementById('color-picker-title');
    const desc = document.getElementById('color-picker-desc');

    if (card.value === 'wild_draw4') {
        badge.textContent = '+4 CORINGA +4';
        title.textContent = '💥 Escolha a Nova Cor (+4)';
        desc.textContent = 'O Bot comprará 4 cartas e perderá a vez! Qual será a nova cor ativa da mesa?';
    } else {
        badge.textContent = '✦ CORINGA';
        title.textContent = '🎨 Escolha a Nova Cor';
        desc.textContent = 'Selecione qual cor ficará ativa na mesa para a próxima jogada:';
    }

    modal.classList.add('active');
}

function closeColorPickerModal() {
    pendingWildCard = null;
    document.getElementById('color-picker-modal').classList.remove('active');
}

async function submitPlayCard(cardId, chosenColor = null) {
    try {
        isAnimating = true;
        const payloadBody = { card_id: cardId };
        if (chosenColor) {
            payloadBody.chosen_color = chosenColor;
        }

        const response = await fetch('/api/play-card/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken'),
            },
            body: JSON.stringify(payloadBody),
        });
        const data = await response.json();
        isAnimating = false;

        if (!response.ok || !data.ok) {
            playSound('invalid');
            document.getElementById('status-message').textContent = data.error || 'Jogada inválida.';
            return;
        }

        await playEventsSequence(data);
    } catch (err) {
        isAnimating = false;
        console.error('Erro ao jogar carta:', err);
    }
}

async function handleCardClick(card, cardElement) {
    if (isAnimating) return;

    if (!card.playable) {
        playSound('invalid');
        cardElement.classList.remove('shake-card');
        void cardElement.offsetWidth;
        cardElement.classList.add('shake-card');
        document.getElementById('status-message').textContent =
            `⚠️ ${card.display_name} não combina com a cor atual ou símbolo do topo da mesa!`;
        return;
    }

    // Se for Coringa ou Coringa +4, abre o modal para o jogador escolher a nova cor
    if (card.type === 'wild' || card.color === 'wild') {
        openColorPickerModal(card);
        return;
    }

    await submitPlayCard(card.id);
}

async function handleDrawCard() {
    if (isAnimating) return;
    try {
        isAnimating = true;
        const response = await fetch('/api/draw-card/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
            },
        });
        const data = await response.json();
        isAnimating = false;

        if (!response.ok || !data.ok) {
            playSound('invalid');
            document.getElementById('status-message').textContent = data.error || 'Não foi possível comprar carta.';
            return;
        }

        await playEventsSequence(data);
    } catch (err) {
        isAnimating = false;
        console.error('Erro ao comprar carta:', err);
    }
}

async function handlePassTurn() {
    if (isAnimating) return;
    try {
        isAnimating = true;
        const response = await fetch('/api/pass-turn/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
            },
        });
        const data = await response.json();
        isAnimating = false;

        if (response.ok && data.ok) {
            await playEventsSequence(data);
        }
    } catch (err) {
        isAnimating = false;
        console.error('Erro ao passar a vez:', err);
    }
}

async function startNewGame() {
    if (isAnimating) return;
    closeColorPickerModal();
    closeEndGameModal();
    try {
        const response = await fetch('/api/new-game/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
            },
        });
        const data = await response.json();
        playSound('card');
        renderFullState(data, true);
    } catch (err) {
        console.error('Erro ao iniciar nova partida:', err);
    }
}

async function clearMatchHistory() {
    try {
        const response = await fetch('/api/clear-history/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken'),
            },
        });
        const data = await response.json();
        renderStatsAndHistory(data.stats);
    } catch (err) {
        console.error('Erro ao limpar histórico:', err);
    }
}

function showEndGameModal(data) {
    const modal = document.getElementById('endgame-modal');
    const title = document.getElementById('endgame-title');
    const desc = document.getElementById('endgame-desc');

    if (data.winner === 'JOGADOR') {
        playSound('win');
        title.textContent = '🏆 Vitória! Você Venceu!';
        title.style.color = '#34d399';
        desc.textContent = `Parabéns! Você zerou sua mão em ${data.turn_count} turnos deixando o Bot com ${data.bot_card_count} carta(s). Partida salva no histórico!`;
    } else {
        playSound('lose');
        title.textContent = '🤖 O Bot Venceu esta Rodada!';
        title.style.color = '#f87171';
        desc.textContent = `O Bot esvaziou a mão em ${data.turn_count} turnos. Que tal uma revanche agora mesmo?`;
    }

    modal.classList.add('active');
}

function closeEndGameModal() {
    document.getElementById('endgame-modal').classList.remove('active');
}

function toggleRulesModal(show) {
    const modal = document.getElementById('rules-modal');
    if (show) {
        modal.classList.add('active');
    } else {
        modal.classList.remove('active');
    }
}

function toggleSound() {
    soundEnabled = !soundEnabled;
    const btn = document.getElementById('sound-toggle-btn');
    btn.textContent = soundEnabled ? '🔊 Som' : '🔇 Mudo';
}

document.addEventListener('DOMContentLoaded', async () => {
    document.getElementById('new-game-btn').addEventListener('click', startNewGame);
    document.getElementById('draw-pile-btn').addEventListener('click', handleDrawCard);
    document.getElementById('pass-turn-btn').addEventListener('click', handlePassTurn);
    document.getElementById('clear-history-btn').addEventListener('click', clearMatchHistory);
    document.getElementById('rules-btn').addEventListener('click', () => toggleRulesModal(true));
    document.getElementById('close-rules-btn').addEventListener('click', () => toggleRulesModal(false));
    document.getElementById('rematch-btn').addEventListener('click', startNewGame);
    document.getElementById('close-endgame-btn').addEventListener('click', closeEndGameModal);
    document.getElementById('sound-toggle-btn').addEventListener('click', toggleSound);

    // Eventos do Modal Seletor de Cores (Coringa / Coringa +4)
    document.getElementById('cancel-color-picker-btn').addEventListener('click', closeColorPickerModal);
    document.querySelectorAll('.color-choice-btn').forEach((btn) => {
        btn.addEventListener('click', async () => {
            if (!pendingWildCard || isAnimating) return;
            const chosenColor = btn.getAttribute('data-color');
            const cardId = pendingWildCard.id;
            closeColorPickerModal();
            await submitPlayCard(cardId, chosenColor);
        });
    });

    // Permite fechar modais tocando no fundo escuro
    document.getElementById('color-picker-modal').addEventListener('click', (e) => {
        if (e.target.id === 'color-picker-modal') {
            closeColorPickerModal();
        }
    });
    document.getElementById('rules-modal').addEventListener('click', (e) => {
        if (e.target.id === 'rules-modal') {
            toggleRulesModal(false);
        }
    });

    try {
        const res = await fetch('/api/state/');
        const data = await res.json();
        renderFullState(data, true);
    } catch (err) {
        console.error('Erro ao carregar estado inicial:', err);
    }
});
