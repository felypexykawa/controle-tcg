"""SUITE DA VACINA — prova que o checks-app.js pega o que promete E nao barra o que e legitimo.

Rodar:  python checks-suite.py     (da raiz do repo; nao toca em nada de producao)

Cada MUTACAO veio de um ataque real de revisao adversarial em 2026-08-20 — tres rodadas, cada
uma furando a versao anterior da vacina. Manter esta suite verde e o que impede a vacina de
regredir para "verde sem ter exercido nada", que foi como a regressao de 19/08 passou.

As REFATORACOES do fim sao o outro lado: trava que barra troca de aspas ou arrow function
ensina a usar --no-verify, e ai ela nao protege mais nada. Falso positivo aqui e defeito igual.
"""
import io, json, os, re, shutil, subprocess, sys, tempfile
# a saida tem seta e acento; sem isto o Windows tenta cp1252, estoura UnicodeEncodeError e a
# suite "falha" sem ter falhado (foi o que abortou a primeira publicacao que a chamou)
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

# pasta de trabalho POR PROCESSO. Antes era um nome fixo: duas execucoes ao mesmo tempo
# (o publicar.sh e uma conferencia manual, ou um agente revisor em paralelo) disputavam a mesma
# pasta — uma apagava a da outra e a suite devolvia "0/6 refatoracoes passam", que e VEREDITO
# FALSO, nao falha real. Instrumento que mente sob concorrencia e pior que instrumento ausente:
# manda consertar o que nao esta quebrado. (Achado ao vivo em 2026-08-21.)
SP = os.path.join(tempfile.gettempdir(), 'checks-suite-tcg-%d' % os.getpid())
REPO = os.path.dirname(os.path.abspath(__file__))
if os.path.isdir(SP):
    shutil.rmtree(SP, ignore_errors=True)
os.makedirs(os.path.join(SP, 'robo'))
import atexit
atexit.register(lambda: shutil.rmtree(SP, ignore_errors=True))
shutil.copy(os.path.join(REPO, 'precos.json'), os.path.join(SP, 'precos.json'))
shutil.copy(os.path.join(REPO, 'robo', 'codigos.txt'), os.path.join(SP, 'robo', 'codigos.txt'))
S = io.open(os.path.join(REPO, 'index.html'), encoding='utf-8').read()

def corta(src, n, decl='function '):
    i = src.index(decl + n + '(')
    j = src.index('{', i); k = 0
    while j < len(src):
        if src[j] == '{': k += 1
        elif src[j] == '}':
            k -= 1
            if k == 0: return i, j + 1
        j += 1
    raise SystemExit('nao fechou: ' + n)

_NOMES_SUB = set()
def sub(nome, texto):
    # [v2.6d, revisor fiacao r7 L5] a guarda de nome repetido mora aqui, e vale para dano, legit e nucleo: com um dano() repetido a suite dizia
    # 34/34 e a mutacao original nunca rodava
    # [v2.6e, revisor fiacao r8 L2] pelo nome sem maiuscula: o <nome>.html vai para uma pasta do Windows, que nao diferencia Q1 de q1
    if nome.lower() in _NOMES_SUB:
        raise SystemExit('MUTACAO REPETIDA: o nome "%s" ja foi usado nesta suite (o Windows nao diferencia maiuscula no nome do arquivo); a segunda sobrescreveria a primeira e so uma rodaria. De outro nome.' % nome)
    _NOMES_SUB.add(nome.lower())
    io.open(os.path.join(SP, nome + '.html'), 'w', encoding='utf-8', newline='').write(texto)
    return nome

ON = ' onchange="this.value=fixaParenteses(this.value);ligaHint(this.value,\'ligaHintCod\')"'
ONN = ' onchange="this.value=fixaParenteses(this.value);ligaHint(this.value,\'ligaHintCodN\')"'

DANO, LEGIT = [], []

def dano(n, t):
    if t == S:
        raise SystemExit(
            'MUTACAO MORTA: "' + n + '" nao alterou nada do index.html. '
            'O texto que ela procura deixou de existir (uma refatoracao mudou o codigo). '
            'Ela reportaria FURO da vacina sendo que o furo e dela — CORRIJA a mutacao, '
            'nunca ignore: mutacao morta e trava desarmada sem ninguem ver.')
    DANO.append(sub(n, t))
def legit(n, t): LEGIT.append(sub(n, t))

i, j = corta(S, 'precoLigaDe')
dano('D', S[:i] + "function precoLigaDe(cod){if(!_precosLiga||!cod)return null;\n const direto=_precosLiga.cartas[(''+cod).trim()];\n if(direto)return direto;\n const ix=idxLigaNorm();if(!ix)return null;\n return ix[normCod(cod)]||null;}" + S[j:])
i, j = corta(S, 'codLimpo')
dano('Q1', S[:i] + "function codLimpo(cod){cod=normCod(cod);const m=cod.match(/\\(([^()]+\\/[^()]+)\\)\\s*$/);if(m)return normCod(m[1]);const t=cod.match(/\\s([0-9A-Za-z]{1,6}\\/[0-9A-Za-z\u221e]{1,6})\\s*$/);return t?normCod(t[1]):cod;}" + S[j:])
dano('F8', S[:i] + "function codLimpo(cod){cod=normCod(cod);const m=cod.match(/\\(([^()]+)\\)\\s*$/);return m?normCod(m[1]):cod;}" + S[j:])
dano('A', S.replace(ON, '').replace(ONN, '').replace('function normCod(', 'function _lixo(){fixaParenteses("a");fixaParenteses("b");fixaParenteses("c");}\nfunction normCod(', 1))
dano('B', S.replace(ON, '').replace(ONN, '').replace('function normCod(', "const _AJUDA='onchange=\"this.value=fixaParenteses(this.value);ligaHint(x)\" '.repeat(3);\nfunction normCod(", 1))
dano('C', S.replace('onclick="abrirPendencias()"', 'onclick="nada()"').replace('function normCod(', 'function _lp(){if(0)abrirPendencias();}\nfunction normCod(', 1))
i, j = corta(S, 'ambiguasPendentes')
dano('E', S[:i] + S[i:j].replace("movs.filter(m=>m.tipo==='COMPRA'&&m.cat==='Single/Carta'&&(+m.qtd||1)>0&&['Em estoque','Pedido','Coleção'].includes(sitDe(m))&&m.codigo&&!m.codigoUrl)", "movs.filter(m=>m.codigo)") + S[j:])
dano('Q2b', S[:i] + S[i:j].replace("['Em estoque','Pedido','Coleção'].includes(sitDe(m))", "sitDe(m)==='Em estoque'") + S[j:])
i, j = corta(S, 'ehCelular')
dano('F', S[:i] + 'function ehCelular(){return /iPhone/i.test(navigator.userAgent);}' + S[j:])
i, j = corta(S, 'voltouDeRedirect')
dano('G', S[:i] + "function voltouDeRedirect(){try{return true;}catch(e){return false;}}" + S[j:])
i, j = corta(S, 'escolherOpcaoAmbigua')
dano('M', S[:i] + '/* apagada: escolherOpcaoAmbigua( escolherOpcaoAmbigua( */' + S[j:])
dano('PERDA', S[:i] + S[j:])
i, j = corta(S, 'pendenciasCodigo')
dano('Q3', S[:i] + 'function pendenciasCodigo(){return [];}' + S[j:])
dano('Q4', S.replace("const salvarCodRes=()=>gravaLocal('tcg_codres',JSON.stringify(codigosResolvidos));", "const salvarCodRes=()=>{};"))
i, j = corta(S, 'setCodigoUrlGlobal')
dano('Q5', S[:i] + 'function setCodigoUrlGlobal(codC){}' + S[j:])
i, j = corta(S, 'abrirPendencias')
dano('F3', S[:i] + '/* removido: function abrirPendencias() e o chamador abrirPendencias() */' + S[j:])
dano('F4', S.replace(ON, '').replace(ONN, '').replace('function normCod(', '/* fixaParenteses( fixaParenteses( fixaParenteses( */\nfunction normCod(', 1))
i, j = corta(S, 'telaCarregando')
dano('F5', S[:i] + 'function telaCarregando(){}' + S[j:])

# ---- mutacoes do 4o reataque (2026-08-20): as 3 que passavam VERDE com dano real ----
def troca(nome, velho, novo_txt):
    if velho in S:
        dano(nome, S.replace(velho, novo_txt, 1))
    else:
        print('  AVISO: alvo de %s nao existe mais no index.html — mutacao NAO gerada' % nome)

troca('M4', 'salvarPontoNuvem(true,true).then(r=>{', 'Promise.resolve({ok:true}).then(r=>{')
troca('M5', 'ids.slice(PONTOS_NUVEM_MAX).forEach', 'ids.slice(1).forEach')
troca('M6', "const SEV={vermelho:['🔴','conta quebrada'],amarelo:['🟡','pendência de conta'],info:['ℹ️','informativo']};",
            "const SEV={vermelho:['🔴','conta quebrada']};")

# ---- rodada EXCLUSAO-LASTRO (21/08): as travas que impedem a exclusao de voltar ----
# X1: o filtro do registro de exclusao some -> volta a uniao pura, o bug que a Laura sofreu
dano('X1', S.replace("return Object.values(byId).filter(m=>!estaExcluido(m&&m.id));",
                     "return Object.values(byId);"))
# X2: o registro para de viajar pela nuvem -> apaga aqui e o outro aparelho nunca fica sabendo
dano('X2', S.replace("codigosResolvidos,excluidos};", "codigosResolvidos};"))
# X3: o filtro do catalogo some -> fornecedor apagado ressuscita pelo outro aparelho
dano('X3', S.replace("if(pref&&estaExcluido(pref+v))return;", ""))
# X4: excluir venda deixa de achar o produto -> item preso em "Vendido" sem dono
i, j = corta(S, 'pecaDaVenda')
dano('X4', S[:i] + 'function pecaDaVenda(v){return null;}' + S[j:])
# X5: a familia deixa de subir ate a raiz -> excluir estoque nao leva mais o pedido junto
dano('X5', S.replace("const raiz=raizDe(m0)||m0;", "const raiz=m0;"))
# X6: devolver para de devolver -> o produto nao volta pro lugar de onde saiu
i, j = corta(S, 'voltarPeca')
dano('X6', S[:i] + "function voltarPeca(peca,v){return 'Em estoque';}" + S[j:])

# ---- correcoes da revisao adversarial (21/08) ----
# X7: aviso de varias linhas volta pra DENTRO do botao -> o template emite quebra de linha
#     de verdade no atributo, o handler nao compila e o clique fica mudo (bug real de 21/08)
dano('X7', S.replace('onclick="limparTudo()"', 'onclick="if(confirm(\'Apagar TODOS?\\n\\nTem certeza?\')){movs=[];save();render()}"'))
# X8: o filtro da exclusao volta a depender do campo vir no snapshot -> aparelho que ainda
#     nao recarregou grava sem o campo e RESSUSCITA tudo (a cura valia so pela metade)
dano('X8', S.replace('if(Array.isArray(movs))movs=movs.filter(m=>!estaExcluido(m&&m.id));',
                     'if(d.excluidos&&Array.isArray(movs))movs=movs.filter(m=>!estaExcluido(m&&m.id));', 1))

# ---- guarda de toque repetido (21/08) ----
# X9/X10: tirar da lista justamente os dois nomes da queixa do dono. Com a comparacao por
#         substring (a 1a versao) os dois passavam VERDE, porque 'salvar' aparece dentro de
#         'salvarNota' e 'excluir' dentro de 'excluirPess'.
dano('X9',  S.replace('const RE_GRAVA=/\\b(salvar|', 'const RE_GRAVA=/\\b(', 1))
dano('X10', S.replace('const RE_GRAVA=/\\b(salvar|salvarNota|salvarVendaVarios|salvarTroca|salvarTransferencia|salvarCadastro|salvarConta|salvarEdicaoNota|salvarPontoNuvem|excluir|', 'const RE_GRAVA=/\\b(salvar|salvarNota|salvarVendaVarios|salvarTroca|salvarTransferencia|salvarCadastro|salvarConta|salvarEdicaoNota|salvarPontoNuvem|', 1))
# X11: a guarda para de engolir o segundo toque -> a venda volta a entrar 2x
dano('X11', S.replace('ev.preventDefault();ev.stopImmediatePropagation();', '', 1))
# X12: o retorno visual some -> a pessoa continua com motivo pra tocar de novo
dano('X12', S.replace("el.classList.add('agindo');", '', 1))

# ---- refatoracoes LEGITIMAS: nao podem barrar ----
i, j = corta(S, 'codLimpo')
corpo = S[i:j]
legit('R1', S[:i] + 'const codLimpo = (cod) => ' + corpo[corpo.index('{'):] + ';' + S[j:])
legit('R2', S.replace('fixaParenteses(this.value);ligaHint(', 'fixaParenteses(this.value); ligaHint('))
legit('R3', S.replace('onchange="this.value=fixaParenteses(this.value);ligaHint(this.value,\'ligaHintCod\')"',
                      'onchange="ligaHint(this.value,\'ligaHintCod\');this.value=fixaParenteses(this.value)"'))
i, j = corta(S, 'voltouDeRedirect')
legit('R4', S[:i] + "function voltouDeRedirect(){try{const t=+sessionStorage.getItem('tcg_redir')||0;return t>0&&Date.now()-t<900000;}catch(e){return false;}}" + S[j:])
legit('R5', S.replace('onclick="abrirPendencias()"', "onclick='abrirPendencias()'"))
legit('OK', S)

# ---- rodada PLANILHA (13/09): caractere de controle gravado literalmente mata o script no navegador ----
# os caracteres sao montados com chr(): escrever o escape no arquivo e justamente o defeito que a mutacao simula
dano('INV', S.replace('function normCod(', '/* ' + chr(0) + ' */' + chr(10) + 'function normCod(', 1))
legit('R6', S.replace('function normCod(', chr(9) + '/*' + chr(9) + 'tab e CRLF sao legitimos */' + chr(13) + chr(10) + 'function normCod(', 1))

def roda(n):
    r = subprocess.run(['node', os.path.join(REPO, 'checks-app.js'), os.path.join(SP, n + '.html')],
                       capture_output=True, cwd=SP)
    saida = (r.stdout + r.stderr).decode('utf-8', 'replace')
    linha = ''
    for l in saida.split('\n'):
        t = l.strip()
        if t and (t[0].islower() or t.startswith('sumiu') or t.startswith('o handler') or t.startswith('checks') or t.startswith('NAO') or t.startswith('funcao') or t.startswith(str(0))):
            linha = t; break
    return r.returncode, linha[:74]

print('MUTACOES COM DANO (todas devem BARRAR, exit=1):')
falhou = 0
for n in DANO:
    c, l = roda(n)
    v = 'ok  ' if c == 1 else 'FUROU'
    if c != 1: falhou += 1
    print('  %-6s exit=%s  %s  %s' % (n, c, v, l))
print()
print('REFATORACOES LEGITIMAS (todas devem PASSAR, exit=0):')
fp = 0
for n in LEGIT:
    c, l = roda(n)
    v = 'ok  ' if c == 0 else 'FALSO POSITIVO'
    if c != 0: fp += 1
    print('  %-6s exit=%s  %s  %s' % (n, c, v, l))
print()
print('RESUMO: %d/%d mutacoes pegas · %d/%d refatoracoes passam' % (len(DANO) - falhou, len(DANO), len(LEGIT) - fp, len(LEGIT)))

# ---- MUTACOES DA PLANILHA (13/09, revisores numero r2/r3 e disco r2/r3) ----
# Cada uma desfaz UMA regra da exportacao, ou das regras que a planilha divide com o app (a caixa aberta em caixaRedistribuida e o
# "comprei" em entraNoComprei), e o testes-nucleo.js TEM de reprovar na secao 31. Na rodada 2, 8 de 17 regras quebradas de proposito
# passavam com a secao verde; na rodada 3, 42 de 60 do revisor disco. Trecho que sumiu ABORTA a suite (mutacao morta).
from concurrent.futures import ThreadPoolExecutor
NUC = []
NL = chr(10)
ESPERADO = {}   # 21/09/2026: nome -> blocos do testes-nucleo.js dos quais ALGUM tem de reprovar (a regra antiga, falha na secao 31, vale pro resto)
def nucleo(nome, velho, novo, blocos=None):
    # [v2.6, revisor fiacao r6 L8] nome repetido: o arquivo N-<nome>.html da segunda sobrescrevia o da primeira antes de a fila rodar, e a
    # primeira nunca rodava (215 entradas, 214 nomes, e o placar dizia 215/215)
    if 'N-' + nome in NUC:
        raise SystemExit('MUTACAO REPETIDA (planilha): o nome "%s" ja foi usado; a segunda sobrescreveria a primeira e so uma rodaria. De outro nome.' % nome)
    c = S.count(velho)
    if c != 1:
        raise SystemExit('MUTACAO MORTA (planilha): "%s" procura um trecho que aparece %d vez(es) no index.html, e devia ser 1. '
                         'Se o trecho mudou por refatoracao legitima, reaponte a mutacao. Se a regra foi COPIADA ou mudou de lugar, '
                         'conserte o app antes: a caixa aberta mora so em caixaRedistribuida e o comprei so em entraNoComprei.' % (nome, c))
    if blocos: ESPERADO['N-' + nome] = blocos.split()
    NUC.append(sub('N-' + nome, S.replace(velho, novo)))
# lote 1 das telas do Lancar (12/12/2026): quantidade nunca cortada calada, data da troca, pagar com confirmacao
nucleo('lt1-venda-corta', "if(qv>dispI){", "if(false){", 'lt1a')
nucleo('lt1-varios-corta', "if(_falta){alert(_falta+' Remova da lista o que passou.');return;}\n  if(!temF", "if(!temF", 'lt1b')
nucleo('lt1-troca-corta', "if(_falta){recusaGravar(_falta+' Remova da lista o que passou.');return;}\n  if(+trocaDin>0", "if(+trocaDin>0", 'lt1c')
nucleo('lt1-troca-data', "const data=document.getElementById('f_data')?.value||hojeISO(),tid", "const data=hojeISO(),tid", 'lt1d')
nucleo('lt1-vendi-nao-reconfere', "if(mud){recusaGravar(mud);return;}\n      const it=", "\n      const it=", 'lt1h')
nucleo('lt1-guardei-nao-reconfere', "g('f_item')?itemMudou(g('f_item'),['Em estoque']):''", "''", 'lt1i')
nucleo('lt1-troca-nao-reconfere', "if(_foi.length){const msg=itemMudou(_foi[0].estoqueId", "if(0){const msg=itemMudou(_foi[0].estoqueId", 'lt1j')
nucleo('lt1-abri-nao-reconfere', "if(mud){_abSobra=", "if(0){_abSobra=", 'lt1k')
nucleo('lt1-conta-de-outro-aparelho', "d.dia===hojeISO()&&d[t]?String(d[t]):''", "'Pix'", 'lt1g')
nucleo('lt1-paguei-direto', "if(!confirm('Marcar como PAGA hoje?", "if(!1&&confirm('Marcar como PAGA hoje?", 'lt1e')
# caixa aberta: a regra e quem soma compra
nucleo('card-soma-caixa', "const tot=fam.reduce((s,x)=>caixaRedistribuida(x)?s:s+(+x.valor||0),0);", "const tot=fam.reduce((s,x)=>s+(+x.valor||0),0);")
nucleo('verLote-soma-caixa', "const totLote=familia.reduce((s,x)=>caixaRedistribuida(x)?s:s+(+x.valor||0),0);", "const totLote=familia.reduce((s,x)=>s+(+x.valor||0),0);")
nucleo('faixa-soma-caixa', "const totL=fam.reduce((s,x)=>caixaRedistribuida(x)?s:s+(+x.valor||0),0);", "const totL=fam.reduce((s,x)=>s+(+x.valor||0),0);")
nucleo('regra-sempre-falsa', "function caixaRedistribuida(x,filhos){if(!x||sitDe(x)!=='Aberto')return false;", "function caixaRedistribuida(x,filhos){return false;")
nucleo('regra-qualquer-situacao', "function caixaRedistribuida(x,filhos){if(!x||sitDe(x)!=='Aberto')return false;", "function caixaRedistribuida(x,filhos){if(!x)return false;")
nucleo('regra-qualquer-filho-mapa', "(filhos.get(x.id)||[]).some(f=>f.origem==='ABERTURA')", "(filhos.get(x.id)||[]).length>0")
nucleo('regra-qualquer-filho-movs', "movs.some(f=>f.tipo==='COMPRA'&&f.loteOrigem===x.id&&f.origem==='ABERTURA')", "movs.some(f=>f.tipo==='COMPRA'&&f.loteOrigem===x.id)")
nucleo('regra-sem-filtro-compra', "movs.some(f=>f.tipo==='COMPRA'&&f.loteOrigem===x.id&&f.origem==='ABERTURA')", "movs.some(f=>f.loteOrigem===x.id&&f.origem==='ABERTURA')")
nucleo('mapa-de-filhos-vazio', "function mapaFilhosCompra(){const f=new Map();", "function mapaFilhosCompra(){return new Map();const f=new Map();")
nucleo('diagLote-soma-caixa', "caixaRedistribuida(x,filhosD)?s:", "false?s:")
nucleo('provaReal-soma-caixa', "caixaRedistribuida(x,filhos)?s:s+(+x.valor||0),0)*100)/100;", "false?s:s+(+x.valor||0),0)*100)/100;")
nucleo('aceitar-soma-caixa', "caixaRedistribuida(x,filhos2)?s:", "false?s:")
nucleo('compraOriginal-soma-caixa', "const redistribuida=x=>caixaRedistribuida(x,filhos);", "const redistribuida=x=>false;")
nucleo('entra-compra-invertido', "return caixaRedistribuida(x,filhos)?'não — o que saiu de dentro entra no lugar':'não — item aberto sem nada lançado dentro (conferir)';",
       "return caixaRedistribuida(x,filhos)?'não — item aberto sem nada lançado dentro (conferir)':'não — o que saiu de dentro entra no lugar';")
nucleo('card-nota-soma-caixa', "tot=totNota-caixasNota.reduce((s,x)=>s+(+x.valor||0),0);", "tot=totNota;")
nucleo('card-pedacos-compra-de-0', "${qt?`compra de ${qt} ${catR||'un'}`:`o que saiu de ${catR||'item'} aberto`}", "compra de ${qt} ${catR||'un'}")
# comprei do Painel: a regra e quem soma
nucleo('motor-sem-regra', "if(!entraNoComprei(m))continue;", "if(false)continue;")
nucleo('regra-comprei-conta-aberto', "return s!=='Trocado'&&s!=='Aberto';}", "return s!=='Trocado';}")
nucleo('comprei-lista-crua', "const compComprei=compPer.filter(entraNoComprei);", "const compComprei=compPer;")
nucleo('comparativo-cru', "o:agg(compComprei,relDimAll,false)[0]}", "o:agg(compPer,relDimAll,false)[0]}")
nucleo('consulta-soma-cru', "const naSoma=m=>(contaComprei&&m.tipo==='COMPRA'&&!entraNoComprei(m))?0:(+m.valor||0);", "const naSoma=m=>(+m.valor||0);")
nucleo('consulta-so-caixa', "const naSoma=m=>(contaComprei&&m.tipo==='COMPRA'&&!entraNoComprei(m))?0:", "const naSoma=m=>(contaComprei&&m.tipo==='COMPRA'&&caixaRedistribuida(m,filhosCons))?0:")
nucleo('trocas-com-regra-do-painel', "const contaComprei=consF==='COMPRA'||consF==='tudo'", "const contaComprei=true")
nucleo('frase-comprei-some', "const notaComprei=foraComprei.length?", "const notaComprei=false?")
nucleo('cabecalho-mes-cru', "ord.forEach(m=>{const k=gKey(m),v=naSoma(m);", "ord.forEach(m=>{const k=gKey(m),v=+m.valor||0;")
nucleo('aba-vazia-sem-aviso', "let vistaNotas=ord.length?'':'<div class=\"empty\">Nada nesse filtro.</div>';", "let vistaNotas='';")
nucleo('botao-some-aba-vazia', "<div class=\"acoes\">${ord.length?`<button class=\"btn g\" onclick=\"imprimir()\">🖨 Imprimir</button>`:''}<button class=\"btn g\" onclick=\"exportarPlanilha()\">⬇ Planilha completa (Excel)</button></div>",
       "${ord.length?`<div class=\"acoes\"><button class=\"btn g\" onclick=\"imprimir()\">🖨 Imprimir</button><button class=\"btn g\" onclick=\"exportarPlanilha()\">⬇ Planilha completa (Excel)</button></div>`:''}")
# planilha: periodo e nada gravado
nucleo('periodo-nao-volta', "finally{perDe=_pd;perAte=_pa;}", "finally{}")
nucleo('periodo-ate-nao-volta', "finally{perDe=_pd;perAte=_pa;}", "finally{perDe=_pd;}")
nucleo('periodo-nao-limpa', "try{perDe='';perAte='';r=motor(false);}", "try{r=motor(false);}")
nucleo('periodo-so-limpa-de', "try{perDe='';perAte='';r=motor(false);}", "try{perDe='';r=motor(false);}")
nucleo('chama-save', "function montarPlanilhaTCG(){", "function montarPlanilhaTCG(){save();")
# arquivo .xlsx
nucleo('total-sem-valor-guardado', "'</f><v>'+(Math.round(cache*100)/100)+'</v></c>'", "'</f></c>'")
nucleo('xml-sem-filtro-de-controle', "String(s).replace(CTRL,'')", "String(s)")
nucleo('ctrl-sem-vt-ff', "String.fromCharCode(8,11,12,14)", "String.fromCharCode(8,14)")
nucleo('total-nao-segue-filtro', "SUBTOTAL(109,", "SUM(")
nucleo('sem-autofiltro', "<autoFilter ref=", "<autoFiltro ref=")
nucleo('impressao-retrato', 'orientation="landscape"', 'orientation="portrait"')
# nomes, codigos e observacao
nucleo('venda-sem-nome-da-origem', "if(!nomeItemDe(m)&&orig&&nomeItemDe(orig))io.item=_plItemObs(orig).item;", "if(false)io.item=_plItemObs(orig).item;")
nucleo('venda-item-sem-codigo-da-origem', "else if(m.cat==='Single/Carta'&&!_plCodigo(m)&&orig", "else if(false&&m.cat==='Single/Carta'&&!_plCodigo(m)&&orig")
nucleo('venda-sem-codigo-da-origem', "const codigoDaVenda=(m,orig)=>_plCodigo(m)||(orig?_plCodigo(orig):'');", "const codigoDaVenda=(m,orig)=>_plCodigo(m);")
nucleo('todos-item-cru', "io=m.tipo==='VENDA'?itemDaVenda(m,origV):_plItemObs(m)", "io=_plItemObs(m)")
nucleo('todos-codigo-cru', "m.tipo==='VENDA'?codigoDaVenda(m,origV):_plCodigo(m)", "_plCodigo(m)")
nucleo('parenteses-ate-o-primeiro', "function _plFimParenteses(o,i){", "function _plFimParenteses(o,i){return o.indexOf(')',i)+1;")
nucleo('emoji-opcional-sem-u', r"o=o.replace(/\s*·?\s*(?:🔓\s*)?aberto (de|em) [^·]*/gi,''); /*", r"o=o.replace(/\s*·?\s*🔓?\s*aberto (de|em) [^·]*/gi,''); /*")
nucleo('codigo-fica-no-nome', "const o=_plNomeSemCodigo(_plObsLimpa(m.obs));", "const o=_plObsLimpa(m.obs);")
nucleo('codigo-sem-letra', "if(!k||!/[A-Za-zÀ-ú]/.test(k[1]))return null;", "if(!k)return null;")
nucleo('codigo-data-vira-codigo', "if(dm&&+dm[1]<=31&&+dm[2]<=12)return null;", "")
nucleo('obs-pista-some', "return {item,obs:(obs&&(diverge||!soRepete))?obs:'',diverge};}", "return {item,obs:(obs&&!soRepete)?obs:'',diverge};}")
nucleo('item-sem-codigo', "item=_plCodigoCarta(cod)?nome+' ('+cod+')':nome;", "item=nome;")
nucleo('item-codigo-em-qualquer-tipo', "const cod=m.cat==='Single/Carta'?_plCodigo(m):''", "const cod=_plCodigo(m)")
nucleo('codigo-malformado-no-nome', r"function _plCodigoCarta(c){return !!(c&&/\d/.test(c)&&!/[()]/.test(c));}", r"function _plCodigoCarta(c){return !!(c&&/\d/.test(c));}")
nucleo('codigo-sem-infinito', r"\s*\/\s*(?:(?:[A-Za-z]{1,4})?\d{2,3}|∞))\s*\)\s*$/);", r"\s*\/\s*(?:[A-Za-z]{1,4})?\d{2,3})\s*\)\s*$/);")
nucleo('obs-sem-normalizar', r"function _plNorm(t){return String(t||'').replace(/\s+/g,' ').trim().toLowerCase();}", "function _plNorm(t){return String(t||'');}")
nucleo('lacrado-sem-travessao', "return {item:base?base+' — '+limpa:limpa,", "return {item:base?base+' '+limpa:limpa,")
nucleo('carta-sem-nome-sem-aviso', "+(tipo==='Single/Carta'?' (sem nome'+(_plCodigoCarta(codS)?', '+codS:'')+')':'')", "+''")
nucleo('carta-sem-nome-sem-codigo', "(_plCodigoCarta(codS)?', '+codS:'')", "''")
# compras: familia, orfas, conferir, parcela, ponte
nucleo('despesa-futura-entra', "const entra=!(m.status==='apagar'&&m.data>hojeISO2);", "const entra=true;")
nucleo('orfa-fora-da-aba', "const fam=new Map();C.forEach(x=>{const k=ridDe(x);", "const fam=new Map();C.forEach(x=>{const k=ridDe(x);if(String(k).indexOf('ORFA:')===0)return;")
nucleo('orfa-sem-grupo', "return (top.loteOrigem&&!byId.get(top.loteOrigem))?'ORFA:'+top.loteOrigem:top.id;};", "return top.id;};")
nucleo('orfa-sem-amarelo', "if(co.orfa){alertas.push(", "if(co.orfa){avisos.push(")
nucleo('orfa-texto-antigo', "alertas.push('Compra não existe mais no app, mas '+", "alertas.push('pedaço de uma compra que não existe mais no app '+")
nucleo('ponte-sempre-fecha', "fechaCompras=celComprasOk&&somaComprasOk;", "fechaCompras=true;")
nucleo('confere-sem-soma-bruta-compras', "fechaCompras=celComprasOk&&somaComprasOk;", "fechaCompras=celComprasOk;")
nucleo('confere-sem-celula-compras', "fechaCompras=celComprasOk&&somaComprasOk;", "fechaCompras=somaComprasOk;")
nucleo('ponte-texto-invertido', "+nFamRef+' das '+nFamDiv+' compras divididas em pedaços têm esse valor)'", "+nFamDiv+' das '+nFamRef+' compras divididas em pedaços têm esse valor)'")
nucleo('ponte-uma-invertida', "' (a única compra dividida em pedaços tem esse valor)':' (a única compra dividida em pedaços não tem esse valor)'", "' (a única compra dividida em pedaços não tem esse valor)':' (a única compra dividida em pedaços tem esse valor)'")
nucleo('ponte-zero-com-contagem', "não tem esse valor)'):''))+' e compara o custo por unidade entre eles.'", "não tem esse valor)'):' (só 0 das 0 compras divididas em pedaços têm esse valor)'))+' e compara o custo por unidade entre eles.'")
nucleo('check-sem-custo-unidade', "+' e compara o custo por unidade entre eles.'", "+'.'")
nucleo('parcela-dividida-errado', "fmt(_pl2(co.custo/(+rz.nParc)))", "fmt(_pl2(co.custo/(+rz.nParc+1)))")
nucleo('parcela-pela-referencia', "fmt(_pl2(co.custo/(+rz.nParc)))", "fmt(_pl2((co.ref||0)/(+rz.nParc)))")
nucleo('conferir-exige-2-pecas', "const temDif=co.ref!=null&&Math.abs(co.custo-co.ref)>0.02;", "const temDif=co.ref!=null&&co.fam.length>1&&Math.abs(co.custo-co.ref)>0.02;")
nucleo('ref-sem-frete-taxa', "_pl2((+raiz.valorProduto||0)+(+raiz.freteRateio||0)+(+raiz.taxaRateio||0))", "_pl2(+raiz.valorProduto||0)")
nucleo('seta-sempre', r"baseSit+(/\babertos?\b/.test(baseSit)?' → saíram ':' · saíram ')", "baseSit+' → saíram '")
nucleo('pagamento-troca-repete', "const pag=ehTroca?'':(parc?", "const pag=ehTroca?'troca':(parc?")
nucleo('unidade-que-nao-multiplica', "qtd||'',unitOk?unit:'',", "qtd||'',qtd>0?_pl2(valMesma/qtd):'',")
nucleo('troca-coluna-vazia', "_plTrocaTexto(rz.obs),io.obs,rz.id]);", "'',io.obs,rz.id]);")
nucleo('mais-antigo-em-cima', ".sort((a,b)=>desc(a.raiz.data,b.raiz.data)||", ".sort((a,b)=>desc(b.raiz.data,a.raiz.data)||")
# contas a pagar e a receber
nucleo('apagar-sem-despesas', "const apT=_pl2(ap.reduce((s,x)=>s+x.valor,0))", "const apT=_pl2(ap.filter(x=>x.pi).reduce((s,x)=>s+x.valor,0))")
nucleo('frase-apagar-sem-futura', "despFut>0?fmt(despFut)+' de despesas com data futura ainda não.':''", "''")
nucleo('frase-apagar-sem-atrasada', "(despAtras>0?', inclusive '+fmt(despAtras)+' que já passaram da data e continuam como a pagar':'')", "''")
nucleo('apagar-despesa-hoje-fora-do-caixa', "(x.m.data||'')<=hojeL", "(x.m.data||'')<hojeL")
nucleo('apagar-atrasada-inclui-hoje', "apDesp.filter(x=>x.venc<h0)", "apDesp.filter(x=>x.venc<=h0)")
nucleo('apagar-sem-parcelas-no-caixa', "(parcT>0||despNoCaixa>0)?'Já está descontado no caixa acima: '", "(despNoCaixa>0)?'Já está descontado no caixa acima: '")
nucleo('apagar-frase-em-utc', "const hojeL=hojeISO(),h0=new Date();", "const hojeL=new Date().toISOString().slice(0,10),h0=new Date();")   # 21/09/2026: um relogio so; a frase "ate amanha" deixou de existir
nucleo('apagar-sem-valor-parcelas', "'as parcelas de compra que ainda vão vencer ('+fmt(parcT)+')'", "'todas as parcelas de compra ('+fmt(parcT)+')'")
nucleo('apagar-mes-inclui-vencido', "ap.filter(x=>x.venc>=h0&&x.venc.getMonth()===hm", "ap.filter(x=>x.venc.getMonth()===hm")
nucleo('receber-mes-errado', "menor do que devia.':'');" + NL + "  const arMes=ar.filter(x=>x.data.getMonth()===hm&&", "menor do que devia.':'');" + NL + "  const arMes=ar.filter(x=>x.data.getMonth()===hm+1&&")
nucleo('zero-com-frase', "lin('A receber (app)',arT,arT>0?", "lin('A receber (app)',arT,true?")
# Liga, Vale e as conferencias
nucleo('vale-pelo-custo-no-resumo', "const ev=valorMercadoDe(r.disp),cv=valorMercadoDe(r.colItens);",
       "const ev={val:_pl2(r.estoque),comN:0,semN:r.disp.length,porUltimo:0,porCusto:r.disp.length},cv={val:_pl2(r.colCusto),comN:0,semN:r.colItens.length,porUltimo:0,porCusto:r.colItens.length};")
nucleo('vale-bruto-pelo-custo', "if(st==='No estoque')somaValeEstB+=valeB;if(st==='Na coleção')somaValeColB+=valeB;", "if(st==='No estoque')somaValeEstB+=custo;if(st==='Na coleção')somaValeColB+=custo;")
nucleo('estoque-bruto-arredondado', "somaEstB[st]+=+m.valor||0;", "somaEstB[st]+=custo;")
nucleo('vendas-bruto-arredondado', "somaLiqB+=liqDe(m);", "somaLiqB+=liq;")
nucleo('bruto-identidade-sempre', "ok:_plMesmaSoma(r.investido-r.cmv,r.estoque+r.colCusto+r.pedido),", "ok:true,")
nucleo('despesas-sempre-fecham', "fechaDesp=celDespOk&&somaDespOk;", "fechaDesp=true;")
nucleo('vale-contagem-errada', "v.comN+'/'+tot+' com preço da Liga'", "v.comN+'/'+v.semN+' com preço da Liga'")
nucleo('vale-menos-custo-sem-branco', "peloCusto?'':_pl2(vm.val-custo)", "_pl2(vm.val-custo)")
nucleo('liga-fonte-errada', "vm.comN?'Liga, hoje':", "vm.comN?'Liga':")
nucleo('arred-sem-limite', "function _plArredOk(celula,bruto){return Math.abs((+celula||0)-(+bruto||0))<=0.005+1e-9;}", "function _plArredOk(celula,bruto){return true;}")
nucleo('mesma-soma-folgada', "function _plMesmaSoma(a,b){a=+a||0;b=+b||0;return Math.abs(a-b)<=Math.min(1e-9*Math.max(1,Math.abs(a),Math.abs(b)),0.004);}", "function _plMesmaSoma(a,b){a=+a||0;b=+b||0;return Math.abs(a-b)<=0.05;}")
nucleo('estoque-diferenca-zero', "ok:fechaEst,dif:_pl2(", "ok:fechaEst,dif:0*_pl2(")
# textos e estrutura do Resumo e das abas
nucleo('margem-sobre-venda', "const margem=r.cmv>0?pct(r.lucro/r.cmv)+' sobre o custo':'';" + NL + "  const ev=valorMercadoDe(r.disp)",
       "const margem=r.cmv>0?pct(r.lucro/r.vendasLiq)+' sobre o custo':'';" + NL + "  const ev=valorMercadoDe(r.disp)")
