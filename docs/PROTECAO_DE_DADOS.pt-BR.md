# Proteção de dados · school-bag

*Rascunho para a entidade e o seu assessor jurídico. Descreve o que o software faz; as decisões legais são da entidade. English: [DATA_PROTECTION.md](DATA_PROTECTION.md)*

## 1. Papéis

- **A entidade é a controladora** do banco do centro: decide por que e como o dado é tratado, e guarda os registros.
- **Cada escola** guarda o seu próprio banco local de relatos. Se a escola é controladora, operadora ou as duas coisas, quem confirma é o assessor jurídico da entidade.
- **O projeto** que escreveu o software não recebe, não hospeda e não vê nenhum dado. O software roda nos computadores da própria entidade e das escolas.

## 2. Base legal usada neste rascunho

| Fonte | O que diz que importa aqui |
|---|---|
| Lei de Proteção de Dados de 2019, seção 33 | Dado de criança é tratado com o consentimento do pai, mãe ou responsável, de um jeito que proteja e promova os direitos e o melhor interesse da criança. |
| Lei de Proteção de Dados de 2019, seção 33(4) | Quem presta exclusivamente serviço de aconselhamento ou de proteção a uma criança pode não precisar do consentimento dos pais (como explica a nota do ODPC sobre crianças, seção 9.7). |
| Lei de Proteção de Dados de 2019, seção 43 | Vazamento com risco real de dano é comunicado ao Comissário de Dados em até 72 horas depois de se tomar conhecimento. |
| Lei de Proteção de Dados de 2019, seções 48 e 49 | Dado pessoal só vai para outro país com prova de garantias adequadas dada ao Comissário de Dados, ou num dos casos listados (s. 48). Dado sensível, que inclui o estado de saúde (s. 2), só sai do Quênia com o consentimento do titular e a confirmação de garantias adequadas (s. 49(1)). A nota do ODPC sobre crianças aplica as mesmas condições aos dados de crianças. |
| Regulamento de Registro de Controladores e Operadores de Dados, 2021 | Registro de controladores e operadores no ODPC. |
| Nota de Orientação do ODPC para o Setor de Educação (dezembro de 2023) | Instituições de ensino têm registro obrigatório, seja qual for o tamanho; a Avaliação de Impacto deve ser feita antes do tratamento. |
| Nota de Orientação do ODPC para o Tratamento de Dados de Crianças (2025) | Seção 9: melhor interesse da criança, consentimento do pai, mãe ou responsável, verificação da autoridade do responsável, verificação de idade, direitos da criança, exceção ao consentimento dos pais. Seção 12: Avaliação de Impacto para tratamento de alto risco de dados de criança. |

## 3. Como o software apoia esses deveres

