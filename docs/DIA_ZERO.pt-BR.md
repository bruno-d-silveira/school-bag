# Dia zero · leia antes de abrir o sistema

*Rascunho para a entidade. English: [DAY_ZERO.md](DAY_ZERO.md)*

Esta página responde a quatro perguntas antes de alguém digitar qualquer coisa: o dado é real, por onde um nome passa, quando entra o conselho jurídico, e quem é avisado num caso grave.

## 1. Hoje, toda pessoa no sistema é fictícia

- Os alunos, responsáveis, professores, relatos e senhas que vêm com o projeto são inventados. Os e-mails dos responsáveis terminam em `example.com`, um domínio reservado para exemplos.
- **Não digite nome, telefone, e-mail ou história real, nem como teste.** O software não sabe distinguir um nome real de um inventado. Esta regra depende das pessoas.
- Não mande as mensagens da demonstração a ninguém de fora da sessão.
- Dado real só começa depois que a entidade aprovar por escrito, com conselho jurídico (parte 3).

Se um nome real for digitado por engano, avise quem cuida da proteção de dados, feche as duas janelas e apague o teste (fim da parte 2).

## 2. Por onde um nome passa, e que rastro deixa

Com dado real, a resposta é sim: **o nome da criança passa pelo sistema**, porque o profissional precisa saber quem precisa de ajuda. Este é o caminho, do jeito que o código funciona hoje:

| Etapa | Leva o nome da criança? | Que rastro fica |
|---|---|---|
| Relato do professor | Sim, e tudo o que o professor escrever, inclusive o nome de outras pessoas | Banco da escola, **não cifrado** pelo software |
| Alerta para a entidade | Não. Só o nível e os temas, que podem ser dado de saúde | A trilha registra que foi aberto. Se houver canal, a mensagem também fica nesse serviço |
| Caso mandado ao centro pela internet | Sim: nome, turma, professor e o relato inteiro | Banco cifrado do centro |
| Caso no pen drive | Sim, o mesmo conteúdo | Um arquivo `.json`, assinado mas **não cifrado**: quem abrir, lê. Uma cópia também fica na pasta de downloads do navegador |
| Convite à família | Sim: nome e turma, nunca o relato | O papel, ou o e-mail nos serviços de quem manda e de quem recebe |
| Livro de registro (JSON ou CSV) | Sim | Um arquivo não cifrado |
| Trilha de auditoria | O código do aluno, não o nome. Traz o nome do funcionário (escola) ou o código dele (centro) | Permanente: o software não deixa mudar nem apagar linhas |

**Agentes de IA.** Nenhum modelo vem configurado, e o sistema funciona sem ele. Se a entidade escolher configurar um:

| Agente | O modelo recebe o nome da criança? |
|---|---|
| Pauta da semana | Não. Recebe um pseudônimo, os temas, o nível e as datas. Pseudônimo não é anônimo: quem tem o segredo da escola acha a criança |
| Resumo do centro | Não. Recebe números e os nomes das escolas |
| Alerta do tempo | Não. Nada de aluno |
| Tradução do relato | **Sim. Recebe o relato inteiro, com qualquer nome que estiver nele.** O software recusa se o modelo não estiver no mesmo computador. O que o software não consegue conferir está em [AGENTES_IA.pt-BR.md](AGENTES_IA.pt-BR.md) |

**Se a administração instalar um agente de IA no computador**, com ferramentas próprias para abrir arquivos, as travas deste sistema não valem para ele. Ele poderia ler o banco da escola, que não é cifrado. Ver [AGENTES_IA.pt-BR.md](AGENTES_IA.pt-BR.md), "O que sai do computador, e o que não sai".

**Quem pode abrir um nome.** Professor: as próprias turmas. Coordenação: a escola inteira. No centro, administração e proteção de dados: tudo. Profissional: os casos de todas as escolas. Quem não tem papel não vê aluno nenhum. O centro também aceita o caso de uma criança sem termo assinado, mostra a essas mesmas pessoas e lista como pendência.

**O que a entidade pode escolher**

- Sem modelo, sem canal e só papel: os dois primeiros já vêm assim. O botão de e-mail para a família continua na tela; não usar é regra para as pessoas.
- Tradução: deixar desligada, ou usar um modelo no mesmo computador.
- Casos: pela internet ou por pen drive.

**Para apagar o teste:** feche as duas janelas e apague `data/escola.db`, `data/centro.db`, os arquivos baixados `remessa-*.json` e `livro-de-registro-*.csv`, e as folhas impressas. Mensagem já enviada precisa ser apagada onde foi recebida.

## 3. O conselho jurídico vem antes do dado real, não depois

O autor do software não é advogado, e estes documentos não são conselho jurídico. Quem escolhe o assessor é a entidade; ele trabalha para a entidade e pode dizer não.

**Quando.** Agora, durante o teste. A nossa leitura da lei, para o assessor confirmar:

- Tratar dado de criança exige uma Avaliação de Impacto sobre a Proteção de Dados (Regulamento Geral de 2021, regra 49(1)(e)).
- O relatório da avaliação é entregue **sessenta dias antes** de o tratamento começar (Lei de Proteção de Dados de 2019, seção 31(5)). Se o Comissário não responder em até sessenta dias da entrega, vale como aprovado (regra 52(3)).

Ou seja, o dado real não pode começar na mesma semana da decisão.

**Como, passo a passo**

