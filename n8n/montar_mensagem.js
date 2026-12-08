// Monta o texto do alerta diário a partir do GitHub Actions e do resumo no banco.
// Não contém segredos: só lê o que os nós anteriores trouxeram.
const TEMAS = __TEMAS__;

const ler = (nome) => {
  try { return $(nome).first().json || {}; } catch (e) { return { error: 'não executado' }; }
};
const gh = ler('Status no GitHub');
const etapas = ler('Etapas no GitHub');
const db = ler('Resumo no banco');

const fmt = (n) => Number(n || 0).toLocaleString('pt-BR');
const fuso = { timeZone: 'America/Sao_Paulo' };
const hoje = new Date().toLocaleDateString('pt-BR', fuso);
const avisos = [];

// 1) O GitHub Actions rodou hoje e terminou bem? (pega até falha nos testes, antes do banco)
const run = (gh.workflow_runs || [])[0];
if (gh.error || !run) {
  avisos.push('não consegui consultar o GitHub Actions');
} else {
  const diaRun = new Date(run.created_at).toLocaleDateString('pt-BR', fuso);
  if (diaRun !== hoje) {
    avisos.push(`o GitHub Actions não rodou hoje (última execução em ${diaRun})`);
  } else if (run.status !== 'completed') {
    avisos.push('a rotina ainda estava rodando no GitHub quando conferi');
  } else if (run.conclusion !== 'success') {
    const falhas = (etapas.jobs || []).flatMap((j) =>
      (j.steps || []).filter((s) => s.conclusion === 'failure').map((s) => s.name));
    avisos.push(`o GitHub Actions terminou com "${run.conclusion}"` +
      (falhas.length ? ` na etapa "${falhas.join('", "')}"` : ''));
  }
}

// 2) O que a rotina gravou no banco
if (db.error || db.id_execucao === undefined || db.id_execucao === null) {
  avisos.push('não consegui ler o resumo no banco');
} else {
  if (!db.e_de_hoje) avisos.push(`nenhuma rotina registrada hoje no banco (última: ${db.inicio})`);
  if (db.status !== 'sucesso') {
    avisos.push(`a carga terminou com status "${db.status}"` +
      (db.mensagem_erro ? `: ${String(db.mensagem_erro).slice(0, 200)}` : ''));
  }
  if (db.ia_status && db.ia_status !== 'sucesso') {
    avisos.push(`a classificação da IA terminou com status "${db.ia_status}"`);
  } else if (!db.ia_status && Number(db.proposicoes_novas) > 0 && Number(db.proposicoes_novas_com_tema) === 0) {
    avisos.push('a IA não classificou as proposições novas (ficam para a próxima rotina)');
  }
  if (Number(db.gold_votacoes) !== Number(db.silver_votacoes)) {
    avisos.push(`a camada gold está desatualizada (${fmt(db.gold_votacoes)} votações na gold × ` +
      `${fmt(db.silver_votacoes)} na silver)`);
  }
}

// 3) Texto da mensagem
let temas = db.temas_top;
if (typeof temas === 'string') { try { temas = JSON.parse(temas); } catch (e) { temas = null; } }
const linhasTemas = (temas || []).map((t, i) => `   ${i + 1}. ${TEMAS[t.tema] || t.tema} (${fmt(t.n)})`);

const linhas = [
  `📊 Radar Legislativo — ${hoje}`,
  avisos.length ? '⚠️ ATENÇÃO: algo falhou' : '✅ Rotina concluída sem erros',
];
if (db.id_execucao !== undefined && db.id_execucao !== null) {
  linhas.push('', `Rotina #${db.id_execucao} (início ${db.inicio}, janela ${db.janela})`);
  linhas.push(`• Proposições novas: ${fmt(db.proposicoes_novas)}` +
    (Number(db.proposicoes_novas) > 0 ? ` (${fmt(db.proposicoes_novas_com_tema)} com tema da IA)` : ''));
  linhas.push(linhasTemas.length ? '• Temas mais frequentes:' : '• Temas mais frequentes: nenhuma proposição nova com tema');
  linhas.push(...linhasTemas);
  linhas.push(`• Votações novas: ${fmt(db.votacoes_novas)}`);
}
if (avisos.length) {
  linhas.push('', 'Avisos:');
  linhas.push(...avisos.map((a) => `• ${a}`));
}
if (run && run.html_url) linhas.push('', `Execução no GitHub: ${run.html_url}`);

return [{ json: { mensagem: linhas.join('\n'), falhou: avisos.length > 0 } }];