nucleo('investido-sem-despesas', "lin('Investido total',_pl2(r.investido+r.despTotal),", "lin('Investido total',_pl2(r.investido),")
nucleo('taxa-como-inteiro', "_pl2(m.valor),app?(+m.taxa||0)/100:''", "_pl2(m.valor),app?(+m.taxa||0):''")
nucleo('recebe-em-sem-dias', "app?_plIsoMaisDias(m.data,+m.recDias||0):m.data", "m.data")
nucleo('situacao-palavra-crua', "const st=compra?(SIT[sitDe(m)]||sitDe(m)):", "const st=compra?sitDe(m):")
nucleo('sem-aviso-nao-restaura', "a planilha não volta para o app.',s:'negrito'", "',s:'negrito'")
nucleo('sem-linha-vendas-sem-vinculo', "if(faltaN>0)lin('Vendas sem vínculo',null,", "if(false)lin('Vendas sem vínculo',null,")
nucleo('sem-linha-vendas-zero', "if(nVendaZero>0)lin('Vendas de R$ 0,00',null,", "if(false)lin('Vendas de R$ 0,00',null,")
nucleo('amarelas-sem-motivos', "+' na aba Compras: '+motivos.join(' · ')+(nMultiAviso?", "+' na aba Compras.'+(nMultiAviso?")
nucleo('amarelas-sem-multi', "if(alertas.length>1){nMultiAviso++;", "if(false){nMultiAviso++;")
nucleo('despesas-aba-sempre', "if(despL.length)abas.push({nome:'Despesas'", "abas.push({nome:'Despesas'")
nucleo('todos-com-total', "abas.push({nome:'Todos os lançamentos',total:false,", "abas.push({nome:'Todos os lançamentos',")
nucleo('toast-sem-aviso', "if(falhou)alert('A planilha foi baixada, mas saiu com erro: veja a linha com ✗ no começo do Resumo.');else ", "")
# v2.5 (rodada 4): codigo a conferir, custo por unidade, Todos sem Pagamento, telas da nota, Relatorio, Painel e o que a rodada 4 achou verde
nucleo('estoque-sem-codigo-a-conferir', "(io.diverge||codNome)?(peloCusto?'custo, código a conferir':'Liga, código a conferir'):", "false?(peloCusto?'custo, código a conferir':'Liga, código a conferir'):")
nucleo('codigo-nome-some', "if(codNome)nCodNome++;", "if(false)nCodNome++;")
nucleo('codigo-nome-sem-rotulo', "(io.diverge||codNome)?(peloCusto?", "io.diverge?(peloCusto?")
nucleo('codigo-nome-conta-lote', "&&q===1&&", "&&")
nucleo('codigo-a-conferir-sempre-liga', "(peloCusto?'custo, código a conferir':'Liga, código a conferir')", "'Liga, código a conferir'")
nucleo('resumo-sem-codigo-diferente', "if(nCodDiv+nCodNome>0)lin('Código a conferir'", "if(false)lin('Código a conferir'")
nucleo('codigo-diferente-conta-um', "if(io.diverge)nCodDiv++;", "if(io.diverge)nCodDiv=1;")
nucleo('estoque-coluna-estreita', "T('De onde veio o valor','texto',24)", "T('De onde veio o valor','texto',18)")
nucleo('liga-ultimo-visto-some', "(vm.porUltimo?'Liga, último visto':'custo (sem preço na Liga)')", "'custo (sem preço na Liga)'")
nucleo('unidade-diferente-some', "if(!temDif&&!co.orfa&&uMax>0&&uMax-uMin>0.05&&(uMax-uMin)/uMax>0.02){", "if(false){")
nucleo('unidade-diferente-sem-folga', "uMax-uMin>0.05&&(uMax-uMin)/uMax>0.02){", "uMax-uMin>0){")
nucleo('unidade-diferente-em-orfa', "if(!temDif&&!co.orfa&&uMax>0", "if(!temDif&&uMax>0")
nucleo('unidade-sem-motivo', "nUnidDif?(nUnidDif+' com o custo por unidade diferente entre os pedaços'):''", "''")
nucleo('unidade-tolerancia-apertada', "<=0.005*qtd+0.005+1e-9", "<=0.005+1e-9")
nucleo('todos-pagamento-abertura', "compra&&!semPag?(m.pgTipo||''):''", "compra?(m.pgTipo||''):''")
nucleo('todos-pagamento-troca', "const semPag=como==='Saiu de item aberto'||como==='Troca';", "const semPag=como==='Saiu de item aberto';")
nucleo('resumo-conta-lancamentos-cru', "const nCompraConta=C.filter(entraNoComprei).length;", "const nCompraConta=C.length;")
nucleo('saldo-contas-fisico', "lin('Saldo em contas',_pl2(contasBanc.reduce((s,cb)=>s+saldoConta(cb),0))", "lin('Saldo em contas',_pl2(contasBanc.reduce((s,cb)=>s+saldoFisicoConta(cb),0))")
nucleo('numero-nao-finito', "if(typeof v!=='number'||!isFinite(v))return txt();", "if(typeof v!=='number')return txt();")
nucleo('formato-moeda-localizado', 'formatCode="&quot;R$&quot; #,##0.00;[Red]-&quot;R$&quot; #,##0.00"', 'formatCode="&quot;R$&quot; #.##0,00;[Red]-&quot;R$&quot; #.##0,00"')
nucleo('espera-catalogo', "if(typeof _precosTentado!=='undefined'&&!_precosTentado){", "if(false){")
nucleo('faixa-sem-caixa', "${algumaCaixaNota?', menos a caixa aberta':''}", "")
nucleo('nota-consulta-ponto', "].filter(Boolean).join(', e ')+((nForaCaixa||nForaTroca)", "].filter(Boolean).join(' · ')+((nForaCaixa||nForaTroca)")
nucleo('faixa-caixa-sempre', "algumaCaixaNota?', menos a caixa aberta", "true?', menos a caixa aberta")
nucleo('nota-parcela-sem-nota-inteira', "${caixasNota.length?' · nota inteira':''}", "")
nucleo('nota-parcela-sem-caixa', "${h.nParc}× ${fmt(totNota/h.nParc)}", "${h.nParc}× ${fmt(tot/h.nParc)}")
nucleo('nota-tira-qualquer-aberto', "caixasNota=todos.filter(x=>caixaRedistribuida(x,filhosCons))", "caixasNota=todos.filter(x=>sitDe(x)==='Aberto')")
nucleo('pedacos-parcela-repete', "(raiz.notaId?`${raiz.nParc}× — na nota`:", "(false?`${raiz.nParc}× — na nota`:")
nucleo('pedacos-aberto-antigo', "outras.length?'saíram '+outrasLista:''", "outras.length?'+'+outrasLista+' (aberto)':''")
nucleo('pedacos-sem-filtro-vazio', "[raiz.colecao||'',outrasLista]).filter(Boolean).join(' · ')", "[raiz.colecao||'',outrasLista]).join(' · ')")
nucleo('pedacos-repete-caixa', "[raiz.colecao||'',outrasLista]", "[(raiz.colecao?raiz.colecao+' · ':'')+(raiz.cat||''),outrasLista]")
nucleo('relatorio-subtitulo-antigo', "caixa aberta conta pelo que saiu dela, e o que saiu em troca pelo que você recebeu, na data em que cada um foi lançado'", "caixa aberta e o que saiu em troca ficam fora'")
nucleo('relatorio-subtitulo-sem-aberto', "(compPer.some(m=>sitDe(m)==='Aberto'&&!caixaRedistribuida(m))?'; item aberto sem nada lançado dentro fica fora':'')", "''")
nucleo('consulta-nota-sem-data', "((nForaCaixa||nForaTroca)?', na data em que cada um foi lançado':'')", "''")
nucleo('consulta-nota-sem-valor-troca', "o que saiu em troca ('+fmt(vForaTroca)+') conta pelo que você recebeu", "o que saiu em troca conta pelo que você recebeu")
nucleo('consulta-nota-caixa-com-valor-na-nota', "(porNotaC?'':' ('+fmt(vForaCaixa)+')')", "(' ('+fmt(vForaCaixa)+')')")
nucleo('relatorio-toque-busca-texto', "if(relDimAll==='pessoa')consPess=k;else if(relDimAll==='jogo')consJogo=k;else if(relDimAll==='cat')consCat=k;else if(relDimAll==='titulo')consTit=k;else consCol=k;", "consQ=k;")   # [05/12] reapontado: opção título no Relatório
nucleo('consulta-vazio-sem-rotulo', "(!consCol||(m.colecao||((m.tipo==='COMPRA'||m.tipo==='VENDA')?'(sem coleção)':''))===consCol)", "(!consCol||(m.colecao||'')===consCol)")
nucleo('consulta-pessoa-vazio-sem-rotulo', "(m.contraparte||((m.tipo==='COMPRA'||m.tipo==='VENDA')?'(sem cliente/fornecedor)':''))===consPess", "(m.contraparte||'')===consPess")
nucleo('filtro-sem-opcao-pessoa', "concat(movs.some(m=>cvF(m)&&!m.contraparte)?['(sem cliente/fornecedor)']:[])", "concat([])")
nucleo('rotulo-pessoa-traco', "(m,d)=>d==='pessoa'?(m.contraparte||'(sem cliente/fornecedor)')", "(m,d)=>d==='pessoa'?(m.contraparte||'—')")
nucleo('consulta-grupo-pessoa-traco', "consOrd==='pessoa'?(m.contraparte||'(sem cliente/fornecedor)')", "consOrd==='pessoa'?(m.contraparte||'—')")
nucleo('painel-vence-com-atrasada', "ap.filter(x=>x.venc>=h0P&&x.venc.getMonth()===hm", "ap.filter(x=>x.venc.getMonth()===hm")
nucleo('painel-sem-atrasada', "${apAtras>0?' · '+fmt(apAtras)+' já passou da data':''}", "")
# ---- v2.6, 2a onda (rodada 5 de numero, disco e fiacao): a conferencia le a celula ja montada, teto da tolerancia, Resultado bruto com
# fracao, aviso de arredondamento, toque do Relatorio por aba do cartao, rodape liquido, frase e faixa da Consulta, bordas do custo por
# unidade, codigo sem digito, 1a parcela no pedaco, A pagar depois das 21h e com parcela vencida, comparativo enganado por comentario ----
nucleo('celula-compras-desligada', "if(!_plArredOk(l[4],b.custo))celComprasOk=_falhaCel(", "if(false)celComprasOk=_falhaCel(")
nucleo('celula-liquido-desligada', "if(!_plArredOk(l[7],b.liq))celVendasOk=_falhaCel(", "if(false)celVendasOk=_falhaCel(")
nucleo('celula-lucro-desligada', "if(b.custo!=null&&!_plArredOk(l[9],_cel(l[7])-_cel(l[8])))celLucroOk=_falhaCel(", "if(false)celLucroOk=_falhaCel(")
nucleo('celula-estoque-desligada', "if(!custoOkE)celEstOk=_falhaCel(", "if(false)celEstOk=_falhaCel(")
nucleo('celula-vale-desligada', "if(!_plArredOk(l[6],b.vale))celValeOk=_falhaCel(", "if(false)celValeOk=_falhaCel(")
nucleo('vale-menos-custo-sem-conferencia', "if(!b.peloCusto&&!_plArredOk(l[8],_cel(l[6])-_cel(l[4])))celValeOk=_falhaCel(", "if(false)celValeOk=_falhaCel(")
nucleo('celula-despesa-desligada', "if(!_plArredOk(l[2],b.valor))celDespOk=_falhaCel(", "if(false)celDespOk=_falhaCel(")
# ---- v2.6c, rodada 6 de numero e disco: o ✗ com o motivo, os rotulos e as colunas de conta conferidos, o limite do arredondamento,
# parcelas vencidas por parcela (nota, marca de paga, hoje, singular), rodape com venda sem taxa, faixa com caixa e lote, arredondamento a menos ----
nucleo('celula-custo-venda-desligada', "if(b.custo!=null&&!_plArredOk(l[8],b.custo))celLucroOk=_falhaCel(", "if(false)celLucroOk=_falhaCel(")
nucleo('conferencia-sem-como-entrou', "if((l[3]==='Troca')!==b.troca)celComprasOk=_falhaCel(", "if(false)celComprasOk=_falhaCel(")
nucleo('conferencia-sem-lucro-pct', "if(l[10]!==''&&_cel(l[8])&&Math.abs(", "if(false&&Math.abs(")
nucleo('conferencia-sem-situacao', "if(l[0]!==b.st){", "if(false){")
nucleo('conferencia-sem-custo-unidade', "if(l[5]!==''&&_cel(l[3])&&!_plArredOk(l[5],_cel(l[4])/_cel(l[3])))celEstOk=_falhaCel(", "if(false)celEstOk=_falhaCel(")
nucleo('conferencia-sem-vale-pct', "if(l[9]!==''&&_cel(l[4])&&Math.abs(", "if(false&&Math.abs(")
nucleo('conferencia-sem-regra-despesa', "if((l[4]==='sim')!==b.entra)celDespOk=_falhaCel(", "if(false)celDespOk=_falhaCel(")
nucleo('arredondamento-sem-limite', "if(c.col&&c.ok&&Math.abs(c.dif)>0.005*(c.n+4)+1e-9){", "if(false){")
nucleo('x-sem-motivo-demais', "('NÃO fecha — '+(c.motivo||(", "('NÃO fecha — '+((")
nucleo('x-sem-motivo-compras', "('NÃO fecha — '+(conferencia[0].motivo||(", "('NÃO fecha — '+((")
nucleo('comprei-ok-sem-limite', "lin((conferencia[0].ok?'✓':'✗')+' = comprei (mercadoria)',_pl2(r.investido),conferencia[0].ok?(", "lin((fechaCompras?'✓':'✗')+' = comprei (mercadoria)',_pl2(r.investido),fechaCompras?(")
nucleo('apagar-vencidas-nunca-listadas', "if(!!vencidas!==!!(iso&&iso<hj))continue;", "if(vencidas||!!(iso&&iso<hj))continue;")
nucleo('apagar-paga-como-vencida', "if(g.marcas[i])continue;", "if(g.marcas[i]&&!vencidas)continue;")
nucleo('apagar-hoje-nas-duas', "if(!!vencidas!==!!(iso&&iso<hj))continue;", "if(!!vencidas!==!!(iso&&iso<=hj))continue;")
nucleo('apagar-singular-trocado', "(nParcVenc===1?' A parcela já vencida", "(nParcVenc===0?' A parcela já vencida")
# [v2.6g] o rodape soma pela somaLiqVendas, a conta do Painel: a mesma mutacao, reapontada para a chamada
nucleo('rodape-liquido-so-com-taxa', "'líquido '+fmt(somaLiqVendas(ord))+', sem a taxa do app'", "'líquido '+fmt(somaLiqVendas(ord.filter(m=>(+m.taxa||0)>0)))+', sem a taxa do app'")
nucleo('rodape-liquido-sem-taxa-tambem', "const notaLiq=consF==='VENDA'&&ord.some(m=>m.tipo==='VENDA'&&(+m.taxa||0)>0)?", "const notaLiq=consF==='VENDA'&&ord.some(m=>m.tipo==='VENDA')?")
nucleo('faixa-soma-caixa-da-nota', "vEscondido+=todos.filter(x=>!vis.has(x.id)&&!caixasNota.includes(x)).reduce(", "vEscondido+=todos.filter(x=>!vis.has(x.id)).reduce(")
nucleo('faixa-soma-caixa-do-lote', "vEscondido+=fam.filter(x=>!vis.has(x.id)&&!caixaRedistribuida(x)).reduce(", "vEscondido+=fam.filter(x=>!vis.has(x.id)).reduce(")
nucleo('faixa-lote-parcial-fora', "if(noFiltro<fam.length){const vis=new Set(famIdx[rid].map(x=>x.id));vEscondido+=", "if(false){const vis=new Set(famIdx[rid].map(x=>x.id));vEscondido+=")
nucleo('arredondamento-sem-sinal', "fmt(Math.abs(c.dif))+(c.dif>0?' a mais':' a menos')+(i?'':' que o Painel')", "fmt(Math.abs(c.dif))+' a mais'+(i?'':' que o Painel')")
nucleo('limite-sem-lado', "(c.dif>0?' a mais':' a menos')+' que o Painel, e isso", "' a mais'+' que o Painel, e isso")
nucleo('arredondamento-compras-sem-aviso', "e compara o custo por unidade entre eles.'+arredTxt([conferencia[0]])", "e compara o custo por unidade entre eles.'")
nucleo('arredondamento-ramo-x-sem-aviso', "c.ok?'Fecha.'+arredTxt([c]):(", "c.ok?'Fecha.':(")
nucleo('filtro-sem-opcao-colecao', "concat(movs.some(m=>cvF(m)&&!m.colecao)?['(sem coleção)']:[])", "concat([])")
nucleo('filtro-vazio-colecao-conta-despesa', "movs.some(m=>cvF(m)&&!m.colecao)?['(sem coleção)']", "movs.some(m=>!m.colecao)?['(sem coleção)']")
nucleo('filtro-sem-opcao-tipo', "concat(movs.some(m=>cvF(m)&&!m.cat)?['(sem tipo)']:[])", "concat([])")
nucleo('filtro-colecao-sem-marca', "${optColFiltro(colsUc,consCol,consJogo)}", "${optColFiltro(colsUc,'',consJogo)}")
nucleo('consulta-vazio-colecao-pega-despesa', "(m.colecao||((m.tipo==='COMPRA'||m.tipo==='VENDA')?'(sem coleção)':''))===consCol", "(m.colecao||'(sem coleção)')===consCol")
nucleo('conferencia-antes-da-celula-mexida', "if(typeof _plDepoisDeMontar==='function')_plDepoisDeMontar(", "if(false)_plDepoisDeMontar(")
nucleo('celula-custo-total-mais-1c', "comoDe(rz),co.custo,pag,", "comoDe(rz),_pl2(co.custo+0.01),pag,")
nucleo('celula-liquido-mais-1c', "_pl2((+m.valor||0)-liqDe(m)),liq,custo,", "_pl2((+m.valor||0)-liqDe(m)),_pl2(liq+0.01),custo,")
nucleo('celula-lucro-mais-100', "vinc?_pl2(liq-custo):''", "vinc?_pl2(liq-custo+100):''")
nucleo('celula-estoque-custo-mais-1c', "q,custo,q?_pl2(custo/q):'',", "q,_pl2(custo+0.01),q?_pl2(custo/q):'',")
nucleo('celula-vale-mais-100', "q?_pl2(custo/q):'',vm.val,(io.diverge||codNome)?", "q?_pl2(custo/q):'',_pl2(vm.val+100),(io.diverge||codNome)?")
nucleo('celula-vale-menos-custo-mais-100', "peloCusto?'':_pl2(vm.val-custo)", "peloCusto?'':_pl2(vm.val-custo+100)")
nucleo('celula-despesa-mais-1c', "return [m.data,m.cat||'',_pl2(m.valor),", "return [m.data,m.cat||'',_pl2((+m.valor||0)+0.01),")
nucleo('vale-dif-pelo-custo', "dif:_pl2(somaValeEst+somaValeCol-ev.val-cv.val)", "dif:_pl2(somaEst['No estoque']+somaEst['Na coleção']-ev.val-cv.val)")
nucleo('bruto-sem-tolerancia', "ok:_plMesmaSoma(r.investido-r.cmv,r.estoque+r.colCusto+r.pedido),", "ok:(r.investido-r.cmv)===(r.estoque+r.colCusto+r.pedido),")
nucleo('mesma-soma-sem-teto', "Math.min(1e-9*Math.max(1,Math.abs(a),Math.abs(b)),0.004)", "1e-9*Math.max(1,Math.abs(a),Math.abs(b))")
nucleo('arredondamento-sem-aviso', "return l.length?' Diferença só de arredondamento de centavo: '", "return false?' Diferença só de arredondamento de centavo: '")
nucleo('filtro-vazio-tipo', "(m.cat||((m.tipo==='COMPRA'||m.tipo==='VENDA')?'(sem tipo)':''))===consCat", "(m.cat||'')===consCat")
nucleo('toque-nao-leva-filtros-rel', "consJogo=relJogo||'todos';consCol=relCol||'';consPess=relPess||'';consCat=relCat||'';", "consJogo='todos';consCol='';consPess='';consCat='';")
nucleo('toque-sem-voltar', "function abrirConsultaPorDim(k,f,hoje){navHist.push(snap());", "function abrirConsultaPorDim(k,f,hoje){")
nucleo('toque-f-ignorado', "consF=f||'tudo';tela='consultar';editId=null;render();}", "consF='tudo';tela='consultar';editId=null;render();}")
nucleo('toque-mantem-busca', "consQ='';expandId=null;consMenu=false;consJogo=relJogo", "expandId=null;consMenu=false;consJogo=relJogo")
nucleo('toque-mantem-conta', "consCat=relCat||'';consConta='';", "consCat=relCat||'';")
nucleo('toque-pessoa-vira-colecao', "if(relDimAll==='pessoa')consPess=k;else if(relDimAll==='jogo')consJogo=k;else if(relDimAll==='cat')consCat=k;else if(relDimAll==='titulo')consTit=k;else consCol=k;", "if(relDimAll==='jogo')consJogo=k;else if(relDimAll==='cat')consCat=k;else if(relDimAll==='titulo')consTit=k;else consCol=k;")   # [05/12] reapontado: opção título no Relatório
nucleo('toque-tipo-vira-colecao', "if(relDimAll==='pessoa')consPess=k;else if(relDimAll==='jogo')consJogo=k;else if(relDimAll==='cat')consCat=k;else if(relDimAll==='titulo')consTit=k;else consCol=k;", "if(relDimAll==='pessoa')consPess=k;else if(relDimAll==='jogo')consJogo=k;else if(relDimAll==='titulo')consTit=k;else consCol=k;")   # [05/12] reapontado: opção título no Relatório
nucleo('toque-jogo-vira-colecao', "if(relDimAll==='pessoa')consPess=k;else if(relDimAll==='jogo')consJogo=k;else if(relDimAll==='cat')consCat=k;else if(relDimAll==='titulo')consTit=k;else consCol=k;", "if(relDimAll==='pessoa')consPess=k;else if(relDimAll==='cat')consCat=k;else if(relDimAll==='titulo')consTit=k;else consCol=k;")   # [05/12] reapontado: opção título no Relatório
nucleo('toque-hoje-mantem-periodo', "if(hoje)emprestaPeriodo(f==='COLECAO'?'Na coleção':'Estoque parado',f);", "")
nucleo('toque-hoje-zera-periodo-do-app', "if(hoje)emprestaPeriodo(f==='COLECAO'?'Na coleção':'Estoque parado',f);", "if(hoje){perDe='';perAte='';perSel='tudo';}")
nucleo('grafico-toque-busca', "onclick=\"abrirConsultaPorDim('${esc}')\"/>", "onclick=\"consQ='${esc}';consF='tudo';go('consultar')\"/>")
nucleo('tabela-toque-busca', "','${f||'tudo'}'${hoje?',1':''})\"><td style=\"${td}\">${k} <span", "','${f||'tudo'}'${hoje?',1':''});consQ='${k}'\"><td style=\"${td}\">${k} <span")
nucleo('tabela-toque-sem-aba', "','${f||'tudo'}'${hoje?',1':''})\"><td style=\"${td}\">${k} <span", "','tudo')\"><td style=\"${td}\">${k} <span")
nucleo('lista-toque-sem-aba', "','${f||'tudo'}'${hoje?',1':''})\"><div style=\"display:flex;justify-content:space-between;font-size:13px\">", "','tudo')\"><div style=\"display:flex;justify-content:space-between;font-size:13px\">")
nucleo('estoque-toque-abre-todos', "'var(--blue)',false,'ESTOQUE',1)", "'var(--blue)',false)")
nucleo('colecao-toque-abre-todos', "'var(--amber)',false,'COLECAO',1)", "'var(--amber)',false)")
nucleo('vendi-toque-abre-todos', "'var(--green)',true,'VENDA')", "'var(--green)',true)")
nucleo('rodape-vendas-sem-liquido', "${notaComprei||notaLiq}</span>", "${notaComprei}</span>")
nucleo('frase-caixa-sem-valor-fora-da-nota', "'caixa aberta'+(porNotaC?'':' ('+fmt(vForaCaixa)+')')+' conta pelo que saiu dela'", "'caixa aberta'+' conta pelo que saiu dela'")
nucleo('frase-por-nota-em-itens', "porNotaC=consF==='COMPRA'&&consVer==='notas'", "porNotaC=consF==='COMPRA'")
nucleo('frase-data-so-com-troca', "((nForaCaixa||nForaTroca)?', na data em que cada um foi lançado':'')", "(nForaTroca?', na data em que cada um foi lançado':'')")
nucleo('faixa-caixa-sempre-nota-sem-caixa', "if(caixasNota.length)algumaCaixaNota=true;", "algumaCaixaNota=true;")
nucleo('nota-inteira-sempre', "${caixasNota.length?' · nota inteira':''}", "${' · nota inteira'}")
nucleo('pedacos-na-nota-mesmo-avulsa', "(raiz.notaId?`${raiz.nParc}× — na nota`:", "(true?`${raiz.nParc}× — na nota`:")
nucleo('subtitulo-aberto-sempre', "(compPer.some(m=>sitDe(m)==='Aberto'&&!caixaRedistribuida(m))?", "(true?")
nucleo('unidade-limite-50-centavos', "uMax-uMin>0.05&&", "uMax-uMin>0.5&&")
nucleo('unidade-limite-1-real', "uMax-uMin>0.05&&", "uMax-uMin>1&&")
nucleo('unidade-limite-20pct', "(uMax-uMin)/uMax>0.02)", "(uMax-uMin)/uMax>0.2)")
nucleo('unidade-limite-6pct', "(uMax-uMin)/uMax>0.02)", "(uMax-uMin)/uMax>0.06)")
nucleo('unidade-inclui-abertura', "const mesma=co.fam.filter(x=>(x.cat||'')===(rz.cat||'')&&x.origem!=='ABERTURA')", "const mesma=co.fam.filter(x=>(x.cat||'')===(rz.cat||''))")
nucleo('codigo-carta-sem-digito', r"function _plCodigoCarta(c){return !!(c&&/\d/.test(c)&&!/[()]/.test(c));}", "function _plCodigoCarta(c){return !!(c&&!/[()]/.test(c));}")
nucleo('todos-venc1-em-pedaco', "compra&&!semPag&&m.pgTipo==='Parcelado'?(m.venc1||'')", "compra&&m.pgTipo==='Parcelado'?(m.venc1||'')")
nucleo('apagar-atras-pelo-utc', "apDesp.filter(x=>x.venc<h0)", "apDesp.filter(x=>(x.m.data||'')<hojeUTC)")
nucleo('apagar-sem-vencidas', "+(nParcVenc?(nParcVenc===1?", "+(false?(nParcVenc===1?")
nucleo('apagar-vencida-como-a-pagar', "if(!!vencidas!==!!(iso&&iso<hj))continue;", "if(vencidas&&!(iso&&iso<hj))continue;")
nucleo('faixa-sem-escondido', "${vEscondido>0.004?", "${false?")
nucleo('comparativo-comentario-engana', "o:agg(compComprei,relDimAll,false)[0]}", "o:agg( compPer,relDimAll,false)[0]/* o:agg(compComprei,relDimAll,false)[0] */}")
# ---- v2.6, 3a onda (le-como-felype r6): periodo emprestado que volta ao sair da Consulta, parcelas vencidas contadas por compra e com o que
# isso muda no dinheiro, textos da faixa, do arredondamento, das amarelas, do codigo e do grafico ----
nucleo('go-nao-devolve-periodo', "if(t!=='consultar')devolvePeriodo();", "")
nucleo('voltar-perde-emprestimo', "_perEmprestado=('perEmp' in s)?s.perEmp:null;", "_perEmprestado=null;")
nucleo('irconsultar-nao-devolve-periodo', "shift();devolvePeriodo();tela='consultar';consMenu=true;", "shift();tela='consultar';consMenu=true;")
nucleo('setper-mantem-emprestimo', "function setPer(k){_perEmprestado=null;perSel=k;", "function setPer(k){perSel=k;")
nucleo('vermov-zera-periodo-do-app', "  emprestaPeriodo('');expandId=id;", "  perDe='';perAte='';perSel='tudo';expandId=id;")
nucleo('aviso-periodo-emprestado-some', ":_perEmprestado?'Tudo só nesta tela'+", ":false?'Tudo só nesta tela'+")   # [05/12] reapontado: as abas de situação dizem "hoje" antes
# ---- v2.6d, rodada 7 de superficie: "Tudo só nesta tela", motivo so na aba que o toque abriu, barra sem o parentese repetido, mensagem
# do vazio na aba Despesas, nome da soma e lado da diferenca no limite ----
nucleo('aviso-motivo-em-outra-aba', "_perEmprestado.motivo&&_perEmprestado.aba===consF&&!consMenu?", "_perEmprestado.motivo&&!consMenu?")
nucleo('barra-repete-parentese', "${(_perEmprestado&&!consSituacao)?' · período Tudo':''}", "${(_perEmprestado&&!consSituacao)?' · período Tudo ('+_perEmprestado.motivo+' é o de hoje)':''}")   # [05/12] reapontado
nucleo('despesa-vazio-sem-explicacao', "const nadaTxt=vazioSoCV.length?", "const nadaTxt=false?")
# ---- v2.6d, revisor disco r7 M1: saidas do emprestimo (data De e Ate, vinculo dentro da Consulta emprestada, limpar da barra), valor do limite
# preso e Lucro % e Vale − custo % sem folga ----
nucleo('emprestimo-sobrescreve', "function emprestaPeriodo(motivo,aba){if(!_perEmprestado)_perEmprestado=", "function emprestaPeriodo(motivo,aba){_perEmprestado=")
nucleo('data-de-nao-desfaz', "perDe=this.value;perSel='custom';_perEmprestado=null;render()", "perDe=this.value;perSel='custom';render()")
nucleo('data-ate-nao-desfaz', "perAte=this.value;perSel='custom';_perEmprestado=null;render()", "perAte=this.value;perSel='custom';render()")
nucleo('limpar-nao-devolve', "consTit='';devolvePeriodo();render()", "consTit='';render()")   # [05/12] reapontado: opção título no Relatório
nucleo('limite-10-vezes', "Math.abs(c.dif)>0.005*(c.n+4)+1e-9", "Math.abs(c.dif)>0.05*(c.n+4)+1e-9")
nucleo('lucro-pct-com-folga', "(_cel(l[7])-_cel(l[8]))/_cel(l[8]))>1e-9", "(_cel(l[7])-_cel(l[8]))/_cel(l[8]))>0.01")
nucleo('vale-pct-com-folga', "(_cel(l[6])-_cel(l[4]))/_cel(l[4]))>1e-9", "(_cel(l[6])-_cel(l[4]))/_cel(l[4]))>0.01")
nucleo('planilha-zera-emprestimo', "r=motor(false);}finally{perDe=_pd;perAte=_pa;}", "r=motor(false);}finally{perDe=_pd;perAte=_pa;_perEmprestado=null;}")
# 21/09/2026: 'apagar-parcelas-por-pedaco', 'vencidas-parcela-por-numero', 'vencidas-orfa-por-pedaco' e 'vencidas-por-mes' deixaram de ter o que mutar: aPagar(true) devolve UMA linha por
# parcela e por COMPRA (gruposParcelados), entao contar por (compra, data), por no da parcela, por mes ou juntar orfaos da o mesmo numero — mutantes EQUIVALENTES, nao teste fraco. A contagem
# por compra segue guardada por 'apagar-vencidas-por-pedaco' abaixo e pelos 34f/31f.
nucleo('apagar-vencidas-por-pedaco', "nCompVenc=new Set(apVenc.map(chaveVenc)).size", "nCompVenc=apVenc.length")
# ---- v2.6d, revisor numero r7: vencidas pela familia da aba e pela data, limite da aba Compras pelos numeros arredondados, ✗ que avisa
# quando ha mais ----
nucleo('limite-compras-uma-por-linha', "n:nArredC,", "n:comprasL.length,")
nucleo('motivo-sem-outras-linhas', "([..._linErr[_abaK(k)]].some(j=>j!==_motI[k])?'; outras linhas dessa aba também têm erro':'')", "''")
nucleo('apagar-vencidas-sem-o-que-muda', "'. Se '+(nParcVenc===1?'ela':'alguma')+' não foi paga, este A pagar está menor do que devia.'", "'.'")
nucleo('apagar-vencidas-caixa-sempre', "((apT>0&&(parcT>0||despNoCaixa>0))?'':", "(false?'':")
nucleo('faixa-escondido-texto-antigo', "`. Com o filtro atual, ${fmt(vEscondido)} do valor dos cards são de lançamentos escondidos, que o total embaixo não soma.`", "`, mesmo quando esta aba mostra só parte dela. Com o filtro de agora, ${fmt(vEscondido)} do valor dos cards são lançamentos que não estão na lista nem no total embaixo.`")
nucleo('amarelas-multi-some', "(nMultiAviso?' ('+nMultiAviso+", "(false?' ('+nMultiAviso+")
nucleo('grafico-subtitulo-antigo', "toque na coluna pra ver os lançamentos dela em Todos, no período", "toque na coluna pra abrir")
nucleo('codigo-sem-substantivo', "(o Vale sai pelo código do Item)", "(o Vale sai pelo do Item)")
# ---- v2.6e, rodada 8 (le-como-felype r8; revisores numero, fiacao e disco r8): o ✗ da soma com nome, lado e total; "outras linhas" contando
# linhas; o Vale culpando o Custo errado; o comprei com a aba; a soma que nao bate no fim do motivo; o menu sem o motivo; o vazio que nomeia
# todos; a mensagem da planilha e o ✗ no topo; o perSel do emprestimo; e as mutacoes do revisor disco r8 que passavam com a secao 31 verde ----
nucleo('soma-sem-nome-no-caminho-da-soma', "else if(!c.ok&&!c.motivo){c.subCentavo=", "else if(false){c.subCentavo=")
nucleo('compras-sem-total', "(c.total!=null?fmt(c.total)+', ':'')", "''")
nucleo('bruto-sem-lado', "'o Resultado bruto dá '+fmt(Math.abs(c.dif))+(c.dif>0?' a mais':' a menos')", "'o Resultado bruto dá '+fmt(Math.abs(c.dif))+' a mais'")
nucleo('soma-some-com-erro-de-celula', "else if(!c.ok&&c.soma===false)c.motivo+=", "else if(false)c.motivo+=")
nucleo('outras-linhas-conta-checagem', "[..._linErr[_abaK(k)]].some(j=>j!==_motI[k])", "[..._linErr[_abaK(k)]].length>0")
nucleo('estoque-e-vale-abas-separadas', "_abaK=k=>k==='vl'?'e':k", "_abaK=k=>k")
nucleo('vale-culpa-vale-menos-custo', "const vcTxt=t=>custoOkE?t:", "const vcTxt=t=>true?t:")
nucleo('motivo-compras-sem-aba', "' da aba Compras não é o custo da compra'", "' não é o custo da compra'")
nucleo('menu-mostra-motivo', "_perEmprestado.aba===consF&&!consMenu?", "_perEmprestado.aba===consF?")
nucleo('vazio-nomeia-so-o-primeiro', "vazioSoCV.map(v=>'\"'+v+'\"').join(', ')", "vazioSoCV.slice(0,1).map(v=>'\"'+v+'\"').join(', ')")
nucleo('topo-sem-conferencia-que-nao-fecha', "if(_falhaReal.length)lin(", "if(false)lin(")
nucleo('emprestimo-sem-persel', "perDe='';perAte='';perSel='tudo';}", "perDe='';perAte='';}")
nucleo('botao-so-nesta-tela-sem-emprestimo', ":_perEmprestado?'Tudo só nesta tela'+(_perEmprestado.motivo&&_perEmprestado.aba===consF&&!consMenu?' ('+_perEmprestado.motivo+' é o de hoje)':''):perRotTxt())", ":('Tudo só nesta tela'+(_perEmprestado&&_perEmprestado.motivo&&_perEmprestado.aba===consF&&!consMenu?' ('+_perEmprestado.motivo+' é o de hoje)':'')))")   # [05/12] reapontado
nucleo('barra-periodo-sem-emprestimo', "${(_perEmprestado&&!consSituacao)?' · período Tudo':''}", "${' · período Tudo'}")   # [05/12] reapontado
# [05/12, 1ª leva] APOSENTADA por equivalência: o motivo do empréstimo só nasce para as abas Estoque/Coleção (abrirConsultaPorDim, único chamador com motivo),
# e essas abas passaram a dizer "hoje" sem o motivo (P1). Sobrescrever o motivo deixou de ter efeito visível — nenhuma tela o mostra mais, então nenhum teste pode pegar.
# Se o motivo voltar a aparecer em alguma tela, religar esta linha.
# nucleo('segundo-emprestimo-apaga-motivo', "motivo:motivo||'',aba:aba||''};", "motivo:motivo||'',aba:aba||''};else{_perEmprestado.motivo=motivo||'';_perEmprestado.aba=aba||'';}")
nucleo('vazio-so-cliente', "[consCol,consCat,consPess].filter(v=>", "[consPess].filter(v=>")
nucleo('vazio-sem-colecao', "v==='(sem coleção)'||v==='(sem tipo)'", "v==='(sem tipo)'")
nucleo('vazio-sem-tipo', "||v==='(sem tipo)'||", "||")
nucleo('vazio-em-toda-aba', "const vazioSoCV=consF==='DESPESA'?", "const vazioSoCV=true?")
nucleo('limite-compras-dois-por-compra', "nArredC+=1+(co.trocado?1:0)", "nArredC+=2+(co.trocado?1:0)")
nucleo('limite-quase-1-centavo', "Math.abs(c.dif)>0.005*(c.n+4)+1e-9", "Math.abs(c.dif)>0.0095*(c.n+4)+1e-9")
nucleo('vencidas-orfas-juntas', "?'F:ORFA:'+t.loteOrigem:", "?'F:ORFA':")
nucleo('nome-vale-antigo', "col:'a coluna Vale das linhas No estoque e Na coleção'", "col:'a coluna Vale da aba Estoque e coleção'")
nucleo('nome-estoque-trocado', "col:'a coluna Custo da aba Estoque e coleção'", "col:'a coluna Custo total da aba Estoque e coleção'")
nucleo('limite-sempre-a-menos', "(c.dif>0?' a mais':' a menos')+' que o Painel, e isso", "' a menos'+' que o Painel, e isso")
# ---- v2.6f, rodada 9 (le-como-felype r9; revisores disco, numero e fiacao r9): a causa da soma que nao bate; abaixo de meio centavo fora do
# topo e do aviso; o topo contando conferencias, com a soma do estoque, o que fazer, o ✗ e o negrito; a janela ao baixar; o texto do Vale; o
# voltar que devolve o menu; e os 5 fios do emprestimo que tinham teste e nenhuma mutacao (fiacao r9, L3) ----
nucleo('soma-sem-causa', "+(c.soma===false?_causaSoma:'')", "")
nucleo('sufixo-sem-causa', "c.motivo+='; e a soma da aba também não bate com o Painel'+_causaSoma;", "c.motivo+='; e a soma da aba também não bate com o Painel';")
nucleo('subcentavo-no-topo', "(!c.ok&&!c.subCentavo)?i:-1", "(!c.ok)?i:-1")
nucleo('subcentavo-no-aviso', "filter(c=>!c.ok&&!c.subCentavo).length", "filter(c=>!c.ok).length")
nucleo('subcentavo-texto-antigo', "' bate com o Painel até o centavo; a diferença é menor que um centavo e não muda soma nenhuma, mas avise o Felype'", "' fica a menos de meio centavo do Painel, mas a soma sem arredondar não bate'")
nucleo('bruto-subcentavo-texto-antigo', "'o Resultado bruto bate com essa conta até o centavo; a diferença é menor que um centavo e não muda o resultado, mas avise o Felype'", "'o Resultado bruto fica a menos de meio centavo dessa conta, mas a conta sem arredondar não bate'")
nucleo('topo-conta-abas', "(_falhaReal.length===1?'Conferência que não fecha'", "(_abasErro.length+(_fr(5)?1:0)===1?'Conferência que não fecha'")
nucleo('topo-estoque-sem-soma', "'aba Estoque e coleção ('+(_fr(2)&&_fr(3)?'Custo e Vale':(_fr(2)?'Custo':'Vale'))+')'", "'aba Estoque e coleção'")
nucleo('topo-estoque-so-custo', "(_fr(2)?'Custo':'Vale')", "'Custo'")
nucleo('topo-sem-negrito', "no fim do Resumo.','negrito');", "no fim do Resumo.');")
nucleo('topo-sem-x', "lin('✗ '+(_falhaReal", "lin(''+(_falhaReal")
nucleo('topo-juncao-sem-e', "_abasErro.join(', ').replace(/, ([^,]*)$/,' e $1')", "_abasErro.join(', ')")
nucleo('topo-bruto-sem-frase', "' não bate com a conta dele: não decida por esse número antes de avisar o Felype.'", "''")
nucleo('topo-plural-de-uma-aba', "'nessas abas. Não some por elas nem use os valores delas'", "'nessa aba. Não some por ela nem use os valores dela'")
nucleo('topo-sem-avise', "' e avise o Felype.'", "'.'")
nucleo('vale-texto-antigo', "' não é o Vale que o app dá a esse item'", "' não é o valor do lançamento'")
nucleo('voltar-perde-menu', "consMenu=s.consMenu;", "consMenu=false;")
nucleo('snap-sem-emprestimo', "perEmp:_perEmprestado?Object.assign({},_perEmprestado):null}", "perEmp:null}")
nucleo('devolve-sem-zerar', "perSel=_perEmprestado.perSel;_perEmprestado=null;}", "perSel=_perEmprestado.perSel;}")
nucleo('devolve-sem-persel', "perAte=_perEmprestado.perAte;perSel=_perEmprestado.perSel;", "perAte=_perEmprestado.perAte;")
nucleo('devolve-sem-perate', "perDe=_perEmprestado.perDe;perAte=_perEmprestado.perAte;", "perDe=_perEmprestado.perDe;")
nucleo('empresta-sem-guardar-persel', "_perEmprestado={perDe,perAte,perSel,motivo", "_perEmprestado={perDe,perAte,motivo")
# ---- v2.6g (revisor numero 14/09, M3 e M2): o liquido pela conta do Painel e a contagem que acompanha o total comprado ----
nucleo('liquido-na-ordem-da-lista', "fmt(somaLiqVendas(ord))", "fmt(ord.reduce((s,m)=>s+(m.tipo==='VENDA'?(+m.valor||0)*(1-(+m.taxa||0)/100):0),0))")
nucleo('liquido-soma-sem-a-ordem-guardada', "const naLista=new Set(lista);let s=0;for(const m of movs)", "const naLista=new Set(lista);let s=0;for(const m of lista)")
nucleo('motor-liquido-noutra-ordem', "const vendasLiq=somaLiqVendas(vendas.map(x=>x.m));", "const vendasLiq=vendas.slice().reverse().reduce((s,x)=>s+x.receita,0);")
nucleo('contagem-com-as-compras-de-fora', "const nNoComprei=contaComprei?ord.filter(entraNoComprei).length:0;", "const nNoComprei=contaComprei?ord.filter(m=>m.tipo==='COMPRA').length:0;")
nucleo('rodape-compras-sem-contagem', "consF==='COMPRA'?(foraComprei.length?", "consF==='COMPRA'?(false?")
nucleo('rodape-compras-plural-com-1', "(nNoComprei===1?' entra':' entram')", "' entram'")
nucleo('rodape-compras-zero-sem-nenhum', "(nNoComprei?nNoComprei+", "(true?nNoComprei+")
nucleo('todos-sem-contagem', "${nNoComprei!==ord.length?' em '+nNoComprei", "${false?' em '+nNoComprei")
nucleo('todos-plural-com-1', "(nNoComprei===1?' lançamento':' lançamentos')", "' lançamentos'")
nucleo('cabecalho-compras-sem-contagem', "consF==='COMPRA'&&(gNC[gk]||0)!==gN[gk]?", "false?")
nucleo('cabecalho-conta-as-de-fora', "if(entraNoComprei(m)){const k=gKey(m);gNC[k]=(gNC[k]||0)+1;}", "if(m.tipo==='COMPRA'){const k=gKey(m);gNC[k]=(gNC[k]||0)+1;}")
# ---- rodada 10 (revisores disco r10 M2/M3/M4/L1, superficie r10 L1/L2/L3): o bloco 31h do testes-nucleo.js tem de reprovar cada um destes defeitos ----
nucleo("liq-naLista-sempre", "m.tipo==='VENDA'&&naLista.has(m))s+=",
       "m.tipo==='VENDA'&&true)s+=")   # disco M2
