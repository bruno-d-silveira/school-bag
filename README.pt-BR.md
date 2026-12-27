# school-bag · Conexão Escola-Família, Quênia

*English: [README.md](README.md)*

**Comece por aqui:** leia o [Dia zero](docs/DIA_ZERO.pt-BR.md) antes de abrir o sistema. Toda pessoa nele é fictícia.

Uma ferramenta para a escola registrar o que o professor observa, pôr a saúde do aluno na frente e ligar a escola, as famílias e os profissionais de saúde e de segurança pública da entidade. Esta versão está montada para uma escola em Kayole, Nairóbi.

A tela abre em inglês e troca para português com um clique. O professor escreve o relato em inglês, português ou kiswahili.

![O professor escreve o relato; a coordenação vê as chaves de perigo e manda o caso, assinado, ao centro da entidade, onde ele entra no banco cifrado, o agente resume os números e cada ação vai para a trilha de auditoria](docs/demo.gif)

## Premissas

O sistema parte destas premissas. O texto do termo e as regras de cada escola são decisão da entidade.

- **O cadastro é a porta.** A criança entra no projeto pelo cadastro da entidade, e a família (ou o responsável legal, no caso de criança órfã) assina o termo de adesão logo na entrada. O termo diz cada finalidade: registro escolar, acompanhamento de caso pela entidade e pelos profissionais dela, contato com a família pelo canal que a entidade escolheu. Pode ser revogado a qualquer momento.
- **Um ano letivo de cada vez.** O termo vale até o fim do ano letivo e é assinado de novo para o próximo.
- **A entidade guarda o próprio registro.** O livro de registro pode ser impresso e guardado à mão, ou salvo em HD ou pen drive, sem nuvem e sem terceiros. A cópia impressa continua sendo dado de criança: armário trancado, acesso restrito, descarte seguro.
- **Pessoas conduzem o processo.** O sistema guarda o registro; cadastrar, conferir o responsável e acompanhar cada caso pedem expertise humana. Jovens que crescem no projeto podem virar os mentores dele.

## Como funciona

| Quem | Faz | Vê |
|---|---|---|
| Professor (senha) | escolhe o aluno, marca o idioma do relato, escreve e assina com o nome completo | só as turmas dele |
| Coordenação (senha) | abre a fila, aprova, manda o caso para o banco da entidade ou para o profissional de saúde, imprime o documento para o Children's Officer | a escola toda, a trilha de acessos, a barra lateral do agente |
| Administração, proteção de dados e profissionais da entidade | trabalham no centro da entidade (`centro/`, painel em `/painel`), nunca no app da escola | veja "Centro da entidade" abaixo |
| Família | recebe o convite para conversar | documento impresso ou mensagem, sem a lista de fatores |

## Três níveis, saúde na frente

O relato é texto livre. Um motor de chaves escrito à mão (`app/chaves.py`, sem IA) lê o texto e devolve só o tema da situação, com a frase que o disparou.

| Nível | Chaves | O que acontece |
|---|---|---|
| imediata | ameaça, arma, fala em se machucar, desmaio, febre alta | o caso entra sozinho na lista de casos da escola, e um sino toca na tela da coordenação enquanto essa página estiver aberta; a coordenação manda ao centro, e a tela oferece a notificação pelo canal da entidade |
| saúde | doença, fome, diarreia ou vômito | sempre prioritário na pauta |
| atenção | conflito físico, discurso de ódio, discurso sombrio, bullying, isolamento, faltas e atrasos, problemas pessoais ou familiares, substâncias, companhias | pauta normal |

- A chave descreve a situação, nunca a pessoa.
- O motor lê inglês e português, com termos do Quênia (`panga`, `bhang`, `miraa`). Relato em kiswahili não dispara chave: recebe a etiqueta "leitura humana" e espera a coordenação. O motor não adivinha idioma.
- O motor não entende negação, por isso a coordenação pode descartar uma chave errada.
- Melhor um falso negativo do que um falso positivo: aviso do tempo Minor ou Unknown não acende nada, e a regra da fome só fala a partir de 3 alunos, porque um número menor apontaria quem é.

## Notificação

A entidade escolhe o canal no `.env` da escola (`CEF_CANAL`): WhatsApp, SMS, e-mail ou nenhum. Quem manda é sempre uma pessoa. Com WhatsApp ou SMS a tela monta um link com o texto pronto; com e-mail, um `mailto`; com nenhum (o padrão), mostra o texto para copiar. A mensagem urgente diz o nível e os temas, nunca o nome do aluno. Não há API de mensagem no código. Abrir a notificação fica na trilha. O aviso do tempo da semana sai do mesmo jeito. Antes de escolher um canal hospedado fora do Quênia para alertas de saúde, veja a nota de transferência em [docs/PROTECAO_DE_DADOS.pt-BR.md](docs/PROTECAO_DE_DADOS.pt-BR.md).

