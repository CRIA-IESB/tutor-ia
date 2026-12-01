'use strict';
// Modo Jarvis (só no /dev): a resposta do tutor volta falada. Três jeitos de usar:
// - "Conversa: sempre ouvindo": o microfone fica aberto e a pergunta sai depois de um silêncio;
// - "Conversa: segurar para falar": segura o atalho (Option + Espaço no Mac, Ctrl + Espaço no
//   Windows) ou o botão, fala e solta. Command + Espaço (Spotlight) e Alt + Espaço (menu da
//   janela no Windows) são do sistema: o navegador nem recebe essas teclas;
// - "Só resposta falada": o aluno escreve como sempre e só a resposta vem em voz.
// Fala -> texto: reconhecimento do próprio navegador (Chrome e Safari; o Firefox não tem).
// Texto -> fala: a Fish Audio, pelo tutor.php (acao=falar), que só lê a última resposta.
// Enquanto o tutor pensa ou fala, o microfone não escuta (para não ouvir a si mesmo).
(() => {
  const barra = document.getElementById('jarvis');
  const form = document.getElementById('chat-form');
  const input = document.getElementById('pergunta');
  const conversa = document.getElementById('conversation');
  const indicador = document.getElementById('sending-indicator');
  if (!barra || !form || !input || !conversa || !indicador) return;
  const token = document.querySelector('meta[name="csrf-token"]')?.content || '';
  const Reconhecimento = window.SpeechRecognition || window.webkitSpeechRecognition;
  const RETOMAR_MS = 400;  // espera o eco da sala sumir antes de voltar a ouvir
  // WAV vazio: tocar no clique libera o áudio no Safari para as falas que vêm depois
  const SILENCIO = 'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=';
  const MAC = /Mac|iPhone|iPad/.test(navigator.userAgentData?.platform || navigator.platform || '');
  const ATALHO = MAC ? 'Option + Espaço' : 'Ctrl + Espaço';
  const DICA_SEGURAR = `Segure ${ATALHO} (ou o botão) enquanto fala e solte para enviar.`;
  const DICA_LER = 'Escreva a pergunta e envie: a resposta vem falada.';
  const ehAtalho = (e) => e.code === 'Space' && (MAC ? e.altKey : e.ctrlKey) && !e.metaKey;

  const estilo = document.createElement('style');
  estilo.textContent = `
    .jarvis-barra{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:-6px 0 14px}
    .jarvis-barra .jarvis-rotulo{font-size:12.5px;color:var(--muted,#6f686a);margin-right:2px}
    .jarvis-barra button{border:1px solid #e3c7cd;background:var(--surface,#fff);color:var(--wine,#8c1730);border-radius:20px;padding:7px 13px;font-size:12.5px;font-weight:700;cursor:pointer}
    .jarvis-barra button:hover{background:var(--rose,#f9e6e8)}
    .jarvis-barra button[aria-pressed="true"]{background:var(--wine,#66121f);border-color:var(--wine,#66121f);color:#fff}
    .jarvis-barra button:disabled{opacity:.5;cursor:not-allowed}
    #jarvis-falar{touch-action:none;user-select:none;-webkit-user-select:none}
    #jarvis-falar.ativo{background:var(--red,#d92936);border-color:var(--red,#d92936);color:#fff}
    #jarvis-status{flex-basis:100%;font-size:12.5px;color:var(--muted,#6f686a);min-height:1em}
    .jarvis-voz{display:inline-flex;align-items:center;gap:6px;margin-left:6px;font-size:12.5px;color:var(--muted,#6f686a)}
    .jarvis-voz select{border:1px solid var(--line,#e4e4e4);background:var(--surface,#fff);color:var(--text,#353b48);border-radius:20px;padding:6px 10px;font:inherit;font-weight:700}`;
  document.head.append(estilo);

  barra.innerHTML = '<span class="jarvis-rotulo">Modo Jarvis:</span>'
    + '<button type="button" data-modo="desligado" aria-pressed="true">Desligado</button>'
    + '<button type="button" data-modo="sempre" aria-pressed="false">Conversa: sempre ouvindo</button>'
    + '<button type="button" data-modo="segurar" aria-pressed="false">Conversa: segurar para falar</button>'
    + '<button type="button" data-modo="ler" aria-pressed="false">Só resposta falada</button>'
    + '<label class="jarvis-voz" hidden>Voz: <select id="jarvis-voz"></select></label>'
    + '<button type="button" id="jarvis-falar" hidden>Segure aqui para falar</button>'
    + '<span id="jarvis-status" role="status" aria-live="polite"></span>';
  const status = barra.querySelector('#jarvis-status');

  // Vozes do fish_config.json (só os nomes; o servidor confere o nome e escolhe o código).
  // A escolha fica salva no navegador.
  const seletorVoz = barra.querySelector('#jarvis-voz');
  let vozes = [];
  try { vozes = JSON.parse(barra.dataset.vozes || '[]').filter((v) => typeof v === 'string'); } catch { vozes = []; }
  vozes.forEach((nome) => seletorVoz.append(new Option(nome, nome)));
  try {
    const salva = localStorage.getItem('tutor-voz');
    if (vozes.includes(salva)) seletorVoz.value = salva;
  } catch { /* navegador sem armazenamento: fica a primeira voz */ }
  seletorVoz.addEventListener('change', () => {
    try { localStorage.setItem('tutor-voz', seletorVoz.value); } catch { /* vale só nesta página */ }
  });
  seletorVoz.closest('label').hidden = vozes.length < 2;
  const botaoFalar = barra.querySelector('#jarvis-falar');
  const botoesModo = [...barra.querySelectorAll('[data-modo]')];
  const mostrar = (texto) => { status.textContent = texto; };
  const respostas = () => conversa.querySelectorAll('.assistant-row').length;

  if (!Reconhecimento) {  // sem reconhecimento de fala, só a resposta falada funciona
    botoesModo.forEach((b) => { b.disabled = b.dataset.modo === 'sempre' || b.dataset.modo === 'segurar'; });
    mostrar('Para conversar por voz, use o Chrome ou o Safari. A resposta falada funciona neste navegador.');
  }

  let modo = 'desligado';   // desligado | sempre | segurar | ler
  let estado = 'parado';    // parado | ouvindo | soltou | pensando | falando
  let ouvindo = false;
  let transcrito = '';
  const audio = new Audio();
  const rec = Reconhecimento ? new Reconhecimento() : null;
  if (rec) {
    rec.lang = 'pt-BR';
    rec.interimResults = true;
  }

  async function post(acao, campos = {}) {
    const dados = new FormData();
    dados.set('csrf', token);
    dados.set('acao', acao);
    Object.entries(campos).forEach(([k, v]) => dados.set(k, v));
    return fetch('tutor.php', {method: 'POST', body: dados, credentials: 'same-origin',
      headers: {'X-Requested-With': 'XMLHttpRequest'}, cache: 'no-store'});
  }

  function ouvir() {
    if (!rec || ouvindo || estado !== 'ouvindo') return;
    transcrito = '';
    rec.continuous = modo === 'segurar';  // segurando, uma pausa não encerra a pergunta
    try {
      rec.start();
      ouvindo = true;
      mostrar(modo === 'segurar' ? 'Ouvindo... solte para enviar.' : 'Ouvindo... pode falar.');
    } catch { /* o navegador ainda fechava a escuta anterior; o onend tenta de novo */ }
  }

  // Termina quando o tutor.js esconde o "preparando a resposta"
  function esperarResposta() {
    return new Promise((pronto) => {
      const obs = new MutationObserver(() => {
        if (indicador.hidden) { obs.disconnect(); pronto(); }
      });
      obs.observe(indicador, {attributes: true, attributeFilter: ['hidden']});
    });
  }

  // Depois que o chat responde: fala a resposta nova, ou volta ao começo se deu erro
  // A resposta escrita só aparece quando a voz começa (pedido do Pablo, 29/11/2026: o texto
  // chegava antes e parecia que a voz demorava). Se a voz falhar, aparece na hora.
  let escondida = null;
  function revelar() {
    if (!escondida) return;
    escondida.style.visibility = '';
    escondida = null;
    conversa.scrollTop = conversa.scrollHeight;
  }

  async function aguardarEFalar(respostasAntes, fim) {
    await fim;
    if (estado !== 'pensando') return;  // desligaram no meio
    if (respostas() <= respostasAntes) { pronto(); return; }
    // Ainda na mesma volta do navegador em que o tutor.js pôs a resposta: esconde antes de pintar
    escondida = conversa.querySelectorAll('.assistant-row')[respostas() - 1];
    escondida.style.visibility = 'hidden';
    await falar();
  }

  function perguntar(texto) {
    estado = 'pensando';
    mostrar('Pensando...');
    const antes = respostas();
    input.value = texto;
    const fim = esperarResposta();
    form.requestSubmit();
    if (indicador.hidden) {  // o chat não enviou: sem créditos ou já havia um envio em andamento
      if (input.disabled) { desligar('Seus créditos acabaram. O modo Jarvis foi desligado.'); return; }
      pronto();
      return;
    }
    aguardarEFalar(antes, fim);
  }

  // "Só resposta falada": o aluno enviou pelo chat (o tutor.js já mostrou o "preparando")
  form.addEventListener('submit', () => {
    if (modo !== 'ler' || estado !== 'parado' || indicador.hidden) return;
    estado = 'pensando';
    mostrar('Pensando...');
    aguardarEFalar(respostas(), esperarResposta());
  });

  async function falar() {
    estado = 'falando';
    mostrar('Preparando a voz...');
    try {
      const resp = await post('falar', {voz: seletorVoz.value});
      if (!resp.ok) {
        const erro = await resp.json().catch(() => ({}));
        throw Error(erro.error || 'Não consegui falar a resposta.');
      }
      const url = URL.createObjectURL(await resp.blob());
      if (estado !== 'falando') { URL.revokeObjectURL(url); revelar(); return; }
      audio.src = url;
      audio.onplaying = () => { revelar(); mostrar('Falando...'); };
      audio.onended = () => { URL.revokeObjectURL(url); pronto(); };
      await audio.play();
    } catch (err) {
      revelar();
      mostrar(err.message);
      setTimeout(pronto, 2500);
    }
  }

  // Depois de cada resposta: volta a ouvir sozinho, ou espera o próximo passo do aluno
  function pronto() {
    if (modo === 'sempre') {
      estado = 'ouvindo';
      setTimeout(ouvir, RETOMAR_MS);
    } else if (modo === 'segurar' || modo === 'ler') {
      estado = 'parado';
      mostrar(modo === 'segurar' ? DICA_SEGURAR : DICA_LER);
    }
  }

  if (rec) {
    rec.onresult = (e) => {
      transcrito = [...e.results].map((r) => r[0].transcript).join(' ').trim();
      input.value = transcrito;  // legenda ao vivo na caixa do chat
      if (modo === 'sempre' && estado === 'ouvindo' && transcrito && e.results[e.results.length - 1].isFinal) {
        rec.stop();
        perguntar(transcrito);
      }
    };
    rec.onend = () => {
      ouvindo = false;
      if (modo === 'sempre' && estado === 'ouvindo') setTimeout(ouvir, RETOMAR_MS);  // silêncio: continua
      if (modo === 'segurar' && estado === 'soltou') {
        if (transcrito) perguntar(transcrito);
        else { estado = 'parado'; mostrar('Não ouvi nada. ' + DICA_SEGURAR); }
      }
    };
    rec.onerror = (e) => {
      if (e.error === 'not-allowed' || e.error === 'service-not-allowed') {
        desligar('Libere o microfone para este site no navegador e tente de novo.');
      }
    };
  }

  // ---- Segurar para falar: atalho do teclado ou botão (no celular, o botão) ----
  function segurar() {
    if (modo !== 'segurar' || estado !== 'parado') return;
    estado = 'ouvindo';
    botaoFalar.classList.add('ativo');
    ouvir();
  }
  function soltar() {
    botaoFalar.classList.remove('ativo');
    if (modo !== 'segurar' || estado !== 'ouvindo') return;
    if (!ouvindo) { estado = 'parado'; mostrar(DICA_SEGURAR); return; }  // soltou antes de o microfone abrir
    estado = 'soltou';
    mostrar('Enviando...');
    rec.stop();  // o onend manda a pergunta
  }
  document.addEventListener('keydown', (e) => {
    if (modo !== 'segurar' || !ehAtalho(e)) return;
    e.preventDefault();  // no Mac, Option + Espaço digitaria um espaço especial
    if (!e.repeat) segurar();
  });
  document.addEventListener('keyup', (e) => {
    if (e.code === 'Space' || e.key === 'Alt' || e.key === 'Control') soltar();
  });
  botaoFalar.addEventListener('pointerdown', (e) => { e.preventDefault(); segurar(); });
  ['pointerup', 'pointerleave', 'pointercancel'].forEach((ev) => botaoFalar.addEventListener(ev, soltar));
  window.addEventListener('blur', soltar);  // trocou de janela segurando: não fica preso ouvindo

  // ---- Troca de modo ----
  function marcar() {
    botoesModo.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.modo === modo)));
    botaoFalar.hidden = modo !== 'segurar';
  }
  function pararTudo() {
    try { rec?.abort(); } catch { /* já estava parado */ }
    ouvindo = false;
    audio.pause();
  }
  function desligar(mensagem = '') {
    modo = 'desligado';
    estado = 'parado';
    pararTudo();
    revelar();
    marcar();
    mostrar(mensagem);
    post('voz_modo', {ligado: '0'}).catch(() => {});
  }
  async function escolher(novo) {
    if (novo === modo) return;
    if (novo === 'desligado') { desligar(); return; }
    if (modo === 'desligado') {
      audio.src = SILENCIO;
      audio.play().catch(() => {});
      const resp = await post('voz_modo', {ligado: '1'}).catch(() => null);
      if (!resp || !resp.ok) { mostrar('Não consegui ligar o modo Jarvis. Atualize a página.'); return; }
    }
    pararTudo();
    modo = novo;
    marcar();
    estado = 'parado';
    pronto();
  }
  botoesModo.forEach((b) => b.addEventListener('click', () => escolher(b.dataset.modo)));
})();