nucleo("liq-motor-de-todas", "const vendasLiq=somaLiqVendas(vendas.map(x=>x.m));",
       "const vendasLiq=somaLiqVendas(movs);")   # disco M2
nucleo("liq-rodape-de-todas", "'líquido '+fmt(somaLiqVendas(ord))+', sem a taxa do app'",
       "'líquido '+fmt(somaLiqVendas(movs))+', sem a taxa do app'")   # disco M2
nucleo("cab-conta-pelo-mes", "if(entraNoComprei(m)){const k=gKey(m);gNC[k]=(gNC[k]||0)+1;}",
       "if(entraNoComprei(m)){const k=(m.data||'').slice(0,7)||'—';gNC[k]=(gNC[k]||0)+1;}")   # disco M3
nucleo("cab-so-com-duas-fora", "consF==='COMPRA'&&(gNC[gk]||0)!==gN[gk]?",
       "consF==='COMPRA'&&gN[gk]-(gNC[gk]||0)>1?")   # disco M3
nucleo("todos-so-com-compra-de-fora", "nNoComprei!==ord.length?' em '",
       "foraComprei.length>0?' em '")   # disco M3
nucleo("cab-sem-singular", "(gNC[gk]||0)===1?'1 entra':",
       "(gNC[gk]||0)===1?'1 entram':")   # superficie L1
nucleo("cab-zero-de-volta", "(gNC[gk]||0)===0?'nenhum entra'",
       "(gNC[gk]||0)===0?'0 entram'")   # superficie L1 / numero L7
nucleo("cab-texto-antigo", "', '+((gNC[gk]||0)===0?'nenhum entra':(gNC[gk]||0)===1?'1 entra':(gNC[gk]||0)+' entram')+' no total':''}",
       "', '+(gNC[gk]||0)+' no total':''}")   # superficie L1 (o patch desfeito)
nucleo("janela-so-com-duas", "if(falhou)alert('A planilha foi baixada",
       "if(falhou>1)alert('A planilha foi baixada")   # disco M4
nucleo("topo-e-no-primeiro", "_abasErro.join(', ').replace(/, ([^,]*)$/,' e $1')",
       "_abasErro.join(', ').replace(/, /,' e ')")   # disco M4
nucleo("soma-vale-sempre-certa", "soma:somaValeOk,",
       "soma:true,")   # disco L1
nucleo("resumo-titulo-antigo", "secao('Lucro real — pela conta do Relatório');",
       "secao('Lucro real — igual ao Relatórios');")   # superficie L2 (o patch desfeito)
nucleo("resumo-sem-nota-de-centavos", " O card Lucro real do Relatório pode diferir em centavos: ele arredonda grupo por grupo (coleção, jogo…) e aqui o arredondamento é um só.','negrito','sinalNegrito');",
       "','negrito','sinalNegrito');")   # superficie L2 (a nota desfeita)
nucleo("verLote-aberto-texto-antigo", "s==='Aberto'?(caixaRedistribuida(x)?'foi aberto em itens':'foi aberto, mas nada de dentro foi lançado: esse valor não entra no comprei do Painel')",
       "s==='Aberto'?'foi aberto em itens'")   # superficie L3 (o patch desfeito)
nucleo("verLote-aberto-sempre-sem-nada", "caixaRedistribuida(x)?'foi aberto em itens':",
       "false?'foi aberto em itens':")   # superficie L3 (texto novo no aberto com pedaco)

# ---- 21-22/09/2026: O PAGAMENTO E DA COMPRA (grupos, parcela vencida sem marca, um relogio so, projecao do saldo fisico) e o EXTRATO (saldo inicial por tipo de movimento) — as 186 mutacoes que provaram os testes 31e, 32g, 32h, 33h e as secoes 34/35/36/37 (mutar34.py: 56 na 1a rodada, 47 mantidas aqui e 9 retiradas por ancora vencida ou orfa; mutar-r7.py: 139 das revisoes pelas faces). Contagens tiradas das listas na hora de gerar, nunca escritas a mao. O 5o argumento diz de quais blocos do testes-nucleo.js ALGUM tem de reprovar ----
nucleo('pagto-r1-saldo-sem-presumida', 'else if(iso&&iso<hj){if(g.conta!==cb.nome)continue;if(antesBase(iso))continue;s-=g.vP;}}', 'else if(false){if(g.conta!==cb.nome)continue;if(antesBase(iso))continue;s-=g.vP;}}', '34a 34b 34c 34d')
nucleo('pagto-r1-saldo-hoje-conta-como-vencida', 'else if(iso&&iso<hj){if(g.conta!==cb.nome)continue;', 'else if(iso&&iso<=hj){if(g.conta!==cb.nome)continue;', '34b')
nucleo('pagto-r1-pagas-hoje-vira-vencida', 'else if(iso&&iso<hj)L.push(linhaDeParcela(g,i,dataDeISO(iso),{presumida:true}));}', 'else if(iso&&iso<=hj)L.push(linhaDeParcela(g,i,dataDeISO(iso),{presumida:true}));}', '34b')
nucleo('pagto-r1-curva-sem-evento-presumido', 'evs.push({data:iso,delta:-g.vP});presumidas++;', 'presumidas++;', '34a 34d')
nucleo('pagto-r1-pagas-sem-flag-presumida', '{presumida:true}', '{}', '34a')
nucleo('pagto-r1-contador-sem-conta-desligado', 'if(!cadastrada(g.conta)){presSemConta++;presSemContaValor+=g.vP;}}', 'if(false){presSemConta++;presSemContaValor+=g.vP;}}', '34a 32h')
nucleo('pagto-r3-repasse-hoje-ja-credita', 'if(d>=hoje)return;dRec=isoLocal(d);', 'if(d>hoje)return;dRec=isoLocal(d);', '34b')
nucleo('pagto-clock-hojeiso-utc', 'function hojeISO(){return isoLocal(new Date());}', 'function hojeISO(){return new Date().toISOString().slice(0,10);}', '34m 34h')
nucleo('pagto-clock-saldoconta-utc', 'function saldoConta(cb){const hoje=hojeISO();', 'function saldoConta(cb){const hoje=new Date().toISOString().slice(0,10);', '34m')
nucleo('pagto-clock-saldofisico-utc', 'function saldoFisicoConta(cb){const hj=hojeISO(),hoje=dataDeISO(hj);', 'function saldoFisicoConta(cb){const hj=new Date().toISOString().slice(0,10),hoje=dataDeISO(hj);', '34m')
nucleo('pagto-clock-extrato-utc', 'function extratoRows(){const rows=[],seen={},hoje=hojeISO();', 'function extratoRows(){const rows=[],seen={},hoje=new Date().toISOString().slice(0,10);', '34m')
nucleo('pagto-clock-marcarpago-utc', 'm.dataPagamento=hojeISO();', 'm.dataPagamento=new Date().toISOString().slice(0,10);', '34h 34m')
nucleo('pagto-clock-motor-utc', 'let despOrd=0,despMat=0;const hojeISO2=hojeISO();', 'let despOrd=0,despMat=0;const hojeISO2=new Date().toISOString().slice(0,10);', '31e')
nucleo('pagto-clock-planilha-frase', 'const hojeL=hojeISO(),h0=new Date();', 'const hojeL=new Date().toISOString().slice(0,10),h0=new Date();', '31e')
nucleo('pagto-venc-sem-clamp-dia-31', 'const dia=Math.min(+b.slice(8,10),new Date(y,mo+1,0).getDate());', 'const dia=+b.slice(8,10);', '34e')
nucleo('pagto-venc-sem-fallback-para-a-data', "function vencBase(h){return dataOk(h.venc1)?h.venc1:(dataOk(h.data)?h.data:'');}", "function vencBase(h){return dataOk(h.venc1)?h.venc1:'';}", '34e')
nucleo('pagto-venc-dataok-frouxa', 'return !isNaN(d.getTime())&&isoLocal(d)===s;}', 'return !isNaN(d.getTime());}', '34e')
nucleo('pagto-marca-sem-data-vale-hoje', 'return dataOk(d)?d:(iso||hojeISO());}', 'return dataOk(d)?d:hojeISO();}', '34d')
nucleo('pagto-grupo-por-pedaco', 'const k=chaveDeCompra(m,porId);', "const k='P:'+m.id;", '34f')
nucleo('pagto-baixar-pedaco-leva-o-pagamento', 'if(extras)Object.assign(ped,extras);delete ped.pgParcelas;movs.push(ped);return ped;}', 'if(extras)Object.assign(ped,extras);movs.push(ped);return ped;}', '34f 32g')
nucleo('pagto-boosters-solto-leva-o-pagamento', 'delete ped.pgParcelas;if(solto)delete solto.pgParcelas;', 'delete ped.pgParcelas;', '34f')
nucleo('pagto-desmarcar-so-o-pedaco-tocado', "membros.forEach(x=>{if(x.pgParcelas&&typeof x.pgParcelas==='object')delete x.pgParcelas[pi];});", 'if(m.pgParcelas)delete m.pgParcelas[pi];', '34g')
nucleo('pagto-repassa-desligado', 'repassaMarcas(antes0||gruposParcelados(),st);', '', '34i')
nucleo('pagto-repassa-sem-reparticao', 'const partes=alvos.length===1?[copiaMarcas(M)]:repartirPagamentos(M,alvos.map(g=>T>0?g.tot/T:1/alvos.length));', 'const partes=alvos.map(()=>copiaMarcas(M));', '34i')
nucleo('pagto-repassa-comprasobra-sem-os-grupos-de-antes', 'some(f.fam.filter(x=>!fica[x.id]).map(x=>x.id),antesG);', 'some(f.fam.filter(x=>!fica[x.id]).map(x=>x.id));', '34i')
nucleo('pagto-repassa-nao-limpa-os-outros-pedacos', 'alvos.forEach((g,j)=>{g.membros.forEach(x=>{if(x!==g.dono)delete x.pgParcelas;});g.dono.pgParcelas=partes[j];});', 'alvos.forEach((g,j)=>{g.dono.pgParcelas=partes[j];});', '34i')
nucleo('pagto-mc-sem-soma-com-o-irmao', 'const irmao=gruposParcelados().find(g=>!g.nota&&g.chave===chave&&g.membros.indexOf(m)<0);', 'const irmao=null;', '34j')
nucleo('pagto-mc-soma-vira-maior', 'return Object.assign({},a,{v:Math.round((vMarca(a)+vMarca(b))*100)/100});', 'return Object.assign({},a,{v:Math.max(vMarca(a),vMarca(b))});', '34j')
nucleo('pagto-mc-nao-leva-a-parte-do-item', 'const partes=repartirPagamentos(M,[f,1-f]);', 'const partes=repartirPagamentos(M,[0,1]);', '34j')
nucleo('pagto-mc-fracao-por-item-e-nao-por-valor', 'f=T>0?Math.min(1,Math.max(0,(+m.valor||0)/T)):1/its.length;', 'f=1/its.length;', '34j')
nucleo('pagto-ma-abertura-entra-no-grupo', "if(m.tipo!=='COMPRA'||m.origem||m.pgTipo!=='Parcelado'||!(+m.nParc>0))return;\n    const k=chaveDeCompra(m,porId);", "if(m.tipo!=='COMPRA'||m.pgTipo!=='Parcelado'||!(+m.nParc>0))return;\n    const k=chaveDeCompra(m,porId);", '34k')
nucleo('pagto-edit-plano-nao-propaga', "if(grN)['nParc','venc1','conta'].forEach(", "if(false)['nParc','venc1','conta'].forEach(", '34l')
nucleo('pagto-edit-pergunta-olha-so-o-pedaco', 'const pgE=grE?grE.marcas:(e&&e.pgParcelas);', 'const pgE=(e&&e.pgParcelas);', '34l')
nucleo('pagto-proj-sem-escopo-de-conta', "const poe=(x,v)=>{((!temContas||cadastrada(x.m.conta||''))?dentro:fora).push({data:x.venc||x.data,v});};", 'const poe=(x,v)=>{dentro.push({data:x.venc||x.data,v});};', '34n')
nucleo('pagto-proj-atual-nao-e-o-saldo-fisico', 'const atual=Math.round(contasBanc.reduce((s,cb)=>s+saldoFisicoConta(cb),0)*100)/100;', 'const atual=Math.round(contasBanc.reduce((s,cb)=>s+saldoConta(cb),0)*100)/100;', '34n 34m 33h')
nucleo('pagto-proj-fora-invisivel-na-tela', '${(pj.fora&&(pj.fora.entra||pj.fora.sai))?`<div class="meta" style="margin-top:4px;color:var(--amber)">', '${(false&&(pj.fora.entra||pj.fora.sai))?`<div class="meta" style="margin-top:4px;color:var(--amber)">', '34n')
nucleo('pagto-saldo-conta-do-pagamento-ignorada', "const pagouDe=p=>(p&&typeof p==='object'&&p.conta)?p.conta:g.conta;", 'const pagouDe=p=>g.conta;', '34c 33h')
nucleo('pagto-saldo-marca-ignora-data-base', 'if(p){if(pagouDe(p)!==cb.nome)continue;if(antesBase(dataDaMarca(p,iso)))continue;s-=pgValor(p,g.vP);}', 'if(p){if(pagouDe(p)!==cb.nome)continue;s-=pgValor(p,g.vP);}', '33h')
nucleo('pagto-saldo-presumida-ignora-data-base', 'else if(iso&&iso<hj){if(g.conta!==cb.nome)continue;if(antesBase(iso))continue;s-=g.vP;}}', 'else if(iso&&iso<hj){if(g.conta!==cb.nome)continue;s-=g.vP;}}', '33h')
nucleo('pagto-selopts-sem-o-valor-gravado', "const fora=(val&&lista.indexOf(val)<0)?`<option selected>${val}</option>`:'';", "const fora='';", '34p')
nucleo('pagto-conta-sem-barrar-nome-repetido', 'if((!id||chaveNome(antigo)!==chaveNome(nome))&&contasBanc.some(', 'if(false&&contasBanc.some(', '34p')
nucleo('pagto-conta-barra-ate-sem-renomear', 'if((!id||chaveNome(antigo)!==chaveNome(nome))&&contasBanc.some(', 'if(contasBanc.some(', '34p')
nucleo('pagto-pagas-sem-dica-do-periodo', 'const dicaPg=nPgEsc?', 'const dicaPg=false?', '34q')
nucleo('pagto-papel-imprime-o-saldo-por-emissao', 'const s=saldoFisicoConta(cb),se=saldoConta(cb);return', 'const s=saldoConta(cb),se=saldoFisicoConta(cb);return', '34q')
nucleo('pagto-diag-botao-volta-pra-consulta', "add('amarelo','Parcela paga a mais do que o plano da compra: '+rotDe(m),corpo,'abrir o lançamento',`fecharModal();abrir('${m.id}')`);", "add('amarelo','Parcela paga a mais do que o plano da compra: '+rotDe(m),corpo,'abrir o lançamento',`verMov('${m.id}')`);", '34o')
nucleo('pagto-diag-texto-manda-tocar-em-editar', 'o botão abaixo abre o lançamento. Só desmarque', 'o botão abaixo leva até ela, e é só tocar em editar. Só desmarque', '34o 33j')
nucleo('pagto-diag-vencimento-invalido-frouxo', 'if(!dataOk(m.venc1||m.data))', 'if(!(m.venc1||m.data))', '34e')
nucleo('pagto-clock-confirmarpagarparcela-utc', "dIn=document.getElementById('pp_data')?.value||'',hj=hojeISO();", "dIn=document.getElementById('pp_data')?.value||'',hj=new Date().toISOString().slice(0,10);", '34h')
nucleo('pagto-uniao-menor-vence', 'const va=vMarca(a),vb=vMarca(b);if(va!==vb)return vb>va?b:a;', 'const va=vMarca(a),vb=vMarca(b);if(va!==vb)return vb<va?b:a;', '32g')
nucleo('pagto-uniao-soma', 'if(!Object.prototype.hasOwnProperty.call(u,k)||melhorMarca(u[k],p)===p)u[k]=p;', 'if(!Object.prototype.hasOwnProperty.call(u,k))u[k]=p;else if(isFinite(vMarca(p))&&isFinite(vMarca(u[k])))u[k]=Object.assign({},u[k],{v:vMarca(u[k])+vMarca(p)});', '32g 34g 34i 34j')
nucleo('pagto-grupo-dono-sempre-o-primeiro', 'h=menorId(hs.length?hs:g.membros);', 'h=g.membros[0];', '34h 36j')
nucleo('pagto-grupo-parcela-do-dono', 'g.vP=g.tot/g.nP;', 'g.vP=(+h.valor||0)/g.nP;', '34f')
nucleo('pagto-grupo-total-so-do-dono', 'g.tot=Math.round(g.membros.reduce((s,x)=>s+(+x.valor||0),0)*100)/100;', 'g.tot=(+h.valor||0);', '34f')
nucleo('pagto-rev7-pgvalor-frouxo', "(x&&typeof x==='object'&&x.v!=null&&x.v!==''&&isFinite(+x.v))?+x.v:fallback;", "(x&&typeof x==='object'&&x.v!=null)?+x.v:fallback;", '36k')
nucleo('pagto-rev7-vencparcela-sem-guarda', "const b=vencBase(h);if(!b||!(i>=1))return '';", "const b=vencBase(h);if(!b)return '';", '36k')
nucleo('pagto-rev7-copiamarcas-proto', "Object.keys(pg||{}).forEach(k=>{if(k==='__proto__')return;const p=pg[k];", 'Object.keys(pg||{}).forEach(k=>{const p=pg[k];', '36k')
nucleo('pagto-rev7-uniao-proto', "Object.keys(pg).forEach(k=>{if(k==='__proto__')return;const p=pg[k];if(!p)return;", 'Object.keys(pg).forEach(k=>{const p=pg[k];if(!p)return;', '36k')
nucleo('pagto-rev7-empate-ultimo-por-data', 'if(da!==db){if(!da)return b;if(!db)return a;return db<da?b:a;}', 'if(da!==db){return b;}', '36j')
nucleo('pagto-rev7-empate-sem-conta', "return String((b&&b.conta)||'')<String((a&&a.conta)||'')?b:a;}", 'return a;}', '36j')
nucleo('pagto-rev7-dono-ignora-quem-guarda-a-marca', 'h=menorId(hs.length?hs:g.membros);', 'h=menorId(g.membros);', '34h')
nucleo('pagto-rev7-dono-maior-id', 'const menorId=ms=>ms.reduce((a,x)=>(String(x.id)<String(a.id)?x:a));', 'const menorId=ms=>ms.reduce((a,x)=>(String(x.id)>String(a.id)?x:a));', '36j')
nucleo('pagto-rev7-np-sem-teto', 'g.nP=Math.min(120,Math.ceil(+h.nParc)||1);', 'g.nP=Math.ceil(+h.nParc)||1;', '36j')
nucleo('pagto-rev7-vp-pela-fracao', 'g.vP=g.tot/g.nP;', 'g.vP=g.tot/(+h.nParc||1);', '36j')
nucleo('pagto-rev7-tot-sem-arredondar', 'g.tot=Math.round(g.membros.reduce((s,x)=>s+(+x.valor||0),0)*100)/100;', 'g.tot=g.membros.reduce((s,x)=>s+(+x.valor||0),0);', '36m')
nucleo('pagto-rev7-repassa-nao-limpa-quem-sai', '    saem.forEach(x=>{delete x.pgParcelas;});});}', '    });}', '36c')
nucleo('pagto-rev7-oferta-sem-residuo', 'return (+pi===g.nP)?Math.round((g.tot-vp*(g.nP-1))*100)/100:vp;}', 'return vp;}', '36g')
nucleo('pagto-rev7-oferta-nao-usada', 'if(gr&&Math.abs((+valor||0)-valorFuturaParcela(gr,pi))<1e-9)valor=valorOfertaParcela(gr,pi);', '', '36g')
nucleo('pagto-rev7-data-padrao-hoje', 'dpad=(iso&&iso<hj)?iso:hj;', 'dpad=hj;', '36f 36g')
nucleo('pagto-rev7-data-futura-aceita', 'const d=(dataOk(dIn)&&dIn<=hj)?dIn:hj;', 'const d=dataOk(dIn)?dIn:hj;', '36f')
nucleo('pagto-rev7-data-do-modal-ignorada', 'const d=(dataOk(dIn)&&dIn<=hj)?dIn:hj;', 'const d=hj;', '36f 36g')
nucleo('pagto-rev7-modal-sem-de-fora', '<option value="—">(de fora das contas cadastradas — não mexe em saldo nenhum)</option>', '<option value="">(sem conta — não aparece em saldo nenhum)</option>', '36f')
nucleo('pagto-rev7-contasumiu-de-fora', "const contaSumiu=nome=>nome&&nome!=='—'&&!nomesContas.has(nome);", 'const contaSumiu=nome=>nome&&!nomesContas.has(nome);', '36f')
nucleo('pagto-rev7-confirma-propaga-desligado', "      if(mexe.length){const n=grE.membros.length,que=grE.nota?'itens':'pedaços';", "      if(false){const n=grE.membros.length,que=grE.nota?'itens':'pedaços';", '34l')
nucleo('pagto-rev7-confirma-propaga-so-nparc', "const mexe=['nParc','venc1','conta'].filter(", "const mexe=['nParc'].filter(", '34l')
nucleo('pagto-rev7-confirma-propaga-sempre', 'grE.membros.some(x=>x!==e&&vz(x[f])!==vz(novo[f])))', 'true)', '34l')
nucleo('pagto-rev7-juntar-guarda-desligada', 'function juntaOk(ids){const d=juntaMudaODinheiro(ids);if(!d)return true;alert(d.erro||textoJuntaBarrada(d,ids));return false;}', 'function juntaOk(ids){return true;}', '36i')
nucleo('pagto-rev7-juntar-porta-soltas', '    if(!juntaOk(ids))return false;\n    const resp=prompt(', '    const resp=prompt(', '36i')
nucleo('pagto-rev7-juntar-porta-nota', "    if(!juntaOk(ids))return false;\n    const jaTem=movs.filter(m=>m.notaId===nid).length;", "    const jaTem=movs.filter(m=>m.notaId===nid).length;", '36i')
nucleo('pagto-rev7-juntar-porta-fusao', "  if(!juntaOk(ids))return false;\n  if(!confirm('Você marcou '", "  if(!confirm('Você marcou '", '36i')
nucleo('pagto-rev7-juntar-fail-open', "}catch(e){return {erro:'Não consegui conferir se juntar", "}catch(e){return null&&{erro:'Não consegui conferir se juntar", '36i')
nucleo('pagto-rev7-juntar-ensaio-sem-devolver-o-original', '  finally{movs=real;}\n  const difs=', '  finally{}\n  const difs=', '36i')
nucleo('pagto-rev7-diag9e-desligado', '      if(ms.length<2)return;\n', '      return;\n', '36b')
nucleo('pagto-rev7-diag9e-iguais-avisam', '      if(!difV&&cts.length<2&&dts.length<2)return;', '', '36b')
nucleo('pagto-rev7-diag9e-so-valor', '      if(!difV&&cts.length<2&&dts.length<2)return;', '      if(!difV)return;', '36b')
nucleo('pagto-rev7-diag9e-tolerancia-50-centavos', 'Math.max(...vs)-Math.min(...vs)>=0.005;', 'Math.max(...vs)-Math.min(...vs)>=0.5;', '36b')
nucleo('pagto-rev7-tot-em-milesimos', 'g.tot=Math.round(g.membros.reduce((s,x)=>s+(+x.valor||0),0)*100)/100;', 'g.tot=Math.round(g.membros.reduce((s,x)=>s+(+x.valor||0),0)*1000)/1000;', '36m')
nucleo('pagto-rev7-retrato-sem-projecao', 'curva:sd.length?sd[sd.length-1].total:0,proj:[pj.atual,pj.d30,pj.d60,pj.d90],fora:[pj.fora.entra,pj.fora.sai]};}', 'curva:sd.length?sd[sd.length-1].total:0,proj:[0,0,0,0],fora:[0,0]};}', '36i')
nucleo('pagto-rev7-difs-sem-pagar', "f('pago',A.pago,D.pago);f('a pagar',A.pagar,D.pagar);", "f('pago',A.pago,D.pago);", '36i')
nucleo('pagto-rev7-difs-sem-pago', "f('pago',A.pago,D.pago);f('a pagar',A.pagar,D.pagar);", "f('a pagar',A.pagar,D.pagar);", '36i')
nucleo('pagto-rev7-difs-sem-saldos', '  A.saldos.forEach((v,i)=>f(\'conta "\'+contasBanc[i].nome+\'"\',v,D.saldos[i]));\n', '', '36i')
nucleo('pagto-rev7-difs-sem-emissao', '  A.emissao.forEach((v,i)=>f(\'conta "\'+contasBanc[i].nome+\'" (por emissão)\',v,D.emissao[i]));\n', '', '36i')
nucleo('pagto-rev7-difs-sem-curva', "  f('gráfico de dinheiro',A.curva,D.curva);\n", '', '36i')
nucleo('pagto-rev7-difs-sem-projecao', "  ['hoje','em +30 dias','em +60 dias','em +90 dias'].forEach((r,i)=>f('projeção do caixa '+r,A.proj[i],D.proj[i]));\n", '', '36i')
nucleo('pagto-rev7-difs-sem-fora', "  f('projeção: entra de fora das contas',A.fora[0],D.fora[0]);f('projeção: sai de fora das contas',A.fora[1],D.fora[1]);\n", '', '36i')
nucleo('pagto-rev7-difs-tolerancia-frouxa', 'const tol=0.011,L=[],r2=x=>', 'const tol=1.1,L=[],r2=x=>', '36i')
nucleo('pagto-rev7-junta-cabeca-invertida', 'const nid=notasSel.length===1?notasSel[0]:tots[0].nid;', 'const nid=notasSel.length===1?notasSel[0]:tots[tots.length-1].nid;', '36i')
nucleo('pagto-rev7-junta-sem-fill-de-conta', "m.venc1=h.venc1||'';if(h.conta&&!m.conta)m.conta=h.conta;});", "m.venc1=h.venc1||'';});", '36i')
nucleo('pagto-rev7-fluxo-sem-lote-inteiro', '  if(juntarNotaCore(ids2)){fxSelMode=false;fxSel={};}render();}', '  if(juntarNotaCore(ids)){fxSelMode=false;fxSel={};}render();}', '36i')
nucleo('pagto-rev7-causa-lote-sem-conselho', "  if(lotes.length)conselhos.push('Selecione o lote inteiro (todos os pedaços). Em Pagar e receber o lote já vai inteiro.');\n", '', '36i')
nucleo('pagto-rev7-causa-plano-ignorada', '  if(planos.length>1){causas.push(', '  if(false){causas.push(', '36i')
nucleo('pagto-rev7-causa-conta-ignorada', '  if(contas.length>1){causas.push(', '  if(false){causas.push(', '36i')
nucleo('pagto-rev7-causa-generica-some', ":'\\n\\nConfira o plano, a conta e as parcelas pagas de cada compra; se estiverem iguais e ainda assim não juntar, avise o Felype.'));}", ":''));}", '36i')
nucleo('pagto-rev7-diag9e-data-crua', 'dts=[...new Set(msC.map(efet))];', 'dts=[...new Set(msC.map(p=>pgData(p)))];', '36b')
nucleo('pagto-rev7-aviso-sem-limite-de-linhas', "O que mudaria:\\n'+L.slice(0,MAX)", "O que mudaria:\\n'+L.slice(0,99)", '36i')
nucleo('pagto-rev7-fluxo-sem-minimo-de-2', "  if(R.notasSel.length===0&&R.soltas.length<2){alert('Marque pelo menos 2 compras pra juntar numa nota.');render();return;}\n", '', '36i')
nucleo('pagto-rev7-retrato-sem-pagar', 'pagar:soma(aPagar())+soma(aPagar(true)),', 'pagar:0,', '36i')
nucleo('pagto-rev7-causa-marcas-diferentes-some', '  if(new Set(gsEnv.map(pagasDe)).size>1){\n', '  if(false){\n', '36i')
nucleo('pagto-rev7-causa-conta-sem-conselho', "    conselhos.push('Se as compras foram pagas por contas diferentes, elas não são a mesma nota. Se uma conta foi digitada errada, corrija a compra (✏️ editar) e junte de novo.');}\n", '    }\n', '36i')
nucleo('pagto-rev7-rodape-generico-com-causa', "(c.causas.length?'':'\\n\\nConfira o plano", "(false?'':'\\n\\nConfira o plano", '36i')
nucleo('pagto-rev7-causas-sem-protecao', 'let c={causas:[],conselhos:[]};try{c=causasJunta(ids);}catch(e){}', 'const c=causasJunta(ids);', '36i')
nucleo('pagto-rev7-aviso-zero-negativo-pequeno', "fmt(r2(a))+' → '+fmt(r2(b))", "fmt(a+0)+' → '+fmt(b+0)", '36i')
nucleo('pagto-rev7-retrato-sem-fora', 'fora:[pj.fora.entra,pj.fora.sai]};}', 'fora:[0,0]};}', '36i')
nucleo('pagto-rev7-9e-alem-filtra-valor', '?x.pgParcelas[k]:null).filter(p=>p);', '?x.pgParcelas[k]:null).filter(p=>p&&conta1(p));', '36b')
nucleo('pagto-rev7-9e-alem-data-inventada', 'efet=p=>alem9?efetAlem(p):dataDaMarca(p,iso9)', 'efet=p=>dataDaMarca(p,iso9)', '36b')
nucleo('pagto-rev7-9e-alem-contada-sempre', 'contada9=conta1(escolhida);', 'contada9=true;', '36b')
nucleo('pagto-rev7-9e-alem-cauda-do-vencimento', "const saida9=alem9?'como a parcela está além do plano", "const saida9=false?'como a parcela está além do plano", '36b')
nucleo('pagto-rev7-causa-rotulo-so-nome', "const rotG=g=>rotDe(g.dono)+' ('+fmt(g.tot)+(dataOk(g.dono.data)?', '+g.dono.data.split('-').reverse().join('/'):'')+')';", 'const rotG=g=>rotDe(g.dono);', '36i')
nucleo('pagto-rev7-fluxo-leitura-sem-protecao', "try{R=resolveJunta(ids);ids2=idsComLote(ids);}catch(e){alert('Não consegui juntar agora (erro interno). Nada foi juntado — tente de novo e, se repetir, avise o Felype.');render();return;}", 'R=resolveJunta(ids);ids2=idsComLote(ids);', '36i')
nucleo('pagto-rev7-9e-alem-contada-so-dataok', 'contada9=conta1(escolhida);', 'contada9=!alem9||dataOk(pgData(escolhida));', '36b')
nucleo('pagto-rev7-9e-chave-fora-do-padrao-entra', 'if(chaveParcelaOk(k))ks.add(k);', "if(k!=='__proto__')ks.add(k);", '36b')
nucleo('pagto-rev7-9e-valor-do-app-infinito', 'fmt(pgValor(escolhida,g.vP))', 'fmt(Math.max(...vs))', '36b')
nucleo('pagto-rev7-9e-conta-data-tambem-das-nao-contadas', 'cts=[...new Set(msC.map(', 'cts=[...new Set(ms.map(', '36b')
nucleo('pagto-rev7-causa-rotulos-iguais', 'const rs=rotsG(gsEnv);', 'const rs=gsEnv.map(rotG);', '36i')
nucleo('pagto-rev7-rotulo-data-impossivel', "(dataOk(g.dono.data)?', '+g.dono.data.split", "(g.dono.data?', '+g.dono.data.split", '36i')
nucleo('pagto-rev7-juntar-leitura-sem-protecao', "let R;try{R=resolveJunta(ids);}catch(e){alert('Não consegui juntar agora (erro interno). Nada foi juntado — tente de novo e, se repetir, avise o Felype.');return false;}", 'const R=resolveJunta(ids);', '36i')
nucleo('pagto-rev7-diag9f-desligado', '&&!m.origem&&!nParcOk(m.nParc)).forEach(m=>{', '&&!m.origem&&false).forEach(m=>{', '36j')
nucleo('pagto-rev7-diag9g-desligado', 'if(contaVista[nm].length<2)return;', 'return;', '36k')
nucleo('pagto-rev7-diag9h-desligado', '    const ruins=Object.keys(m.pgParcelas).filter(k=>!chaveParcelaOk(k));if(!ruins.length)return;', '    const ruins=[];if(!ruins.length)return;', '36k')
nucleo('pagto-rev7-dica-presumidas-desligada', 'const dicaPres=nPres?', 'const dicaPres=false?', '36d')
nucleo('pagto-rev7-dica-presumidas-nao-entra', 'dicaPg+dicaPres+bloco(fPg,', 'dicaPg+bloco(fPg,', '36d')
nucleo('pagto-rev7-fora-90-texto-antigo', 'que não está no cadastro), vencido ou a vencer até +90 dias: entra', 'que não está no cadastro), até +90 dias: entra', '36h')
nucleo('pagto-rev7-curva-sem-contar-nao-repassadas', 'const arRep=aReceber();serie.naoRepassadas=arRep.length;', 'const arRep=[];serie.naoRepassadas=arRep.length;', '36h')
nucleo('pagto-rev7-curva-aviso-nao-entra', 'avisoEst+avisoDin+avisoPres+avisoRep+avisoAlem', 'avisoEst+avisoDin+avisoPres+avisoAlem', '36h')
nucleo('pagto-rev7-okctg-utc', 'function okCtG(x){return okCtBase(x)&&noPer(isoLocal(x.venc||x.data));}', 'function okCtG(x){return okCtBase(x)&&noPer((x.venc||x.data).toISOString().slice(0,10));}', '36l')
nucleo('pagto-rev7-gk-utc', '(isoLocal(x.venc||x.data).slice(0,7));', '((x.venc||x.data).toISOString().slice(0,7));', '36l')
nucleo('pagto-rev7-despesa-corte-pela-emissao', "  return {data:m.dataPagamento||m.data||'',valor:+m.valor||0};}", "  return {data:m.data||'',valor:+m.valor||0};}", '36k 37e')
nucleo('pagto-rev7-parcelatxt-do-pedaco', "return m.nParc+'× de '+fmt(gr.vP)+' (a compra toda: '+fmt(gr.tot)+')';}", "return m.nParc+'× de '+fmt((+m.valor||0)/m.nParc);}", '36e')
nucleo('pagto-rev7-ficha-do-pedaco', 'parcelaTxt(m,gruposParcelados().find(x=>x.membros.indexOf(m)>=0))', 'parcelaTxt(m,undefined)', '36e')
nucleo('pagto-rev7-consulta-do-pedaco', 'parcelaTxt(m,grDeCons.get(m.id),true)', 'parcelaTxt(m,undefined,true)', '36e')
nucleo('pagto-rev8-despesa-vencida-debita-o-saldo', "function caixaDaDespesa(m){if(!m||m.tipo!=='DESPESA'||m.status==='apagar')return null;", "function caixaDaDespesa(m){if(!m||m.tipo!=='DESPESA')return null;if(m.status==='apagar'&&(m.data||'')>hojeISO())return null;", '37a 37e')
nucleo('pagto-rev8-despesa-vencida-fora-da-projecao', '  aPagar().forEach(x=>poe(x,-x.valor));', "  aPagar().forEach(x=>{if(x.m.tipo==='DESPESA'&&(x.m.data||'')<=hj&&temContas&&cadastrada(x.m.conta||''))return;poe(x,-x.valor);});", '37a')
nucleo('pagto-rev8-despesa-sem-data-some', 'L.push({venc:isFinite(+d)?d:hoje,valor:+m.valor||0,m});', 'L.push({venc:d,valor:+m.valor||0,m});', '37a')
nucleo('pagto-rev8-linha-da-parcela-pelo-plano', 'L={venc,valor:valorFuturaParcela(g,i),m:h,pi:i,pn:g.nP,tot:g.tot};', 'L={venc,valor:g.vP,m:h,pi:i,pn:g.nP,tot:g.tot};', '37b')
nucleo('pagto-rev8-grupo-sem-conta-de-futura', 'g.marcas=marcasDoGrupo(g.membros);g.fut=valoresFuturosDoGrupo(g);', 'g.marcas=marcasDoGrupo(g.membros);g.fut=null;', '37b')
nucleo('pagto-rev8-futura-sem-residuo-de-centavo', 'fut.forEach((i,j)=>{M[i]=(j===fut.length-1)?Math.round((resto-v*(fut.length-1))*100)/100:v;});', 'fut.forEach(i=>{M[i]=v;});', '37b')
nucleo('pagto-rev8-futura-pode-ficar-negativa', 'const resto=Math.max(0,Math.round((g.tot-pagoExp-nPres*g.vP-pagoAlem)*100)/100);', 'const resto=Math.round((g.tot-pagoExp-nPres*g.vP-pagoAlem)*100)/100;', '37b')
nucleo('pagto-rev8-futura-ignora-alem-do-plano', 'const resto=Math.max(0,Math.round((g.tot-pagoExp-nPres*g.vP-pagoAlem)*100)/100);', 'const resto=Math.max(0,Math.round((g.tot-pagoExp-nPres*g.vP)*100)/100);', '37b')
nucleo('pagto-rev8-futura-ignora-a-presumida', 'const resto=Math.max(0,Math.round((g.tot-pagoExp-nPres*g.vP-pagoAlem)*100)/100);', 'const resto=Math.max(0,Math.round((g.tot-pagoExp-pagoAlem)*100)/100);', '37b')
nucleo('pagto-rev8-futura-ignora-a-marca', 'if(p){temMarca=true;pagoExp+=pgValor(p,g.vP);continue;}', 'if(p){temMarca=true;continue;}', '37b')
nucleo('pagto-rev8-oferta-do-modal-pelo-plano', '  if(g&&g.fut&&Object.prototype.hasOwnProperty.call(g.fut,pi))return g.fut[pi];\n', '', '37b')
nucleo('pagto-rev8-aviso-a-vencer-pelo-plano', 'semPagarValor+=valorFuturaParcela(g,i);', 'semPagarValor+=g.vP;', '37b')
nucleo('pagto-rev8-edicao-compra-sem-ensaio', 'if(!perguntaEdicao(_perguntaEd,mudouOPlanoDaCompra(e,obj)?(()=>aplicaEdicaoCompra(i,Object.assign({},obj),e)):null))return;', 'if(!perguntaEdicao(_perguntaEd,null))return;', '37c')
nucleo('pagto-rev8-edicao-nota-sem-ensaio', 'if(!perguntaEdicao(pergunta,mudouOPlanoDaNota(itens[0],venc1N,dataN)?(()=>aplicaEdicaoNota(D)):null))return;', 'if(!perguntaEdicao(pergunta,null))return;', '37c')
nucleo('pagto-rev8-edicao-pergunta-ate-por-preco', "  if(['nParc','venc1','conta','pgTipo'].some(f=>vz(e[f])!==vz(obj[f])))return true;", '  return true;', '37c')
nucleo('pagto-rev8-edicao-cega-pra-data-sem-venc1', '  return (!dataOk(e.venc1)||!dataOk(obj.venc1))&&vz(e.data)!==vz(obj.data);}', '  return false;}', '37c')
nucleo('pagto-rev8-edicao-nota-cega-pra-data-sem-venc1', "  return !dataOk(h.venc1)&&String(dataN==null?'':dataN)!==String(h.data==null?'':h.data);}", '  return false;}', '37c')
nucleo('pagto-rev8-edicao-projecao-vira-alarme', '  const cego=R=>({pago:R.pago,pagar:R.pagar,saldos:R.saldos,emissao:R.emissao,curva:R.curva,proj:[0,0,0,0],fora:[0,0]});', '  const cego=R=>R;', '37c')
nucleo('pagto-rev8-edicao-ensaio-nao-devolve-o-original', '  finally{movs=real;}   /* o original volta SEMPRE', '  finally{}   /* o original volta SEMPRE', '37c')
nucleo('pagto-rev8-edicao-ensaio-quebrado-cala', '  if(!d||d.erro)return d;', '  if(!d||d.erro)return null;', '37c')
nucleo('pagto-rev8-edicao-cancelar-nao-cancela', "  return confirm(partes.join('\\n\\n———\\n\\n')+(corpo?'':'\\n\\nOK = salvar mesmo assim. Cancelar = voltar.'));}", "  confirm(partes.join('\\n\\n———\\n\\n')+(corpo?'':'\\n\\nOK = salvar mesmo assim. Cancelar = voltar.'));return true;}", '37c')
nucleo('pagto-rev8-edicao-segunda-pergunta-come-a-primeira', "        _perguntaEd=(_perguntaEd?_perguntaEd+'\\n\\n———\\n\\n':'')+(grE.nota?'Essa nota tem ':'Essa compra tem ')", "        _perguntaEd=(grE.nota?'Essa nota tem ':'Essa compra tem ')", '34l')
nucleo('pagto-rev8-edicao-aviso-sem-limite-de-linhas', "mexe no dinheiro:\\n'+L.slice(0,MAX)", "mexe no dinheiro:\\n'+L.slice(0,99)", '37c')
nucleo('pagto-rev8-9e-imprime-data-crua', 'efet=p=>alem9?efetAlem(p):dataDaMarca(p,iso9)', 'efet=p=>alem9?pgData(p):dataDaMarca(p,iso9)', '37d')
nucleo('pagto-rev8-chave-canonica-so-o-formato', "function chaveParcelaOk(k){return typeof k==='string'&&/^[1-9]\\d*$/.test(k)&&String(+k)===k;}", "function chaveParcelaOk(k){return typeof k==='string'&&/^[1-9]\\d*$/.test(k);}", '37d')
nucleo('pagto-rev8-9h-um-aviso-por-lancamento', "    const rz=raizDe(m)||m,ch=m.notaId?('N:'+m.notaId):('F:'+rz.id);", '    const rz=m,ch=m.id;', '37d')
nucleo('pagto-rev9-emissao-futura-entra-sempre', "  if(m.status==='apagar'&&!(comPeriodo&&perAte)&&(m.data||'')>hoje)return null;", '  if(false)return null;', '34m 37e')
nucleo('pagto-rev9-emissao-ignora-o-periodo', '&&!(comPeriodo&&perAte)&&', '&&', '37e')
nucleo('pagto-rev9-emissao-data-do-pagamento', "  return {data:m.data||'',valor:+m.valor||0};}", "  return {data:m.dataPagamento||m.data||'',valor:+m.valor||0};}", '37e')
nucleo('pagto-rev9-extrato-sem-par-de-caixa', '</b></div>${parCaixa}`;', '</b></div>`;', '37e')
nucleo('pagto-rev9-extrato-par-sem-escopo', '  const cbExt=(!dim&&!perAte&&extConta)?contasBanc.find(c=>c.nome===extConta):null;', '  const cbExt=extConta?contasBanc.find(c=>c.nome===extConta):null;', '37e')
nucleo('pagto-rev9-extrato-par-sempre-visivel', '  const parCaixa=(fisico!==null&&Math.abs(fisico-fim)>0.01)?', '  const parCaixa=(fisico!==null)?', '37e')
nucleo('pagto-rev9-extrato-par-pela-funcao-errada', '  const fisico=cbExt?saldoFisicoConta(cbExt):null;', '  const fisico=cbExt?saldoConta(cbExt):null;', '37e')
nucleo('pagto-rev9-extrato-rodape-sem-rotulo', "'💰 Saldo final (por emissão)'", "'💰 Saldo final'", '37e')
nucleo('pagto-rev9-curva-hoje-vira-vencida', 'if(!iso||iso>=hj){semPagar++;semPagarValor+=valorFuturaParcela(g,i);continue;}', 'if(!iso||iso>hj){semPagar++;semPagarValor+=valorFuturaParcela(g,i);continue;}', '34b')
nucleo('pagto-rev9-base-transf-desligada', "if(m.tipo==='TRANSF'){const v=+m.valor||0;\n      if(extConta){if(antesDaBaseDe(extConta,m.data))return;", "if(m.tipo==='TRANSF'){const v=+m.valor||0;\n      if(false){", '37f')
nucleo('pagto-rev9-base-transf-sinal', 'if(m.contaDe===extConta)base-=v;if(m.contaPara===extConta)base+=v;}', 'if(m.contaDe===extConta)base+=v;if(m.contaPara===extConta)base-=v;}', '37f')
nucleo('pagto-rev9-base-transf-so-saida', 'if(m.contaPara===extConta)base+=v;}', 'if(false)base+=v;}', '37f')
nucleo('pagto-rev9-base-aporte-sinal', 'else if(!m.contaDe&&m.contaPara){if(!antesDaBaseDe(m.contaPara,m.data))base+=v;}', 'else if(!m.contaDe&&m.contaPara){if(!antesDaBaseDe(m.contaPara,m.data))base-=v;}', '37f')
nucleo('pagto-rev9-base-sem-troca', "    if(m.tipo==='COMPRA'&&m.origem==='TROCA'&&+m.din>0&&m.dinConta){if((!extConta||m.dinConta===extConta)&&!antesDaBaseDe(m.dinConta,m.data))base-=(+m.din);return;}\n", '', '37f')
nucleo('pagto-rev9-base-troca-ignora-conta', '{if((!extConta||m.dinConta===extConta)&&!antesDaBaseDe(m.dinConta,m.data))base-=(+m.din);return;}', '{if(!antesDaBaseDe(m.dinConta,m.data))base-=(+m.din);return;}', '37f')
nucleo('pagto-rev9-base-transf-sem-data-base', 'if(extConta){if(antesDaBaseDe(extConta,m.data))return;if(m.contaDe===extConta)base-=v;', 'if(extConta){if(m.contaDe===extConta)base-=v;', '37f')
nucleo('pagto-rev9-extrato-transf-sem-data-base', 'if(extConta){if(antesDaBaseDe(extConta,m.data))return;\n        if(m.contaDe===extConta)rows.push(', 'if(extConta){\n        if(m.contaDe===extConta)rows.push(', '37f')
nucleo('pagto-rev9-extrato-troca-sem-data-base', "if((!extConta||m.dinConta===extConta)&&!antesDaBaseDe(m.dinConta,m.data))rows.push({data:m.data,v:-(+m.din),desc:'Troca — dinheiro dado'", "if(!extConta||m.dinConta===extConta)rows.push({data:m.data,v:-(+m.din),desc:'Troca — dinheiro dado'", '37f')
nucleo('pagto-rev9-antesdabasede-cega', "function antesDaBaseDe(nome,data){const cb=contasBanc.find(c=>c.nome===(nome||''));return !!(cb&&cb.saldoData&&(data||'')<cb.saldoData);}", 'function antesDaBaseDe(nome,data){return false;}', '37f')
nucleo('pagto-rev9-rodape-crava-3-causas', 'const soDaConvencao=Math.abs(difTela-difConv)<0.01;', 'const soDaConvencao=true;', '37f')
nucleo('pagto-rev9-rodape-sempre-inexplicado', 'const soDaConvencao=Math.abs(difTela-difConv)<0.01;', 'const soDaConvencao=false;', '37f')
# 03/10/2026 — a nota com "chegou" e "colecao" (bloco 38): cada mutacao desfaz UMA regra do gesto e o testes-nucleo.js TEM de reprovar num dos blocos listados
nucleo('nota38-chegou-pega-tudo', "function pedidosDaNota(nid){return movs.filter(m=>m.tipo==='COMPRA'&&m.notaId===nid&&sitDe(m)==='Pedido');}", "function pedidosDaNota(nid){return movs.filter(m=>m.tipo==='COMPRA'&&m.notaId===nid);}", '38c 38e')
nucleo('nota38-chegou-de-qualquer-nota', "function pedidosDaNota(nid){return movs.filter(m=>m.tipo==='COMPRA'&&m.notaId===nid&&sitDe(m)==='Pedido');}", "function pedidosDaNota(nid){return movs.filter(m=>m.tipo==='COMPRA'&&sitDe(m)==='Pedido');}", '38c')
nucleo('nota38-chegou-sem-efeito', "its.forEach(aplicaChegada);", "its.forEach(()=>{});", '38c 38e')
nucleo('nota38-chegada-sem-data', "function aplicaChegada(m){m.situacao='Em estoque';m.destino='Vender';m.dataChegada=hojeISO();", "function aplicaChegada(m){m.situacao='Em estoque';m.destino='Vender';", '38c 38e')
nucleo('nota38-chegada-nao-limpa-origempedido', "m.dataChegada=hojeISO();\n  delete m.origemPedido; /* [CORRIGIDO 2026-09-15, 4ª rodada — M-1]", "m.dataChegada=hojeISO();\n  /* [CORRIGIDO 2026-09-15, 4ª rodada — M-1]", '38c')
nucleo('nota38-colecao-sem-destini', "  peca.destIni='Coleção';\n  return peca;\n}", "  return peca;\n}", '38d')
nucleo('nota38-colecao-sem-origempedido', "const peca=baixarLote(id,qtd,'Coleção',{origemPedido:true});", "const peca=baixarLote(id,qtd,'Coleção',{});", '38d')
nucleo('nota38-colecao-nota-so-1-un', "its.forEach(m=>aplicaSeparacaoColecao(m.id,+m.qtd||1));", "its.forEach(m=>aplicaSeparacaoColecao(m.id,1));", '38d')
nucleo('nota38-sem-botoes-da-nota-inteira', "    ${topoCam}\n    ${lin}", "    ${lin}", '38b')
nucleo('nota38-item-sem-chegou', "+bt('green','✓ chegou',`_chegDepois=function(){${volta}};chegouPedido('${id}')`)+maisAcoes(id);", "+maisAcoes(id);", '38b 38f')
nucleo('nota38-sem-ponte-mais-acoes', "const maisAcoes=id=>bt('mut','☰ mais ações',`verMov('${id}')`,'abrir a caixa, vincular a uma venda já lançada e as demais ações desta compra');", "const maisAcoes=id=>'';", '38b 38f')
nucleo('nota38-mais-acoes-irdetalhe', "const maisAcoes=id=>bt('mut','☰ mais ações',`verMov('${id}')`,", "const maisAcoes=id=>bt('mut','☰ mais ações',`irDetalhe('${id}')`,", '38f')
nucleo('nota38-pedaco-pedido-fora-da-lista', "const pendente=m=>sitDe(m)==='Pedido'||aguardaChegar.has(m.id);", "const pendente=m=>aguardaChegar.has(m.id);", '38h')
nucleo('nota38-so-pedacos-sem-botoes', "${pendente(pz)?acoesSit(pz):''}", "${''}", '38h')
nucleo('nota38-estoque-sem-vender', "if(s==='Em estoque')return bt('green','💰 vender',`fecharModal();venderDe('${id}')`)+bt('amber','⭐ coleção',`fecharModal();guardarDe('${id}')`)+maisAcoes(id);", "if(s==='Em estoque')return bt('amber','⭐ coleção',`fecharModal();guardarDe('${id}')`)+maisAcoes(id);", '38b 38f')
nucleo('nota38-aguarda-sem-colecao', "g.pecas.forEach(p=>aguardaChegar.add(p.peca.id));g.colecao.forEach(x=>aguardaChegar.add(x.id));", "g.pecas.forEach(p=>aguardaChegar.add(p.peca.id));", '38d 38e')
nucleo('nota38-pedaco-pendente-invisivel', "+pedacos.filter(pendente).map(", "+pedacos.filter(pz=>false).map(", '38e')
nucleo('nota38-resumo-sem-plural', "return nItens(its.length)+', '+q+' un · '+fmt(v);}", "return its.length+' itens, '+q+' un · '+fmt(v);}", '38b')
nucleo('nota38-vermov-sem-detalhado', "  consVer='itens';\n  emprestaPeriodo('');expandId=id;editId=null;render();", "  emprestaPeriodo('');expandId=id;editId=null;render();", '38g')