## Agentes: as regras decidem, o modelo só escreve

Os agentes são do próprio projeto e funcionam sem nenhum serviço de IA de fora. O agente mora numa barra lateral na tela da coordenação (botão "Agentes", no canto inferior direito).

- **Pauta da semana:** casos abertos por pseudônimo, em ordem de urgente, prioritário (saúde conta sempre como prioritário) e acompanhar, com os minutos de reunião sugeridos. O agente nunca vê nome nem relato.
- **Alerta do tempo:** os alertas oficiais do KMD que cobrem o ponto da escola. Sem aviso, nada sai.
- **Tradução do relato:** só com modelo na mesma máquina, para o relato não sair dela.

Sem modelo, os textos saem das regras. Com modelo, uma guarda barra a pauta ou o resumo que voltar com nome. A tradução é a exceção: recebe o relato inteiro.

| Provedor | Onde | O que sai |
|---|---|---|
| nenhum | — | nada |
| Ollama (`gemma3:4b`) | local, offline, com a nuvem do Ollama desligada | nada sai da máquina |
| Compatível | LM Studio ou llama.cpp na mesma máquina | nada sai da máquina |

Modelo fora deste computador não é aceito: com endereço de fora ou modelo de nuvem, as regras escrevem o texto e nada é enviado.

## Mar e chuva

