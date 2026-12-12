# Sistema de Moeda Estudantil

Projeto da disciplina **Projeto de Software** (PUC Minas) — Laboratório 3.

Stack: **Java 21 + Spring Boot + Spring Data JPA + PostgreSQL**, com o front em **React** na pasta `frontend/`. O Spring responde JSON em `/api` e mantém a sessão no cookie.

## Como executar

1. Suba o PostgreSQL e o servidor SMTP local de demonstração (Mailpit):

```bash
docker compose up -d
```

2. Rode a API:

```bash
mvn spring-boot:run
```

3. Em outro terminal, rode o front:

```bash
cd frontend
npm install
npm run dev
```

4. Acesse http://localhost:5173

Para servir o mesmo front pelo Spring, em `frontend/` rode `npm run build` e acesse http://localhost:8080. O build é gravado em `src/main/resources/static`.

Credenciais do banco (padrão):

| Item | Valor |
|------|-------|
| URL | `jdbc:postgresql://localhost:5432/moeda_estudantil` |
| Usuário | `moeda` |
| Senha | `moeda123` |

### Professores pré-cadastrados

A instituição envia a lista. Neste protótipo ela entra na subida da aplicação:

| Nome | E-mail | Senha | Instituição |
|------|--------|-------|-------------|
| Ana Souza | ana.souza@pucminas.br | prof123 | PUC Minas |
| Carlos Lima | carlos.lima@ufmg.br | prof123 | UFMG |

Alunos e empresas se cadastram pela tela inicial. Na inicialização e diariamente à meia-noite (America/Sao_Paulo), todos os professores recebem 1.000 moedas por semestre pendente. O acesso ao painel também reconcilia o saldo. O cálculo recupera períodos sem login e preserva o saldo anterior, sem duplicar créditos concorrentes.

### E-mail

As notificações são gravadas junto com a operação de moedas. O envio SMTP começa **após o commit**; uma operação desfeita não envia cupom. A tela distingue mensagem pendente, falha e envio aceito pelo servidor SMTP.

Com `docker compose up -d`, o SMTP local já fica disponível em `localhost:1025`. Abra [a caixa de demonstração](http://localhost:8025) para conferir as mensagens recebidas pelo Mailpit. Ele captura os e-mails localmente; **não entrega nas caixas pessoais dos destinatários**.

Para entrega externa, configure um servidor e um remetente autorizados conforme [Configuração de e-mail](docs/sprint3/email.md). Há até 5 tentativas, com varredura a cada minuto. Falha de SMTP preserva saldo, transação e o mesmo cupom para nova tentativa.

### Consistência e atualização de bases existentes

- Resgates, envios, créditos semestrais e edição do cadastro do aluno usam bloqueios de escrita no banco. Operações simultâneas não podem gastar ou sobrescrever o mesmo saldo.
- Novos professores armazenam `dataCadastro`; o primeiro crédito inclui todos os semestres desde essa data. Cadastros antigos usam `ultimoPeriodoCreditado`; se ambos os campos estiverem ausentes, somente o período atual é creditado, pois o sistema não possui evidência da data de ingresso. Para recuperar períodos anteriores desses cadastros, informe a data real de cadastro antes da primeira execução da versão atualizada.
- `ddl-auto: update` acrescenta os novos campos. Notificações preexistentes recebem status `LEGADO`, sem reenvio automático: seu histórico não distingue envio SMTP de mero registro. `dataEnvio` mantém a data de registro; `enviadoEm` é a data do aceite pelo servidor SMTP.
- Como o SMTP não participa da transação do banco, uma interrupção depois do aceite pelo servidor e antes de gravar o status pode causar reenvio. O código do cupom é preservado.

## Entregas

### Sprint 1 (Lab03S01) — Modelagem

Ver [docs/sprint1/](docs/sprint1/) · PDF: [Lab03S01_Moeda_Estudantil.pdf](docs/sprint1/Lab03S01_Moeda_Estudantil.pdf)

### Sprint 2 (Lab03S02) — Persistência e CRUDs iniciais

- Modelo ER: [docs/sprint2/modelo-er.puml](docs/sprint2/modelo-er.puml) · [PNG](docs/sprint2/images/modelo-er.png)
- ORM: Spring Data JPA / Hibernate

### Sprint 3 (Lab03S03) — Versão final

- Login por perfil e cadastro do próprio aluno ou da própria empresa
- Crédito semestral, envio de moedas, extratos, vantagens e resgate com cupom
- Slides: [docs/sprint3/slides.pptx](docs/sprint3/slides.pptx) · [PDF](docs/sprint3/slides.pdf)

### Sprint 1 (Lab04S01) — Sequência e visão geral de interação

Ver [docs/lab04s01/](docs/lab04s01/) · PDF: [Lab04S01_Moeda_Estudantil.pdf](docs/lab04s01/Lab04S01_Moeda_Estudantil.pdf)

### Release 3 — Sprint 1 (Lab05S01) — Padrões de projeto

- 2.3 Ciclo de vida do resgate: padrão **State**
- 2.6 Histórico e estorno de operações: padrão **Command**
- Justificativas GoF e GRASP, diagramas de estados e de visão geral de cada funcionalidade

Ver [docs/lab05s01/](docs/lab05s01/) · PDF: [Lab05S01_Moeda_Estudantil.pdf](docs/lab05s01/Lab05S01_Moeda_Estudantil.pdf)

## Rotas

O navegador usa caminhos comuns (`http://localhost:5173/aluno`). Os dados passam por `/api`.

| Quem | Tela | API |
|------|------|-----|
| Visitante | `/`, `/entrar`, `/cadastro/aluno`, `/cadastro/empresa` | `POST /api/sessao`, `POST /api/alunos`, `POST /api/empresas` |
| Aluno | `/aluno`, `/aluno/extrato`, `/aluno/vantagens` | `/api/aluno` |
| Professor | `/professor`, `/professor/enviar`, `/professor/extrato` | `/api/professor` |
| Empresa | `/empresa`, `/empresa/vantagens/nova` | `/api/empresa` |

## Estrutura

```
src/main/java/br/pucminas/moeda/
  domain/        # Entidades JPA
  repository/    # Spring Data JPA
  service/       # Regras de negócio
  web/           # Controllers MVC
  config/        # Seed e recursos estáticos de upload
src/main/resources/static/   # build do React
frontend/                    # Vite, React e React Router
docs/sprint1/    # UML da Sprint 1
docs/sprint2/    # ER
docs/sprint3/    # Slides e documentação
docs/lab04s01/   # Sequências e visão geral de interação
docs/lab05s01/   # Padrões State e Command: estados e visão geral
```

Fotos das vantagens ficam em `data/uploads/` (não versionado).

## Testes

```bash
mvn test
```

Os testes usam H2 em memória e um servidor SMTP GreenMail isolado, sem enviar e-mails externos. Cobrem concorrência de saldos, semestres perdidos e crédito único, edição concorrente, entrega SMTP, rollback e novas tentativas. A aplicação em execução usa PostgreSQL.

Para repetir a suíte em um **banco PostgreSQL descartável**, configure `TEST_DATABASE_URL`, `TEST_DATABASE_DRIVER=org.postgresql.Driver`, `TEST_DATABASE_USERNAME` e `TEST_DATABASE_PASSWORD`. Os testes usam `create-drop`: nunca aponte essas variáveis para uma base com dados que deseja manter.

## Autor
Daniel Verissimo
Pedro Henrique Carvalho Pereira
Pedro Soares
https://moeda-estudantil-hazel.vercel.app/