# coleção excluída (vazia) não ressuscita pela fusão entre aparelhos — túmulo POR JOGO (03/10/2026). Cada mutação tira UMA peça do conserto e a seção 39 do
# testes-nucleo.js tem de reprovar num dos blocos listados. Sem estas, a seção 39 era verde por omissão: a prova por mutação morava só no scratchpad do dia.
# (gerado a partir da lista de mutações do dia; a âncora é o texto do index.html e tem de aparecer 1x — se uma refatoração mudar o texto, a suíte ABORTA, de propósito)
nucleo('colj-fusao-sem-filtro-colsJ', 'R.colsJ=filtraColsJ(R.colsJ);', '', '39c')
nucleo('colj-fusao-sem-filtro-colsG', 'R.colsG=filtraColsG(R.colsG);', '', '39c')
nucleo('colj-fusao-nem-chama-o-filtro', 'return aplicaTumuloCols({', 'return ({', '39c 39n')
nucleo('colj-porta-principal-sem-filtro', "{const uso=colsEmUso(movs);const rev=reavivaveis(excluidos,colsJ,uso);if(rev.length)marcaPresente(rev);colsJ=filtraColsJ(colsJ);colsG=filtraColsG(colsG);let pd=false;try{pd=localStorage.getItem('tcg_pend_nuvem')==='1';}catch(e){}if(!pd){gravaLocal('tcg_colsj',JSON.stringify(colsJ));gravaLocal('tcg_colsg',JSON.stringify(colsG));}}", '', '39f 39o 39x')
nucleo('colj-chave-so-com-o-nome', "function chaveColJ(j,c){return 'colj:'+nomeSeguro(j)+':'+nomeSeguro(c);}", "function chaveColJ(j,c){return 'colj:'+nomeSeguro(c);}", '39e 39a')
nucleo('colj-uso-nao-reaviva', "function reavivaveis(mapa,colsJ,uso){const L=[];if(!mapa||!colsJ||typeof colsJ!=='object'||!uso)return L;", 'function reavivaveis(mapa,colsJ,uso){const L=[];return L;', '39h 39o 39u')
nucleo('colj-recriar-addColModal-nao-desfaz', 'desmarcaCol(j,n);organizaNovaCol(j,n);salvarColsG();saveL();abrirCols(j);}', 'organizaNovaCol(j,n);salvarColsG();saveL();abrirCols(j);}', '39j')
nucleo('colj-recriar-novo-nao-desfaz', 'if(!cols.includes(n))cols.push(n);desmarcaCol(j,n);organizaNovaCol(j,n);saveL();}else{', 'if(!cols.includes(n))cols.push(n);organizaNovaCol(j,n);saveL();}else{', '39j')
nucleo('colj-recriar-renomear-nao-desfaz', 'colsJ[j]=colsJ[j].map(x=>x===c?nv:x);desmarcaCol(j,nv);', 'colsJ[j]=colsJ[j].map(x=>x===c?nv:x);', '39j 39w')
nucleo('colj-esquecer-sem-colecoes-por-jogo', "if(o.colsJ&&typeof o.colsJ==='object')Object.keys(o.colsJ).forEach(j=>{(Array.isArray(o.colsJ[j])?o.colsJ[j]:[]).forEach(n=>{if(n)ids.push(chaveColJ(j,n));});});", '', '39s 39k 39l')
nucleo('colj-excluir-sem-tumulo-antigo', "marcaExcluido('cols:'+c);/* [cura 03/10] + o túmulo", '/* [cura 03/10] + o túmulo', '39a')
nucleo('colj-excluir-sem-tumulo-por-jogo', 'marcaExcluido(chaveColJ(j,c));colsJ[j]=colsJ[j].filter(x=>x!==c);', 'colsJ[j]=colsJ[j].filter(x=>x!==c);', '39a')
nucleo('colj-filtro-colsG-nao-filtra', 'const n={};Object.keys(d).forEach(c=>{if(!colExcluida(j,c))n[c]=d[c];});out[j]=n;', 'const n={};Object.keys(d).forEach(c=>{n[c]=d[c];});out[j]=n;', '39c')
nucleo('colj-importar-nao-desfaz-tumulo', 'esqueceExclusaoDe(Object.assign({},(d&&!Array.isArray(d))?d:{},{movs:arr}));', '', '39l 39t')
nucleo('colj-tumulo-antigo-tambem-filtra', 'function colExcluida(j,c){return estaExcluido(chaveColJ(j,c));}', "function colExcluida(j,c){return (estaExcluido(chaveColJ(j,c))||estaExcluido('cols:'+c));}", '39e 39i')
nucleo('colj-recriar-no-op', "function desmarcaCol(j,c){desmarcaExcluido('cols:'+c);marcaPresente(chaveColJ(j,c));}", 'function desmarcaCol(j,c){}', '39j 39r')
nucleo('colj-chave-ingenua-lanca', '}catch(x){const R=String.fromCharCode(65533);', '}catch(x){throw x;const R=String.fromCharCode(65533);', '39m')
nucleo('colj-uso-do-movs-cru', 'const uso=colsEmUso(R.movs);', 'const uso=colsEmUso(movs);', '39n')
nucleo('colj-recriar-sem-marca-de-presenca', "function desmarcaCol(j,c){desmarcaExcluido('cols:'+c);marcaPresente(chaveColJ(j,c));}", "function desmarcaCol(j,c){desmarcaExcluido('cols:'+c);desmarcaExcluido(chaveColJ(j,c));}", '39r')
nucleo('colj-restaurar-ponto-sem-esquecer', 'esqueceExclusaoDe(o);   /* antes de aplicar: o ponto e uma decisao de trazer de volta */', 'void 0;   /* antes de aplicar: o ponto e uma decisao de trazer de volta */', '39s')
nucleo('colj-porta-principal-sem-uso', '{const uso=colsEmUso(movs);const rev=', '{const uso=null;const rev=', '39o')
nucleo('colj-uso-so-pelo-nome', 'uso.has(JSON.stringify([String(j),String(c)])))L.push(', 'Array.from(uso).some(k=>JSON.parse(k)[1]===String(c)))L.push(', '39p')
nucleo('colj-uso-sem-jogo-padrao', "s.add(JSON.stringify([String(m.jogo||'Pokémon'),String(m.colecao)]));", 's.add(JSON.stringify([String(m.jogo),String(m.colecao)]));', '39q')
nucleo('colj-fusao-esvazia-colsJ', 'R.colsJ=filtraColsJ(R.colsJ);', 'R.colsJ={};', '39c 39h')
nucleo('colj-fusao-nao-reaviva', 'if(rev.length)carimboPresente(R.excluidos,rev);', '', '39h 39o 39u')
nucleo('colj-porta-principal-nao-reaviva', 'if(rev.length)marcaPresente(rev);colsJ=filtraColsJ(colsJ);', 'colsJ=filtraColsJ(colsJ);', '39o')
nucleo('colj-porta-principal-nao-grava-disco', "if(!pd){gravaLocal('tcg_colsj',JSON.stringify(colsJ));gravaLocal('tcg_colsg',JSON.stringify(colsG));}", '', '39x')
nucleo('colj-porta-principal-sem-guarda-de-duas-abas', "if(!pd){gravaLocal('tcg_colsj',JSON.stringify(colsJ));gravaLocal('tcg_colsg',JSON.stringify(colsG));}", "gravaLocal('tcg_colsj',JSON.stringify(colsJ));gravaLocal('tcg_colsg',JSON.stringify(colsG));", '39z')
nucleo('colj-mergeexcl-sem-desempate', '||(Math.abs(+vb||0)===Math.abs(+va||0)&&+vb>+va)', '', '39y')
nucleo('colj-mergeexcl-desempata-pelo-negativo', '&&+vb>+va))out[k]=vb;', '&&+vb<+va))out[k]=vb;', '39y')
nucleo('colj-chave-sem-teto', 'if(e.length<=200)return e;let h=5381;', 'return e;let h=5381;', '39m')
nucleo('colj-renomear-sem-tumulo-do-antigo', 'duplicado */marcaExcluido(chaveColJ(j,c));', 'duplicado */', '39w')
nucleo('colj-presenca-nao-vai-ao-disco', "function marcaPresente(...ids){carimboPresente(excluidos,ids);gravaLocal('tcg_excluidos',JSON.stringify(excluidos));}", 'function marcaPresente(...ids){carimboPresente(excluidos,ids);}', '39v')
nucleo('colj-presenca-sem-monotonico', 'const t=Math.max(Date.now(),m+1);ids.flat()', 'const t=Date.now();ids.flat()', '39v')
nucleo('colj-recriar-sem-desmarcar-antigo', "function desmarcaCol(j,c){desmarcaExcluido('cols:'+c);marcaPresente(chaveColJ(j,c));}", 'function desmarcaCol(j,c){marcaPresente(chaveColJ(j,c));}', '39j')
nucleo('colj-filtro-joga-fora-lista-malformada', 'out[j]=Array.isArray(o[j])?o[j].filter(c=>!colExcluida(j,c)):o[j];', 'out[j]=Array.isArray(o[j])?o[j].filter(c=>!colExcluida(j,c)):[];', '39m')
nucleo('colj-porta-principal-uso-do-snapshot-cru', '{const uso=colsEmUso(movs);const rev=', '{const uso=colsEmUso(d.movs);const rev=', '39n')
nucleo('colj-reavivar-sem-normalizar-tipo', 'uso.has(JSON.stringify([String(j),String(c)])))L.push(', 'uso.has(JSON.stringify([j,c])))L.push(', '39q')

# 03/10/2026 — etapa 2 reduzida: datas pelo dia local (bloco 40) e texto sem < e > (bloco 41). Cada mutacao desfaz UMA regra e o testes-nucleo.js TEM de reprovar num dos blocos listados
nucleo('data40-setper-utc', "const h=new Date(),iso=isoLocal;", "const h=new Date(),iso=x=>x.toISOString().slice(0,10);", '40a')
nucleo('data40-proxdata-utc', "else d.setDate(d.getDate()+(intD||30)*i);return isoLocal(d);}", "else d.setDate(d.getDate()+(intD||30)*i);return d.toISOString().slice(0,10);}", '40a')
nucleo('data40-perrange-utc', "e=new Date(d);e.setDate(d.getDate()+6);return[k,isoLocal(e)];}", "e=new Date(d);e.setDate(d.getDate()+6);return[k,e.toISOString().slice(0,10)];}", '40a')
nucleo('data40-chaveper-utc', "x.setDate(d.getDate()-((d.getDay()+6)%7));return isoLocal(x);}return data;}", "x.setDate(d.getDate()-((d.getDay()+6)%7));return x.toISOString().slice(0,10);}return data;}", '40a')
nucleo('data40-periodo-inicial-utc', "const d=new Date();d.setDate(d.getDate()-30);return isoLocal(d);})()", "const d=new Date();d.setDate(d.getDate()-30);return d.toISOString().slice(0,10);})()", '40a')
nucleo('data40-lim90-utc', "const lim=tudo?'':isoLocal(new Date(Date.now()-90*864e5));", "const lim=tudo?'':new Date(Date.now()-90*864e5).toISOString().slice(0,10);", '40a')
nucleo('texto41-limpatxt-so-menor', ".replace(/</g,'‹').replace(/>/g,'›')", ".replace(/</g,'‹')", '41b 41c')
nucleo('texto41-save-sem-limpar', "const save=()=>{limpaEstado();gravaLocal(MK,JSON.stringify(movs));", "const save=()=>{gravaLocal(MK,JSON.stringify(movs));", '41c 41e')
nucleo('texto41-savel-sem-limpar', "const saveL=()=>{limpaEstado();gravaLocal('tcg_cats',JSON.stringify(cats));", "const saveL=()=>{gravaLocal('tcg_cats',JSON.stringify(cats));", '41c')
nucleo('texto41-gravatudo-sem-limpar', "  limpaEstado();   /* o que veio do outro aparelho (versao antiga) tambem sai limpo */\n", "", '41c')
nucleo('texto41-profundo-sem-chaves', "if(nk!==k){delete x[k];x[nk]=v;}", "", '41b 41c')
nucleo('texto41-campo-nao-limpa', "t.value=limpaTxt(v);try{t.setSelectionRange(p,p);}catch(_){}", "try{t.setSelectionRange(p,p);}catch(_){}", '41d')
nucleo('texto41-campo-limpa-numero', "(t.tagName==='INPUT'&&/^(text|search|)$/.test(t.type||''))", "(t.tagName==='INPUT')", '41d')
nucleo('texto41-campo-nao-ligado', "document.addEventListener('input',limpaCampoAoDigitar,true);", "", '41d')
nucleo('texto41-codigo-compra-sem-aspas', "value=\"${(e?.codigo||'').replace(/\"/g,'&quot;')}\" placeholder=\"ex: 245/198", "value=\"${e?.codigo||''}\" placeholder=\"ex: 245/198", '41f')
nucleo('texto41-codigo-venda-sem-aspas', "value=\"${(e?.codigo||'').replace(/\"/g,'&quot;')}\" placeholder=\"ex: SV3-125", "value=\"${e?.codigo||''}\" placeholder=\"ex: SV3-125", '41f')
nucleo('texto41-limpaestado-lanca', "function limpaEstado(){try{[movs,cats,cols,pess,pgs,jogos,despCats,colsJ,colsG,contasBanc,cadastros].forEach(x=>{if(x&&typeof x==='object')limpaProfundo(x);});\n  [cats,cols,pess,pgs,jogos,despCats].forEach(dedupeNomes);if(colsJ&&typeof colsJ==='object')Object.keys(colsJ).forEach(j=>dedupeNomes(colsJ[j]));}catch(e){}}", "function limpaEstado(){[movs,cats,cols,pess,pgs,jogos,despCats,colsJ,colsG,contasBanc,cadastros].forEach(x=>{if(x&&typeof x==='object')limpaProfundo(x);});\n  [cats,cols,pess,pgs,jogos,despCats].forEach(dedupeNomes);if(colsJ&&typeof colsJ==='object')Object.keys(colsJ).forEach(j=>dedupeNomes(colsJ[j]));}", '41g')
nucleo('texto41-dedupe-lista-plana-ausente', "[cats,cols,pess,pgs,jogos,despCats].forEach(dedupeNomes);", "", '41g')
nucleo('texto41-dedupe-colsj-ausente', "if(colsJ&&typeof colsJ==='object')Object.keys(colsJ).forEach(j=>dedupeNomes(colsJ[j]));", "", '41g')
nucleo('texto41-chave-nao-canonica', "function nomeSeguro(s){s=limpaTxt(String(s));let e;", "function nomeSeguro(s){s=String(s);let e;", '41h')