| Fonte (pública, sem chave) | O que traz |
|---|---|
| [Alertas CAP do KMD](https://meteo.go.ke/api/cap/rss.xml) | avisos oficiais; um alerta só vale se o ponto da escola cair dentro do polígono do alerta |
| [Open-Meteo Forecast](https://open-meteo.com/en/docs) | chuva, temperatura e o tempo de cada dia, nas coordenadas da escola |
| [Open-Meteo Marine](https://open-meteo.com/en/docs/marine-weather-api) | onda no mar aberto e na praia de Diani, swell, nível do mar |

- Moderate → atenção; Severe e Extreme → alerta. Alerta vencido fica de fora.
- Depois de um alerta de chuva forte, a pauta mostra o lembrete da malária por 60 dias.
- Telefone de emergência nos avisos: 999 · Kenya Red Cross 1199 (conferido na página de contato da Kenya Red Cross em 05/12/2026).
- É a única parte que precisa de internet. Com uma fonte fora do ar, a rota responde 503 e o resto segue funcionando; o alerta do tempo mostra o último lido, com a hora.

## Modelo de evasão: fica por enquanto, não vale para o Quênia

A coordenação ainda vê uma estimativa de risco de evasão, de um modelo treinado com a base [UCI 697](https://archive.ics.uci.edu/dataset/697) (4.424 estudantes do ensino superior em Portugal, CC BY 4.0). Ele **não** vale para uma escola de ensino fundamental ou médio no Quênia: fica nesta versão como provisório, até a escola ter dado próprio. O modelo nunca lê o relato nem as chaves.

## Centro da entidade

Um serviço separado, da entidade (`uvicorn centro.main:app --port 8030`), ao qual todas as escolas se conectam. O painel da administração abre em `/painel`; a mesma API está no Swagger em `/docs`.

- **Papéis:** administração (registra e muda), proteção de dados (lê tudo, não muda nada), profissional (saúde ou segurança pública: vê só os casos; cada caso aberto vai para a trilha).
- **Agente · resumo da entidade:** recebe o pedido, lê só números (casos por nível e escola, pendências de registro, termos vencidos ou a vencer, escolas que pararam de mandar) e devolve o resumo, datado. As regras escolhem os alertas; um modelo, se houver, só reescreve os números, e texto com nome de aluno é derrubado.

- **Banco cifrado** (SQLCipher): sem a `CEF_CENTRO_CHAVE`, o arquivo é ilegível, e o centro não sobe.
- **Registro declarado:** funcionários (administração e proteção de dados), escolas (cada uma com a sua chave), alunos com data de nascimento, responsáveis com o jeito como a autoridade foi conferida (formulário assinado, documento oficial, assinatura eletrônica ou documento de tutela), e o termo de adesão por finalidade, válido até o fim do ano letivo.
- **Casos das escolas,** assinados por cada escola (HMAC-SHA256), pela internet ou por pen drive: o mesmo arquivo nos dois caminhos. Arquivo alterado, ou de outra escola, é recusado.
- **Pendências de registro:** caso de criança fora do registro, ou com o termo vencido, entra na lista para a entidade regularizar a partir da ficha de cadastro dela.
- **Livro de registro** em JSON ou CSV, para imprimir ou guardar em disco. Cada exportação, login, leitura e mudança vai para a trilha, que só aceita inclusão.
- **Primeiro acesso:** `python -m centro.primeiro_acesso "Nome"` cria a primeira conta da administração; a senha é digitada e nunca aparece.

## Proteção de dados

- Senha guardada só como hash PBKDF2-SHA256 com sal.
- Cinco senhas erradas seguidas bloqueiam o login daquele usuário por 15 minutos.
- O login dá um passe temporário (2 h, só na memória). Revogar um profissional vale na hora, mesmo com o passe aberto.
- O profissional nunca vê o cadastro de alunos, a fila nem o agente.
- Trilha de auditoria só de inclusão: gatilhos do SQLite barram alterar ou apagar uma linha.
- Relato e chave aparecem como texto, nunca como código de página.
- Nomes e senhas da demonstração são fictícios. `data/escola.db` e `.env` não vão para o repositório.

## Rodar

```bash
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload
```

- Telas: http://127.0.0.1:8000 · documentação da API: http://127.0.0.1:8000/docs
- Senhas de demonstração: professor `escola2026`, coordenação `coord2026`. O centro da entidade não tem senha de demonstração: o primeiro administrador nasce com `python -m centro.primeiro_acesso`.
- No `.env`, ponha em `CEF_ESCOLA_LAT` e `CEF_ESCOLA_LON` o ponto da escola.

## Rodar a escola com o centro

A escola funciona sozinha: a coordenação salva os casos num arquivo para o pen drive. Para ligar a escola ao centro da entidade no mesmo computador, use dois terminais na pasta do projeto, os dois com o ambiente virtual ativo.

1. Gere a chave do banco cifrado do centro e ponha no `.env` como `CEF_CENTRO_CHAVE`. Guarde uma cópia fora do computador: sem a chave, o banco não abre.

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

2. Crie a primeira pessoa da administração. A senha (10 caracteres ou mais) é digitada e não aparece; a conta é `F001`.

```bash
python -m centro.primeiro_acesso "Nome"
```

3. Terminal 1, o centro. O painel abre em http://127.0.0.1:8030/painel e a API em http://127.0.0.1:8030/docs.

```bash
uvicorn centro.main:app --port 8030
```

4. No painel, **Escolas** → registrar a escola. A chave dela aparece uma vez só, numa janela com as três linhas do `.env` e o botão **Copiar**. Se a chave se perder, **Chave nova** dá outra à mesma escola, e a antiga para de valer.
5. No `.env`, preencha `CEF_ESCOLA_ID` e `CEF_ESCOLA_CHAVE` com o código e a chave da escola, e `CEF_CENTRO_URL=http://127.0.0.1:8030`.
6. Terminal 2, a escola, como em "Rodar". Na Coordenação, **Mandar ao centro** envia os casos; **Arquivo para o pen drive** salva o mesmo arquivo assinado, que o centro recebe em **Escolas** → subir o arquivo.

## Testes

```bash
python -m pytest -q
```

Sem rede e sem modelo: as fontes públicas e o modelo são trocados por dados montados.

## Mapa do projeto

O código está em português, a língua do projeto original. Este mapa e o glossário abaixo são a porta de entrada.

| Caminho | O que faz |
|---|---|
| `app/main.py` | Entrada da escola: as telas em `/web`, a API em `/v1`, o Swagger em `/docs` |
| `web/index.html` | As telas da escola: Professor e Coordenação, em inglês e português |
| `app/escola.py` | O banco SQLite da escola: alunos, professores, coordenação, relatos, chaves e a trilha de auditoria |
| `app/chaves.py` | Motor de chaves, sem IA: lê o relato e devolve só o tema e a frase que o disparou |
| `app/routers/escola.py` | Fluxo do professor e da coordenação: entrar, escrever o relato, aprovar, imprimir |
| `app/routers/ocorrencias.py` | O banco de ocorrências da escola: encaminhar o caso e notificar a entidade |
| `app/corneteiro.py` | O sino do caso grave: quais casos em aberto tocam agora, sem o nome da criança |
| `app/remessa.py`, `app/routers/centro.py` | O lado da escola na ligação com o centro: monta, assina e manda os casos, ou salva o arquivo do pen drive |
| `app/agentes/` | Agentes da escola: pauta da semana da coordenação (`coordenacao.py`), alerta do tempo (`cenario.py`, `kmd.py`), o modelo de linguagem que só escreve (`modelo.py`) e as guardas do que entra e sai (`guarda.py`) |
| `app/clima.py`, `app/routers/clima.py` | Previsão de mar e chuva para sete dias e os avisos oficiais do KMD |
| `app/seguranca.py`, `app/sessoes.py` | Hash das senhas, bloqueio do login e passes temporários |
| `app/schemas.py` | Contratos da API (Pydantic): o que entra e o que sai |
| `app/services.py`, `app/regras.py`, `treinar.py`, `models/` | O modelo de evasão (provisório, veja acima): treino, inferência, níveis de risco |
| `app/indicadores.py`, `app/routers/indicadores.py`, `app/routers/predicao.py` | Indicadores da base de treino, rotas de saúde do serviço e de inferência |
| `centro/main.py` | Entrada do centro da entidade: API e painel |
| `centro/banco.py` | O banco cifrado do centro (SQLCipher): registro, casos, livro de registro, trilha só de acréscimo |
| `centro/remessa.py` | Assinatura do pacote que cada escola manda (HMAC-SHA256) |
| `centro/agente.py` | O agente do centro: o resumo da entidade, só com números |
| `centro/painel.html` | O painel da administração |
| `centro/primeiro_acesso.py` | Cria a primeira pessoa da administração, só com o centro vazio |
| `centro/schemas.py` | Contratos da API do centro |
| `data/`, `gerar_*.py` | Dados fictícios de demonstração e os scripts que os geram; `data/data.csv` é a base de treino UCI 697 |
| `tests/` | Testes, um arquivo por área |
| `docs/AGENTES_IA.pt-BR.md` | Os agentes em detalhe |

**Glossário**

| Português | Inglês |
|---|---|
| `aluno`, `matrícula` | student, enrolment number |
| `professor`, `coordenação` | teacher, coordination |
| `relato`, `registro` | the teacher's report, a saved report |
| `chave`, `gravidade` | key (a theme found in the report), severity |
| `ocorrência`, `caso`, `encaminhar` | case, case, refer |
| `trilha`, `acessos` | audit trail, access history |
| `pauta`, `cenário` | weekly agenda, weather scenario |
| `entidade`, `centro` | the organisation, its centre |
| `remessa` | the signed packet of cases a school sends to the centre |
| `funcionário`, `responsável` | staff member, guardian |
| `consentimento`, `termo de adesão` | consent, enrolment term |
| `livro`, `pendência` | registry book, pending registration |
| `passe`, `senha` | temporary pass, password |

## O que ainda vem do Brasil

Os alunos de demonstração, as disciplinas e o calendário escolar (fevereiro a dezembro) vêm da versão brasileira do projeto. A carta para a família está em português. São as próximas coisas a adaptar com a escola.

## Propósito e os Objetivos de Desenvolvimento Sustentável

O school-bag serve a dois Objetivos de Desenvolvimento Sustentável das Nações Unidas:

- **ODS 4, Educação de Qualidade, meta 4.1:** até 2030, garantir que todas as meninas e meninos completem o ensino primário e secundário gratuito, equitativo e de qualidade, com resultados de aprendizagem relevantes e eficazes. O sistema ajuda a escola a perceber a tempo a criança que está ficando para trás ou prestes a abandonar a escola.
- **ODS 16, meta 16.2:** acabar com o abuso, a exploração, o tráfico e todas as formas de violência e tortura contra crianças. O sistema leva o caso de perigo às pessoas que protegem a criança.

## Piloto e políticas

- **[Dia zero: dados fictícios, o caminho de um nome, conselho jurídico](docs/DIA_ZERO.pt-BR.md)**
- [Agentes de IA: o que fazem, o que sai do computador e o que não sai](docs/AGENTES_IA.pt-BR.md)
- [Início rápido: instalação passo a passo](docs/INICIO_RAPIDO.pt-BR.md)
- [Plano do piloto](docs/PLANO_DO_PILOTO.pt-BR.md)
- [Proteção da criança e "não causar dano"](docs/PROTECAO_DA_CRIANCA.pt-BR.md)
- [Proteção de dados](docs/PROTECAO_DE_DADOS.pt-BR.md)
- [Procedimentos de operação](docs/PROCEDIMENTOS.pt-BR.md)
- [Modelo do termo de matrícula](docs/TERMO_DE_CONSENTIMENTO.pt-BR.md)
- [Política de conteúdo](docs/POLITICA_DE_CONTEUDO.pt-BR.md)

## Dono

O school-bag foi criado por Bruno Duarte da Silveira, que detém o direito autoral (ver [NOTICE](NOTICE)) e mantém o projeto. Dúvidas e contribuições vão pelas issues deste repositório.

## Licença

O código está sob a licença [Apache-2.0](LICENSE): qualquer entidade, escola ou voluntário pode usar, copiar, mudar e instalar, sem custo, mantendo o aviso da licença. A base de treino `data/data.csv` ([UCI 697](https://archive.ics.uci.edu/dataset/697)) tem licença própria, CC BY 4.0, que pede o crédito à fonte.
