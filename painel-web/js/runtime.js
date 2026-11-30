/*
 * Mini "motor" do painel: carrega os arquivos de dados/, guarda os filtros
 * (estado e período) no endereço da página e redesenha tudo quando algo muda.
 *
 * O código do painel (js/painel.js) só usa esta interface:
 *   dash.calc(id, {inputs, fn})  registra um cálculo sobre um ou mais arquivos
 *   dash.draw(nome, fn)          desenha os elementos com data-draw="nome"
 *   dash.data(id)                {status: 'loading' | 'ok' | 'error', data}
 *   dash.params() / setParams() / resetParams()   filtros atuais
 *   dash.onData(fn)              roda depois de cada atualização
 */
(function () {
  'use strict';

  const PADRAO = {uf: '', de: 2017, ate: 2025};
  const ANO_MIN = 2017, ANO_MAX = 2025;

  const arquivos = {};   // id do arquivo -> {status, data}
  const calculos = {};   // id do cálculo -> {inputs, fn}
  const resultados = {}; // id do cálculo -> {status, data}
  const desenhos = [];   // [{nome, fn}]
  const ouvintes = [];
  let params = lerEndereco();

  // ---------- filtros no endereço: #uf=PE&de=2019&ate=2025 ----------
  function lerEndereco() {
    const q = new URLSearchParams(location.hash.slice(1));
    const ano = (v, padrao) => {
      const n = Number(v);
      return Number.isInteger(n) && n >= ANO_MIN && n <= ANO_MAX ? n : padrao;
    };
    const uf = (q.get('uf') || '').toUpperCase();
    let de = ano(q.get('de'), PADRAO.de), ate = ano(q.get('ate'), PADRAO.ate);
    if (de > ate) [de, ate] = [ate, de];
    return {uf: /^[A-Z]{2}$/.test(uf) ? uf : '', de, ate};
  }

  function escreverEndereco() {
    const q = new URLSearchParams();
    if (params.uf) q.set('uf', params.uf);
    if (params.de !== PADRAO.de) q.set('de', params.de);
    if (params.ate !== PADRAO.ate) q.set('ate', params.ate);
    const hash = q.toString();
    history.replaceState(null, '', hash ? `#${hash}` : location.pathname + location.search);
  }

  // ---------- cálculos e desenhos ----------
  function calcular() {
    for (const [id, c] of Object.entries(calculos)) {
      const entradas = c.inputs.map((i) => arquivos[i] || {status: 'loading'});
      if (entradas.some((e) => e.status === 'error')) { resultados[id] = {status: 'error', data: null}; continue; }
      if (entradas.some((e) => e.status !== 'ok')) { resultados[id] = {status: 'loading', data: null}; continue; }
      try {
        resultados[id] = {status: 'ok', data: c.fn(...entradas.map((e) => e.data))};
      } catch (erro) {
        console.error(`Cálculo ${id} falhou:`, erro);
        resultados[id] = {status: 'error', data: null};
      }
    }
  }

  function desenhar() {
    for (const {nome, fn} of desenhos) {
      document.querySelectorAll(`[data-draw="${nome}"]`).forEach((el) => {
        try { fn(el); } catch (erro) { console.error(`Desenho ${nome} falhou:`, erro); }
      });
    }
    for (const fn of ouvintes) {
      try { fn(); } catch (erro) { console.error('onData falhou:', erro); }
    }
  }

  let agendado = false;
  function atualizar() {
    if (agendado) return;
    agendado = true;
    requestAnimationFrame(() => { agendado = false; calcular(); desenhar(); });
  }

  // ---------- carga dos arquivos ----------
  function carregar(id) {
    arquivos[id] = {status: 'loading', data: null};
    fetch(`dados/${id}.json`)
      .then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
      .then((j) => { arquivos[id] = {status: 'ok', data: Array.isArray(j) ? j : j.rows}; })
      .catch((erro) => {
        console.error(`Não consegui carregar dados/${id}.json:`, erro);
        arquivos[id] = {status: 'error', data: null};
        if (location.protocol === 'file:') {
          document.getElementById('aviso-arquivo')?.removeAttribute('hidden');
        }
      })
      .finally(atualizar);
  }

  function iniciar() {
    const ids = new Set(Object.values(calculos).flatMap((c) => c.inputs));
    ids.forEach(carregar);
    atualizar();
    let espera;
    window.addEventListener('resize', () => { clearTimeout(espera); espera = setTimeout(desenhar, 150); });
    window.addEventListener('hashchange', () => { params = lerEndereco(); atualizar(); });
  }

  window.dash = {
    colors: ['var(--p-serie-1)'],
    params: () => ({...params}),
    setParams(p) { params = {...params, ...p}; escreverEndereco(); atualizar(); },
    resetParams() { params = {...PADRAO}; escreverEndereco(); atualizar(); },
    calc(id, def) { calculos[id] = def; },
    draw(nome, fn) { desenhos.push({nome, fn}); },
    data: (id) => resultados[id] || {status: 'loading', data: null},
    onData(fn) { ouvintes.push(fn); },
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar);
  else queueMicrotask(iniciar);
})();