# 12-13/10/2026 — lotes UX (vinculo so com provaveis, carta avulsa nao abre, carta sem preco na Liga, custo/valor atual, item isolado, vendido sem venda de proposito, renomear jogo, colecao fora da lista): cada mutacao desfaz UMA regra e o testes-nucleo.js TEM de reprovar num dos blocos listados
nucleo('ux42-abrivel-aceita-carta', "function ehAbrivel(m){return !!m&&m.cat!=='Single/Carta';}", 'function ehAbrivel(m){return !!m;}', '42b 42f')
nucleo('ux42-abrirtransf-sem-guarda', "if(!ehAbrivel(m)){toast('Carta avulsa não se abre — não tem nada dentro.');return;}_abrirId=id;", '_abrirId=id;', '42b')
nucleo('ux42-lista-abrir-sem-filtro', "(sitDe(m)==='Em estoque'||sitDe(m)==='Coleção')&&ehAbrivel(m));}", "(sitDe(m)==='Em estoque'||sitDe(m)==='Coleção'));}", '42b')
nucleo('ux42-abrir-tela-sem-filtro', 'const dispA=abrivelDisp();', "const dispA=movs.filter(m=>m.tipo==='COMPRA'&&(sitDe(m)==='Em estoque'||sitDe(m)==='Coleção'));", '42b')
nucleo('ux42-botao-abrir-sempre', '${ehAbrivel(m)?`<button class="x cont" style="color:var(--purple)" onclick="abrirTransf(\'${m.id}\')">🔓 abrir</button>`:\'\'}', '${true?`<button class="x cont" style="color:var(--purple)" onclick="abrirTransf(\'${m.id}\')">🔓 abrir</button>`:\'\'}', '42f')
nucleo('ux42-link-direto-some-sem-preco', "if(!(m.codigoUrl||!m.codigo||!pl||ambig||semPrecoLiga))return '';", "if(!(m.codigoUrl||!m.codigo||!pl||ambig))return '';", '42f')
nucleo('ux42-texto-sem-preco-ausente', "if(!vs.length&&pl.status!=='AMBIGUO'){const inf=", 'if(false){const inf=', '42f')
nucleo('ux42-pend-sem-botoes-liga', "const acoes=x.motivo==='sem_preco'?[['🔗 colar o link da Liga'", "const acoes=x.motivo==='nunca'?[['🔗 colar o link da Liga'", '42f')
nucleo('ux42-pend-sem-motivo', "const por=x.motivo==='sem_preco'?(inf?", "const por=x.motivo==='nunca'?(inf?", '42f')
nucleo('ux42-pend-sem-botao-lote', "(x.motivo==='sem_codigo'||(x.motivo==='sem_preco'&&(+m.qtd||1)>1))?", "(x.motivo==='sem_codigo')?", '42f')
nucleo('ux42-vinculo-so-tipo', 'provavel:mesmoTipo&&(mesmaCol||mista),', 'provavel:mesmoTipo,', '42c 42d')
nucleo('ux42-vinculo-sem-filtro', 'const lista=(filtrado?provaveis:buscados).slice();', 'const lista=buscados.slice();', '42c 42e')
nucleo('ux42-vinculo-busca-filtra', 'const filtrado=!(q||todos||!provaveis.length);', 'const filtrado=!(todos||!provaveis.length);', '42c 42e')
nucleo('ux42-vinculo-antes-nao-pesa', 'pts:(antes?0:10)+(mesmoTipo?4:0)+(mesmaCol?3:(mista?1:0))+(mesmaSaida?5:0)};}', 'pts:(mesmoTipo?4:0)+(mesmaCol?3:(mista?1:0))+(mesmaSaida?5:0)+(antes?0:1)};}', '42c')
nucleo('ux42-vinculo-sem-proximidade', 'lista.sort((a,b)=>b.pts-a.pts||a.dias-b.dias||', 'lista.sort((a,b)=>b.pts-a.pts||', '42c')
nucleo('ux42-vinculo-curinga-nao-vale', "const k=vinculoNorm(x&&x.colecao);return !k||k==='(diversos)';}", 'const k=vinculoNorm(x&&x.colecao);return false;}', '42c 42d')
nucleo('ux42-vinculo-sem-normalizar', 'const cb=vinculoNorm(base.colecao),cc=vinculoNorm(c.colecao);', "const cb=(base.colecao||'').trim(),cc=(c.colecao||'').trim();", '42c')
nucleo('ux42-vinculo-sem-booster-compat', "||((+compra.boosters||1)>1&&(venda.cat==='Booster'||venda.cat==='Sleeved'))", '', '42c')
nucleo('ux42-vinculo-sem-orfas', "||sitDe(c)==='Pedido'||fragOrfao(c)));", "||sitDe(c)==='Pedido'));", '42d 42e')
nucleo('ux42-vinculo-sem-mesma-saida', "const mesmaSaida=modo==='deVenda'&&!!c.dataVenda&&c.dataVenda===base.data;", 'const mesmaSaida=false;', '42d')
nucleo('ux42-vinculo-orfa-baixa-de-novo', "const alvo=x.orfa?`aplicarOrigem('${m.id}','${c.id}')`:`confirmVinculo('${c.id}')`;", "const alvo=`confirmVinculo('${c.id}')`;", '42e')
nucleo('ux42-vinculo-busca-sem-foco', "const n=document.getElementById('vinc_q');if(n){n.focus();try{n.setSelectionRange(pos,pos);}catch(e){}}},200);}", '},200);}', '42e')
nucleo('ux42-vinculo-input-sem-id', '<input id="vinc_q" value=', '<input value=', '42e')
nucleo('ux42-vinculo-vazio-todos-zero', "const nota=R.nTotal===0?'Nenhum candidato encontrado.'", "const nota=false?'Nenhum candidato encontrado.'", '42e')
nucleo('ux42-vinculo-sem-cabecalho', '<div class="item" style="display:block;padding:8px 12px;margin-bottom:6px"><b>${_vincModo===\'deCompra\'?\'Item do estoque/coleção\':\'Venda\'}</b><div class="meta">${det(m)} · ', '<div class="item" style="display:block;padding:8px 12px;margin-bottom:6px"><b>${_vincModo===\'deCompra\'?\'Item do estoque/coleção\':\'Venda\'}</b><div class="meta">', '42e')
nucleo('ux42-vinculo-sem-etiquetas', "const marcas=(x.orfa?tag('já saiu do estoque — só reconecta','v'):'')+(x.mesmaCol?tag('mesma coleção','v'):(x.mista?tag('coleção não identificada'):''))+(x.mesmoTipo?'':tag('outro tipo'))+(x.antes?tag('⚠ venda antes da compra'):'');", "const marcas='';", '42e')
nucleo('ux42-vinculo-sem-ver-todos', '<span class="lnk" onclick="_vincTodos=true;renderVinculo()">ver todos (${R.nTotal})</span>', '', '42e')
nucleo('ux42-vinculo-gemeos-por-total', '(gruposDup[k]=gruposDup[k]||[]).push(Math.round((+c.valor||0)/Math.max(+c.qtd||1,1)*100));});', '(gruposDup[k]=gruposDup[k]||[]).push(Math.round((+c.valor||0)*100));});', '42e')
nucleo('ux42-vinculo-obs-inteira', "${c.obs?' · '+(String(c.obs).length>70?String(c.obs).slice(0,70)+'…':c.obs):''}", "${c.obs?' · '+c.obs:''}", '42e')
nucleo('ux42-aviso-peca-sem-idioma-qtd', "+((f.idioma&&f.idioma!=='—')?' · '+f.idioma:'')+((+f.qtd||1)>1?' · '+(+f.qtd)+' un':''),", ',', '42g')
nucleo('ux42-liga-infinito-sem-normalizar', "encodeURIComponent(normCod(cod)),'_blank');}", "encodeURIComponent(cod),'_blank');}", '42f')
nucleo('ux42-liga-busca-so-nome', "encodeURIComponent(normCod(cod)),'_blank');}", "encodeURIComponent(String(normCod(cod)).replace(/\\s*\\([^()]*∞[^()]*\\)\\s*$/,'')),'_blank');}", '42f')
nucleo('ux42-aviso-promete-vincular', 'foi excluída. Para ligar: abra a venda correspondente e toque em 🔗 de onde saiu? (ou 🔍 procurar origem sozinho). Se não vai ligar, marque como "sem venda, de propósito".\',\'ver o item\',`verMov(\'${f.id}\',true)`,`marcarSemVenda(\'${f.id}\');abrirPendencias(\'amarelo\')`,\'📜 sem venda, de propósito\');});', "foi excluída.','ver o item (dali dá pra vincular)',`verMov('${f.id}')`);});", '42g 43e')
nucleo('ux43-sem-rotulo-custo', '${(m.tipo===\'COMPRA\'||venda)?`<div style="font-size:10px;font-weight:400;color:var(--mut);line-height:1.1">${venda?\'venda\':\'custo\'}</div>`:\'\'}', '', '43b')
nucleo('ux43-rotulo-na-despesa', '${(m.tipo===\'COMPRA\'||venda)?`<div style="font-size:10px;font-weight:400;color:var(--mut);line-height:1.1">', '${true?`<div style="font-size:10px;font-weight:400;color:var(--mut);line-height:1.1">', '43b')
nucleo('ux43-sem-valor-atual', "${(m.tipo==='COMPRA'&&['Em estoque','Coleção','Pedido'].includes(sitDe(m)))?(function(){const vm=valorMercadoDe([m]);", '${false?(function(){const vm=valorMercadoDe([m]);', '43c')
nucleo('ux43-valor-atual-no-vendido', "${(m.tipo==='COMPRA'&&['Em estoque','Coleção','Pedido'].includes(sitDe(m)))?(function(){const vm=valorMercadoDe([m]);", "${(m.tipo==='COMPRA')?(function(){const vm=valorMercadoDe([m]);", '43c')
nucleo('ux43-valor-atual-sem-fonte', "const fonte=vm.comN?'preço atual da Liga':vm.porUltimo?'último preço visto na Liga':'sem preço da Liga: considero o custo';", "const fonte='';", '43c')
nucleo('ux43-so-id-nao-isola', 'let ord=consSoId?movs.filter(m=>m.id===consSoId):((consSituacao||q)?doTipo.slice():doTipo.filter(m=>noPer(m.data)));', 'let ord=((consSituacao||q)?doTipo.slice():doTipo.filter(m=>noPer(m.data)));', '43d')   # [05/12] reapontado
nucleo('ux43-pendencia-nao-isola', "function abrirCorrigirCodigo(id){_pendVolta=_pendFiltro;consVer='itens';verMov(id,true);}", "function abrirCorrigirCodigo(id){_pendVolta=_pendFiltro;consVer='itens';verMov(id);}", '43d')
nucleo('ux43-sem-aviso-isolado', 'onclick="consSoId=\'\';render()">mostrando só este item · toque para ver a lista completa ✕', 'onclick="consSoId=\'\';render()">', '43d')
nucleo('ux43-go-nao-limpa', "consSoId='';_ultLanc=null;_famAberta='';navHist.push", "_ultLanc=null;_famAberta='';navHist.push", '43d')
nucleo('ux43-irconsultar-nao-limpa', "function irConsultar(){consSoId='';consTit='';_ultLanc=null;navHist.push", 'function irConsultar(){navHist.push', '43d')
nucleo('ux43-verfiltro-nao-limpa', "function verFiltro(f){consSoId='';consF=f;", 'function verFiltro(f){consF=f;', '43d')
nucleo('ux43-vermov-sempre-isola', "consGrupoFech={};consSoId=soEste?id:'';", 'consGrupoFech={};consSoId=id;', '43d')
nucleo('ux43-orfao-conta-vendas-reclamadas', "const vendasPai=movs.filter(v=>v.tipo==='VENDA'&&v.origemId===x.loteOrigem&&!movs.some(y=>y.tipo==='COMPRA'&&y.loteOrigem===x.loteOrigem&&y.vendaRef===v.id)).length;", "const vendasPai=movs.filter(v=>v.tipo==='VENDA'&&v.origemId===x.loteOrigem).length;", '43e')
nucleo('ux43-orfao-ignora-marca', "if(x.semVenda==='proposito')return false;", '', '43e 43f')
nucleo('ux43-marca-nao-grava', "m.semVenda='proposito';save();", 'save();', '43e')
nucleo('ux43-sem-botao-marcar', '<button class="x" style="color:var(--mut)" onclick="marcarSemVenda(\'${m.id}\')">📜 vendido sem venda, de propósito</button>', '', '43e')
nucleo('ux43-sem-botao-desfazer', 'onclick="desmarcarSemVenda(\'${m.id}\')">↩ voltar a avisar</button>', 'onclick="">↩ voltar a avisar</button>', '43e')
nucleo('ux43-alerta-sem-acao2', ",`marcarSemVenda('${f.id}');abrirPendencias('amarelo')`,'📜 sem venda, de propósito');});", ');});', '43e')
nucleo('ux43-alerta-nao-isola', "'ver o item',`verMov('${f.id}',true)`,", "'ver o item',`verMov('${f.id}')`,", '43e')
nucleo('ux43-desmarcar-nao-remove', 'function desmarcarSemVenda(id){const m=movs.find(x=>x.id===id);if(!m)return;delete m.semVenda;', 'function desmarcarSemVenda(id){const m=movs.find(x=>x.id===id);if(!m)return;', '43e')
nucleo('ux43-massa-sem-conferi', 'function aplicarSemVendaMassa(){\n  if(!_svSel.__conferi)return;', 'function aplicarSemVendaMassa(){', '43f')
nucleo('ux43-massa-marca-todas', "const alvo=movs.filter(x=>fragOrfao(x)&&_svSel[x.id]);\n  if(!alvo.length)return;\n  alvo.forEach(x=>x.semVenda='proposito');", "const alvo=movs.filter(x=>fragOrfao(x));\n  if(!alvo.length)return;\n  alvo.forEach(x=>x.semVenda='proposito');", '43f')
nucleo('ux43-massa-lista-tudo', 'function renderSemVendaMassa(){const pend=movs.filter(x=>fragOrfao(x));', "function renderSemVendaMassa(){const pend=movs.filter(x=>x.tipo==='COMPRA'&&sitDe(x)!=='Pedido');", '43f')
nucleo('ux43-massa-link-sempre', "(g.id==='amarelo'&&movs.some(x=>fragOrfao(x))?", "(g.id==='amarelo'?", '43f')
nucleo('ux43-massa-link-ausente', '(g.id===\'amarelo\'&&movs.some(x=>fragOrfao(x))?`<div class="ctx" style="margin:6px 0">', '(false?`<div class="ctx" style="margin:6px 0">', '43f')
# (13/10) 'ux43-voltar-nao-limpa' saiu: com o item isolado voltando junto no snapshot (limite c), voltar() reescreve consSoId logo abaixo, entao o 'consSoId=''' do topo ficou redundante e a sabotagem virou equivalente; a regra segue vigiada por iso43c-*
nucleo('ux43-busca-nao-limpa', "consQ=v;consSoId='';expandId=null;", 'consQ=v;expandId=null;', '43d')
nucleo('ux43-texto-infinito-errado', 'a Liga acha a carta pelo nome e código completos, e a rotina de preços passou a buscar assim — o preço pode chegar na próxima coleta', 'a busca da Liga não a acha por ele', '42f')
nucleo('ux43-pedido-sem-valor-atual', "${(m.tipo==='COMPRA'&&['Em estoque','Coleção','Pedido'].includes(sitDe(m)))?(function(){const vm=valorMercadoDe([m]);", "${(m.tipo==='COMPRA'&&['Em estoque','Coleção'].includes(sitDe(m)))?(function(){const vm=valorMercadoDe([m]);", '43c')
nucleo('ux43-valor-atual-repete-custo', "${(vm.comN||vm.porUltimo)?' · custo '+fmt(+m.valor||0):''}", "${' · custo '+fmt(+m.valor||0)}", '43c')
nucleo('ux43-marcar-sem-guarda-compra', "function marcarSemVenda(id){const m=movs.find(x=>x.id===id);if(!m||m.tipo!=='COMPRA')return;", 'function marcarSemVenda(id){const m=movs.find(x=>x.id===id);if(!m)return;', '43e')
nucleo('ux43-massa-sem-filtro-orfa', 'const alvo=movs.filter(x=>fragOrfao(x)&&_svSel[x.id]);', 'const alvo=movs.filter(x=>_svSel[x.id]);', '43f')
nucleo('ux43-pedacos-contam-marcada', "&&!y.vendaRef&&y.semVenda!=='proposito'&&!movs.some", '&&!y.vendaRef&&!movs.some', '43e')
nucleo('ux43-alerta-generico-nao-isola', "Estados contraditórios — abra e desfaça um dos dois.','abrir a venda',`verMov('${v.id}',true)`", "Estados contraditórios — abra e desfaça um dos dois.','abrir a venda',`verMov('${v.id}')`", '43g')
nucleo('ux44-renomear-sem-mover', "moveJogoColecoes(antigo,nv);marcaExcluido('jogos:'+antigo);", "marcaExcluido('jogos:'+antigo);", '44b')
nucleo('ux44-renomear-sem-tumulo', "marcaExcluido('jogos:'+antigo);marcaPresente('jogos:'+nv);", "marcaPresente('jogos:'+nv);", '44b')
nucleo('ux44-renomear-sem-presenca', "marcaExcluido('jogos:'+antigo);marcaPresente('jogos:'+nv);", "marcaExcluido('jogos:'+antigo);", '44b')
nucleo('ux44-mover-sem-colsG', "if(colsG&&colsG[antigo]&&typeof colsG[antigo]==='object'){colsG[nv]=", 'if(false){colsG[nv]=', '44b')
nucleo('ux44-mover-sobrescreve', 'colsJ[nv]=alvo.concat(colsJ[antigo].filter(c=>!alvo.includes(c)));', 'colsJ[nv]=colsJ[antigo].slice();', '44b')
nucleo('ux44-mover-nao-apaga-antigo', 'colsJ[nv]=alvo.concat(colsJ[antigo].filter(c=>!alvo.includes(c)));delete colsJ[antigo];}', 'colsJ[nv]=alvo.concat(colsJ[antigo].filter(c=>!alvo.includes(c)));}', '44b')
nucleo('ux44-sem-opcao-fora', 'const fora=(val&&!ja)?', 'const fora=false?', '44c')
nucleo('ux44-fora-sempre', 'const fora=(val&&!ja)?', 'const fora=(val)?', '44c')
nucleo('ux44-fora-sem-escape', 'String(val).replace(/"/g,\'&quot;\')}" selected>${val} ⚠', 'String(val)}" selected>${val} ⚠', '44c')
# errata do revisor 13/10: rotulo custo/venda nos cartoes das visoes agrupadas
nucleo('ux43-cartao-nota-sem-rotulo', '${rotVal(\'custo\')}<div style="font-weight:700">${fmt(tot)}</div><div style="font-size:11px;font-weight:600;color:var(--red)">${pg}</div></div>\n        </div></div>`;return Object.assign(chaveOrd(h,todos),{html});});', '<div style="font-weight:700">${fmt(tot)}</div><div style="font-size:11px;font-weight:600;color:var(--red)">${pg}</div></div>\n        </div></div>`;return Object.assign(chaveOrd(h,todos),{html});});', '43b')
nucleo('ux43-cartao-lote-sem-rotulo', '${rotVal(\'custo\')}<div style="font-weight:700">${fmt(tot)}</div><div style="font-size:11px;font-weight:600;color:var(--red)">${pg}</div></div></div></div>`;};', '<div style="font-weight:700">${fmt(tot)}</div><div style="font-size:11px;font-weight:600;color:var(--red)">${pg}</div></div></div></div>`;};', '43b')
nucleo('ux43-cartao-avulso-sem-rotulo', '${rotVal(\'custo\')}<div style="font-weight:700">${fmt(+m.valor||0)}</div></div></div></div>`;};', '<div style="font-weight:700">${fmt(+m.valor||0)}</div></div></div></div>`;};', '43b')
nucleo('ux43-cartao-venda-sem-rotulo', '${rotVal(\'venda\')}<div style="font-weight:700">${fmt(tot)}</div><div style="font-size:11px;font-weight:600;color:var(--green)">', '<div style="font-weight:700">${fmt(tot)}</div><div style="font-size:11px;font-weight:600;color:var(--green)">', '43b')
nucleo('ux43-venda-unica-sem-rotulo', '${rotVal(\'venda\')}<div style="font-weight:700">${fmt(+m.valor||0)}</div></div></div></div>`;return Object.assign(chaveOrd(m),{html});});', '<div style="font-weight:700">${fmt(+m.valor||0)}</div></div></div></div>`;return Object.assign(chaveOrd(m),{html});});', '43b')
nucleo('ux43-cartao-venda-diz-custo', '${rotVal(\'venda\')}<div style="font-weight:700">${fmt(tot)}</div><div style="font-size:11px;font-weight:600;color:var(--green)">', '${rotVal(\'custo\')}<div style="font-weight:700">${fmt(tot)}</div><div style="font-size:11px;font-weight:600;color:var(--green)">', '43b')
nucleo('ux43-cartao-nota-diz-venda', '${rotVal(\'custo\')}<div style="font-weight:700">${fmt(tot)}</div><div style="font-size:11px;font-weight:600;color:var(--red)">${pg}</div></div>\n        </div></div>`;return Object.assign(chaveOrd(h,todos),{html});});', '${rotVal(\'venda\')}<div style="font-weight:700">${fmt(tot)}</div><div style="font-size:11px;font-weight:600;color:var(--red)">${pg}</div></div>\n        </div></div>`;return Object.assign(chaveOrd(h,todos),{html});});', '43b')
# 13/10/2026 — cura do _upd GRAVE (dois aparelhos no mesmo milissegundo) + achados do revisor do mundo real (commit ambiguo, aviso falso): cada parte do conserto tem de ser acusada pelo teste 39upd/39upd2
nucleo('upd39-fusao-sem-id', "if(remoto&&remoto._upd&&(widsTx.has(remoto._wid)||_semConfirma.has(remoto._wid)||remoto._upd!==_ultimoUpdAplicado||(remoto._wid||'')!==_ultimoWid)){", 'if(remoto&&remoto._upd&&(widsTx.has(remoto._wid)||_semConfirma.has(remoto._wid)||remoto._upd!==_ultimoUpdAplicado)){', '39upd')
nucleo('upd39-fusao-so-pelo-id', "if(remoto&&remoto._upd&&(widsTx.has(remoto._wid)||_semConfirma.has(remoto._wid)||remoto._upd!==_ultimoUpdAplicado||(remoto._wid||'')!==_ultimoWid)){", "if(remoto&&remoto._upd&&(widsTx.has(remoto._wid)||_semConfirma.has(remoto._wid)||(remoto._wid||'')!==_ultimoWid)){", '39upd')
nucleo('upd39-fusao-sempre', "if(remoto&&remoto._upd&&(widsTx.has(remoto._wid)||_semConfirma.has(remoto._wid)||remoto._upd!==_ultimoUpdAplicado||(remoto._wid||'')!==_ultimoWid)){", 'if(remoto&&remoto._upd){', '39upd')
nucleo('upd39-eco-sem-id', "if(d._upd&&d._upd===_ultimoUpdAplicado&&(d._wid||'')===_ultimoWid)return;", 'if(d._upd&&d._upd===_ultimoUpdAplicado)return;', '39upd')
nucleo('upd39-eco-so-pelo-id', "if(d._upd&&d._upd===_ultimoUpdAplicado&&(d._wid||'')===_ultimoWid)return;", "if(d._upd&&(d._wid||'')===_ultimoWid)return;", '39upd')
nucleo('upd39-eco-id-sem-vazio', "if(d._upd&&d._upd===_ultimoUpdAplicado&&(d._wid||'')===_ultimoWid)return;", 'if(d._upd&&d._upd===_ultimoUpdAplicado&&d._wid===_ultimoWid)return;', '39upd')
nucleo('upd39-payload-sem-id', '_upd:Date.now(),_wid:novoWid(),_by:', '_upd:Date.now(),_by:', '39upd')
nucleo('upd39-id-constante', 'function novoWid(){return Date.now().toString(36)+Math.random().toString(36).slice(2,10)+Math.random().toString(36).slice(2,6);}', "function novoWid(){return 'fixo-fixo-fixo';}", '39upd')
nucleo('upd39-id-nao-registrado', '_ultimoUpdAplicado=payload._upd;_ultimoWid=payload._wid;widsTx.add(payload._wid);lembraWid(payload._wid);', '_ultimoUpdAplicado=payload._upd;widsTx.add(payload._wid);lembraWid(payload._wid);', '39upd')
nucleo('upd39-aplicar-nao-registra-id', "if(d._upd){_ultimoUpdAplicado=d._upd;_ultimoWid=d._wid||'';}", 'if(d._upd){_ultimoUpdAplicado=d._upd;}', '39upd')
nucleo('upd39-aplicar-nao-registra-carimbo', "if(d._upd){_ultimoUpdAplicado=d._upd;_ultimoWid=d._wid||'';}", "if(d._upd){_ultimoWid=d._wid||'';}", '39upd')
nucleo('upd39-aplicar-id-sem-vazio', "if(d._upd){_ultimoUpdAplicado=d._upd;_ultimoWid=d._wid||'';}", 'if(d._upd){_ultimoUpdAplicado=d._upd;_ultimoWid=d._wid;}', '39upd')
nucleo('upd39b-ambiguo-sem-ids-da-transacao', "if(remoto&&remoto._upd&&(widsTx.has(remoto._wid)||_semConfirma.has(remoto._wid)||remoto._upd!==_ultimoUpdAplicado||(remoto._wid||'')!==_ultimoWid)){", "if(remoto&&remoto._upd&&(remoto._upd!==_ultimoUpdAplicado||(remoto._wid||'')!==_ultimoWid)){", '39upd2')
nucleo('upd39b-ids-da-transacao-nao-registra', 'widsTx.add(payload._wid);lembraWid(payload._wid);_semConfirma.set(payload._wid,aqui);', 'lembraWid(payload._wid);', '39upd2')
nucleo('upd39b-aviso-sempre', "if(fundiuDeOutro)toast('☁️ mesclado com o que o outro aparelho salvou ✓');", "toast('☁️ mesclado com o que o outro aparelho salvou ✓');", '39upd2')
nucleo('upd39b-aviso-nunca', "if(fundiuDeOutro)toast('☁️ mesclado com o que o outro aparelho salvou ✓');", '', '39upd2')
nucleo('upd39b-proprios-nao-lembra', '_ultimoUpdAplicado=payload._upd;_ultimoWid=payload._wid;widsTx.add(payload._wid);lembraWid(payload._wid);', '_ultimoUpdAplicado=payload._upd;_ultimoWid=payload._wid;widsTx.add(payload._wid);', '39upd2')
nucleo('upd39b-eco-antigo-reaplica', 'if(d._wid&&_widsProprios.has(d._wid))return;', 'if(false)return;', '39upd2')
nucleo('upd39b-outro-aparelho-vira-proprio', 'fundiu=true;fundiuDeOutro=!_widsProprios.has(remoto._wid);', 'fundiu=true;fundiuDeOutro=false;', '39upd2')
# 13/10/2026 — limite (c) do lote 3: o item isolado volta junto no voltar (editar a partir dele e salvar devolve ele isolado)
nucleo('iso43c-snap-sem-item', 'consCat,consGrupoFech:Object.assign({},consGrupoFech),soId:consSoId,scrollY:sy,', 'consCat,consGrupoFech:Object.assign({},consGrupoFech),scrollY:sy,', '43d')
nucleo('iso43c-voltar-nao-restaura', "consSoId=(s.soId&&movs.some(x=>x.id===s.soId))?s.soId:'';", "consSoId='';", '43d')
nucleo('iso43c-voltar-sem-guarda-do-item-apagado', "consSoId=(s.soId&&movs.some(x=>x.id===s.soId))?s.soId:'';", "consSoId=s.soId||'';", '43d')
# 13/10/2026 — 'local vence' na porta do salvarNuvem: base confirmada por registro QUANDO existe, local vence quando nao existe
nucleo('lv39-sem-base-remoto-vence', 'if(b===undefined||hashReg(m)!==b)byId[m.id]=m;});', 'if(b!==undefined&&hashReg(m)!==b)byId[m.id]=m;});', '39upd2')
nucleo('lv39-sempre-local', 'if(b===undefined||hashReg(m)!==b)byId[m.id]=m;});', 'byId[m.id]=m;});', '39upd2')
nucleo('lv39-base-ignora-edicao-local', 'if(b===undefined||hashReg(m)!==b)byId[m.id]=m;});', 'if(b===undefined)byId[m.id]=m;});', '39upd2')
nucleo('lv39-salvar-sem-base', "final=fundirComRemoto(remoto,'base');", 'final=fundirComRemoto(remoto);', '39upd2')
nucleo('lv39-refusao-sem-base', "const g=fundirComRemoto(final,(_ultimoWid===payload._wid)?'base':undefined);", 'const g=fundirComRemoto(final);', '39upd2')
nucleo('lv39b-refusao-sempre-base', "const g=fundirComRemoto(final,(_ultimoWid===payload._wid)?'base':undefined);", "const g=fundirComRemoto(final,'base');", '39upd2')
nucleo('lv39b-refusao-modo-base-pura', "const g=fundirComRemoto(final,(_ultimoWid===payload._wid)?'base':undefined);", 'const g=fundirComRemoto(final,true);', '39upd2')
nucleo('lv39b-colsg-remoto-vence-no-modo-base', "const G=(a,b)=>remotoVence===true?mergeColsG3(a,b,_baseH.__cols,true):remotoVence==='base'?mergeColsG3(a,b,_baseH.__cols):mergeColsG(a,b);", 'const G=(a,b)=>remotoVence?mergeColsG(b,a):mergeColsG(a,b);', '39upd2')
nucleo('intuit1211-resto-fora-do-ver-todos', '<details class="maisNum" ${localStorage.getItem(\'tcg_painelMais\')', '<section class="maisNum" ${localStorage.getItem(\'tcg_painelMais\')', 'Painel')
nucleo('intuit1211-frase-prejuizo-sempre', '${caixaP<0&&r.estoque>0?', '${true?', 'Painel')
nucleo('intuit1211-lembra-sem-olhar-o-dia', 'hojeC=(ultC&&ultC.data===hoje)?ultC:null', 'hojeC=ultC', 'Lançar')
nucleo('intuit1211-codigo-sempre-aparece', "(e?.cat==='Single/Carta'||e?.codigo)?'block':'none'", "'block'", 'Lançar')
nucleo('intuit1211-sem-botao-ainda-nao-chegou', 'id="limpoCheg" onclick="LIMPO.cheg()">🚚 Ainda não chegou</button>', 'id="limpoCheg" onclick="LIMPO.cheg()">🚚</button>', 'Lançar')
nucleo('limpo1212-comprei-volta-as-caixas', 'if(limpo)campos=compraLimpa(', 'if(false)campos=compraLimpa(', 'Lançar')
nucleo('limpo1212-comprei-sem-hojec', "limpoChip('f_cp',c,c,h.contraparte===c)", "limpoChip('f_cp',c,c,false)", 'Lançar')
nucleo('limpo1212-estoque-sem-botao-chegou', 'onclick="${x.cheg}">✓ Chegou</button>', 'onclick="">✓ Chegou</button>', '32i')
nucleo('chegou1212-grava-sem-perguntar', 'if(semAvisoCheg()){feito();return;}', 'if(true){feito();return;}', '32k 32b')
nucleo('chegou1212-nao-avisar-ignorado', 'if(n&&n.checked===true)setSemAvisoCheg(true);', '', '32k')
nucleo('chegou1212-desfazer-nao-devolve', 'regs.forEach((m,n)=>{const antes=u.itens[n].antes;', '[].forEach((m,n)=>{const antes=u.itens[n].antes;', '32k')
nucleo('chegou1212-desfaz-por-cima-de-mudanca', "if(regs.some((m,n)=>fotoReg(m)!==u.itens[n].depois))", 'if(false)', '32k')
nucleo('chegou1212-volta-sem-prazo', '_desfaz=_desfaz.filter(u=>u.ate>agora);', '', '32k')
nucleo('chegou1212-nota-sem-volta', "ofereceDesfazer(voltas,'a nota, '+nItens(its.length));", '', '32k')
nucleo('chegou1212-toque-colado-passa', "if(chegadaRecente()){toast('Um de cada vez: toque de novo em 1 segundo.');return;}", '', '32k')
nucleo('chegou1212-uma-volta-so', '_desfaz.push({rot,', '_desfaz=[];_desfaz.push({rot,', '32k')
nucleo('chegou1212-troca-data-de-outro-aparelho', "if(x.dataChegada){toast('A chegada desse item já estava confirmada.');return;}", '', '32k')
nucleo('familias1212-sem-mais-tipos', "f==='mais'?'Outro tipo: '+_eH(v):'Mais tipos…'", "f==='mais'?'Outro tipo: '+_eH(v):''", 'Famílias')
nucleo('familias1212-caixas-fora-de-ordem', "caixas:['Mini BB','ETB',", "caixas:['ETB','Mini BB',", 'Famílias')
nucleo('familias1212-escolhido-some-do-botao', "${on&&k!=='carta'?rot+': '+_eH(v):rot}", "${rot}", 'Famílias')
nucleo('familias1212-booster-sem-tabela', "'Booster':1,'Duplo':2,", '', 'Famílias')
nucleo('selecao1212-sem-botao', 'onclick="selEntra()">Selecionar</button>', 'onclick="">Selecionar</button>', 'Seleção')
nucleo('selecao1212-entra-na-nota-sem-perguntar', "if(!confirm('Colocar '+soltas.length+' compra(s) na nota", "if(false&&!confirm('Colocar '+soltas.length+' compra(s) na nota", '32k')
nucleo('selecao1212-busca-nao-poda', 'if(!_selVis.has(i)){delete selIds[i];n++;}', '', '32k')
nucleo('selecao1212-nota-marca-nada', "ids.forEach(i=>{if(todos)delete selIds[i];else selIds[i]=1;});render();}", "render();}", 'Seleção')
nucleo('selecao1212-chega-o-que-nao-estava-a-caminho', "const its=selMarcadas().filter(m=>sitDe(m)==='Pedido');if(!its.length)return;", "const its=selMarcadas();if(!its.length)return;", 'Seleção')
nucleo('ordem1212-seletor-some-na-nota', "${segVer}${vistaBar}${selMode?selTopoHTML():''}${consF==='COMPRA'?faixaHojeHTML():''}${ordBar}", "${segVer}${vistaBar}${selMode?selTopoHTML():''}${consF==='COMPRA'?faixaHojeHTML():''}", 'Ordem')
nucleo('ordem1212-nota-volta-a-vir-antes', "return L.sort(cmpK).map(", "return L.map(", 'Linha do tempo')
nucleo('limpo1212-salvar-solto-de-novo', '`<div class="salvaFixo"><button', '`<div class="salvaFixo solta"><button', 'Compra')
nucleo('familias1212-cancelar-junta-mesmo-assim', "if(resp===null)return false;", '', 'Cancelar no número')
nucleo('familias1212-mais-lancar-apaga', "if(t==='lancar'&&tela==='lancar'&&lancarTemRascunho()){mostraSalvar();return;}", '', 'Lançar do topo')
nucleo('intuit1211-grafico-estoque-aberto-de-cara', '<details class="limpo-mais" data-tour="estoque-tempo">', '<div class="limpo-mais" data-tour="estoque-tempo">', 'Estoque')
nucleo('grave0712-sem-gravacao-no-ar', '||_semConfirma.has(remoto._wid)||remoto._upd!==', '||remoto._upd!==', '39upd3 39upd4')
nucleo('grave0712-sem-regua-do-envio', 'if(minha)_baseH=minha;', 'if(false)_baseH=minha;', '39upd3 39upd4')
nucleo('grave0712-base-fora-de-ordem', 'if(ordemTx>_nBase){', 'if(true){', '39upd3 39upd4')
nucleo('grave0712-colecao-sem-campo', 'v=k=>l[k]!==b[k]?l[k]:o[k];', 'v=k=>l[k];', '39upd3 39upd4')
nucleo('grave0712-semnet-colecao-inteira', 'remotoVence===true?mergeColsG3(a,b,_baseH.__cols,true)', 'remotoVence===true?mergeColsG(b,a)', '39upd3 39upd4')
nucleo('lv39-dicionario-remoto-vence', 'const D=(a,b)=>remotoVence===true?mergeDictRaso(b,a):mergeDictRaso(a,b);', 'const D=(a,b)=>remotoVence?mergeDictRaso(b,a):mergeDictRaso(a,b);', '39upd2')
nucleo('lv39-modo-base-vira-base-pura', "remotoVence==='base'?mergePorIdBaseOuLocal(a,b):remotoVence?mergePorIdBase(a,b):mergePorId(a,b)", 'remotoVence?mergePorIdBase(a,b):mergePorId(a,b)', '39upd2')
# 13-14/10/2026 — Aparencia (temas, minhas imagens, jogos novos, testada em 2 toques, caixas translucidas): cada regra tem de ser acusada pelo nucleo (blocos 45, 46 e 47)
nucleo('apar45-imagens-off-nao-esconde', '  if(est.imagens){\n', '  if(true){\n', '45b')
nucleo('apar45-topo-ignora-liga', "if(est.topo){const id=aparEscolha(est,chave,'topo')", "if(true){const id=aparEscolha(est,chave,'topo')", '45b')
nucleo('apar45-fundo-ignora-liga', "if(est.fundo){const id=aparEscolha(est,chave,'fundo')", "if(true){const id=aparEscolha(est,chave,'fundo')", '45b')
nucleo('apar45-escuro-sem-tinta', 'ink:escuro?T.inkEsc:T.ink', 'ink:T.ink', '45b')
nucleo('apar45-escuro-op-topo-igual', 'est.opTopo*(escuro?.75:1)', 'est.opTopo*(1)', '45b')
nucleo('apar45-tom-no-escuro', 'if(!escuro&&tom&&tom.bg)', 'if(tom&&tom.bg)', '45b')
nucleo('apar45-norm-sem-clamp', 'Math.min(b,Math.max(a,Math.round(v)))', 'Math.round(v)', '45b')
nucleo('apar45-fonte-invalida-aceita', '(FONTES.some(f=>f.id===o.fonte)?o.fonte:P.fonte)', '(o.fonte||P.fonte)', '45b')   # [05/12] reapontado: migração da letra
nucleo('apar45-foco-consulta-vaza', "if(tela==='consultar'&&consJogo&&consJogo!=='todos')return consJogo;", "if(consJogo&&consJogo!=='todos')return consJogo;", '45c')
nucleo('apar45-set-nao-grava', 'aparSalva();aplicaAparencia();render();}\nfunction aparLiga', 'aplicaAparencia();render();}\nfunction aparLiga', '45e')
nucleo('apar45-modal-fundo-aceita-svg', "slot==='topo'||T.artes[k].arq", 'true', '45f')
nucleo('apar45-modal-sem-desabilitar', "${campo!=='imagens'&&!A.imagens?'disabled':''}", '', '45f')
nucleo('apar45-camada-fica-ao-desligar', "else{if(f)f.remove();b.classList.remove('comFundoTema');}", "else{b.classList.remove('comFundoTema');}", '45h')
nucleo('apar45-fonte-app-sempre-ligada', "b.classList.toggle('fonteApp',c.fonte.id!=='sistema'&&APAR.fonteEm==='app')", "b.classList.toggle('fonteApp',c.fonte.id!=='sistema')", '45h')
nucleo('apar45b-auto-sem-filtro-vira-geral', 'const f=jogoFoco();return f?temaChave(f):A.temaFixo;}', "const f=jogoFoco();return f?temaChave(f):'geral';}", '45i')
nucleo('apar45b-fixo-ignorado', "if(A.temaModo==='fixo')return A.temaFixo;", '', '45i')
nucleo('apar45b-tela-gira-a-cada-render', 'if(tela!==_temaUltTela){if(_temaUltTela)_temaTelaIdx++;_temaUltTela=tela;}', '_temaTelaIdx++;_temaUltTela=tela;', '45i')
nucleo('apar45b-tela-nunca-gira', 'if(tela!==_temaUltTela){if(_temaUltTela)_temaTelaIdx++;_temaUltTela=tela;}', '_temaUltTela=tela;', '45i')
nucleo('apar45b-tempo-janela-fixa', 'Math.floor(Date.now()/(A.temaMin*60000))', 'Math.floor(Date.now()/(30*60000))', '45i')
nucleo('apar45b-modo-invalido-aceito', 'temaModo:TEMA_MODOS.some(m=>m[0]===o.temaModo)?o.temaModo:P.temaModo', 'temaModo:o.temaModo||P.temaModo', '45j 47i')
nucleo('apar45b-altura-nao-escala', 'const f=(alt||170)/170;', 'const f=1;', '45k')
nucleo('apar45b-zoom-sem-escalar-distancias', 'a.topo.r*f*z-j.x', 'a.topo.r*f-j.x', '45k')
nucleo('apar45b-ajuste-sem-clamp', 'x:n(v.x,-300,300,0)', 'x:n(v.x,-30000,30000,0)', '45k')
nucleo('apar45b-reset-nao-apaga', "delete aj[ch+':'+slot];", '', '45k')
nucleo('apar45b-ajuste-vaza-entre-jogos', "const a=est.aj&&est.aj[chave+':'+slot];", "const a=est.aj&&(est.aj[chave+':'+slot]||est.aj['pokemon:'+slot]);", '45k')
nucleo('apar45b-fundo-com-zoom-fantasma', "pos:'calc(50% + '+j.x+'px) calc('+a.fundo.py+'% + '+j.y+'px)'", "pos:'calc(50% + '+j.x+'px) calc('+a.fundo.py+'% + '+j.x+'px)'", '45k')
# 14/10/2026 — Aparencia fase B (minhas imagens): cada regra tem de ser acusada pelo bloco 46
nucleo('meus46-meu-herda-proto', "Object.prototype.hasOwnProperty.call(MEUS,v.slice(2))", "(v.slice(2) in MEUS)", '46d')
nucleo('meus46-arte-sem-meu', "const m=aparMeu(id);return m?{rot:m.nome,url:m.url,meu:true,", "const m=null;return m?{rot:m.nome,url:m.url,meu:true,", '46d')
nucleo('meus46-fundo-py', "fundo:{py:30}}:null;}", "fundo:{py:0}}:null;}", '46d')
nucleo('meus46-topo-url-de-fabrica', "r.topo={id,tipo:'mascara',url:aparUrl(a),", "r.topo={id,tipo:'mascara',url:'temas/'+a.arq,", '46d')
nucleo('meus46-fundo-url-de-fabrica', "r.fundo={id,url:aparUrl(a),", "r.fundo={id,url:'temas/'+a.arq,", '46d')
nucleo('meus46-geom-retrato-igual-paisagem', "(ar<1?0.2:0.5)", "0.5", '46c')
nucleo('meus46-geom-largura', "Math.round(260/ar)", "Math.round(400/ar)", '46c 46d')
nucleo('meus46-geom-sem-teto', "alt=Math.min(700,Math.max(196,alt));", "alt=Math.max(196,alt);", '46c')
nucleo('meus46-nome-com-extensao', "String(n||'').replace(/\\.[A-Za-z0-9]{1,5}$/,'').replace(/[_-]+/g,' ')", "String(n||'').replace(/[_-]+/g,' ')", '46c')
nucleo('meus46-nome-sem-teto', "replace(/\\s+/g,' ').trim().slice(0,40).trim();return s||'Minha imagem';", "replace(/\\s+/g,' ').trim();return s||'Minha imagem';", '46c')
nucleo('meus46-h-sem-escape', "function aparH(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')", "function aparH(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/>/g,'&gt;')", '46c 46i 46j')
nucleo('meus46-pixels-sem-corte', "a=s<=24?0:Math.min(255,Math.round((s-24)*255/231));", "a=Math.min(255,Math.round(s));", '46b')
nucleo('meus46-pixels-fundo-escuro-cego', "escuro=(soma/qt)<110;", "escuro=false;", '46b')
nucleo('meus46-pixels-alfa-ignorado', "const temAlfa=semi>n*0.02;", "const temAlfa=false;", '46b')
nucleo('meus46-aviso-preenchido-mudo', "if(info&&info.cobertura>0.85)return", "if(info&&info.cobertura>2)return", '46b')
nucleo('meus46-aviso-vazio-mudo', "if(info&&info.cobertura<0.005)return", "if(info&&info.cobertura<-1)return", '46b')
nucleo('meus46-atribui-nao-zera-ajuste', "if(arte[k]!==v)delete aj[k];arte[k]=v;", "arte[k]=v;", '46e')
nucleo('meus46-atribui-sempre-zera-ajuste', "if(arte[k]!==v)delete aj[k];arte[k]=v;", "delete aj[k];arte[k]=v;", '46e')
nucleo('meus46-atribui-nao-grava', "APAR=aparNorm(Object.assign({},APAR,{arte:arte,aj:aj}));aparSalva();}\n/* trocar o ARQUIVO", "APAR=aparNorm(Object.assign({},APAR,{arte:arte,aj:aj}));}\n/* trocar o ARQUIVO", '46e')
nucleo('meus46-excluir-sem-perguntar', "if(!confirm('Excluir a imagem \"'+m.nome+'\"? Ela some deste aparelho.'))return;", "", '46e')
nucleo('meus46-excluir-finge', "aparDbDel(id,function(ok){if(!ok){toast('Não consegui excluir agora');return;}", "aparDbDel(id,function(ok){", '46e')
nucleo('meus46-excluir-deixa-escolha', "if(arte[k]==='u:'+id){delete arte[k];delete aj[k];}", "if(arte[k]==='u:'+id){delete aj[k];}", '46e')
nucleo('meus46-excluir-deixa-ajuste', "if(arte[k]==='u:'+id){delete arte[k];delete aj[k];}", "if(arte[k]==='u:'+id){delete arte[k];}", '46e')
nucleo('meus46-excluir-apaga-tudo', "if(arte[k]==='u:'+id){delete arte[k];delete aj[k];}", "{delete arte[k];delete aj[k];}", '46e')
nucleo('meus46-arquivo-nao-imagem-passa', "if(f.type&&f.type.indexOf('image/')!==0){", "if(false){", '46f')
nucleo('meus46-arquivo-enorme-passa', "if(f.size>APAR_MAX_ARQ){", "if(false){", '46f')
nucleo('meus46-sem-limite', "if(alvo.modo!=='trocar'&&Object.keys(MEUS).length>=APAR_MAX_IMGS){", "if(false){", '46f')
nucleo('meus46-limite-barra-troca', "if(alvo.modo!=='trocar'&&Object.keys(MEUS).length>=APAR_MAX_IMGS){", "if(Object.keys(MEUS).length>=APAR_MAX_IMGS){", '46f')
nucleo('meus46-alvo-nao-volta', "alvo=_aparAlvo;_aparAlvo={modo:'novo',id:'',slot:''};try{inp.value='';}catch(e){}", "alvo=_aparAlvo;try{inp.value='';}catch(e){}", '46f')
nucleo('meus46-campo-nao-limpa', "try{inp.value='';}catch(e){}\n  if(!f)return;", "\n  if(!f)return;", '46f')
nucleo('meus46-trocar-perde-id', "aparMeuGrava(antigo?antigo.id:'',antigo?antigo.nome:aparNomeDoArquivo(f.name),res,", "aparMeuGrava('',aparNomeDoArquivo(f.name),res,", '46f')
nucleo('meus46-nao-usa-no-espaco', "if(alvo.slot)aparAtribui(temaAtual(),alvo.slot,'u:'+id);", "", '46f')
nucleo('meus46-endereco-antigo-fica', "if(ant&&ant.url){try{URL.revokeObjectURL(ant.url);}catch(e){}}", "", '46g')
nucleo('meus46-nome-vazio-passa', ".slice(0,40)||'Minha imagem';if(nome===m.nome)return;", ".slice(0,40);if(nome===m.nome)return;", '46g')
nucleo('meus46-nome-igual-regrava', "if(nome===m.nome)return;", "", '46g')
nucleo('meus46-carga-aceita-quebrado', "if(!lista)return;\n    lista.forEach(function(r){if(r&&r.id&&r.blob){try{aparMeuEntra(r);}catch(e){}}});", "if(!lista)return;\n    lista.forEach(function(r){try{aparMeuEntra(r);}catch(e){}});", '46h')
nucleo('meus46-carga-sempre-redesenha', "if(Object.keys(APAR.arte).some(function(k){return String(APAR.arte[k]).slice(0,2)==='u:';})){", "if(true){", '46h')
nucleo('meus46-carga-nunca-redesenha', "if(Object.keys(APAR.arte).some(function(k){return String(APAR.arte[k]).slice(0,2)==='u:';})){", "if(false){", '46h')
nucleo('meus46-carga-sem-guarda', "function aparCarregaMeus(){if(typeof indexedDB==='undefined')return;", "function aparCarregaMeus(){", '46h')
nucleo('meus46-lista-nome-sem-escape', "value=\"${aparH(m.nome)}\" maxlength", "value=\"${m.nome}\" maxlength", '46i')
nucleo('meus46-opcao-nome-sem-escape', "'★ '+aparH(MEUS[id].nome)", "'★ '+MEUS[id].nome", '46i')
nucleo('meus46-lista-tamanho-errado', "kb=Math.round(kb/1024);", "kb=Math.round(kb);", '46i')
nucleo('meus46-lista-sem-marca-de-uso', "${uT?'✓ ':''}Topo", "Topo", '46i')
nucleo('meus46-listas-sem-minhas', ".concat(aparMeusIds().map(id=>['u:'+id,'★ '+aparH(MEUS[id].nome)]));", ";", '46i')
nucleo('meus46-modal-sem-campo-de-arquivo', "Fechar</button></div>${APAR_ARQ_INPUT}", "Fechar</button></div>", '46i')
nucleo('meus46-botao-trocar-sem-alvo', "onclick=\"aparAlvo('trocar','${id}','')\"", "onclick=\"aparAlvo('novo','','')\"", '46i')
nucleo('meus46-engrenagem-abre-outra-coisa', "<button class=\"ttAj ttCfg\" onclick=\"abrirAparencia()\"", "<button class=\"ttAj ttCfg\" onclick=\"abrirEnquadrar()\"", '46j')
nucleo('meus46-folha-intensidade-do-topo-no-fundo', "const campo=s==='topo'?'opTopo':'opFundo',lim=s==='topo'?[10,100]:[0,40];", "const campo='opTopo',lim=[10,100];", '46j')
nucleo('meus46-folha-alvo-fixo', "aparAlvo('novo','','${s}')", "aparAlvo('novo','','topo')", '46j')
nucleo('meus46-folha-meu-vira-fixo', "svg=!!(art&&!art.arq&&!art.url)", "svg=!!(art&&!art.arq)", '46j')
nucleo('meus46-folha-sem-campo-de-arquivo', "Pronto</button></div>${APAR_ARQ_INPUT}", "Pronto</button></div>", '46j')
nucleo('meus46-folha-sem-nome-da-imagem', "Imagem do ${s}: <b>${art?aparH(art.rot):'nenhuma'}</b>", "Imagem do ${s}", '46j')
# --- reforco v3.1 (duas janelas, limite na gravacao, persistencia, enquadramento orfao, faixa sem render completo)
nucleo('meus46-atualiza-ressuscita', "rq.onsuccess=function(){const r=rq.result;if(!r)return;novo=fn(r)||r;st.put(novo);};", "rq.onsuccess=function(){const r=rq.result||{id:id};novo=fn(r)||r;st.put(novo);};", '46m')
nucleo('meus46-adiciona-sem-limite', "c.onsuccess=function(){if(c.result>=max){cheio=true;return;}st.put(reg);};", "c.onsuccess=function(){st.put(reg);};", '46m')
nucleo('meus46-conexao-errada', "db.onversionchange=function(){try{db.close();}catch(e){}if(_aparDb===db)_aparDb=null;};", "db.onversionchange=function(){try{_aparDb.close();}catch(e){}_aparDb=null;};", '46m')
nucleo('meus46-nome-regrava-o-arquivo', "aparDbAtualiza(id,function(r){r.nome=nome;return r;},", "aparDbAtualiza(id,function(r){return {id:r.id,nome:nome};},", '46g')
nucleo('meus46-sumiu-sem-aviso', "if(motivo==='sumiu'){aparSincronizaMeus();toast('Essa imagem foi excluída em outra janela');}", "if(motivo==='sumiu'){aparSincronizaMeus();}", '46f 46g 46l')
nucleo('meus46-sumiu-sem-sincronizar', "if(motivo==='sumiu'){aparSincronizaMeus();toast('Essa imagem foi excluída em outra janela');}", "if(motivo==='sumiu'){toast('Essa imagem foi excluída em outra janela');}", '46f 46g 46l')
nucleo('meus46-limite-sem-aviso-proprio', "else if(motivo==='limite')toast('Limite de '+APAR_MAX_IMGS+' imagens — exclua alguma antes');else toast(padrao);}", "else toast(padrao);}", '46f')
nucleo('meus46-excluir-nao-avisa-outras', "aparSalva();aparAvisaOutras();aplicaAparencia();render();aparRefazTela();toast('Imagem excluída ✓');", "aparSalva();aplicaAparencia();render();aparRefazTela();toast('Imagem excluída ✓');", '46l')
nucleo('meus46-persistir-nunca', "aparAvisaOutras();aparPedePersistir();cb(true,id);", "aparAvisaOutras();cb(true,id);", '46f')
nucleo('meus46-persistir-sempre', "if(!_aparPersist&&navigator.storage&&navigator.storage.persist){_aparPersist=true;navigator.storage.persist();}", "if(navigator.storage&&navigator.storage.persist){navigator.storage.persist();}", '46f')
nucleo('meus46-aj-orfao-vaza', "if(typeof e==='string'&&e.slice(0,2)==='u:'&&!aparMeu(e))return {x:0,y:0,z:100};const a=est.aj", "const a=est.aj", '46k')
nucleo('meus46-storage-ignora-chave', "if(!e||e.key!==APAR_KEY)return;", "if(!e)return;", '46k')
nucleo('meus46-storage-nao-adota', "APAR=aparNorm(n);aplicaAparencia();aparRefazFaixa();aparRefazTela();}", "aplicaAparencia();aparRefazFaixa();aparRefazTela();}", '46k')
nucleo('meus46-storage-json-ruim-derruba', "try{n=JSON.parse(e.newValue||'{}');}catch(x){}", "n=JSON.parse(e.newValue||'{}');", '46k')
nucleo('meus46-faixa-sempre-render', "if(h){e.outerHTML=h;return;}", "if(false){e.outerHTML=h;return;}", '46k')
nucleo('meus46-faixa-apaga-formulario', "if(typeof lancarTemRascunho==='function'&&lancarTemRascunho())return;try{render();}catch(x){}}", "try{render();}catch(x){}}", '46k')
nucleo('meus46-sincroniza-nao-libera-url', "Object.keys(MEUS).forEach(function(k){try{URL.revokeObjectURL(MEUS[k].url);}catch(e){}});MEUS={};", "MEUS={};", '46k')
nucleo('meus46-sincroniza-soma', "Object.keys(MEUS).forEach(function(k){try{URL.revokeObjectURL(MEUS[k].url);}catch(e){}});MEUS={};", "Object.keys(MEUS).forEach(function(k){try{URL.revokeObjectURL(MEUS[k].url);}catch(e){}});", '46k')
nucleo('meus46-sincroniza-zera-se-falha', "aparDbTodos(function(lista){if(!lista)return;\n    Object.keys(MEUS).forEach", "aparDbTodos(function(lista){lista=lista||[];\n    Object.keys(MEUS).forEach", '46k')
nucleo('meus46-carga-redesenha-tudo', "{aplicaAparencia();aparRefazFaixa();}});}", "{aplicaAparencia();try{render();}catch(e){}}});}", '46k')
nucleo('meus46-inverte-dois-toques', "if(!m||_aparTrab)return;_aparTrab=true;toast('Invertendo…');", "if(!m)return;_aparTrab=true;toast('Invertendo…');", '46l')
nucleo('meus46-inverte-trava-eterna', "function(ok,motivo){_aparTrab=false;if(!ok){aparFalhou(motivo,'Não consegui guardar agora');return;}", "function(ok,motivo){if(!ok){aparFalhou(motivo,'Não consegui guardar agora');return;}", '46l')
nucleo('meus46-inverte-falha-trava', "if(err||!res){_aparTrab=false;toast(err&&err.message==='grande'", "if(err||!res){toast(err&&err.message==='grande'", '46l')
nucleo('meus46-heic-sem-dica', " — se for HEIC (iPhone), salve como JPG", "", '46f')
nucleo('meus46-grande-sem-aviso-proprio', "toast(err&&err.message==='grande'?'Imagem grande demais (mais de 50 megapixels)", "toast(false?'Imagem grande demais (mais de 50 megapixels)", '46f')
nucleo('meus46-troca-vira-nova', "  if(idEx){/* trocar o arquivo", "  if(false){/* trocar o arquivo", '46f 46g')
nucleo('meus46-ordem-perdida', "function(r){r.blob=res.blob;r.w=res.w;r.h=res.h;return r;}", "function(r){return {id:r.id,nome:r.nome,blob:res.blob,w:res.w,h:res.h,em:Date.now()};}", '46f 46g')
nucleo('meus46-guardar-falho-entra', "aparDbAdiciona(reg,APAR_MAX_IMGS,function(ok,motivo){if(!ok){cb(false,motivo);return;}try{aparMeuEntra(reg);}", "aparDbAdiciona(reg,APAR_MAX_IMGS,function(ok,motivo){try{aparMeuEntra(reg);}", '46f 46g')
nucleo('meus46-nome-antes-de-gravar', "function(ok,r){if(!ok){aparFalhou(r,'Não consegui renomear agora');return;}m.nome=nome;aparAvisaOutras();", "function(ok,r){m.nome=nome;if(!ok){aparFalhou(r,'Não consegui renomear agora');return;}aparAvisaOutras();", '46g')
nucleo('meus46-adiciona-nao-avisa-outras', "aparAvisaOutras();aparPedePersistir();", "aparPedePersistir();", '46f')
nucleo('meus46-troca-nao-avisa-outras', "aparAvisaOutras();cb(true,idEx);", "cb(true,idEx);", '46f')
nucleo('meus46-renomear-nao-avisa-outras', "m.nome=nome;aparAvisaOutras();aparRefazTela();", "m.nome=nome;aparRefazTela();", '46g')
# --- reforco v3.2 (conversor sem "inverter" morto, imagem colorida, enquadramento por imagem, ordem das telas, portas com hasOwnProperty, conexao do banco)
nucleo('meus46-inverte-alfa-nao-inverte', "for(let i=3;i<d.length;i+=4)d[i]=255-d[i];return d;}", "for(let i=3;i<d.length;i+=4)d[i]=d[i];return d;}", '46b')
nucleo('meus46-inverte-alfa-mexe-na-cor', "for(let i=3;i<d.length;i+=4)d[i]=255-d[i];return d;}", "for(let i=3;i<d.length;i+=4){d[i]=255-d[i];d[i-3]=255;}return d;}", '46b')
nucleo('meus46-colorida-nunca', "const colorida=cobre>0&&cor/cobre>0.25;", "const colorida=false;", '46b')
nucleo('meus46-colorida-sempre', "const colorida=cobre>0&&cor/cobre>0.25;", "const colorida=true;", '46b')
nucleo('meus46-colorida-tudo', "Math.max(r,gg,b)-Math.min(r,gg,b)>60", "Math.max(r,gg,b)-Math.min(r,gg,b)>=0", '46b')
nucleo('meus46-aviso-colorida-sugere-inverter', "Funciona melhor com traço escuro em fundo branco'", "Tente o botão Inverter'", '46b')
nucleo('meus46-aviso-colorida-mudo', "if(info&&info.colorida)return 'A imagem tem muita cor", "if(false)return 'A imagem tem muita cor", '46b')
nucleo('meus46-pixels-cor-fica', "    d[p]=0;d[p+1]=0;d[p+2]=0;d[p+3]=a;}", "    d[p+3]=a;}", '46b')
nucleo('meus46-usa-no-tema-errado', "function aparMeuUsa(id,slot){if(!aparMeu('u:'+id))return;aparAtribui(temaAtual(),slot,'u:'+id);", "function aparMeuUsa(id,slot){if(!aparMeu('u:'+id))return;aparAtribui('pokemon',slot,'u:'+id);", '46g')
nucleo('meus46-trocar-nao-zera-ajuste', "if(antigo)aparZeraAj(antigo.id);", "", '46n')
nucleo('meus46-zera-ajuste-de-todas', "if(APAR.arte[k]==='u:'+id&&aj[k]){delete aj[k];mudou=true;}", "if(aj[k]){delete aj[k];mudou=true;}", '46n')
nucleo('meus46-porta-nome-herdado', "function aparMeuNome(id,v){const m=aparMeu('u:'+id);", "function aparMeuNome(id,v){const m=MEUS[id];", '46n')
nucleo('meus46-porta-inverte-herdado', "function aparMeuInverte(id){const m=aparMeu('u:'+id);", "function aparMeuInverte(id){const m=MEUS[id];", '46n')
nucleo('meus46-porta-usa-herdado', "function aparMeuUsa(id,slot){if(!aparMeu('u:'+id))return;", "function aparMeuUsa(id,slot){if(!MEUS[id])return;", '46n')
nucleo('meus46-porta-exclui-herdado', "function aparMeuExcluir(id){const m=aparMeu('u:'+id);", "function aparMeuExcluir(id){const m=MEUS[id];", '46n')
nucleo('meus46-adicionar-abaixo-da-lista', "</div><div class=\"acoes\" style=\"margin-top:8px\"><label class=\"btn\" for=\"aparFile\" onclick=\"aparAlvo('novo','','')\" title=\"Escolher um arquivo de imagem deste aparelho\">+ Adicionar imagem</label></div>${lin}`;}", "</div>${lin}<div class=\"acoes\" style=\"margin-top:8px\"><label class=\"btn\" for=\"aparFile\" onclick=\"aparAlvo('novo','','')\" title=\"Escolher um arquivo de imagem deste aparelho\">+ Adicionar imagem</label></div>`;}", '46n')
nucleo('meus46-texto-limite-promete-foto', "imagem colorida vira uma silhueta de uma cor só e pode ficar estranha. A imagem usa", "foto também funciona. A imagem usa", '46n')
nucleo('meus46-texto-original-guardado', "só a versão convertida (o original não é guardado); se você limpar os dados do navegador, elas somem. ${ids.length}", "e o original também. ${ids.length}", '46n')
nucleo('meus46-gravacao-falha-conexao-fica', "tx.oncomplete=function(){cb(!cheio,cheio?'limite':null);};tx.onerror=tx.onabort=function(){_aparDb=null;cb(false,'erro');};", "tx.oncomplete=function(){cb(!cheio,cheio?'limite':null);};tx.onerror=tx.onabort=function(){cb(false,'erro');};", '46n')
nucleo('meus46-onclose-esquecida', "db.onclose=function(){if(_aparDb===db)_aparDb=null;};", "", '46n')
# --- v4 (14/10/2026): jogos novos, testada em 2 toques, caixas translucidas; troca das sabotagens antigas cujo texto mudou
nucleo('apar45-chave-sem-acento', "function aparNormaliza(s){return String(s==null?'':s).toLowerCase().normalize('NFD')", "function aparNormaliza(s){return String(s==null?'':s).toLowerCase()", '45c 47b')
nucleo('apar45-escolha-vazia-vira-padrao', "return (v===''||Object.prototype.hasOwnProperty.call(T.artes,v)||aparMeu(v))?v:T.padrao[slot];", "return (Object.prototype.hasOwnProperty.call(T.artes,v)||aparMeu(v))?v:T.padrao[slot];", '45d')
nucleo('apar45-reset-nao-grava', "function aparReset(){APAR=aparNorm({jogos:APAR.jogos});aparSalva();", "function aparReset(){APAR=aparNorm({jogos:APAR.jogos});", '45e')
nucleo('apar45b-botao-ativo-sempre', "return aparBolinha(auto?'on':'','',", "return aparBolinha('on','',", '45j')
nucleo('apar45b-faixa-so-pokemon', "+aparChaves(A).map(function(k){const T=aparTemaDe(A,k);return aparBolinha(", "+aparChaves(A).slice(1).map(function(k){const T=aparTemaDe(A,k);return aparBolinha(", '45j 47f')
nucleo('meus46-escolha-ignora-meu', "return (v===''||Object.prototype.hasOwnProperty.call(T.artes,v)||aparMeu(v))?v:T.padrao[slot];", "return (v===''||Object.prototype.hasOwnProperty.call(T.artes,v))?v:T.padrao[slot];", '46d')
nucleo('meus46-restaurar-titulo', "(seus jogos e suas imagens continuam guardados)", "", '46n')
# jogos criados: normalizacao
nucleo('jogos47-chave-qualquer', "||!/^x[a-z0-9]{1,14}$/.test(k)||!d||typeof d!=='object')return;", "||!d||typeof d!=='object')return;", '47b')
nucleo('jogos47-sem-limite', "if(Object.keys(jogos).length>=APAR_MAX_JOGOS||!/^x", "if(!/^x", '47b')
nucleo('jogos47-nome-sem-trim', "const nome=String(d.nome==null?'':d.nome).replace(/\\s+/g,' ').trim().slice(0,24);if(!nome)return;", "const nome=String(d.nome==null?'':d.nome).slice(0,24);if(!nome)return;", '47b')
nucleo('jogos47-nome-sem-corte', ".replace(/\\s+/g,' ').trim().slice(0,24);if(!nome)return;", ".replace(/\\s+/g,' ').trim();if(!nome)return;", '47b')
nucleo('jogos47-cor-invalida-passa', "cor:/^#[0-9a-fA-F]{6}$/.test(String(d.cor))?String(d.cor).toLowerCase():APAR_COR_PADRAO};});", "cor:String(d.cor)};});", '47b')
nucleo('jogos47-chaves-so-de-fabrica', "const chavesOk=aparChaves({jogos:jogos});", "const chavesOk=Object.keys(TEMAS);", '47b')
nucleo('jogos47-caixa-sem-teto', "trPainel:n(o.trPainel,0,80,P.trPainel)", "trPainel:n(o.trPainel,0,800,P.trPainel)", '47b')
nucleo('jogos47-caixa-outras-usa-painel', "trOutras:n(o.trOutras,0,80,P.trOutras)", "trOutras:n(o.trPainel,0,80,P.trOutras)", '47b 47g')
# cores
nucleo('jogos47-cinza-tingido', "const S1=d>0?Math.min(100,Math.max(25,Math.round(S*100))):0;", "const S1=Math.min(100,Math.max(25,Math.round(S*100)));", '47b')
nucleo('jogos47-tinta-clara', "ink:aparHsl(H,S1*0.8,22)", "ink:aparHsl(H,S1*0.8,92)", '47b')
nucleo('jogos47-hsl-rgb-trocado', "return '#'+x(f(0))+x(f(8))+x(f(4));", "return '#'+x(f(4))+x(f(8))+x(f(0));", '47b')
# catalogo
nucleo('jogos47-chaves-sem-criados', ".concat(Object.keys((est&&est.jogos)||{})).concat('geral');}", ".concat('geral');}", '47c')
nucleo('jogos47-geral-no-meio', ".concat(Object.keys((est&&est.jogos)||{})).concat('geral');}", ".concat('geral').concat(Object.keys((est&&est.jogos)||{}));}", '47c')
nucleo('jogos47-rota-com-geral', "function aparRota(est){return aparChaves(est).filter(function(k){return k!=='geral';});}", "function aparRota(est){return aparChaves(est);}", '47c')
nucleo('jogos47-tema-de-herdado', "if(Object.prototype.hasOwnProperty.call(TEMAS,chave))return TEMAS[chave];", "if(chave in TEMAS)return TEMAS[chave];", '47c')
nucleo('jogos47-tema-jogo-herdado', "return (J&&Object.prototype.hasOwnProperty.call(J,chave))?aparTemaUsuario(chave,J[chave]):null;}", "return (J&&J[chave])?aparTemaUsuario(chave,J[chave]):null;}", '47c')
nucleo('jogos47-tema-usuario-com-arte', "artes:{},padrao:{topo:'',fundo:''},casa:[aparNormaliza(d.nome)],usuario:true};}", "artes:{},padrao:{topo:'meu',fundo:''},casa:[aparNormaliza(d.nome)],usuario:true};}", '47c')
nucleo('jogos47-criado-exato-nao-ganha', "if(aparNormaliza(J[js[i]].nome)===s)return js[i];}", "}", '47c 47i')
nucleo('jogos47-fabrica-so-exato', "(TEMAS[ks[i]].casa||[]).some(bate)", "(TEMAS[ks[i]].casa||[]).some(function(c){return s===c;})", '45c 47c')
nucleo('jogos47-rota-fixa-no-tempo', "if(A.temaModo==='tempo'){const R=aparRota(A);return R[", "if(A.temaModo==='tempo'){const R=['pokemon','onepiece','dragonball','yugioh'];return R[", '47c')
# testada e grade
nucleo('jogos47-grade-sempre', "${A.temaModo!=='auto'?temaGradeHTML():''}", "${temaGradeHTML()}", '45j')
nucleo('jogos47-grade-nunca', "${A.temaModo!=='auto'?temaGradeHTML():''}", "", '45j')
nucleo('jogos47-sem-bolinha-editar', "+aparBolinha('','','Editar este tema: imagem, intensidade, posição e transparência das caixas',\"abrirEnquadrar()\",'✥');}", ";}", '45j 46j')
nucleo('jogos47-legenda-vazia', "if(A.temaModo==='auto')return 'Padrão ligado: o tema segue o jogo filtrado';", "if(A.temaModo==='auto')return '';", '45j')
nucleo('jogos47-legenda-sem-nome', "'Padrão desligado: tema fixo'+(T?' · '+T.rot:'')", "'Padrão desligado: tema fixo'", '47f')
nucleo('jogos47-faixa-sem-letra', "const arte=!c.topo?`<div class=\"ttLetra\"", "const arte=!c.topo?`<div class=\"ttX\"", '47f')
nucleo('jogos47-faixa-some-sem-imagem', "const alt=aparAltBanner(),c=aparenciaCSS(A,temaAtual(),aparEscuro(),alt);\n", "const alt=aparAltBanner(),c=aparenciaCSS(A,temaAtual(),aparEscuro(),alt);if(!c.topo)return '';\n", '47f')
nucleo('jogos47-faixa-ignora-imagens-off', "if(!A.imagens||!A.topo)return '';", "if(!A.topo)return '';", '45g 47f')
nucleo('jogos47-faixa-nome-sem-escape', ">${aparH(c.rot)}</b>", ">${c.rot}</b>", '47f')   # [05/12] reapontado: o <b> ganhou atributos
nucleo('jogos47-grade-letra-sem-escape', "`aparTema('${k}')`,aparH(T.letra));}).join('')", "`aparTema('${k}')`,T.letra);}).join('')", '47f')
nucleo('jogos47-grade-sem-criados', "+aparChaves(A).map(function(k){const T=aparTemaDe(A,k);return aparBolinha(", "+Object.keys(TEMAS).map(function(k){const T=aparTemaDe(A,k);return aparBolinha(", '47f')
nucleo('jogos47-bolinha-escura-no-escuro', "function aparCorBolinha(T){return aparEscuro()?T.inkEsc:T.ink;}", "function aparCorBolinha(T){return T.ink;}", '47f')
nucleo('jogos47-grade-sem-mais', "\"abrirJogoEditor('','')\",'+')", "\"aparModo('auto')\",'+')", '45j')
# tela de Aparencia
nucleo('jogos47-chip-mais-sem-rotulo', "title=\"Novo jogo (ex.: Lorcana, Naruto, Magic)\" aria-label=\"Novo jogo\"", "title=\"Novo jogo (ex.: Lorcana, Naruto, Magic)\" aria-label=\"X\"", '45f')
nucleo('jogos47-painel-edita-fabrica', "${T.usuario?`<button class=\"btn g\" onclick=\"abrirJogoEditor(", "${true?`<button class=\"btn g\" onclick=\"abrirJogoEditor(", '45f')
nucleo('jogos47-painel-aberto-sempre', "const selJ=(_aparJogoSel&&aparTemaDe(A,_aparJogoSel))?_aparJogoSel:'';", "const selJ=(_aparJogoSel&&aparTemaDe(A,_aparJogoSel))?_aparJogoSel:'pokemon';", '45f')
nucleo('jogos47-escolhe-nao-alterna', "_aparJogoSel=(_aparJogoSel===k?'':k);", "_aparJogoSel=k;", '47e')
nucleo('jogos47-escolhe-lista-sem-criados', "const chipsJ=aparChaves(A).map(", "const chipsJ=Object.keys(TEMAS).map(", '47f')
# criar / editar / excluir
nucleo('jogos47-salva-sem-nome', "if(!nome){toast('Escreva o nome do jogo');return;}", "", '47e')
nucleo('jogos47-salva-sem-limite', "if(!id&&Object.keys(APAR.jogos).length>=APAR_MAX_JOGOS){toast('Limite de '+APAR_MAX_JOGOS+' jogos criados — exclua algum antes');return;}", "", '47e')
nucleo('jogos47-salva-troca-chave', "k=id||('x'+Date.now().toString(36)", "k=('x'+Date.now().toString(36)", '47e')
nucleo('jogos47-exclui-sem-perguntar', "  if(!confirm('Excluir o jogo \"'+d.nome+'\"? A faixa e as cores dele somem deste aparelho (as imagens que você enviou continuam guardadas).'))return;\n", "", '47e')
nucleo('jogos47-exclui-deixa-painel', "if(_aparJogoSel===id)_aparJogoSel='';", "", '47e')
nucleo('jogos47-reset-apaga-jogos', "function aparReset(){APAR=aparNorm({jogos:APAR.jogos});", "function aparReset(){APAR=aparNorm({});", '47e')
nucleo('jogos47-editor-sem-excluir', "${id?`<button class=\"btn g\" onclick=\"aparJogoExclui('${id}')\"", "${false?`<button class=\"btn g\" onclick=\"aparJogoExclui('${id}')\"", '47e')
nucleo('jogos47-aparset-jogos', "||campo==='jogos')return;", ")return;", '47e')
# caixas translucidas
nucleo('caixas47-sem-variavel', "root.style.setProperty('--caixa',(100-(tela==='painel'?APAR.trPainel:APAR.trOutras))+'%');", "root.style.setProperty('--caixa','90%');", '47g')
nucleo('caixas47-so-painel', "(100-(tela==='painel'?APAR.trPainel:APAR.trOutras))", "(100-APAR.trPainel)", '47g')
nucleo('caixas47-invertida', "(100-(tela==='painel'?APAR.trPainel:APAR.trOutras))+'%'", "((tela==='painel'?APAR.trPainel:APAR.trOutras))+'%'", '47g')
nucleo('caixas47-num-so-imagem', "if(['opTopo','opFundo','trPainel','trOutras'].indexOf(campo)<0)return;", "if(['opTopo','opFundo'].indexOf(campo)<0)return;", '47g')
nucleo('caixas47-folha-fixa-no-painel', "const campoCx=tela==='painel'?'trPainel':'trOutras',", "const campoCx='trPainel',", '47g')
nucleo('caixas47-folha-sem-caixa', "    ${rngCx}\n", "", '47g')
nucleo('caixas47-aparencia-sem-painel', "'Transparência das caixas do Painel'", "'Caixas'", '47g')
nucleo('caixas47-aparencia-sem-outras', "'Transparência das caixas das demais telas'", "'Outras'", '47g')
# --- rodada de correcao do revisor (14/10): padrao lembra o tema sem filtro, criar recusa nome de fabrica, painel so reabre mantendo, folha com editar/excluir e sem controles mudos, atalhos no alto
nucleo('jogos47-salva-nao-abre-painel', "if(novo&&_aparJogoVolta==='apar')_aparJogoSel=k;", "", '47e')
nucleo('jogos47-salva-abre-painel-da-testada', "if(novo&&_aparJogoVolta==='apar')_aparJogoSel=k;", "if(novo)_aparJogoSel=k;", '47e')
nucleo('jogos47-salva-nao-grava', "aparSalva();fecharModal();aplicaAparencia();render();if(_aparJogoVolta==='apar')abrirAparencia(true);\n  toast(novo?", "fecharModal();aplicaAparencia();render();if(_aparJogoVolta==='apar')abrirAparencia(true);\n  toast(novo?", '47e')
nucleo('jogos47-salva-volta-sempre', "if(_aparJogoVolta==='apar')abrirAparencia(true);\n  toast(novo?", "abrirAparencia(true);\n  toast(novo?", '47e')
nucleo('jogos47-cancela-volta-sempre', "function aparJogoCancela(){fecharModal();if(_aparJogoVolta==='apar')abrirAparencia(true);}", "function aparJogoCancela(){fecharModal();abrirAparencia(true);}", '47e')
nucleo('jogos47-salva-aceita-nome-de-fabrica', "const fab=temaChave(nome,{jogos:{}});if(fab!=='geral'){toast('Esse nome já tem tema pronto ('+aparTemaDe(APAR,fab).rot+')');return;}", "", '47e')
nucleo('jogos47-fabrica-depois-do-criado', "  for(let i=0;i<ks.length;i++){if(ks[i]!=='geral'&&(TEMAS[ks[i]].casa||[]).some(bate))return ks[i];}\n  for(let i=0;i<js.length;i++){if(aparNormaliza(J[js[i]].nome)===s)return js[i];}", "  for(let i=0;i<js.length;i++){if(aparNormaliza(J[js[i]].nome)===s)return js[i];}\n  for(let i=0;i<ks.length;i++){if(ks[i]!=='geral'&&(TEMAS[ks[i]].casa||[]).some(bate))return ks[i];}", '47c')
nucleo('jogos47-abrir-sempre-mantem', "if(manter!==true)_aparJogoSel='';", "", '45f 47h')
nucleo('jogos47-redesenho-fecha-painel', "fecharModal();abrirAparencia(true);try{const n=document.querySelector('#modal > div');if(n)n.scrollTop=y;}catch(e){}}", "fecharModal();abrirAparencia();try{const n=document.querySelector('#modal > div');if(n)n.scrollTop=y;}catch(e){}}", '47h')
nucleo('jogos47-atalho-sem-novo-jogo', ">+ Novo jogo</button>", ">+ N</button>", '47h')
nucleo('jogos47-atalho-sem-editar-tema', ">✥ Editar o tema atual</button>", ">✥ E</button>", '47h')
nucleo('jogos47-folha-sem-editar-jogo', "const doJogo=T.usuario?", "const doJogo=false?", '47h')
nucleo('jogos47-folha-fabrica-edita', "const doJogo=T.usuario?", "const doJogo=true?", '47h')
nucleo('jogos47-folha-controles-mudos', "const posicao=sem?`", "const posicao=false?`", '47h')
nucleo('jogos47-folha-baixa', "max-height:54vh;overflow:auto;box-shadow", "max-height:46vh;overflow:auto;box-shadow", '47h')
nucleo('meus46-folha-texto-alcance', "Posição e zoom: só deste jogo. Intensidade e caixas: de todos os jogos. Tudo só neste aparelho.", "Vale só para este jogo, neste aparelho.", '46n 47h')
# --- rodada 3 (14/10, revisor sobre a v4): UMA porta para o modo/tema, migracao de jogo criado que virou de fabrica, folha sem controle mudo, aviso de letra, casa estreita, nome curto, jogo excluido em outra janela
nucleo('apar45b-toque-nao-fixa', r'''aparModoPara('fixo',chave);}''', r'''}''', '45j 47i')
nucleo('apar45b-modo-nao-grava', r'''aparModoPatch(APAR,modo,fixo)));aparSalva();aplicaAparencia();render();}''', r'''aparModoPatch(APAR,modo,fixo)));aplicaAparencia();render();}''', '45j 47i')
nucleo('jogos47-casa-dragon-sumiu', r'''casa:['dragon ball','dragonball','dragon-ball']''', r'''casa:[]''', '45c 47c')
nucleo('jogos47-casa-dragon-larga', r'''casa:['dragon ball','dragonball','dragon-ball']''', r'''casa:['dragon']''', '47i')
nucleo('jogos47-casa-yu-larga', r'''casa:['yu-gi','yu gi','yugi']''', r'''casa:['^yu','yugi']''', '47i')
nucleo('jogos47-casa-yu-curta-demais', r'''casa:['yu-gi','yu gi','yugi']''', r'''casa:['yugi']''', '47i')
nucleo('jogos47-salva-duplicado-passa', r'''if(aparChaves(APAR).some(function(k){return k!==id&&aparNormaliza(aparTemaDe(APAR,k).rot)===n;})){toast('Já existe um jogo com esse nome');return;}''', r'''''', '47e')
nucleo('jogos47-salva-duplicado-consigo', r'''return k!==id&&aparNormaliza(''', r'''return aparNormaliza(''', '47e')
nucleo('jogos47-salva-geral-passa', r'''return k!==id&&aparNormaliza(''', r'''return k!=='geral'&&k!==id&&aparNormaliza(''', '47i')
nucleo('jogos47-salva-nao-usa-tema', r'''novo?aparModoPatch(APAR,'fixo',k):{}''', r'''{}''', '47e')
nucleo('jogos47-salva-nao-lembra-sem-filtro', r'''novo?aparModoPatch(APAR,'fixo',k):{}''', r'''novo?{temaModo:'fixo',temaFixo:k}:{}''', '47i')
nucleo('jogos47-ajustar-nao-fixa', r'''function aparJogoAjustar(k){if(!aparTemaDe(APAR,k))return;aparModoPara('fixo',k);abrirEnquadrar('topo');}''', r'''function aparJogoAjustar(k){if(!aparTemaDe(APAR,k))return;abrirEnquadrar('topo');}''', '47e')
nucleo('jogos47-ajustar-perde-sem-filtro', r'''function aparJogoAjustar(k){if(!aparTemaDe(APAR,k))return;aparModoPara('fixo',k);abrirEnquadrar('topo');}''', r'''function aparJogoAjustar(k){if(!aparTemaDe(APAR,k))return;APAR=aparNorm(Object.assign({},APAR,{temaModo:'fixo',temaFixo:k}));aparSalva();aplicaAparencia();render();abrirEnquadrar('topo');}''', '47i')
nucleo('jogos47-editor-nome-sem-escape', r'''value="${aparH(nome)}" oninput=''', r'''value="${nome}" oninput=''', '47e')
nucleo('jogos47-padrao-nao-fixa-tema', r'''p.temaFixo=fixo||temaAtual();}''', r'''p.temaFixo=fixo||A.temaFixo;}''', '47c 47i')
nucleo('jogos47-padrao-nao-lembra', r'''p.padraoSem=A.temaFixo;p.temaFixo=fixo||temaAtual();''', r'''p.temaFixo=fixo||temaAtual();''', '47c 47i')
nucleo('jogos47-padrao-nao-devolve', r'''p.temaFixo=A.padraoSem||A.temaFixo;p.padraoSem='';''', r'''p.padraoSem='';''', '47c 47i')
nucleo('jogos47-padrao-nunca-liga', r'''function aparPadrao(){aparModoPara(APAR.temaModo==='auto'?'fixo':'auto');}''', r'''function aparPadrao(){aparModoPara('fixo');}''', '45j 47c')
nucleo('jogos47-padraosem-descartado', r'''padraoSem:chavesOk.includes(trad(o.padraoSem))?trad(o.padraoSem):'',''', r'''padraoSem:'',''', '47c')
nucleo('jogos47-folha-intensidade-muda', r'''${desl?'':(sem?'':rngOp)}''', r'''${rngOp}''', '47h')
nucleo('meus46-folha-sem-intensidade', r'''${desl?'':(sem?'':rngOp)}''', r'''''', '46j')
nucleo('r3-porta-lista-modo', r'''if(campo==='temaModo'){aparModoPara(v);return;}''', r'''''', '47i')
nucleo('r3-grade-sem-porta', r'''aparModoPara('fixo',chave);}''', r'''APAR=aparNorm(Object.assign({},APAR,{temaModo:'fixo',temaFixo:chave}));aparSalva();aplicaAparencia();render();}''', '47i')
nucleo('r3-bolinha-modo-sem-porta', r'''function aparModo(modo){aparModoPara(modo);}''', r'''function aparModo(modo){APAR=aparNorm(Object.assign({},APAR,{temaModo:modo}));aparSalva();aplicaAparencia();render();}''', '47i')
nucleo('r3-modo-invalido-passa', r'''modo=APAR_PADRAO.temaModo;const sai=''', r'''return {};const sai=''', '45j 47i')
nucleo('r3-sai-sempre', r'''sai=A.temaModo==='auto'&&modo!=='auto',''', r'''sai=modo!=='auto',''', '47i')
nucleo('r3-fixo-explicito-ignorado', r'''else if(fixo)p.temaFixo=fixo;''', r'''''', '47i')
nucleo('r3-saida-ignora-fixo', r'''p.temaFixo=fixo||temaAtual();''', r'''p.temaFixo=temaAtual();''', '47i')
nucleo('r3-migra-nao-remove', r'''if(f!=='geral'){mig[k]=f;delete jogos[k];}''', r'''if(f!=='geral'){mig[k]=f;}''', '47i')
nucleo('r3-migra-fixo-nao-traduz', r'''temaFixo:chavesOk.includes(trad(o.temaFixo))?trad(o.temaFixo):''', r'''temaFixo:chavesOk.includes(o.temaFixo)?o.temaFixo:''', '47i')
nucleo('r3-fixo-excluido-nao-usa-lembrado', r''':(chavesOk.includes(trad(o.padraoSem))?trad(o.padraoSem):P.temaFixo),''', r''':P.temaFixo,''', '47i')
nucleo('r3-padraosem-nao-traduz', r'''padraoSem:chavesOk.includes(trad(o.padraoSem))?trad(o.padraoSem):'',''', r'''padraoSem:chavesOk.includes(o.padraoSem)?o.padraoSem:'',''', '47i')
nucleo('r3-salva-ressuscita', r'''if(id&&!(APAR.jogos&&Object.prototype.hasOwnProperty.call(APAR.jogos,id))){fecharModal();if(_aparJogoVolta==='apar')abrirAparencia(true);toast('Esse jogo foi excluído em outra janela — nada foi salvo');return;}''', r'''''', '47i')
nucleo('r3-letra-a-sem-aviso', r'''if(L==='A')return 'A letra A é a do botão do padrão na testada — use outra para não confundir.';''', r'''''', '47i')
nucleo('r3-letra-repetida-sem-aviso', r'''return outro?'A letra '+L+' já é a bolinha de '+aparTemaDe(est,outro).rot+' — use outra para não confundir.':'';}''', r'''return '';}''', '47i')
nucleo('r3-letra-propria-avisa', r'''k!=='geral'&&k!==id;}).find(''', r'''k!=='geral';}).find(''', '47i')
nucleo('r3-letra-vazia-sem-inicial', r'''||Array.from(String(nome||'').trim().toUpperCase())[0]||'';''', r'''||'';''', '47i')
nucleo('r3-hint-nao-escreve', r'''if(av)av.textContent=aparLetraAviso(APAR,g('aparJ_letra'),g('aparJ_nome'),id);''', r'''''', '47i')
nucleo('r3-editor-sem-aviso', r'''<div class="ctx" id="aparJ_aviso" style="color:#b35c00">${aparH(aparLetraAviso(APAR,letra,nome,id))}</div>''', r'''''', '47i')
nucleo('r3-editor-nome-sem-hint', r'''value="${aparH(nome)}" oninput="aparLetraHint('${id||''}')"''', r'''value="${aparH(nome)}"''', '47i')
nucleo('r3-folha-sem-desl', r'''desl=!APAR.imagens?'as imagens':(s==='topo'?(APAR.topo?'':'a testada'):(APAR.fundo?'':'o fundo das telas')),''', r'''desl='',''', '47j')
nucleo('r3-folha-desl-fundo-ignorado', r'''(APAR.fundo?'':'o fundo das telas')''', r"""''""", '47j')
nucleo('r3-folha-desl-topo-ignorado', r'''(APAR.topo?'':'a testada')''', r"""''""", '47j')
nucleo('r3-folha-desl-imagens-ignorado', r'''desl=!APAR.imagens?'as imagens':(''', r'''desl=(''', '47j')
nucleo('r3-folha-caixas-sempre', r'''rngCx=comFundo?`''', r'''rngCx=true?`''', '47j 47h')
nucleo('r3-folha-caixas-nunca', r'''rngCx=comFundo?`''', r'''rngCx=false?`''', '47j')
nucleo('r3-botao-enquadrar-repetido', r'''<div class="sec" style="margin-top:14px">Jogos e imagens</div>''', r'''<div class="acoes"><button class="btn g" onclick="abrirEnquadrar('topo')">✥ Enquadrar a imagem do tema atual</button></div><div class="sec" style="margin-top:14px">Jogos e imagens</div>''', '47j')
nucleo('r3-rotulo-tema-fixo-estatico', r'''A.temaModo==='auto'?'Tema quando não há filtro de jogo':'Tema fixo',''', r''''Tema fixo',''', '47j')
nucleo('r3-dica-religar-sem-tema', r'''(A.padraoSem&&aparTemaDe(A,A.padraoSem)?' ('+aparH(aparTemaDe(A,A.padraoSem).rot)+')':'')''', r"""''""", '47j')
nucleo('r3-supports-sem', r'''@supports (background:color-mix(in srgb,red 50%,transparent)){body.comFundoTema :where(.card,.item,.mini):where(:not([style*="sticky"])){background:color-mix(in srgb,var(--card) var(--caixa,90%),transparent)}}''', r'''body.comFundoTema :where(.card,.item,.mini):where(:not([style*="sticky"])){background:color-mix(in srgb,var(--card) var(--caixa,90%),transparent)}''', '47j')
# --- rodada 4 (14/10, revisor sobre a v4.1): migracao por espaco, "Pronto" no cabecalho (sem barra fixa), "Voltar ao original" que reage, nome mais longo, jogos de nome repetido, letra em maiuscula antes de cortar, ß e tracos Unicode
nucleo('jogos47-letra-varias', r'''const letra=Array.from(String(d.letra==null?'':d.letra).trim().toUpperCase()).slice(0,1).join('')||''', r'''const letra=Array.from(String(d.letra==null?'':d.letra).trim().toUpperCase()).join('')||''', '47b')
nucleo('jogos47-letra-sem-inicial', r'''.join('')||Array.from(nome.toUpperCase())[0];''', r'''.join('')||'';''', '47b')
nucleo('r4-letra-corta-antes-de-maiuscula', r'''Array.from(String(d.letra==null?'':d.letra).trim().toUpperCase()).slice(0,1)''', r'''Array.from(String(d.letra==null?'':d.letra).trim()).slice(0,1).join('').toUpperCase().split('')''', '47k')
nucleo('r4-inicial-do-nome-corta-antes', r'''Array.from(nome.toUpperCase())[0];''', r'''Array.from(nome)[0].toUpperCase();''', '47k')
nucleo('apar45b-ajuste-padrao-guardado', r'''if(a.x||a.y||a.z!==100)aj[k]=a;}});''', r'''aj[k]=a;}});''', '45k')
nucleo('jogos47-criado-so-exato', r'''if(c.length>=3&&c.length>bl&&cont(s,c)){best=js[i];bl=c.length;}''', r'''if(c.length>=3&&c.length>bl&&s===c){best=js[i];bl=c.length;}''', '47c')
nucleo('jogos47-criado-sem-minimo', r'''if(c.length>=3&&c.length>bl&&cont(s,c)){best=js[i];bl=c.length;}''', r'''if(c.length>bl&&cont(s,c)){best=js[i];bl=c.length;}''', '47i')
nucleo('jogos47-criado-sem-palavra-inteira', r'''if(c.length>=3&&c.length>bl&&cont(s,c)){best=js[i];bl=c.length;}''', r'''if(c.length>=3&&c.length>bl&&s.indexOf(c)>=0){best=js[i];bl=c.length;}''', '47i 47k')
nucleo('r4-criado-primeiro-nao-mais-longo', r'''if(c.length>=3&&c.length>bl&&cont(s,c)){best=js[i];bl=c.length;}''', r'''if(c.length>=3&&!best&&cont(s,c)){best=js[i];bl=c.length;}''', '47k')
nucleo('r4-nome-repetido-passa', r'''const nn=aparNormaliza(nome);if(vistos[nn])return;vistos[nn]=1;''', r'''const nn=aparNormaliza(nome);''', '47k')
nucleo('r4-nome-repetido-sem-normalizar', r'''const nn=aparNormaliza(nome);if(vistos[nn])return;vistos[nn]=1;''', r'''const nn=nome;if(vistos[nn])return;vistos[nn]=1;''', '47k')
nucleo('r3-migra-sem-mover-arte', r'''if(tem(oa,ko))oa[kf]=oa[ko];if(tem(oj,ko))oj[kf]=oj[ko];}}));''', r'''if(tem(oj,ko))oj[kf]=oj[ko];}}));''', '47i')
nucleo('r4-migra-sem-mover-enquadramento', r'''if(tem(oa,ko))oa[kf]=oa[ko];if(tem(oj,ko))oj[kf]=oj[ko];}}));''', r'''if(tem(oa,ko))oa[kf]=oa[ko];}}));''', '47i')
nucleo('r3-migra-fabrica-nao-vence', r'''if(!tem(oa,kf)&&!tem(oj,kf)){''', r'''if(true){''', '47i 47k')
nucleo('r4-migra-fabrica-so-pela-imagem', r'''if(!tem(oa,kf)&&!tem(oj,kf)){''', r'''if(!tem(oa,kf)){''', '47k')
nucleo('r4-migra-fabrica-so-pelo-ajuste', r'''if(!tem(oa,kf)&&!tem(oj,kf)){''', r'''if(!tem(oj,kf)){''', '47k')
nucleo('r3-migra-passada-unica', r'''Object.keys(mig).forEach(k=>['topo','fundo'].forEach(sl=>{''', r'''Object.keys(mig).forEach(k=>['topo'].forEach(sl=>{''', '47i 47k')
nucleo('r4-ajuste-voltar-nao-aparece', r'''try{const vb=document.getElementById('aparAjVoltar');if(vb&&vb.style)vb.style.display='';}catch(e){}''', r'''''', '47k')
nucleo('r3-folha-voltar-sempre', r'''${podeAj?`<button class="btn g" id="aparAjVoltar" style="${temAj?'':'display:none'}"''', r'''${podeAj?`<button class="btn g" id="aparAjVoltar" style=""''', '47j 45k')
nucleo('r3-folha-voltar-nunca', r'''style="${temAj?'':'display:none'}"''', r'''style="display:none"''', '45k 47j')
nucleo('r4-voltar-sem-podeaj', r'''${podeAj?`<button class="btn g" id="aparAjVoltar"''', r'''${true?`<button class="btn g" id="aparAjVoltar"''', '47k')
nucleo('r4-podeaj-sem-svg', r'''podeAj=!desl&&!sem&&!svg,''', r'''podeAj=!desl&&!sem,''', '47k')
nucleo('r4-pronto-sem-cabecalho', r'''<span>✥ Editar o tema · ${aparH(T.rot)}</span><button class="btn g" style="flex:none;width:auto;margin:0;padding:6px 14px;font-size:13px" onclick="fecharModal()">Pronto</button>''', r'''<span>✥ Editar o tema · ${aparH(T.rot)}</span>''', '47j')
nucleo('r3-pronto-solto', r'''<div class="acoes" style="margin-top:8px">${podeAj?''', r'''<div class="acoes" style="position:sticky;bottom:0;background:var(--card);margin-top:8px">${podeAj?''', '47j')
nucleo('r4-pronto-do-fim-sumiu', r'''</button>`:''}<button class="btn g" onclick="fecharModal()">Pronto</button></div>''', r'''</button>`:''}</div>''', '47j')
nucleo('r4-aviso-fundo-desligado-igual', r'''semFundo=(!APAR.imagens||!APAR.fundo)?'o fundo das telas está desligado':'este tema está sem imagem de fundo agora';''', r'''semFundo='este tema está sem imagem de fundo agora';''', '47k')
nucleo('r4-aviso-sem-imagem-igual', r'''semFundo=(!APAR.imagens||!APAR.fundo)?'o fundo das telas está desligado':'este tema está sem imagem de fundo agora';''', r'''semFundo='o fundo das telas está desligado';''', '47k')
nucleo('r4-aviso-simbolo-sem', r'''  if('★+🔀⏱'.indexOf(L)>=0)return 'Esse símbolo já é de um botão da testada — use uma letra para não confundir.';''', r'''''', '47k')
nucleo('r4-eszett-sem-ss', r'''.replace(/ß/g,'ss')''', r'''''', '47k')
nucleo('r4-traco-unicode-sem', r'''.replace(/[‐-―]/g,'-')''', r'''''', '47k')
# --- 22/10/2026 — organizar as colecoes (titulo, ano, idioma, pastas, ordem alfabetica, "Organizar sozinho"): cada regra tem de ser acusada pelo nucleo (bloco 48)
nucleo('col48-parse-sem-trim', r'''o.ano=_tCol(v);return o;}''', r'''o.ano=v;return o;}''', '48b')
nucleo('col48-parse-numero-vira-vazio', r'''if(typeof v==='number')v=String(v);''', r'''''', '48b')
nucleo('col48-parse-nunca-json', r'''if(v.charAt(0)==='{'){try{''', r'''if(false){try{''', '48b')
nucleo('col48-parse-json-sem-teto-titulo', r'''o.titulo=_tCol(j.t).slice(0,60);o.idioma=_tCol(j.i).slice(0,24);return o;}catch(e){}}''', r'''o.titulo=_tCol(j.t);o.idioma=_tCol(j.i).slice(0,24);return o;}catch(e){}}''', '48b')
nucleo('col48-parse-json-sem-teto-idioma', r'''o.titulo=_tCol(j.t).slice(0,60);o.idioma=_tCol(j.i).slice(0,24);return o;}catch(e){}}''', r'''o.titulo=_tCol(j.t).slice(0,60);o.idioma=_tCol(j.i);return o;}catch(e){}}''', '48b')
nucleo('col48-parse-json-sem-teto-ano', r'''o.ano=_tCol(j.a).slice(0,40);o.titulo=''', r'''o.ano=_tCol(j.a);o.titulo=''', '48b')
nucleo('col48-parse-json-ano-no-titulo', r'''o.ano=_tCol(j.a).slice(0,40);o.titulo=''', r'''o.ano=_tCol(j.t).slice(0,40);o.titulo=''', '48b')
nucleo('col48-parse-json-idioma-no-ano', r'''o.idioma=_tCol(j.i).slice(0,24);return o;}catch(e){}}''', r'''o.idioma=_tCol(j.a).slice(0,24);return o;}catch(e){}}''', '48b')
nucleo('col48-fmt-sempre-json', r'''if(!t&&!l)return a;const o={};''', r'''const o={};''', '48b')
nucleo('col48-fmt-ignora-idioma', r'''if(!t&&!l)return a;''', r'''if(!t)return a;''', '48b')
nucleo('col48-fmt-ignora-titulo', r'''if(!t&&!l)return a;''', r'''if(!l)return a;''', '48b')
nucleo('col48-fmt-campo-vazio-entra', r'''if(a)o.a=a;if(t)o.t=t;if(l)o.i=l;''', r'''o.a=a;if(t)o.t=t;if(l)o.i=l;''', '48b')
nucleo('col48-fmt-sem-teto-titulo', r'''t=_tCol(i.titulo).slice(0,60),l=''', r'''t=_tCol(i.titulo),l=''', '48b')
nucleo('col48-fmt-sem-teto-idioma', r'''l=_tCol(i.idioma).slice(0,24);
  if(!t''', r'''l=_tCol(i.idioma);
  if(!t''', '48b')
