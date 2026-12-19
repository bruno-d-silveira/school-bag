# Agentes de IA: primeira versão completa

*English: [AI_AGENTS.md](AI_AGENTS.md)*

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

## 1. Aplicações práticas

- **Pauta da semana da coordenação.** Urgente: ameaça, arma, fala em se machucar, desmaio, febre alta. Prioritário: chave de saúde (doença, fome, diarreia ou vômito) sempre, ou 3 ou mais chaves abertas, ou 2 temas diferentes. Acompanhar: o resto. Cada caso traz os minutos sugeridos na reunião.
- **Avisos da escola na pauta.** Fome em 3 ou mais alunos ao mesmo tempo (menos que isso apontaria quem são); lembrete de malária por 60 dias depois de um alerta de chuva forte; relatos em suaíli esperando leitura humana.
- **Alerta do tempo.** Aviso do KMD de severidade *Moderate* ou maior, para hoje ou os próximos 2 dias, cobrindo o ponto da escola, vira um comunicado para todos os professores, com os telefones de emergência (999 · Cruz Vermelha do Quênia 1199). Sem aviso, nada sai. Com o KMD fora do ar, a tela mostra o último aviso lido, com a hora.
- **Tradução.** Inglês, português e suaíli, só com modelo local, porque o relato tem o nome da criança.
- **Banco da entidade.** Caso imediato entra sozinho; os outros, a coordenação manda. A coordenação manda os casos ao centro da entidade, assinados; lá a administração e os profissionais que ela cadastra veem os casos, e cada visita vai para a trilha de auditoria.

## 2. Requisitos de implantação

- **Software:** Python 3.13, `pip install -r requirements.txt`, nenhum outro serviço. Banco SQLite em arquivo.
- **Hardware:** qualquer computador no modo só regras. Para modelo local, 8 GB de RAM e nenhuma placa de vídeo: `ollama pull gemma3:4b`.
- **Internet:** só para o painel de mar e chuva e o alerta do tempo. O resto funciona offline.
- **Escolher o modelo ("cole sua API"):** no `.env`, `CEF_LLM_PROVEDOR` = `nenhum` (regras), `ollama` (local), `compativel` (qualquer serviço no formato OpenAI: LM Studio ou llama.cpp na mesma máquina, ou um serviço na nuvem como Moonshot/Kimi ou OpenRouter, com endereço, chave e modelo) ou `groq` (nuvem, plano gratuito). Trocar é mudar a configuração, não o código.
- **Para implantação real:** HTTPS na frente da aplicação (um proxy reverso local, por exemplo), disco criptografado na máquina, backup criptografado e um `CEF_SEGREDO_PSEUDONIMO` fixo.
- **Quênia, Data Protection Act 2019** (por um resumo de escritório de advocacia; o site oficial não respondeu na consulta, em 06/12/2026): instituição de ensino e ONG precisam se registrar no ODPC, qualquer que seja o tamanho; saúde e detalhes de família são dado pessoal sensível; dado sensível só sai do Quênia com consentimento; vazamento é comunicado ao ODPC em até 72 horas. Escolher modelo na nuvem é, portanto, decisão da entidade, a responsável pelos dados.

## 3. Sustentabilidade

- **Custo:** zero no modo só regras e com modelo local. Serviço na nuvem, pago ou gratuito, é opcional.
- **Sem amarra:** qualquer provedor no formato OpenAI entra pelo `.env`; a lógica da decisão é Python simples, sem modelo dentro.
- **Falha sem queda:** modelo fora do ar, lento (limite de 30 s) ou sem cota não para o agente: as regras escrevem o texto, e a tela diz isso ("Texto escrito por: regras").
- **Testado:** 140 testes automáticos rodam sem internet e sem modelo.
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
| 3. Propriedade clara | falta uma declaração de propriedade explícita |
| 4. Independência de plataforma | todo modelo é opcional; só regras e modelos locais são as alternativas abertas |
| 5. Documentação | README, este documento, OpenAPI em `/docs` |
| 6. Extração de dados | todo dado pela API em JSON |
| 7. Privacidade e lei aplicável | só dados fictícios; implantação real pede registro no ODPC e política de privacidade sob o Data Protection Act 2019 do Quênia |
| 8. Padrões | OpenAPI, alertas CAP, códigos de tempo da WMO |
| 9. Não causar dano | pseudônimos, nenhum nome ao modelo, guarda de saída contra nomes, aprovação humana; falta um código de conduta |
