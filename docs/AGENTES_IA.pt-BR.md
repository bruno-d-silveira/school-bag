# Agentes de IA: primeira versão completa

*English: [AI_AGENTS.md](AI_AGENTS.md)*

**Estes agentes são do próprio projeto.** Estão escritos neste código, rodam nos computadores da escola e da entidade, e funcionam sem nenhum serviço de IA de fora. Eles não mandam para fora do computador nenhum dado de criança, de relato ou de funcionário. Um agente de IA de fora só entra se a entidade decidir instalar; o projeto não instala, e essa decisão tem regras próprias, em "O que sai do computador, e o que não sai".

O fluxo da escola funciona sem agente nenhum: o professor escreve o relato, o motor de chaves lê, a coordenação revisa e manda o caso para a entidade. Os agentes só levam informação dentro desse fluxo. Cada um faz três coisas e nada mais:

- **A · recebe** um pedido;
- **B · lê ou busca** só o que precisa;
- **C · retorna** a resposta, datada.

**As regras decidem; o modelo de linguagem só escreve.** Sem modelo nenhum, todo agente continua funcionando, e o texto sai das regras.

| Agente | A · recebe | B · lê ou busca | C · retorna | Nunca vê |
|---|---|---|---|---|
| Pauta da semana | pedido da coordenação | chaves abertas no banco de chaves, por **pseudônimo** | casos em ordem (urgente, prioritário, acompanhar), minutos de reunião, avisos da escola, lista de encaminhamentos | nome, turma, contato do responsável, o relato, a frase que disparou a chave |
| Alerta do tempo | pedido de professor ou da coordenação | avisos oficiais do KMD que cobrem o ponto da escola | o comunicado para todos os professores, ou nada | nada de aluno |
| Tradução do relato | pedido da coordenação | um relato | a tradução | — (só com modelo na mesma máquina) |

## O que sai do computador, e o que não sai

**O sistema não precisa de nenhum agente de IA.** Relatos, chaves, fila, sino, casos, trilha e documentos impressos são código comum e um banco no computador da escola. Os "agentes" acima fazem parte desse código. O projeto não instala nem configura modelo nenhum.

**Sem modelo (é assim que chega):**

| O que sai do computador da escola | Quando | O que leva |
|---|---|---|
| Pedido de previsão do tempo (Open-Meteo) | quando a coordenação ou o alerta pede a previsão | as coordenadas da escola; nada de pessoas |
| Avisos do tempo (KMD) | quando o alerta é pedido | nada; só lê uma página pública |
| Caso mandado ao centro da entidade | só quando a coordenação aperta o botão, ou leva o arquivo do pen drive | nome, turma, professor e o relato inteiro |
| Alerta para a entidade, convite à família | só quando uma pessoa manda | ver [DIA_ZERO.pt-BR.md](DIA_ZERO.pt-BR.md), parte 2 |

Nada mais sai por ação do próprio software.

**O que muda se a entidade configurar um modelo para os textos.** Só é aceito modelo no mesmo computador, então nada a mais sai:

| Função | O que o modelo local recebe |
|---|---|
| Pauta da semana | pseudônimo, temas, nível e datas; sem nome e sem relato |
| Comunicado do tempo | o aviso público |
| Resumo do centro | números e os nomes das escolas |
| Tradução do relato | o relato inteiro, com o nome |

**O limite desse modelo.** Ele recebe um texto e devolve um texto. O software não lhe dá ferramenta nenhuma: ele não busca contexto, não abre arquivo, não lê o banco, não usa a internet pelo sistema e não manda mensagem. Vê só o que está na tabela acima, e o texto dele vai para a tela, para uma pessoa ler.

**Como o modelo de fora é recusado.** O modelo só é usado quando tudo isto é verdade. Senão, nada é enviado: as regras escrevem os textos, e a tradução responde com erro:

1. o endereço do modelo é este mesmo computador (`localhost`, `127.0.0.1` ou `::1`);
2. o nome do modelo não termina em `cloud`. O Ollama tem modelos que mantêm o endereço local, mas [rodam nos servidores dele](https://docs.ollama.com/cloud);
3. o pedido vai sempre direto a esse endereço, sem passar pelo proxy do computador.

**O que o software não consegue conferir.** Ele não vê o que outro programa faz com o texto depois de receber. Um programa instalado neste computador pode repassar, ou um modelo de nuvem pode ter sido renomeado. Por isso, quem instala um modelo local precisa: desligar a nuvem do Ollama (`OLLAMA_NO_CLOUD=1`, [perguntas frequentes do Ollama](https://docs.ollama.com/faq)), tirar a internet e confirmar que a tradução continua funcionando.

**Outro caso: um agente de IA instalado no computador pela administração.** É um assistente com ferramentas próprias, de programação ou de área de trabalho, por exemplo, que abre arquivos, busca contexto e chama serviços. Ele **não** faz parte deste sistema, e nenhuma das travas acima vale para ele. O banco da escola não é cifrado, então um agente assim, se tiver acesso à pasta, consegue ler nomes e relatos e mandar para a empresa que roda o modelo dele. O mesmo vale para o arquivo do pen drive, as exportações e os PDFs.

Antes do dado real, a regra que sugerimos à entidade:

- nenhum agente de IA com acesso a arquivos nos computadores que guardam `data/escola.db`, `data/centro.db` ou os arquivos do pen drive;
- se precisar de um agente para outro trabalho, usar outro computador, ou outra conta do Windows sem acesso a essas pastas;
- nunca colar um relato num chat;
- todo agente novo é aprovado antes pela proteção de dados, com o assessor jurídico, e fica por escrito: o que lê, para onde manda e quem responde por ele.

## 1. Aplicações práticas

- **Pauta da semana da coordenação.** Urgente: ameaça, arma, fala em se machucar, desmaio, febre alta. Prioritário: chave de saúde (doença, fome, diarreia ou vômito) sempre, ou 3 ou mais chaves abertas, ou 2 temas diferentes. Acompanhar: o resto. Cada caso traz os minutos sugeridos na reunião.
- **Avisos da escola na pauta.** Fome em 3 ou mais alunos ao mesmo tempo (menos que isso apontaria quem são); lembrete de malária por 60 dias depois de um alerta de chuva forte; relatos em suaíli esperando leitura humana.
- **Alerta do tempo.** Aviso do KMD de severidade *Moderate* ou maior, para hoje ou os próximos 2 dias, cobrindo o ponto da escola, vira um comunicado para todos os professores, com os telefones de emergência (999 · Cruz Vermelha do Quênia 1199). Sem aviso, nada sai. Com o KMD fora do ar, a tela mostra o último aviso lido, com a hora.
- **Tradução.** Inglês, português e suaíli, só com modelo local, porque o relato tem o nome da criança.
- **Banco da entidade.** Caso imediato entra sozinho na lista de casos da escola; os outros, a coordenação inclui. Nenhum caso chega sozinho ao centro da entidade: a coordenação manda, assinados; lá a administração e os profissionais que ela cadastra veem os casos, e cada visita vai para a trilha de auditoria.

## 2. Requisitos de implantação

- **Software:** Python 3.13, `pip install -r requirements.txt`, nenhum outro serviço. Banco SQLite em arquivo.
- **Hardware:** qualquer computador no modo só regras. Para modelo local, 8 GB de RAM e nenhuma placa de vídeo: `ollama pull gemma3:4b`.
- **Internet:** só para o painel de mar e chuva e o alerta do tempo. O resto funciona offline.
- **Escolher o modelo:** no `.env`, `CEF_LLM_PROVEDOR` = `nenhum` (regras), `ollama` (local) ou `compativel` (LM Studio ou llama.cpp na mesma máquina). Trocar é mudar a configuração, não o código.
- **Para implantação real:** HTTPS na frente da aplicação (um proxy reverso local, por exemplo), disco criptografado na máquina, backup criptografado e um `CEF_SEGREDO_PSEUDONIMO` fixo.
- **Quênia, Data Protection Act 2019** ([texto oficial](https://www.odpc.go.ke/wp-content/uploads/2024/02/TheDataProtectionAct__No24of2019.pdf), lido em 27/12/2026): saúde e detalhes de família são dado pessoal sensível (seção 2); dado sensível só sai do Quênia com consentimento e confirmação de salvaguardas adequadas (seção 49(1)); vazamento com risco real de dano é comunicado ao ODPC em até 72 horas depois de tomar conhecimento (seção 43). Instituição de ensino precisa se registrar no ODPC, qualquer que seja o tamanho (guia do ODPC, em [PROTECAO_DE_DADOS.pt-BR.md](PROTECAO_DE_DADOS.pt-BR.md), seção 2); o assessor confirma quem mais precisa ([DIA_ZERO.pt-BR.md](DIA_ZERO.pt-BR.md), parte 3). Por isso o software não aceita modelo na nuvem.

## 3. Sustentabilidade

- **Custo:** zero no modo só regras e com modelo local.
- **Sem amarra:** qualquer programa local com o mesmo formato de chat (o da OpenAI) entra pelo `.env`; a lógica da decisão é Python simples, sem modelo dentro.
- **Falha sem queda:** modelo fora do ar ou lento (limite de 30 s) não para o agente: as regras escrevem o texto, e a tela diz isso ("Texto escrito por: regras").
- **Testado:** 163 testes automáticos rodam sem internet e sem modelo.
- **Aberto:** licença Apache-2.0.

## 4. Uso em ambiente comunitário

- **Local primeiro:** cada escola roda no seu computador; sem internet, a escola continua funcionando.
- **Humano no circuito:** os agentes não falam com a família, não dão diagnóstico e descrevem situações, nunca pessoas. Uma pessoa aperta *enviar* em toda mensagem, qualquer que seja o canal. A coordenação aprova o relato e pode descartar a chave que o motor errou.
- **Papéis:** professor (as próprias turmas), coordenação (a escola inteira). No centro da entidade: administração (tudo), proteção de dados (lê tudo, não muda nada), profissional (só os casos; o acesso pode ser revogado na hora).
- **Tudo datado:** quem abriu o quê, e quando, numa trilha de auditoria que só aceita inclusão; cinco senhas erradas travam aquele login por 15 minutos.
- **Idioma:** telas em inglês e português; relatos em inglês, português ou suaíli.

## Limites conhecidos

- O motor de chaves lê inglês e português, não suaíli, e não entende negação ("não bateu em ninguém" ainda dispara *conflito físico*).
- Alunos, disciplinas, calendário e a carta à família da demonstração ainda vêm da versão brasileira.
- O modelo de risco de evasão foi treinado com dados do ensino superior português (UCI 697). Fica como marcador até a escola ter dados próprios; nunca lê o relato nem as chaves.

## Padrão Digital Public Goods: onde estamos

| Indicador | Estado |
|---|---|
| 1. Relevância ODS | candidatos: ODS 4 (4.1, 4.a), 16.2 (violência contra crianças), 11.5/13.1 (resiliência a desastres) |
| 2. Licença aberta | Apache-2.0 |
| 3. Propriedade clara | declarada no README ("Dono") e no [NOTICE](../NOTICE) |
| 4. Independência de plataforma | todo modelo é opcional; só regras e modelos locais são as alternativas abertas |
| 5. Documentação | README, este documento, OpenAPI em `/docs` |
| 6. Extração de dados | todo dado pela API em JSON |
| 7. Privacidade e lei aplicável | só dados fictícios; implantação real pede registro no ODPC e política de privacidade sob o Data Protection Act 2019 do Quênia |
| 8. Padrões | OpenAPI, alertas CAP, códigos de tempo da WMO |
| 9. Não causar dano | pseudônimos, nenhum nome ao modelo, exceto na tradução opcional, guarda de saída contra nomes, aprovação humana; falta um código de conduta |