nucleo('col48-fmt-sem-teto-ano', r'''const a=_tCol(i.ano).slice(0,40),t=''', r'''const a=_tCol(i.ano),t=''', '48b')
nucleo('col48-tcol-sem-juntar-espacos', r'''function _tCol(x){return String(x==null?'':x).replace(/\s+/g,' ').trim();}''', r'''function _tCol(x){return String(x==null?'':x).trim();}''', '48b')
nucleo('col48-infocol-nao-le-colsg', r'''function infoCol(j,c){return colInfoParse(colsG&&colsG[j]&&colsG[j][c]);}''', r'''function infoCol(j,c){return colInfoParse('');}''', '48b')
nucleo('col48-any-nao-procura-em-outro-jogo', r'''for(let k=0;k<js.length;k++){if(colsG[js[k]]&&colsG[js[k]][c]!=null)return infoCol(js[k],c);}return colInfoParse('');}''', r'''return colInfoParse('');}''', '48b 48e')
nucleo('col48-grupodefine-devolve-tudo', r'''const grupoDe=(j,c)=>infoCol(j,c).ano;''', r'''const grupoDe=(j,c)=>infoCol(j,c).titulo;''', '48b')
nucleo('col48-modo-invalido-passa', r'''function colModoOk(v){return COL_MODOS.some(m=>m[0]===v)?v:'titulo';}''', r'''function colModoOk(v){return v||'titulo';}''', '48b 48l')
nucleo('col48-ordem-numero-como-texto', r'''localeCompare(String(b),'pt',{numeric:true})''', r'''localeCompare(String(b),'pt',{numeric:false})''', '48c')
nucleo('col48-sem-rot-ano-igual-titulo', r'''function colSemRot(modo){return modo==='ano'?'sem ano':modo==='idioma'?'sem idioma':'sem título';}''', r'''function colSemRot(modo){return 'sem título';}''', '48d')
nucleo('col48-sem-rot-idioma-igual-ano', r'''modo==='ano'?'sem ano':modo==='idioma'?'sem idioma':'sem título';}''', r'''modo==='ano'?'sem ano':modo==='idioma'?'sem ano':'sem título';}''', '48d')
nucleo('col48-rotulo-repete-idioma-na-pasta-idioma', r'''if(modo!=='idioma'&&info.idioma)p.push(info.idioma);''', r'''if(info.idioma)p.push(info.idioma);''', '48c 48d')
nucleo('col48-rotulo-repete-ano-na-pasta-ano', r'''if(modo!=='ano'&&info.ano)p.push(info.ano);''', r'''if(info.ano)p.push(info.ano);''', '48c 48d')
nucleo('col48-rotulo-sem-idioma', r'''if(modo!=='idioma'&&info.idioma)p.push(info.idioma);''', r'''''', '48c 48d')
nucleo('col48-rotulo-sem-ano', r'''if(modo!=='ano'&&info.ano)p.push(info.ano);''', r'''''', '48c 48d')
nucleo('col48-escape-sem-e-comercial', r'''function _eH(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/"/g,'&quot;')''', r'''function _eH(s){return String(s==null?'':s).replace(/"/g,'&quot;')''', '48d')
nucleo('col48-escape-sem-aspas', r'''.replace(/"/g,'&quot;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}''', r'''.replace(/</g,'&lt;').replace(/>/g,'&gt;');}''', '48d')
nucleo('col48-escape-sem-menor', r'''.replace(/</g,'&lt;').replace(/>/g,'&gt;');}''', r'''.replace(/>/g,'&gt;');}''', '48d')
nucleo('col48-escape-sem-maior', r'''.replace(/</g,'&lt;').replace(/>/g,'&gt;');}''', r'''.replace(/</g,'&lt;');}''', '48d')
nucleo('col48-opcao-valor-vira-texto-com-rotulo', r'''return `<option value="${_eH(it.nome)}" ${it.nome===val?'selected':''}>${_eH(it.nome)}${r?' — '+_eH(r):''}</option>`;}''', r'''return `<option value="${_eH(it.nome)+(r?' — '+_eH(r):'')}" ${it.nome===val?'selected':''}>${_eH(it.nome)}${r?' — '+_eH(r):''}</option>`;}''', '48d')
nucleo('col48-opcao-nao-marca-selecionada', r'''${it.nome===val?'selected':''}>${_eH(it.nome)}${r?''', r'''>${_eH(it.nome)}${r?''', '48d 48e')
nucleo('col48-opcao-sem-rotulo-ao-lado', r'''${_eH(it.nome)}${r?' — '+_eH(r):''}</option>`;}''', r'''${_eH(it.nome)}</option>`;}''', '48d')
nucleo('col48-pastas-sem-grupo-solitario-vira-pasta', r'''(ag.grupos.length?`<optgroup label="📂 ${colSemRot(modo)}">${ag.soltas.map(op).join('')}</optgroup>`:ag.soltas.map(op).join(''))''', r'''(`<optgroup label="📂 ${colSemRot(modo)}">${ag.soltas.map(op).join('')}</optgroup>`)''', '48d 48e')
nucleo('col48-pastas-soltas-ficam-soltas', r'''(ag.grupos.length?`<optgroup label="📂 ${colSemRot(modo)}">${ag.soltas.map(op).join('')}</optgroup>`:ag.soltas.map(op).join(''))''', r'''ag.soltas.map(op).join('')''', '48d 48e')
nucleo('col48-pastas-sem-soltas', r'''+(ag.soltas.length?(ag.grupos.length?''', r'''+(false?(ag.grupos.length?''', '48d')
nucleo('col48-pastas-sem-icone-de-pasta', r'''`<optgroup label="📁 ${_eH(g.rot)}">''', r'''`<optgroup label="${_eH(g.rot)}">''', '48d')
nucleo('col48-grava-nao-salva-no-aparelho', r'''function gravaColsG(){salvarColsG();if(USAR_NUVEM)''', r'''function gravaColsG(){if(USAR_NUVEM)''', '48h modo.nuvem')
nucleo('col48-grava-nao-marca-nuvem', r'''function gravaColsG(){salvarColsG();if(USAR_NUVEM){marcaPendNuvem();''', r'''function gravaColsG(){salvarColsG();if(USAR_NUVEM){''', 'modo.nuvem')
nucleo('col48-setinfo-nao-apaga-chave-vazia', r'''if(f)colsG[j][c]=f;else delete colsG[j][c];gravaColsG();atualizarColSel(j);''', r'''colsG[j][c]=f;gravaColsG();atualizarColSel(j);''', '48h')
nucleo('col48-setinfo-nao-atualiza-seletor', r'''delete colsG[j][c];gravaColsG();atualizarColSel(j);''', r'''delete colsG[j][c];gravaColsG();''', '48h')
nucleo('col48-setinfo-nao-grava', r'''delete colsG[j][c];gravaColsG();atualizarColSel(j);''', r'''delete colsG[j][c];atualizarColSel(j);''', '48h')
nucleo('col48-setinfo-apaga-o-resto', r'''const i=infoCol(j,c);i[campo]=valor;''', r'''const i=colInfoParse('');i[campo]=valor;''', '48h')
nucleo('col48-modo-nao-grava-no-aparelho', r'''colModo=m;gravaLocal('tcg_colmodo',JSON.stringify(m));''', r'''colModo=m;''', '48l')
nucleo('col48-modo-nao-muda', r'''colModo=m;gravaLocal('tcg_colmodo',JSON.stringify(m));''', r'''gravaLocal('tcg_colmodo',JSON.stringify(m));''', '48l')
nucleo('col48-modo-nao-atualiza-seletor', r'''atualizarColSel(jogo||'Pokémon');abrirCols(jogo||'Pokémon');}''', r'''abrirCols(jogo||'Pokémon');}''', '48l')
nucleo('col48-modo-nao-reabre-janela', r'''atualizarColSel(jogo||'Pokémon');abrirCols(jogo||'Pokémon');}''', r'''atualizarColSel(jogo||'Pokémon');}''', '48l')
nucleo('col48-modo-aceita-invalido', r'''function setColModo(m,jogo){if(colModoOk(m)!==m)return;''', r'''function setColModo(m,jogo){''', '48l')
nucleo('col48-norm-sem-minuscula', r'''function normCol(s){return String(s==null?'':s).toLowerCase().normalize('NFD')''', r'''function normCol(s){return String(s==null?'':s).normalize('NFD')''', '48f')
nucleo('col48-norm-sem-acento', r'''function normCol(s){return String(s==null?'':s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')''', r'''function normCol(s){return String(s==null?'':s).toLowerCase().normalize('NFD')''', '48f')
nucleo('col48-norm-sem-pontuacao', r'''.replace(/[^a-z0-9]+/g,' ').trim();}''', r'''.replace(/\s+/g,' ').trim();}''', '48f')
nucleo('col48-catalogo-troca-titulo-greninja', r'''{j:'Pokémon',t:'Greninja',a:'2026',''', r'''{j:'Pokémon',t:'Froakie',a:'2026',''', '48f')
nucleo('col48-catalogo-troca-ano-greninja', r'''{j:'Pokémon',t:'Greninja',a:'2026',''', r'''{j:'Pokémon',t:'Greninja',a:'2025',''', '48f')
nucleo('col48-catalogo-idioma-ninja-errado', r'''['Ninja Spinner','Japonês']''', r'''['Ninja Spinner','Inglês']''', '48f')
nucleo('col48-catalogo-apelido-sem-idioma', r'''['Escuridao absoluta br','Português']''', r'''['Escuridao absoluta br','']''', '48f')
nucleo('col48-catalogo-nome-duplicado-em-duas-familias', r'''{j:'Pokémon',t:'Zygarde',a:'2026',n:[['Equilíbrio Perfeito','Português'],''', r'''{j:'Pokémon',t:'Zygarde',a:'2026',n:[['Caos Ascendente','Português'],['Equilíbrio Perfeito','Português'],''', '48f')
nucleo('col48-catalogo-ano-com-texto', r'''{j:'Pokémon',t:'Pikachu',a:'2024',''', r'''{j:'Pokémon',t:'Pikachu',a:'dois mil e vinte e quatro',''', '48f')
nucleo('col48-catalogo-idioma-estranho', r'''['Fagulhas Impetuosas','Português']''', r'''['Fagulhas Impetuosas','Portugues-BR']''', '48f')
nucleo('col48-sugere-ignora-jogo', r'''const r=catalogoIdx()[jogo+'|'+normCol(nome)];''', r'''const r=catalogoIdx()['Pokémon|'+normCol(nome)];''', '48f')
nucleo('col48-sugere-casa-por-prefixo', r'''const r=catalogoIdx()[jogo+'|'+normCol(nome)];return r?''', r'''const k=jogo+'|'+normCol(nome);const r=catalogoIdx()[k]||catalogoIdx()[Object.keys(catalogoIdx()).find(x=>x.indexOf(k)===0)];return r?''', '48f')
nucleo('col48-sugestoes-sem-lista-dos-nao-reconhecidos', r'''if(!s){if(!i.titulo)nao.push(c);return;}''', r'''if(!s){return;}''', '48g')
nucleo('col48-sugestoes-lista-os-ja-organizados', r'''if(!s){if(!i.titulo)nao.push(c);return;}''', r'''if(!s){nao.push(c);return;}''', '48g')
nucleo('col48-sugestoes-sobrescreve-titulo', r'''const nv={titulo:i.titulo||s.titulo,''', r'''const nv={titulo:s.titulo||i.titulo,''', '48g')
nucleo('col48-sugestoes-sobrescreve-ano', r'''const nv={titulo:i.titulo||s.titulo,ano:i.ano||s.ano,''', r'''const nv={titulo:i.titulo||s.titulo,ano:s.ano||i.ano,''', '48g')
nucleo('col48-sugestoes-sobrescreve-idioma', r'''idioma:i.idioma||s.idioma};''', r'''idioma:s.idioma||i.idioma};''', '48g')
nucleo('col48-sugestoes-so-quando-muda-titulo', r'''if(nv.titulo!==i.titulo||nv.ano!==i.ano||nv.idioma!==i.idioma)out.push''', r'''if(nv.ano!==i.ano||nv.idioma!==i.idioma)out.push''', '48g')
nucleo('col48-sugestoes-so-quando-muda-ano', r'''if(nv.titulo!==i.titulo||nv.ano!==i.ano||nv.idioma!==i.idioma)out.push''', r'''if(nv.titulo!==i.titulo||nv.idioma!==i.idioma)out.push''', '48g')
nucleo('col48-sugestoes-so-quando-muda-idioma', r'''if(nv.titulo!==i.titulo||nv.ano!==i.ano||nv.idioma!==i.idioma)out.push''', r'''if(nv.titulo!==i.titulo||nv.ano!==i.ano)out.push''', '48g')
nucleo('col48-sugestoes-repete-as-ja-feitas', r'''if(nv.titulo!==i.titulo||nv.ano!==i.ano||nv.idioma!==i.idioma)out.push''', r'''if(true)out.push''', '48g')
nucleo('col48-painel-singular-plural', r'''Reconheci ${r.out.length} coleç${r.out.length===1?'ão':'ões'}''', r'''Reconheci ${r.out.length} coleç${'ões'}''', '48k 48g')
nucleo('col48-painel-sem-aviso-do-que-nao-conhece', r'''const naoTxt=r.nao.length?`<div class="meta" style="margin-top:6px">Sem sugestão''', r'''const naoTxt=false?`<div class="meta" style="margin-top:6px">Sem sugestão''', '48k')
nucleo('col48-painel-nada-novo-sem-aviso', r'''if(!r.out.length){el.innerHTML=`<div class="item" style="display:block;padding:10px 12px;margin-top:8px"><b>Nada novo para preencher</b>''', r'''if(false){el.innerHTML=`<div class="item" style="display:block;padding:10px 12px;margin-top:8px"><b>Nada novo para preencher</b>''', '48k')
nucleo('col48-painel-sem-escapar-nome', r'''`• ${_eH(s.nome)} → <b>${_eH(s.para.titulo)}</b>''', r'''`• ${s.nome} → <b>${_eH(s.para.titulo)}</b>''', '48k')
nucleo('col48-painel-nao-oferece-aplicar', r'''<button class="btn" onclick="aplicarSugestoesCols('${ej}')"''', r'''<button class="btn" onclick="void 0"''', '48k')
nucleo('col48-aplicar-nao-grava', r'''if(f)colsG[jogo][s.nome]=f;});
  gravaColsG();atualizarColSel(jogo);''', r'''if(f)colsG[jogo][s.nome]=f;});
  atualizarColSel(jogo);''', '48g')