1. A entidade nomeia uma pessoa para acompanhar este assunto.
2. Escolhe um advogado. Se não tiver um, o [Pro Bono Institute of Kenya](https://www.vancecenter.org/?p=5890) liga organizações da sociedade civil a advogados voluntários.
3. Confere se o advogado tem o certificado de exercício em dia, no [portal da Law Society of Kenya](https://online.lsk.or.ke/), como orienta o [Judiciário](https://judiciary.go.ke/advocates/).
4. Entrega ao assessor esta página, [PROTECAO_DE_DADOS.pt-BR.md](PROTECAO_DE_DADOS.pt-BR.md), [PROTECAO_DA_CRIANCA.pt-BR.md](PROTECAO_DA_CRIANCA.pt-BR.md) e o [termo de matrícula](TERMO_DE_CONSENTIMENTO.pt-BR.md), e mostra o sistema com os dados fictícios. O assessor não precisa de dado real de criança para isso.
5. Pede por escrito as respostas às perguntas abaixo.
6. Prepara a avaliação de impacto com o assessor e entrega. A entidade também pode pedir ao escritório do Comissário conselho sobre os riscos e as medidas (regra 52(1)).
7. Decide por escrito: seguir, mudar algo antes, ou não seguir.

**Perguntas para o assessor**

1. Quem responde pelos dados: a entidade, a escola ou as duas? Quem precisa se registrar no ODPC?
2. O professor pode gravar um relato, e o centro pode receber, antes de o responsável assinar o termo? Em que casos vale a seção 33(4)?
3. Quando o perigo pode estar em casa, quem é avisado, e quem não é?
4. Um nome pode ir por e-mail? Que canal pode levar um alerta de saúde, se os servidores ficam fora do Quênia?
5. Um modelo de IA pode ser usado? Com pseudônimo? Para traduzir, no mesmo computador?
6. Por quanto tempo fica cada registro? Como o direito da família de pedir o apagamento convive com uma trilha que não se apaga?
7. E as outras pessoas citadas num relato: outra criança, um parente, um vizinho?
8. O termo de matrícula está claro, e em que línguas?
9. A entidade precisa de um encarregado de proteção de dados (seção 24)?

**Até estas respostas estarem por escrito, o sistema fica com dados fictícios.**

## 4. Num caso grave, quem é avisado?

**O software não chama ninguém.** Ele marca o relato e toca um sino na tela da coordenação. O sino só toca se essa página estiver aberta, com alguém dentro (cada entrada vale duas horas) e o som do computador ligado. Ele não manda mensagem sozinho, e o centro não tem sino. **Ele não é um serviço de emergência.** Pessoa avisa pessoa, e o registro vem depois.

Caso grave, aqui, é ameaça, arma, fala em se machucar, desmaio ou febre alta.

| Momento | O que a pessoa faz | O que o software faz |
|---|---|---|
| 1. Agora | Quem está com a criança fica com ela, pede socorro e avisa a pessoa de referência, de viva voz ou por telefone | Nada ainda |
| 2. Em seguida | O professor escreve o relato | Marca como perigo iminente, põe no topo da fila da coordenação e toca o sino, sem o nome. A tela do professor só diz que o relato foi enviado |
| 3. A coordenação ouve o sino | Abre o caso, aperta **Está comigo**, manda o aviso à pessoa de referência, e o caso ao centro | Abrir o caso cala o sino. Se ninguém assumir, encaminhar ou rever, o sino volta em dois minutos, mais longo, e a tela manda ligar para a pessoa de referência ou o substituto. **Está comigo** mantém o sino calado e registra quem assumiu. O aviso fica até o caso ser encaminhado, revisto ou recebido pelo centro. Prepara o aviso, sem o nome. Uma pessoa escolhe quem recebe e aperta enviar |
| 4. O profissional abre o centro | Lê o caso e cuida da criança | Mostra os casos imediatos primeiro. Registra quem abriu o caso, mas não quem assumiu nem como terminou |

A marcação pode falhar. Ela procura palavras em inglês e português. Um relato em kiswahili, ou que conte o perigo com outras palavras, **não** é marcado, e o sino não toca. Por isso o passo 1 nunca espera pelo sistema.

**Antes do dado real, a entidade preenche esta tabela.** Sem um nome e um substituto em cada linha, o sistema não recebe dado real.

| Papel | O que esta pessoa faz | Nome e telefone | Substituto |
|---|---|---|---|
| Pessoa de referência para casos graves | Recebe a ligação, decide quem age e confirma que alguém assumiu | [ ] | [ ] |
| Profissional de saúde mental ou de saúde | Dá o apoio psicológico ou o atendimento, ou encaminha a criança | [ ] | [ ] |
| Proteção da criança | Aciona o Children's Officer ou a polícia quando precisa | [ ] | [ ] |
| Administração da entidade | Providencia transporte, gente e recursos; não decide o cuidado | [ ] | [ ] |
| Apoio técnico | Mantém o sistema funcionando; não precisa ler os casos e não decide o cuidado | [ ] | [ ] |

- Se a pessoa de referência não atender em [minutos], ligue para o substituto.
- À noite, no fim de semana e nas férias, ligue para: [nome e telefone].
- Hospital mais perto: [ ]. Polícia: [ ]. Children's Officer: [ ].
- Linha de ajuda à criança no Quênia: 116, gratuita e 24 horas, segundo o [UNICEF](https://www.unicef.org/kenya/stories/call-help-open-line-protecting-children) (2021). A entidade confirma o número antes de pôr na parede.
- Se o perigo pode estar em casa, ou se a pessoa suspeita trabalha na escola ou na entidade, essa pessoa não é avisada. Ligue para: [nome e telefone].

No teste, treine isto com um caso inventado e meça o tempo até alguém dizer "está comigo".

*Fontes lidas em 26/12/2026: [Data Protection Act, 2019](https://www.odpc.go.ke/wp-content/uploads/2024/02/TheDataProtectionAct__No24of2019.pdf) e [Data Protection (General) Regulations, 2021](https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-GENERAL-REGULATIONS-2021-1.pdf), publicados pelo ODPC. O assessor confirma se houve mudança.*