| Dever | No software |
|---|---|
| Consentimento do responsável (s. 33; nota 9.2) | O centro só registra aluno menor de 18 anos com um responsável registrado e o consentimento dele. O consentimento é gravado por finalidade (registro escolar, acompanhamento de caso, contato com a família pelo canal da entidade), com quem deu, quando, quem registrou e a revogação. |
| Verificação da autoridade do responsável (nota 9.3) | Cada responsável é gravado com o jeito como a autoridade dele foi conferida: formulário assinado, documento oficial, assinatura eletrônica ou documento de tutela (ordem do tribunal, Children's Officer ou o lar que acolhe a criança). |
| Verificação de idade (nota 9.4) | A data de nascimento é gravada, e o software trata como criança quem tem menos de 18 anos. O aluno de 18 anos ou mais consente por si mesmo. |
| Limitação de finalidade | O consentimento é por finalidade e vale até o fim do ano letivo; depois, renova. Sem o consentimento do registro escolar, o aluno sai da lista ativa. |
| Minimização | Notificação sem nome; o convite à família leva o nome (seção 7, item 6). Agentes de IA não recebem nome, exceto a tradução opcional do relato ([DIA_ZERO.pt-BR.md](DIA_ZERO.pt-BR.md), parte 2). Sem foto, voz, biometria ou rastreamento. |
| Segurança | Banco do centro inteiro cifrado (SQLCipher, AES-256); sem a chave, o centro não sobe. Senhas guardadas só como hash PBKDF2-SHA256 com sal. Cinco senhas erradas bloqueiam o login por 15 minutos. O passe temporário vence em 2 horas. A chave da escola é guardada só como hash. O caso vai assinado pela escola (HMAC-SHA256); arquivo alterado é recusado. |
| Prestação de contas | Trilha só de inclusão de todo login, leitura, exportação e mudança; gatilhos do banco impedem editar ou apagar. |
| Direitos da criança e da família (nota 9.6) | O livro de registro exporta em JSON ou CSV, para atender a um pedido de acesso. O consentimento pode ser revogado a qualquer momento. |

## 4. Consentimento

O termo de matrícula é assinado antes de qualquer dado real de criança entrar no sistema. O modelo está em [TERMO_DE_CONSENTIMENTO.pt-BR.md](TERMO_DE_CONSENTIMENTO.pt-BR.md). A entidade aprova a redação final e as línguas.

## 5. Avaliação de Impacto sobre a Proteção de Dados (roteiro)

A entidade faz a avaliação antes da fase 2 do piloto e entrega o relatório sessenta dias antes de o tratamento começar (seção 31(5) da Lei). Roteiro sugerido:

1. Descrição do tratamento: quem, que dados, quais finalidades, onde fica guardado, quem pode ver.
2. Necessidade e proporcionalidade: por que cada campo é necessário; o que ficou de fora.
3. Riscos para as crianças: rótulo errado, exposição de um relato, acesso de quem não tem o papel, perda da chave, perda do computador ou do pen drive.
4. Medidas: as da seção 3, os procedimentos de [PROCEDIMENTOS.pt-BR.md](PROCEDIMENTOS.pt-BR.md) e as decisões sobre os itens em aberto da seção 7.
5. Assinatura do papel de proteção de dados da entidade, com data.

## 6. Vazamento

Se um computador, pen drive, documento impresso, senha ou a chave do banco for perdido ou exposto, vale o procedimento de [PROCEDIMENTOS.pt-BR.md](PROCEDIMENTOS.pt-BR.md), seção 5. Pela seção 43 da Lei, o Comissário de Dados é avisado em até 72 horas depois de se tomar conhecimento de um vazamento com risco real de dano.

## 7. Itens técnicos em aberto antes do dado real

A entidade decide cada um antes da fase 2.

1. **O banco local da escola não é cifrado pelo software.** Enquanto não for, o computador da escola precisa de disco cifrado, conta de usuário própria com senha e acesso físico restrito.
2. **Conexão pela internet.** Quando a escola manda casos a um centro em outro computador, o centro precisa ser servido por HTTPS. O envio por pen drive dispensa a internet.
3. **Guarda e apagamento.** O software ainda não apaga registros sozinho. A entidade define por quanto tempo cada registro fica, e o apagamento é feito pelo procedimento dela até o software dar suporte.
4. **Cópia da chave do banco.** Sem a chave, o banco do centro não abre. A entidade guarda uma cópia da chave num lugar seguro, longe do computador.
5. **Modelo de evasão.** A coordenação ainda vê uma estimativa de risco de evasão, de um modelo treinado com uma base pública de uma instituição de ensino superior de Portugal (UCI 697, 4.424 estudantes do ensino superior). No futuro, os próprios dados anonimizados do projeto do Quênia podem substituí-la (ver [PLANO_DO_PILOTO.pt-BR.md](PLANO_DO_PILOTO.pt-BR.md), seção 8). Ele não vale para uma escola do Quênia (ver o README) e nunca lê o relato nem as chaves. A entidade decide se ele fica visível no piloto ou desligado até a escola ter os próprios dados.
6. **Canal das notificações e transferência para fora do Quênia.** A entidade escolhe o canal no `.env` da escola (`CEF_CANAL`: WhatsApp, SMS, e-mail ou nenhum; nenhum é o padrão). As mensagens não levam nome, mas um alerta urgente leva temas como febre alta ou fala de se machucar, que são dado de saúde. Se os servidores do canal ficam fora do Quênia (WhatsApp, a maioria dos serviços de e-mail), mandar o alerta pode ser transferência pelas seções 48 e 49. O advogado da entidade decide qual canal pode levar alertas de saúde. O convite à família não segue o `CEF_CANAL`: depois que a coordenação aprova o relato, a tela oferece imprimir ou abrir um e-mail para o responsável, mesmo com o canal em nenhum. Ele leva o nome e a turma da criança, nunca o relato. No teste, os nomes e endereços são fictícios. Antes do dado real, a entidade decide, com o assessor jurídico, se ele vai por e-mail ou só em papel.