nucleo('col48-aplicar-nao-atualiza-seletor', r'''gravaColsG();atualizarColSel(jogo);toast('✨ ''', r'''gravaColsG();toast('✨ ''', '48g')
nucleo('col48-aplicar-nao-reabre-janela', r'''coleç'+(r.out.length===1?'ão organizada':'ões organizadas'));abrirCols(jogo);}''', r'''coleç'+(r.out.length===1?'ão organizada':'ões organizadas'));}''', '48g')
nucleo('col48-aplicar-sem-guarda-de-vazio', r'''function aplicarSugestoesCols(jogo){const r=sugestoesCols(jogo);if(!r.out.length)return;''', r'''function aplicarSugestoesCols(jogo){const r=sugestoesCols(jogo);''', '48g')
nucleo('col48-aplicar-aviso-singular-plural', r'''(r.out.length===1?'ão organizada':'ões organizadas')''', r'''('ões organizadas')''', '48g')
nucleo('col48-nova-nao-organiza', r'''function organizaNovaCol(j,n){try{const s=sugereCol(j,n);if(!s)return;''', r'''function organizaNovaCol(j,n){try{const s=null;if(!s)return;''', '48g 48i')
nucleo('col48-nova-troca-o-que-ja-tem', r'''const i=infoCol(j,n),f=colInfoFmt({titulo:i.titulo||s.titulo,ano:i.ano||s.ano,idioma:i.idioma||s.idioma});''', r'''const i=infoCol(j,n),f=colInfoFmt({titulo:s.titulo||i.titulo,ano:s.ano||i.ano,idioma:s.idioma||i.idioma});''', '48g')
nucleo('col48-nova-nao-guarda', r'''colsG[j][n]=f;salvarColsG();}catch(e){}}''', r'''colsG[j][n]=f;}catch(e){}}''', '48g')
nucleo('col48-lancar-nao-organiza-a-nova', r"""desmarcaCol(j,n);organizaNovaCol(j,n);saveL();}else{const L=tipo==='cat'""", r"""desmarcaCol(j,n);saveL();}else{const L=tipo==='cat'""", '48g')
nucleo('col48-seletor-nao-usa-pastas', r'''return `<option value="">— selecionar —</option>`+fora+colPastasHTML(ag,modo,val)+''', r'''return `<option value="">— selecionar —</option>`+fora+ag.soltas.concat(ag.grupos.flatMap(g=>g.itens)).map(it=>colOptHTML(it,modo,val)).join('')+''', '48d 48m')
nucleo('col48-seletor-modo-fixo-titulo', r'''function selColOpts(jogo,val){const modo=colModo,lista=colsDe(jogo);''', r'''function selColOpts(jogo,val){const modo='titulo',lista=colsDe(jogo);''', '48d')
nucleo('col48-seletor-sem-fora-da-lista', r'''const fora=(val&&!ja)?''', r'''const fora=false?''', '44c 39o')
nucleo('col48-filtro-sem-extras', r'''(arr||[]).forEach(c=>{if(c==='(sem coleção)')extras.push(c);else reais.push(''', r'''(arr||[]).forEach(c=>{if(false)extras.push(c);else reais.push(''', '48e 31f')
nucleo('col48-filtro-extras-nas-pastas', r'''colPastasHTML(ag,modo,val)+extras.map(''', r'''extras.map(''', '48e 31f')
nucleo('col48-filtro-modo-fixo', r'''function optColFiltro(arr,val,jogoPref){const modo=colModo,extras''', r'''function optColFiltro(arr,val,jogoPref){const modo='ano',extras''', '48e')
nucleo('col48-filtro-extras-marcado', r'''extras.map(c=>`<option ${c===val?'selected':''}>${_eH(c)}</option>`).join('');}''', r'''extras.map(c=>`<option>${_eH(c)}</option>`).join('');}''', '48e 31f')
nucleo('col48-filtro-relatorio-sem-pastas', r'''<option value="">todas</option>${optColFiltro(colsU,relCol,relJogo)}''', r'''<option value="">todas</option>${opt(colsU,relCol)}''', '48m')
nucleo('col48-filtro-consulta-sem-pastas', r'''<option value="">todas</option>${optColFiltro(colsUc,consCol,consJogo)}''', r'''<option value="">todas</option>${optC(colsUc,consCol)}''', '48m 31f')
nucleo('col48-filtro-consulta-sem-jogo', r'''${optColFiltro(colsUc,consCol,consJogo)}''', r'''${optColFiltro(colsUc,consCol,'')}''', '48m')
nucleo('col48-renomear-perde-titulo', r'''const g=colsG[j]&&colsG[j][c];if(g){if(!colsG[j])colsG[j]={};colsG[j][nv]=g;delete colsG[j][c];}''', r'''const g=grupoDe(j,c);if(g){if(!colsG[j])colsG[j]={};colsG[j][nv]=g;delete colsG[j][c];}''', '48i')
nucleo('col48-renomear-deixa-rotulo-antigo', r'''colsG[j][nv]=g;delete colsG[j][c];}''', r'''colsG[j][nv]=g;}''', '48i')
nucleo('col48-excluir-nao-descreve', r'''const g=colsG[j]&&colsG[j][c]?(function(){const i=infoCol(j,c);return [i.titulo,i.ano,i.idioma].filter(Boolean).join(' · ');})():'';''', r'''const g='';''', '48i')
nucleo('col48-excluir-descricao-sem-titulo', r'''return [i.titulo,i.ano,i.idioma].filter(Boolean).join(' · ');})():'';''', r'''return [i.ano,i.idioma].filter(Boolean).join(' · ');})():'';''', '48i')
nucleo('col48-add-ignora-titulo-digitado', r'''const f=colInfoFmt({ano:a,titulo:t});if(f){if(!colsG[j])colsG[j]={};colsG[j][n]=f;}''', r'''const f=colInfoFmt({ano:a});if(f){if(!colsG[j])colsG[j]={};colsG[j][n]=f;}''', '48i')
nucleo('col48-add-ignora-ano-digitado', r'''const f=colInfoFmt({ano:a,titulo:t});if(f){''', r'''const f=colInfoFmt({titulo:t});if(f){''', '48i')
nucleo('col48-add-nao-organiza-sozinha', r'''desmarcaCol(j,n);organizaNovaCol(j,n);salvarColsG();saveL();abrirCols(j);}''', r'''desmarcaCol(j,n);salvarColsG();saveL();abrirCols(j);}''', '48i')
nucleo('col48-set-grupo-antigo-apaga-titulo', r'''function setGrupoCol(j,c,g){setInfoCol(j,c,'ano',g);}''', r'''function setGrupoCol(j,c,g){setInfoCol(j,c,'ano',g);setInfoCol(j,c,'titulo','');}''', '48h')
nucleo('col48-mgr-botao-do-modo-sempre-destacado', r'''`<button class="btn ${modo===m[0]?'':'g'}" onclick="setColModo(''', r'''`<button class="btn" onclick="setColModo(''', '48j')
nucleo('col48-mgr-sem-botao-organizar-sozinho', r'''✨ Organizar sozinho</button>''', r'''</button>''', '48j')
nucleo('col48-mgr-idioma-atual-nao-marcado', r'''<option ${l===i.idioma?'selected':''}>${l}</option>`).join('')''', r'''<option>${l}</option>`).join('')''', '48j')
nucleo('col48-mgr-idioma-fora-da-lista-some', r'''+((i.idioma&&!COL_IDIOMAS.includes(i.idioma))?`<option selected>${_eH(i.idioma)}</option>`:'')''', r'''''', '48j')
nucleo('col48-mgr-campo-titulo-grava-ano', r'''onchange="setInfoCol('${ej}','${ec}','titulo',this.value)"''', r'''onchange="setInfoCol('${ej}','${ec}','ano',this.value)"''', '48j')
nucleo('col48-mgr-campo-ano-grava-titulo', r'''onchange="setInfoCol('${ej}','${ec}','ano',this.value)" style="padding:8px;min-width:0"><select''', r'''onchange="setInfoCol('${ej}','${ec}','titulo',this.value)" style="padding:8px;min-width:0"><select''', '48j')
nucleo('col48-mgr-campo-idioma-grava-ano', r'''onchange="setInfoCol('${ej}','${ec}','idioma',this.value)"''', r'''onchange="setInfoCol('${ej}','${ec}','ano',this.value)"''', '48j')
nucleo('col48-mgr-pasta-sem-total', r'''(${g.itens.length})</span></div>`+g.itens.map(linha).join('')''', r'''</span></div>`+g.itens.map(linha).join('')''', '48j')
nucleo('col48-mgr-sem-pastas-soltas', r'''(ag.soltas.length?`<div class="meta" style="margin:12px 0 4px;font-weight:700;color:var(--txt)">📂''', r'''(false?`<div class="meta" style="margin:12px 0 4px;font-weight:700;color:var(--txt)">📂''', '48j')
nucleo('col48-mgr-apostrofo-quebra-o-clique', r'''const esc=s=>(s||'').replace(/\\/g,'\\\\').replace(/'/g,"\\'").replace(/"/g,'&quot;');const ej=esc(jogo);''', r'''const esc=s=>(s||'').replace(/"/g,'&quot;');const ej=esc(jogo);''', '48j')
nucleo('col48-mgr-nome-sem-escape', r'''<div style="flex:1;min-width:0"><b>${_eH(c)}</b><div class="meta">${n} lanç.</div>''', r'''<div style="flex:1;min-width:0"><b>${c}</b><div class="meta">${n} lanç.</div>''', '48j')
nucleo('col48-mgr-sem-campo-novo-titulo', r'''<input id="novaColT" list="colTits"''', r'''<input id="novaColT_fora" list="colTits"''', '48j')
nucleo('nomes0712-nada-aplica', "const L=nomesAAplicar();if(!L.length){fecharModal();return;}", "const L=[];if(!L.length){fecharModal();return;}", 'Nomes')
nucleo('bkp0712-arquivo-atropela-titulo', "colsG[j]=juntaColsG(colsG[j],d.colsG[j]);", "colsG[j]=Object.assign(colsG[j]||{},d.colsG[j]);", 'Importar')
nucleo('bkp0712-perde-idioma', "idioma:n.idioma||a.idioma});if(f)r[c]=f;", "idioma:n.idioma});if(f)r[c]=f;", 'Importar')
nucleo('img0712-colorida-sem-contorno', "if(colorida&&lum0){const m=aparTracoDe(lum0,w,h);", "if(false){const m=aparTracoDe(lum0,w,h);", 'Imagem')
nucleo('col48-mgr-sem-rotulo-acessivel-ano', r'''aria-label="ano de ${_eH(c)}" ''', r'''''', '48j')
nucleo('col48-mgr-vazio-sem-aviso', r'''<div class="empty">Sem coleções nesse jogo ainda.</div>''', r'''<div class="empty"></div>''', '48j')
nucleo('col48-mgr-jogo-add-quebra', r'''jogo=(jogo&&jogo!=='__add__')?jogo:'Pokémon';const L=colsDe(jogo),modo=colModo;''', r'''jogo=jogo;const L=colsDe(jogo),modo=colModo;''', '48j')
nucleo('col48-any-ignora-jogo-pedido', r'''function infoColAny(c,jogoPref){if(jogoPref&&jogoPref!=='todos')return infoCol(jogoPref,c);''', r'''function infoColAny(c,jogoPref){''', '48b 48n')
nucleo('col48-agrupa-sempre-por-titulo', r'''const t=_tCol(modo==='ano'?it.info.ano:modo==='idioma'?it.info.idioma:it.info.titulo),k=''', r'''const t=_tCol(it.info.titulo),k=''', '48c 48d')
nucleo('col48-agrupa-idioma-vira-ano', r'''modo==='ano'?it.info.ano:modo==='idioma'?it.info.idioma:it.info.titulo),k=''', r'''modo==='ano'?it.info.ano:modo==='idioma'?it.info.ano:it.info.titulo),k=''', '48c 48d')
nucleo('col48-agrupa-mapa-comum', r'''const porG=Object.create(null),rot=Object.create(null),soltas=[];''', r'''const porG={},rot=Object.create(null),soltas=[];''', '48c')
nucleo('col48-agrupa-pastas-sem-ordem', r'''const ks=Object.keys(porG).sort(modo==='ano'?(a,b)=>cmpNome(rot[b],rot[a]):(a,b)=>cmpNome(rot[a],rot[b]));''', r'''const ks=Object.keys(porG).sort();''', '48c')
nucleo('col48-agrupa-ano-do-mais-antigo', r'''const ks=Object.keys(porG).sort(modo==='ano'?(a,b)=>cmpNome(rot[b],rot[a]):(a,b)=>cmpNome(rot[a],rot[b]));''', r'''const ks=Object.keys(porG).sort((a,b)=>cmpNome(rot[a],rot[b]));''', '48c')
nucleo('col48-agrupa-titulo-do-fim-para-o-comeco', r'''const ks=Object.keys(porG).sort(modo==='ano'?(a,b)=>cmpNome(rot[b],rot[a]):(a,b)=>cmpNome(rot[a],rot[b]));''', r'''const ks=Object.keys(porG).sort((a,b)=>cmpNome(rot[b],rot[a]));''', '48c')
nucleo('col48-agrupa-itens-sem-ordem', r'''.slice().sort((a,b)=>cmpNome(a.nome,b.nome)).forEach(it=>{const t=''', r'''.slice().forEach(it=>{const t=''', '48c 48n')
nucleo('col48-agrupa-lista-nula-quebra', r'''(itens||[]).slice().sort(''', r'''(itens).slice().sort(''', '48c')
nucleo('col48-catalogo-sem-apelido-abbys', r'''['ABBYs eyes','Japonês'],['Abyss Eyes','Japonês']]}''', r'''['Abyss Eyes','Japonês']]}''', '48f 48n')
nucleo('col48-catalogo-sem-mega-greneja', r''''Caos','Mega Greneja','Mega Greninja''', r''''Caos','Mega Greninja''', '48f')
nucleo('col48-mgr-sem-lista-de-titulos', r'''<datalist id="colTits">${colTitsHTML(jogo)}</datalist>''', r'''<datalist id="colTits"></datalist>''', '48j')
nucleo('col48-mgr-lista-de-titulos-com-vazio', r'''if(k&&!v[k])v[k]=t;''', r'''if(!v[k])v[k]=t;''', '48n')
nucleo('col48-mgr-sem-dica-no-titulo', r'''title="O título é o Pokémon principal da coleção — as traduções da mesma coleção ficam juntas quando têm o mesmo título" ''', r'''''', '48j')
# --- consertos da revisao independente (22/10/2026): cada um tem de ser acusado pelo bloco 48n
nucleo('col48n-agrupa-chave-bruta', r'''k=t&&(normCol(t)||t);if(k){if(!porG[k])''', r'''k=t;if(k){if(!porG[k])''', '48n')
nucleo('col48n-agrupa-sinais-somem', r'''k=t&&(normCol(t)||t);if(k){if(!porG[k])''', r'''k=t&&normCol(t);if(k){if(!porG[k])''', '48n')
nucleo('col48n-agrupa-grafia-ultima', r'''if(!porG[k]){porG[k]=[];rot[k]=t;}porG[k].push(it);''', r'''if(!porG[k])porG[k]=[];rot[k]=t;porG[k].push(it);''', '48n')
nucleo('col48n-agrupa-sem-copia', r'''(itens||[]).slice().sort(''', r'''(itens||[]).sort(''', '48n')
nucleo('col48n-tits-sem-catalogo', r'''.concat(CATALOGO_COLS.filter(f=>f.j===jogo).map(f=>f.t))''', r'''''', '48n')
nucleo('col48n-tits-catalogo-de-outro-jogo', r'''CATALOGO_COLS.filter(f=>f.j===jogo).map(f=>f.t)''', r'''CATALOGO_COLS.filter(f=>true).map(f=>f.t)''', '48n')
nucleo('col48n-tits-ultima-grafia', r'''const k=t&&(normCol(t)||t);if(k&&!v[k])v[k]=t;''', r'''const k=t&&(normCol(t)||t);if(k)v[k]=t;''', '48n')
nucleo('col48n-tits-sem-normalizar', r'''const k=t&&(normCol(t)||t);if(k&&!v[k])v[k]=t;''', r'''const k=t;if(k&&!v[k])v[k]=t;''', '48n')
nucleo('col48n-tits-fora-de-ordem', r'''return Object.keys(v).map(k=>v[k]).sort(cmpNome);}''', r'''return Object.keys(v).map(k=>v[k]);}''', '48n')
nucleo('col48n-tits-html-sem-escape', r'''colTitsOpts(jogo).map(x=>`<option value="${_eH(x)}">`)''', r'''colTitsOpts(jogo).map(x=>`<option value="${x}">`)''', '48n')
nucleo('col48n-setinfo-sem-lista', r'''if(campo==='titulo'){const dl=document.getElementById('colTits');if(dl)dl.innerHTML=colTitsHTML(j);}''', r'''''', '48n')
nucleo('col48n-setinfo-lista-em-todo-campo', r'''if(campo==='titulo'){const dl=document.getElementById('colTits');''', r'''if(true){const dl=document.getElementById('colTits');''', '48n')
nucleo('col48n-setinfo-lista-sem-guarda', r'''if(dl)dl.innerHTML=colTitsHTML(j);''', r'''dl.innerHTML=colTitsHTML(j);''', '48n')
nucleo('col48n-atualiza-sem-venda', r'''['f_col','n_col','r_col','v_col'].forEach(''', r'''['f_col','n_col','r_col'].forEach(''', '48n')
nucleo('col48n-infoany-vaza-jogo', r'''function infoColAny(c,jogoPref){if(jogoPref&&jogoPref!=='todos')return infoCol(jogoPref,c);''', r'''function infoColAny(c,jogoPref){if(jogoPref&&colsG&&colsG[jogoPref]&&colsG[jogoPref][c]!=null)return infoCol(jogoPref,c);''', '48n')
nucleo('col48n-infoany-todos-vira-jogo', r'''if(jogoPref&&jogoPref!=='todos')return infoCol(jogoPref,c);''', r'''if(jogoPref)return infoCol(jogoPref,c);''', '48n')
nucleo('col48n-busca-sem-titulo', r'''semAcento([m.desc,m.codigo,m.colecao,infoCol(m.jogo||'Pokémon',m.colecao||'').titulo,m.cat,''', r'''semAcento([m.desc,m.codigo,m.colecao,m.cat,''', '48n')   # [05/12] reapontado: o Achar repete a mesma lista de campos
nucleo('col48n-busca-titulo-de-outro-jogo', r'''semAcento([m.desc,m.codigo,m.colecao,infoCol(m.jogo||'Pokémon',m.colecao||'').titulo,m.cat,''', r'''semAcento([m.desc,m.codigo,m.colecao,infoColAny(m.colecao||'').titulo,m.cat,''', '48n')   # [05/12] reapontado
nucleo('col48n-cat-sem-green-ninja', r''''Mega Greninja','Green Ninja']}''', r''''Mega Greninja']}''', '48n')
nucleo('col48n-cat-sem-mega-evolucao-com-espaco', r'''['Mega Gard/Lucario',['Mega Evolução','Português']]''', r'''['Mega Gard/Lucario']''', '48n')
nucleo('col48n-cat-sem-team-rocket', r''',['Glory of Team Rocket','Japonês']''', r'''''', '48n')
nucleo('col48n-cat-abbys-sem-idioma', r'''['ABBYs eyes','Japonês'],''', r''''ABBYs eyes',''', '48n')
nucleo('col48n-cat-abyss-eyes-sem-idioma', r'''['Abyss Eyes','Japonês']]}''', r''''Abyss Eyes']}''', '48n')
nucleo('col48n-mgr-placeholder-longo', r'''placeholder="título" title="O título é o Pokémon principal da coleção''', r'''placeholder="título (Pokémon principal)" title="O título é o Pokémon principal da coleção''', '48n')

