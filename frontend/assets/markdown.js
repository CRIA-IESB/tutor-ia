'use strict';
// Formata a resposta do tutor (títulos, listas, negrito, código, tabelas, citações [1]
// e o bloco "Fontes do material"). Nunca insere HTML vindo do modelo: tudo vira nó de texto.
(function (raiz) {
  const FONTES = /^fontes do material:?\s*$/i;
  const ehTabela = (l) => /^\s*\|.*\|\s*$/.test(l);
  const ehSeparador = (l) => /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/.test(l);
  const ehMarcador = (l) => /^\s*[-*•+]\s+/.test(l);
  const ehNumerado = (l) => /^\s*\d+[.)]\s+/.test(l);
  const ehTitulo = (l) => /^\s{0,3}#{1,6}\s+/.test(l);
  const ehCercaCodigo = (l) => /^\s*```/.test(l);
  const ehInicioDeBloco = (l) => ehTitulo(l) || ehMarcador(l) || ehNumerado(l)
    || ehCercaCodigo(l) || /^\s*>/.test(l) || ehTabela(l) || FONTES.test(l.trim());

  const celulas = (l) => l.trim().replace(/^\||\|$/g, '').split('|').map((c) => c.trim());

  // Texto -> lista de blocos {tipo, ...}
  function blocos(texto) {
    const linhas = String(texto || '').replace(/\r\n?/g, '\n').split('\n');
    const saida = [];
    let i = 0;
    const coletar = (teste, limpar) => {
      const itens = [];
      while (i < linhas.length && teste(linhas[i])) itens.push(limpar(linhas[i++]));
      return itens;
    };
    while (i < linhas.length) {
      const linha = linhas[i];
      let m;
      if (/^\s*$/.test(linha)) { i++; continue; }
      if (ehCercaCodigo(linha)) {
        i++;
        const codigo = coletar((l) => !ehCercaCodigo(l), (l) => l);
        i++;  // fecha a cerca (ou passa do fim)
        saida.push({ tipo: 'codigo', texto: codigo.join('\n') });
      } else if ((m = linha.match(/^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$/))) {
        saida.push({ tipo: 'titulo', nivel: m[1].length, texto: m[2] });
        i++;
      } else if (/^\s{0,3}([-*_])(\s*\1){2,}\s*$/.test(linha)) {
        saida.push({ tipo: 'divisor' });
        i++;
      } else if (FONTES.test(linha.trim())) {
        i++;
        const itens = coletar((l) => /\S/.test(l), (l) => l.trim());
        saida.push({ tipo: 'fontes', itens });
      } else if (ehTabela(linha) && i + 1 < linhas.length && ehSeparador(linhas[i + 1])) {
        const cabecalho = celulas(linha);
        i += 2;
        const corpo = coletar(ehTabela, celulas);
        saida.push({ tipo: 'tabela', cabecalho, corpo });
      } else if (/^\s*>/.test(linha)) {
        const texto2 = coletar((l) => /^\s*>/.test(l), (l) => l.replace(/^\s*>\s?/, ''));
        saida.push({ tipo: 'citacao', linhas: texto2 });
      } else if (ehMarcador(linha)) {
        saida.push({ tipo: 'lista', ordenada: false, itens: coletar(ehMarcador, (l) => l.replace(/^\s*[-*•+]\s+/, '')) });
      } else if (ehNumerado(linha)) {
        const inicio = parseInt(linha.match(/\d+/)[0], 10);
        saida.push({ tipo: 'lista', ordenada: true, inicio, itens: coletar(ehNumerado, (l) => l.replace(/^\s*\d+[.)]\s+/, '')) });
      } else {
        const paragrafo = [linha.trim()];
        i++;
        while (i < linhas.length && /\S/.test(linhas[i]) && !ehInicioDeBloco(linhas[i])) paragrafo.push(linhas[i++].trim());
        saida.push({ tipo: 'paragrafo', linhas: paragrafo });
      }
    }
    return saida;
  }

  // Linha -> trechos {t: texto|negrito|italico|codigo|cita, v}
  function trechos(linha) {
    const padrao = /(`[^`]+`)|(\*\*[^*]+\*\*)|(\*[^*\s][^*]*\*)|(\[\d+\])/g;
    const saida = [];
    let ultimo = 0;
    let m;
    while ((m = padrao.exec(linha)) !== null) {
      if (m.index > ultimo) saida.push({ t: 'texto', v: linha.slice(ultimo, m.index) });
      if (m[1]) saida.push({ t: 'codigo', v: m[1].slice(1, -1) });
      else if (m[2]) saida.push({ t: 'negrito', v: m[2].slice(2, -2) });
      else if (m[3]) saida.push({ t: 'italico', v: m[3].slice(1, -1) });
      else saida.push({ t: 'cita', v: m[4] });
      ultimo = padrao.lastIndex;
    }
    if (ultimo < linha.length) saida.push({ t: 'texto', v: linha.slice(ultimo) });
    return saida.map((p) => (p.t === 'texto' ? { t: 'texto', v: semAsteriscoSolto(p.v) } : p));
  }

  // Asterisco que sobrou de ênfase aninhada ("que *todos* os", "possível?*") sai;
  // conta continua: "2 * 3" (espaços dos dois lados) e "2*3" (entre dígitos).
  function semAsteriscoSolto(texto) {
    let saida = '';
    for (let i = 0; i < texto.length; i++) {
      const c = texto[i];
      if (c !== '*') { saida += c; continue; }
      const antes = texto[i - 1] || ' ';
      const depois = texto[i + 1] || ' ';
      const conta = (/\s/.test(antes) && /\s/.test(depois)) || (/\d/.test(antes) && /\d/.test(depois));
      if (conta) saida += c;
    }
    return saida;
  }

  // ---- Montagem no DOM (só no navegador) ----
  const TAGS = { negrito: 'strong', italico: 'em', codigo: 'code', cita: 'sup' };

  function preencher(el, linha) {
    for (const p of trechos(linha)) {
      if (p.t === 'texto') { el.append(p.v); continue; }
      const filho = document.createElement(TAGS[p.t]);
      filho.textContent = p.v;
      if (p.t === 'cita') filho.className = 'md-cita';
      el.append(filho);
    }
    return el;
  }

  function criar(tag, classe) {
    const el = document.createElement(tag);
    if (classe) el.className = classe;
    return el;
  }

  function montar(bloco) {
    switch (bloco.tipo) {
      case 'titulo': return preencher(criar(bloco.nivel <= 2 ? 'h3' : 'h4'), bloco.texto);
      case 'divisor': return criar('hr');
      case 'codigo': { const pre = criar('pre'); const code = criar('code'); code.textContent = bloco.texto; pre.append(code); return pre; }
      case 'citacao': { const q = criar('blockquote'); bloco.linhas.forEach((l, n) => { if (n) q.append(criar('br')); preencher(q, l); }); return q; }
      case 'lista': {
        const lista = criar(bloco.ordenada ? 'ol' : 'ul');
        if (bloco.ordenada && bloco.inicio !== 1) lista.start = bloco.inicio;
        bloco.itens.forEach((item) => lista.append(preencher(criar('li'), item)));
        return lista;
      }
      case 'tabela': {
        const caixa = criar('div', 'md-tabela');
        const tabela = criar('table');
        const cab = criar('tr');
        bloco.cabecalho.forEach((c) => cab.append(preencher(criar('th'), c)));
        const thead = criar('thead'); thead.append(cab);
        const tbody = criar('tbody');
        bloco.corpo.forEach((linha) => { const tr = criar('tr'); linha.forEach((c) => tr.append(preencher(criar('td'), c))); tbody.append(tr); });
        tabela.append(thead, tbody);
        caixa.append(tabela);
        return caixa;
      }
      case 'fontes': {
        const caixa = criar('div', 'md-fontes');
        const titulo = criar('strong'); titulo.textContent = 'Fontes do material';
        const lista = criar('ul');
        bloco.itens.forEach((item) => {
          const li = criar('li');
          const fonte = trechosPorNumero.get((item.match(/^\[\d+\]/) || [''])[0]);
          if (fonte && fonte.texto) {
            // Clicar na fonte mostra o trecho do slide que o tutor usou
            const detalhes = criar('details');
            const resumo = criar('summary'); resumo.textContent = item;
            const trecho = criar('p', 'md-trecho'); trecho.textContent = fonte.texto;
            detalhes.append(resumo, trecho);
            li.append(detalhes);
          } else if (linksPorTitulo.has(item)) {
            // Fonte com link: abre o arquivo do material em outra aba
            const link = criar('a');
            link.href = linksPorTitulo.get(item);
            link.target = '_blank';
            link.rel = 'noopener noreferrer';
            link.textContent = item;
            li.append(link);
          } else {
            li.textContent = item;
          }
          lista.append(li);
        });
        caixa.append(titulo, lista);
        return caixa;
      }
      default: { const p = criar('p'); bloco.linhas.forEach((l, n) => { if (n) p.append(criar('br')); preencher(p, l); }); return p; }
    }
  }

  let trechosPorNumero = new Map();
  let linksPorTitulo = new Map();

  // Só endereço http(s) vira link; o resto fica como texto
  const ehLinkSeguro = (url) => /^https?:\/\//i.test(String(url || ''));

  // Fontes {titulo, url} -> título da linha do bloco "Fontes do material" -> link
  function linksDasFontes(fontes) {
    return new Map((Array.isArray(fontes) ? fontes : [])
      .filter((f) => f && f.titulo && ehLinkSeguro(f.url))
      .map((f) => [String(f.titulo).trim(), f.url]));
  }

  function renderMarkdown(el, texto, fontes) {
    trechosPorNumero = new Map((Array.isArray(fontes) ? fontes : []).map((f) => ['[' + f.numero + ']', f]));
    linksPorTitulo = linksDasFontes(fontes);
    el.replaceChildren(...blocos(texto).map(montar));
    el.classList.add('md');
  }

  function lerFontes(el) {
    try { return JSON.parse(el.dataset.fontes || '[]'); } catch (e) { return []; }
  }

  if (typeof module !== 'undefined') {
    module.exports = { blocos, trechos, linksDasFontes };
  } else {
    raiz.renderMarkdown = renderMarkdown;
    // Respostas que já vieram do servidor (histórico da sessão)
    document.addEventListener('DOMContentLoaded', () => {
      document.querySelectorAll('.assistant-row [data-md]').forEach((el) => renderMarkdown(el, el.textContent, lerFontes(el)));
    });
  }
})(typeof window !== 'undefined' ? window : globalThis);
