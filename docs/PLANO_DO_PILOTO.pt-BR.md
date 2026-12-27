# Plano do piloto · school-bag

*Rascunho para conversar com a entidade. English: [PILOT_PLAN.md](PILOT_PLAN.md)*

Este plano propõe um piloto pequeno para a entidade avaliar se o school-bag serve aos seus programas e escolas antes de qualquer uso maior. Todo número entre colchetes é uma proposta que a entidade confirma ou muda.

## 1. O que o piloto responde

1. Professores e coordenadores acham o fluxo útil e claro na rotina?
2. O caso chega à pessoa certa da entidade a tempo, com o nível certo (imediato, saúde, atenção)?
3. O que precisa mudar antes de o sistema guardar dados reais de crianças: palavras, línguas, papéis, procedimentos, equipamento?

## 2. Duas fases, dado real só depois da aprovação

| Fase | Dados | Quem | Quando termina |
|---|---|---|---|
| **1. Teste com dados fictícios** | Só os alunos, professores e relatos fictícios que o projeto gera (`gerar_*_ficticios.py`). Nenhum dado real de criança, família ou funcionário. | Equipe de [uma] escola e da entidade | Depois de [uma] sessão de trabalho e de uma rodada de retorno por escrito |
| **2. Uso acompanhado com dados reais** | Dados reais, com o termo de matrícula assinado | A mesma escola, num período limitado escolhido pela entidade | Só começa depois que a entidade aprovar por escrito a lista da seção 6 |

A fase 1 pode começar assim que a entidade escolher a escola e os participantes. Não precisa de termo de consentimento, porque nenhum dado de pessoa real entra no sistema.

## 3. Participantes (fase 1)

| Papel | Número proposto | Usa |
|---|---|---|
| Professores | [2 a 4] | app da escola: escrevem e assinam relatos |
| Coordenação da escola | [1 a 2] | app da escola: fila, aprovação, envio do caso |
| Administração da entidade | [1] | centro: escolas, registro, casos |
| Proteção de dados da entidade | [1] | centro: lê tudo, não muda nada |
| Profissional de saúde ou de proteção da criança | [1] | centro: vê só os casos |

Até [10] adultos no total. O piloto é pequeno de propósito, como um piloto pequeno deve ser: poucas pessoas, uma escola, para todo problema ser visto e corrigido antes de o sistema crescer. Os alunos não usam o sistema.

## 4. Roteiro da sessão (fase 1)

| Passo | Tempo | O que acontece |
|---|---|---|
| 1 | [30 min] | Apresentação: o que o sistema faz e o que nunca faz ([PROTECAO_DA_CRIANCA.pt-BR.md](PROTECAO_DA_CRIANCA.pt-BR.md)) |
| 2 | [30 min] | A administração da entidade cria a escola no centro e conecta |
| 3 | [60 min] | Professores escrevem relatos fictícios, em inglês e em kiswahili; a coordenação trabalha a fila |
| 4 | [30 min] | Os casos vão ao centro, pela internet e por pen drive; o profissional abre; a trilha é conferida |
| 5 | [30 min] | Rodada de retorno, com as perguntas da seção 7 |

## 5. Equipamento

- Um computador para o centro da entidade e um para a escola (no teste, o mesmo computador serve).
- Windows, macOS ou Linux com Python 3.13; a instalação segue o README, "Run the school with the centre".
- Internet é opcional: os casos podem ir por pen drive.
- Uma pessoa do projeto pode acompanhar a sessão, presencialmente ou por videochamada, para ajudar na instalação.

## 6. Lista antes da fase 2 (dados reais)

A entidade decide cada item. Nada aqui é decidido pelo software.

- [ ] Registro da entidade (e, se exigido, de cada escola) no Escritório do Comissário de Proteção de Dados (ODPC). A Nota de Orientação do ODPC para o Setor de Educação (dezembro de 2023) diz que instituições de ensino têm registro obrigatório, seja qual for o tamanho.
- [ ] Conselho jurídico obtido por escrito, conforme [DIA_ZERO.pt-BR.md](DIA_ZERO.pt-BR.md), parte 3.
- [ ] Avaliação de Impacto sobre a Proteção de Dados feita, com o relatório entregue sessenta dias antes do tratamento. Ver [PROTECAO_DE_DADOS.pt-BR.md](PROTECAO_DE_DADOS.pt-BR.md), seção 5.
- [ ] Termo de matrícula aprovado pela entidade, traduzido onde precisar e assinado por cada pai, mãe ou responsável ([TERMO_DE_CONSENTIMENTO.pt-BR.md](TERMO_DE_CONSENTIMENTO.pt-BR.md)).
- [ ] Política de proteção da criança da entidade ligada aos procedimentos do sistema ([PROTECAO_DA_CRIANCA.pt-BR.md](PROTECAO_DA_CRIANCA.pt-BR.md)).
- [ ] Procedimentos com pessoas nomeadas ([PROCEDIMENTOS.pt-BR.md](PROCEDIMENTOS.pt-BR.md)).
- [ ] Os itens técnicos em aberto de [PROTECAO_DE_DADOS.pt-BR.md](PROTECAO_DE_DADOS.pt-BR.md), seção 7, resolvidos ou aceitos por escrito.
- [ ] Os itens da seção do README "What still comes from Brazil" adaptados com a escola (calendário, disciplinas, carta à família).

## 7. Perguntas de retorno

1. Qual passo demorou mais, e por quê?
2. Alguma palavra das telas ficou confusa ou errada para uma escola do Quênia?
3. Algum nível (imediato, saúde, atenção) pareceu errado para um relato fictício? Qual?
4. Do que a escola precisaria que o sistema não faz?
5. O que o sistema faz que a escola preferiria que não fizesse?
6. Quem, na escola e na entidade, cuidaria de cada procedimento?

## 8. Depois do piloto: crescer passo a passo

- **De uma escola ao programa.** O site da entidade diz que ela apoia mais de 230 crianças por ano na escola. O sistema foi feito para crescer até todas elas e mais escolas: cada escola se conecta ao mesmo centro da entidade com a sua própria chave. Cresce um passo por vez, só depois de o passo anterior ser revisto.
- **Ajustar o código a cada passo.** O retorno de cada passo ajusta o sistema: as chaves de perigo, as palavras das telas, as línguas, os papéis. O que o piloto ensina vai para o código antes do passo seguinte.
- **O modelo de evasão hoje.** A estimativa de risco que a coordenação vê é treinada com uma base pública de uma instituição de ensino superior de Portugal: [UCI 697](https://archive.ics.uci.edu/dataset/697), 4.424 estudantes do ensino superior, CC BY 4.0. É um tapa-buraco. Não vale para uma escola de ensino fundamental ou médio do Quênia, e nunca lê o relato nem as chaves.
- **O projeto do Quênia como base do futuro.** À medida que o programa cresce, os próprios registros dele podem substituir a base de Portugal: um modelo treinado com a realidade das escolas do Quênia. Com a aprovação da entidade, e só com dados anonimizados e agregados, como a lei do Quênia permite e as famílias concordaram, esses resultados podem servir depois de base para estudos de outras organizações que trabalham com crianças. Esse uso seria uma finalidade nova, que só entra no termo de matrícula se a entidade decidir.

## 9. O que o projeto oferece

- O código, sob a licença Apache-2.0, sem custo.
- Ajuda na instalação e na adaptação de telas e chaves depois do retorno, como combinado com a entidade.
- Estes documentos, que a entidade pode mudar para caber nas suas políticas.