def roda_nucleo(n):
    r = subprocess.run(['node', os.path.join(REPO, 'testes-nucleo.js'), os.path.join(SP, n + '.html')], capture_output=True, cwd=SP)
    saida = (r.stdout + r.stderr).decode('utf-8', 'replace')
    falhas = [l.strip() for l in saida.split('\n') if l.strip().startswith('FALHOU')]
    if n in ESPERADO:   # mutacao do pagamento por compra: tem de reprovar num dos blocos que a provam, e nao em qualquer lugar
        return n, r.returncode, [l for l in falhas if any(re.match(r'FALHOU\s+' + b + r'\b', l) for b in ESPERADO[n])]
    return n, r.returncode, [l for l in falhas if '31' in l]
print()
print('MUTACOES DA PLANILHA (os testes do nucleo devem REPROVAR na secao 31, exit=1):')
furou_nuc = 0
with ThreadPoolExecutor(max_workers=4) as ex:
    for n, c, f31 in ex.map(roda_nucleo, NUC):
        pegou = c == 1 and len(f31) > 0
        if not pegou: furou_nuc += 1
        print('  %-32s exit=%s  %s  %s' % (n, c, 'ok  ' if pegou else 'FUROU', f31[0][8:84] if f31 else ''))

# ---- PORTAO DO NUCLEO (13/09, revisores fiacao r2 M1 e r3 M3): trava-nucleo.sh e a regra das 3 portas e nao pode sair muda.
# Tres estados, nunca "provado" para o que nao rodou (sem sh = NAO PROVADO). ----
print()
print('PORTAO DO NUCLEO (trava-nucleo.sh com nucleos falsos: tem de barrar dizendo o motivo e deixar passar o que passa):')
portao, furou_portao = 'NAO PROVADO', 0
SH = shutil.which('sh')
TRAVA = os.path.join(REPO, 'trava-nucleo.sh')
if not SH:
    print('  sem sh nesta maquina: o portao NAO foi provado aqui (ambiente)')
elif not os.path.isfile(TRAVA):
    furou_portao, portao = 1, 'FUROU'
    print('  FUROU: trava-nucleo.sh nao existe')
else:
    fake, minimo = os.path.join(SP, 'nucleo-falso.js'), os.path.join(SP, 'nucleo-falso.minimo')
    for rot, js, mn, deve_passar, textos in (
            ('nucleo que falha', "console.log('  FALHOU  regra de mentira quebrada');console.log('  3 passaram, 1 falharam');process.exit(1);", '3', False, ('ABORTADO', 'FALHOU  regra de mentira quebrada')),
            ('abaixo do minimo', "console.log('  3 passaram, 0 falharam');process.exit(0);", '5', False, ('ABORTADO', 'minimo declarado 5')),
            ('minimo vazio', "console.log('  3 passaram, 0 falharam');process.exit(0);", '', False, ('ABORTADO', 'nao tem um numero')),
            ('minimo com BOM', "console.log('  5 passaram, 0 falharam');process.exit(0);", chr(65279) + '5', True, ('5 passaram',)),
            ('sai 0 sem contagem', "console.log('tudo certo, confia');process.exit(0);", '5', False, ('ABORTADO', 'passou 0 testes')),
            ('nucleo que passa', "console.log('  5 passaram, 0 falharam');process.exit(0);", '5', True, ('5 passaram',)),
            # [v2.5, revisor fiacao r4 L3] com `sh -e`, como o Actions roda: sem o `|| N=` a trava saia MUDA aqui, e o portao dizia provado
            ('sem contagem, sh -e', "console.log('tudo certo, confia');process.exit(0);", '5', False, ('ABORTADO', 'passou 0 testes')),
            # [v2.5, revisor fiacao r4 L2] o proprio arquivo de testes quebra: sem linha FALHOU, a trava tem de mostrar o erro
            ('testes que explodem', "throw new Error('arquivo de testes quebrado de mentira');", '5', False, ('ABORTADO', 'quebrou antes de terminar', 'arquivo de testes quebrado de mentira')),
            # [v2.6d, revisor fiacao r7 L2] quebra no meio, depois de ~200 linhas de testes impressas: a trava tem de achar o arquivo:linha onde
            # estiver (a v2.6 so olhava as 4 primeiras linhas, e a regressao passava verde aqui)
            ('quebra no meio', "for(let i=0;i<220;i++)console.log('  PASSOU  teste de mentira '+i);throw new Error('quebra no meio de mentira');", '5', False, ('ABORTADO', 'quebrou antes de terminar', 'nucleo-falso.js:1'))):
        io.open(fake, 'w', encoding='utf-8').write(js)
        io.open(minimo, 'w', encoding='utf-8').write(mn)
        r = subprocess.run([SH] + (['-e'] if rot.endswith('sh -e') else []) + [TRAVA.replace(chr(92), '/'), 'index.html', fake.replace(chr(92), '/'), minimo.replace(chr(92), '/')], capture_output=True, cwd=REPO)
        saida = (r.stdout + r.stderr).decode('utf-8', 'replace')
        certo = ((r.returncode == 0) == deve_passar) and all(x in saida for x in textos)
        if not certo: furou_portao += 1
        print('  %-18s exit=%s  %s' % (rot, r.returncode, 'ok' if certo else 'FUROU: ' + saida.strip().replace(chr(10), ' | ')[:150]))
    portao = 'provado' if not furou_portao else 'FUROU'

# ---- NEGATIVOS DOS CAMINHOS POR TEXTO (13/09, revisor fiacao r3 M1): quem mata a mutacao de um caminho e o app, nao o
# caminhos.js. Toda publicacao e o CI conferem por texto se cada mutacao ainda casa com o index.html. ----
print()
print('NEGATIVOS DOS CAMINHOS (a mutacao de cada caminho ainda casa com o index.html?):')
furou_neg = 0
CAM = os.path.join(REPO, 'caminhos.js')
if not os.path.isfile(CAM):
    print('  este repo nao tem caminhos.js: nada a conferir')
else:
    r = subprocess.run(['node', '-e', "const c=require(process.argv[1]);console.log(JSON.stringify((c.caminhos||[]).map(x=>({id:x.id,de:x.negativo&&x.negativo.de}))))", CAM], capture_output=True)
    if r.returncode != 0:
        furou_neg += 1
        print('  FUROU: nao consegui ler o caminhos.js — ' + (r.stdout + r.stderr).decode('utf-8', 'replace')[:200])
    else:
        # [v2.5, revisor fiacao r4 M1] ocorrencia dentro de comentario nao conta: a cura reescrita com a grafia antiga guardada num
        # comentario fazia o trecho "casar" e o negativo morto sair verde numa publicacao. Comentario = /* */ ou // depois de espaco ou
        # pontuacao de codigo (assim "image/*" e "https://" nao viram comentario).
        S_SEM_COMENT = re.sub(r'(?<=[\s;{}(),])//[^\n]*', '', re.sub(r'(?<=[\s;{}(),])/\*[\s\S]*?\*/', '', S))
        for cam in json.loads(r.stdout.decode('utf-8')):
            total = S.count(cam['de']) if cam.get('de') else 0
            n = S_SEM_COMENT.count(cam['de']) if cam.get('de') else 0
            if n < 1: furou_neg += 1
            print('  %-44s %s' % (cam['id'], ('ok     (%d no index.html, fora de comentario)' % n) if n >= 1 else ('MORTA  (sem negativo declarado)' if not cam.get('de') else ('MORTA  (o trecho so existe dentro de comentario)' if total else 'MORTA  (o trecho nao existe mais no index.html)'))))
print()
print('RESUMO DA PLANILHA: %d/%d mutacoes pegas pelos testes do nucleo · portao do nucleo %s · negativos dos caminhos %s' % (
    len(NUC) - furou_nuc, len(NUC), portao, 'ok' if not furou_neg else 'FUROU'))
# [v2.5, revisor fiacao r4 L3] tres estados tambem na SAIDA: NAO PROVADO (sem sh nesta maquina) sai 3, como a suite do runner; quem
# chama decide (o publicar.sh segue e marca o commit com SEM-PORTAO). Nunca 0, que e "provado".
# ---- PORTAS DA V2.6C A V2.6F (revisores fiacao r7 L2, r8 L3 e r9 M1): as curas das portas, guardadas por texto e por comportamento. Na v2.6e
# o texto bastava aparecer em qualquer lugar do arquivo: 3 guardas eram satisfeitas por outra linha ou por um comentario, 17 curas nao tinham
# guarda, e 4 regressoes com efeito (git mv da peca, o inventario no gatilho, a fase do push, o trap desligado logo depois de ligado) passavam
# com 300/300 e "PORTAS ok". Agora a regua e a das mutacoes: cada trecho aparece 1 vez, fora de comentario, ancorado na linha que cura (a fase
# junto do comando dela); e o pre-commit roda de verdade num repositorio temporario. ----
import shutil, tempfile
PUB = io.open(os.path.join(REPO, 'publicar.sh'), encoding='utf-8').read() if os.path.isfile(os.path.join(REPO, 'publicar.sh')) else ''
PCM = io.open(os.path.join(REPO, '.githooks', 'pre-commit'), encoding='utf-8').read() if os.path.isfile(os.path.join(REPO, '.githooks', 'pre-commit')) else ''
def _sem_coment_sh(t):
    return NL.join(l for l in t.replace(chr(13), '').split(NL) if not l.lstrip().startswith('#'))
furou_portas = 0
def porta(arq, txt, rot, trecho):
    global furou_portas
    n = _sem_coment_sh(txt).count(trecho)
    if n != 1:
        furou_portas += 1
        print('  PORTAS FUROU: %s, "%s": o trecho aparece %d vez(es) fora de comentario, e devia ser 1 (%s)' % (arq, rot, n, trecho.replace(NL, ' / ')[:150]))
for rot, trecho in (
        ('md5 do runner pelo conteudo', 'MD5_RUN=$(md5sum 2>/dev/null < "$RUNNER_CAMINHOS" | cut -c1-8) || MD5_RUN=""'),
        ('md5 fora de 8 hexadecimais vale desconhecido', 'printf \'%s\' "$MD5_RUN" | grep -qE \'^[0-9a-f]{8}$\' || MD5_RUN="desconhecido"'),
        ('runner= so da linha NEGATIVO-OK', "grep '^NEGATIVO-OK' | grep -oE 'runner=[0-9a-f]{8}([^0-9a-f]|$)'"),
        ('contagem tirada do resumo do runner, no codigo', "N_OK=$(grep -oE '^  [0-9]+ verdes / 0 vermelhos' \"$SAIDA_NEG\""),
        ('inventario na consulta do que mudou nesta publicacao', 'if [ -n "$(git status --porcelain -- caminhos.js caminhos-controles.json)" ]; then'),
        ('inventario no gatilho do negativo', 'N_CAM=$(git rev-list --count "$H_NEG"..HEAD -- caminhos.js caminhos-controles.json'),
        ('saida do negativo na hora, e o tee que falha diz que nada foi publicado', '} | tee "$SAIDA_NEG" \\' + NL + '        || { rm -f "$SAIDA_NEG" "$RC_ARQ"; echo "ABORTADO: nao consegui gravar a saida do controle negativo (disco cheio?). Nada foi publicado."; exit 1; }'),
        ('REPETIDA e PORTAS no filtro da suite', "grep -E 'RESUMO|FUROU|MORTA|REPETIDA|NAO PROVADO|PORTAS' | head -20"),
        ('trap no topo', 'trap interrompe INT TERM'),
        ('o trap so e desligado dentro da interrupcao', 'trap - INT TERM'),
        ('a interrupcao apaga os temporarios', 'interrompe() {' + NL + '  trap - INT TERM; limpa_pub'),
        ('os temporarios que a interrupcao apaga', 'limpa_pub() { for f in "${NOAR:-}" "${SAIDA_NEG:-}" "${RC_ARQ:-}"; do [ -n "$f" ] && rm -f "$f"; done; return 0; }'),
        ('saida 130 da interrupcao', '  esac' + NL + '  exit 130' + NL + '}' + NL + 'trap interrompe INT TERM'),
        ('mensagem do push', '"no push") echo "[publicar] interrompido no push: pode ter subido ou nao. Confira no GitHub antes de publicar de novo." ;;'),
        ('mensagem da conferencia do ar', '"na conferencia do ar") echo "[publicar] interrompido na conferencia do ar: a publicacao ja tinha sido feita." ;;'),
        ('mensagem do commit que ficou so neste computador, com o HEAD lido pelo proprio shell (v2.6f)', '"no commit") cabeca_agora; if [ -n "$CAB" ] && [ "$CAB" != "$H_ANTES" ]; then'),
        ('o HEAD lido sem processo novo (v2.6f)', '{ read -r LH < .git/HEAD; } 2>/dev/null || LH=""'),
        ('mensagem das outras fases', '*) echo "[publicar] interrompido $FASE. Nada foi publicado." ;;'),
        ('fase do build', 'FASE="no build"' + NL + 'if [ -f _build_deploy.py ] && [ -f "$SRC_DEV" ]; then'),
        ('fase do carimbo', 'FASE="no carimbo"' + NL + 'python - "$TAG" <<\'PY\''),
        ('fase da conferencia contra o app no ar', 'FASE="na conferencia contra o app no ar"' + NL + 'PULOU_CONTRA=""'),
        ('fase dos caminhos', 'FASE="nos caminhos do usuario"' + NL + 'if [ -f caminhos.js ] && [ -f "$RUNNER_CAMINHOS" ]; then'),
        ('fase do controle negativo', '      FASE="no controle negativo"' + NL + '      SAIDA_NEG=$(mktemp'),
        ('fase da trava', 'FASE="na trava do nucleo"' + NL + '[ -f trava-nucleo.sh ]'),
        ('fase da suite, com o aviso', '  FASE="na suite da vacina"' + NL + '  echo "[publicar] suite da vacina rodando: 2 a 4 min sem mostrar nada (interromper aqui nao publica nada)"'),
        ('HEAD guardado antes da fase do commit (v2.6f)', 'cabeca_agora; H_ANTES=$CAB' + NL + 'FASE="no commit"' + NL + 'git add -A .'),
        ('fase do push, e o push recusado avisa (v2.6f)', 'FASE="no push"' + NL + 'git push -q origin master || { echo "ABORTADO: o push nao foi aceito'),
        ('fase da conferencia do ar, depois do publicado', 'echo "publicado: $(git rev-parse --short HEAD) as $(date \'+%H:%M:%S\')"' + NL + 'FASE="na conferencia do ar"')):
    porta('publicar.sh', PUB, rot, trecho)
# [v2.6f, cenas K1f0 do autor] processo novo dentro da interrupcao trava ou falha com a tecla de verdade: o corpo da interrupcao nao chama o git
_pub_sc = _sem_coment_sh(PUB); _ini = _pub_sc.find('interrompe() {'); _fim = _pub_sc.find(NL + '}', _ini)
if _ini < 0 or _fim < 0 or 'git ' in _pub_sc[_ini:_fim] or '$(' in _pub_sc[_ini:_fim]:
    furou_portas += 1
    print('  PORTAS FUROU: publicar.sh chama processo novo dentro da interrupcao (git ou $(...)), que trava ou falha com a tecla de verdade')
for rot, trecho in (
        ('peca fora do indice barra', 'if ! git cat-file -e :checks-app.js 2>/dev/null; then'),
        ('ausente so e ambiente quando o HEAD tambem nao tem a peca', 'if git cat-file -e HEAD:checks-app.js 2>/dev/null; then'),
        ('renomeacao nao esconde a peca que sai', "MUDOU=$(git diff --cached --no-renames --name-only | grep -xE 'index.html|checks-app.js|checks-suite.py|testes-nucleo.js|testes-nucleo.minimo|trava-nucleo.sh' || true)"),
        ('renomeacao nao esconde o dado de preco', "DADO=$(git diff --cached --no-renames --name-only | grep -xE 'precos.json|robo/codigos.txt' || true)"),
        ('interrupcao do hook limpa e avisa', "trap 'limpa; echo \"[pre-commit] interrompido: nada foi commitado\"; exit 130' INT TERM"),
        ('a limpeza leva a pasta das pecas', 'limpa() { for f in "$TMP" "$BASE" "$PECAS" "$TP" "$TC"; do [ -n "$f" ] && rm -rf "$f"; done; return 0; }'),
        ('peca fora do commit barra', 'COMMIT BARRADO: ${par%%:*} nao esta neste commit'),
        ('temporarios com prefixo fixo (v2.6f)', 'tmpf() { mktemp "$TMPD/tcg-precommit.XXXXXX"'),
        ('pasta das pecas com prefixo fixo (v2.6f)', 'tmpd() { mktemp -d "$TMPD/tcg-precommit.XXXXXX"'),
        ('faxina dos temporarios de hook interrompido (v2.6f)', "find \"$TMPD\" -maxdepth 1 -name 'tcg-precommit.*' -mmin +10 -exec rm -rf {} + 2>/dev/null || true"),
        ('as pecas do indice na pasta com prefixo (v2.6f)', 'PECAS=$(tmpd)')):
    porta('.githooks/pre-commit', PCM, rot, trecho)
# comportamento: o pre-commit de verdade num repositorio temporario (so o git; nesses tres casos o hook barra antes de chamar o node)
if not shutil.which('git'):
    furou_portas += 1
    print('  PORTAS FUROU: sem git nesta maquina, o comportamento do pre-commit nao foi provado')
elif PCM:
    _envg = dict(os.environ, GIT_AUTHOR_NAME='suite', GIT_AUTHOR_EMAIL='suite@local', GIT_COMMITTER_NAME='suite', GIT_COMMITTER_EMAIL='suite@local')
    for _nome, _acao in (('git mv checks-app.js', ['mv', 'checks-app.js', 'vacina-renomeada.js']), ('git rm --cached checks-app.js', ['rm', '-q', '--cached', 'checks-app.js']),
                         ('git mv testes-nucleo.js', ['mv', 'testes-nucleo.js', 'testes-renomeados.js'])):
        _d = tempfile.mkdtemp(prefix='portas-')
        try:
            def _g(*a):
                return subprocess.run(['git', '-c', 'core.autocrlf=false'] + list(a), cwd=_d, capture_output=True, env=_envg)
            for _f in ('index.html', 'checks-app.js', 'testes-nucleo.js', 'testes-nucleo.minimo', 'trava-nucleo.sh', 'checks-suite.py'):
                if os.path.isfile(os.path.join(REPO, _f)): shutil.copy(os.path.join(REPO, _f), os.path.join(_d, _f))
            os.makedirs(os.path.join(_d, '.githooks')); shutil.copy(os.path.join(REPO, '.githooks', 'pre-commit'), os.path.join(_d, '.githooks', 'pre-commit'))
            os.chmod(os.path.join(_d, '.githooks', 'pre-commit'), 0o755)
            _g('init', '-q'); _g('add', '-A', '.'); _g('commit', '-q', '--no-verify', '-m', 'base'); _g('config', 'core.hooksPath', '.githooks')
            _h0 = _g('rev-parse', 'HEAD').stdout
            _g(*_acao)
            with io.open(os.path.join(_d, 'index.html'), 'a', encoding='utf-8', newline='') as _fh: _fh.write(NL)
            _g('add', 'index.html')
            _r = _g('commit', '-q', '-m', 'porta')
            _h1 = _g('rev-parse', 'HEAD').stdout
            _s = (_r.stdout + _r.stderr).decode('utf-8', 'replace')
            _ok = _r.returncode != 0 and 'COMMIT BARRADO' in _s and _h0 == _h1 and bool(_h0.strip())
            if not _ok: furou_portas += 1
            print('  comportamento do pre-commit, %-30s %s' % (_nome, 'barra ok' if _ok else 'FUROU (saida %d, HEAD %s): %s' % (_r.returncode, 'igual' if _h0 == _h1 else 'mudou', _s.strip()[-160:])))
        finally:
            shutil.rmtree(_d, ignore_errors=True)
print('PORTAS DA V2.6C A V2.6F: %s' % ('ok' if not furou_portas else 'FUROU (%d)' % furou_portas))
sys.exit(1 if (falhou or fp or furou_nuc or furou_portao or furou_neg or furou_portas) else (3 if portao == 'NAO PROVADO' else 0))
