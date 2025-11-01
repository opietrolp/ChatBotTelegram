# Bot de Compromissos do Telegram

Um assistente pessoal que te ajuda a organizar seus compromissos diretamente no Telegram. Esse projeto nasceu da necessidade de ter um sistema simples mas poderoso para gerenciar minha agenda do dia a dia.

## O que ele faz?

Imagine poder gerenciar todos seus compromissos sem sair do Telegram. É exatamente isso que esse bot oferece:

**Para seu dia a dia:**
- Agenda reuniões, consultas, eventos e muito mais
- Recebe lembretes automáticos antes de cada compromisso
- Edita ou remove compromissos quando precisar
- Tudo sincronizado com sua conta do Google Calendar

**Como funciona na prática:**
Você simplesmente manda uma mensagem como "marque reuniao" e o bot te guia por um cadastro simples. Ele pergunta data, hora, local e outros detalhes específicos. Depois, te avisa quando o compromisso estiver chegando.

## Tecnologias que usei

Construí esse projeto com:
- Python para a lógica principal
- Biblioteca python-telegram-bot para integrar com o Telegram
- Google Calendar API para sincronizar com sua agenda
- SQLite para armazenar tudo localmente
- Sistema de autenticação OAuth 2.0 do Google

## Como está organizado o código?

Separei tudo em módulos específicos para facilitar a manutenção:

- `handlers/` - Cuida dos diferentes tipos de comandos que o bot entende
- `database/` - Gerencia como os dados são armazenados
- `utils/` - Funções auxiliares como formatação e validação
- `templates/` - Modelos de perguntas para cada tipo de compromisso

## Tipos de compromissos que o bot entende

Desenvolvi mais de 70 categorias diferentes, incluindo:
- Compromissos profissionais (reuniões, entrevistas)
- Saúde (consultas, exames)
- Pessoais (eventos, viagens)
- Acadêmicos (aulas, provas)
- E muitos outros

## Como usar?

É bem simples:

1. Comece com `/start` para ver as opções
2. Use `marque <tipo>` para agendar (ex: "marque reuniao")
3. Veja seus compromissos com `/listar`
4. Conecte com Google Calendar usando `/login`

O bot te guia por todo o processo com perguntas claras e objetivas.

## Por que criei isso?

Sempre tive dificuldade em manter uma agenda organizada. Testei vários apps mas nenhum era tão conveniente quanto usar diretamente no Telegram, onde já passo boa parte do meu tempo. Decidi então construir minha própria solução.

O desafio foi fazer algo que fosse ao mesmo tempo poderoso nas funcionalidades mas simples na usabilidade. Acredito que consegui esse equilíbrio.

Feito por:
Pietro Leal