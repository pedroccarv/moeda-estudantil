# Lab05S01 — Seleção de funcionalidades, padrões de projeto e diagramas

Release 3 do Sistema de Moeda Estudantil. O grupo escolheu duas funcionalidades do enunciado:

| # | Funcionalidade | Padrão GoF | Princípios GRASP |
|---|----------------|-----------|------------------|
| 2.3 | Controle do ciclo de vida dos resgates | **State** | Polimorfismo, Especialista na Informação, Controlador, Variações Protegidas, Invenção Pura |
| 2.6 | Histórico e reversão de operações | **Command** | Indireção, Baixo Acoplamento, Controlador, Criador, Variações Protegidas |

## PDF de entrega

Arquivo para envio da sprint: **[Lab05S01_Moeda_Estudantil.pdf](Lab05S01_Moeda_Estudantil.pdf)**

Para regenerar (o `plantuml.jar` fica em `.tools/`, fora do Git):

```powershell
java -jar .\.tools\plantuml.jar -tpng -charset UTF-8 -o "$PWD\docs\lab05s01\images" docs\lab05s01\*.puml
python -m pip install reportlab pillow
python docs\lab05s01\gerar_pdf.py
```

## Artefatos

| Funcionalidade | Diagrama de estados | Diagrama de visão geral | Estrutura do padrão |
|---|---|---|---|
| 2.3 Ciclo de vida do resgate | [`estados-resgate.puml`](estados-resgate.puml) · [PNG](images/estados-resgate.png) | [`visao-geral-resgate.puml`](visao-geral-resgate.puml) · [PNG](images/visao-geral-resgate.png) | [`classes-state-resgate.puml`](classes-state-resgate.puml) · [PNG](images/classes-state-resgate.png) |
| 2.6 Histórico e estorno | [`estados-operacao.puml`](estados-operacao.puml) · [PNG](images/estados-operacao.png) | [`visao-geral-operacoes.puml`](visao-geral-operacoes.puml) · [PNG](images/visao-geral-operacoes.png) | [`classes-command-operacoes.puml`](classes-command-operacoes.puml) · [PNG](images/classes-command-operacoes.png) |

O diagrama de classes não é exigido pela sprint. Ele mostra como cada padrão se liga às classes atuais.

---

## Funcionalidade 2.3 — Controle do ciclo de vida dos resgates (State)

### Situação atual

`ResgateService.resgatar` debita o aluno, cria a `TransacaoResgate` com o código do cupom e envia os e-mails numa única etapa. O resgate não tem situação: o sistema não sabe se o cupom foi usado, cancelado ou se venceu, e a empresa não tem como confirmar a utilização.

### Problema de projeto

Um resgate passa por **Solicitado → Aguardando utilização → Confirmado / Cancelado / Expirado**. O mesmo evento muda de sentido conforme a situação:

- `cancelar()` devolve as moedas quando o cupom ainda não foi usado, mas é proibido depois da confirmação;
- `confirmarUso()` só vale enquanto o cupom aguarda utilização e está dentro da validade;
- nenhum estado final pode voltar a um estado anterior (Confirmado não vira Solicitado).

Uma solução ingênua põe um `switch (situacao)` em cada método de `ResgateService`. A cada novo estado ou regra, todos esses `switch` mudam, e as regras de transição se espalham pelo serviço.

### Responsabilidades

| Responsável | Responsabilidade |
|---|---|
| `TransacaoResgate` (Context) | Guarda a situação atual, o código, a validade e as datas. Expõe os eventos `gerarCupom`, `confirmarUso`, `cancelar` e `expirar` e os delega ao objeto de estado. |
| `EstadoResgate` (State) | Interface com um método por evento. |
| `Solicitado`, `AguardandoUtilizacao` | Validam o evento, executam as ações da transição (devolver moedas, gravar a data de uso) e trocam o estado do contexto. |
| `EstadoFinal` → `Confirmado`, `Cancelado`, `Expirado` | Recusam qualquer evento com `TransicaoInvalidaException`. |
| `SituacaoResgate` (enum persistido) | Coluna gravada pelo JPA. Cada constante devolve o objeto de estado correspondente. |
| `ResgateService` (Controlador) | Abre a transação, bloqueia o saldo, carrega o resgate e dispara o evento. Não decide se a transição é válida. |
| `ExpiracaoResgateJob` (Invenção Pura) | Tarefa `@Scheduled` diária que chama `expirar()` nos cupons vencidos. |
| `EmailService` (existente) | Avisa aluno e empresa depois do commit, como já ocorre hoje. |

### Justificativa do padrão

- **GoF State:** cada estado vira uma classe com o comportamento daquela situação. Para incluir um estado (por exemplo, "Em análise"), cria-se uma classe e alteram-se só as transições que levam a ele, sem condicionais espalhadas. A tabela de transições fica explícita no código e coincide com o diagrama de estados.
- **GRASP Polimorfismo:** o comportamento que varia com o tipo (aqui, com a situação) é resolvido por chamada polimórfica, não por teste de tipo.
- **GRASP Especialista na Informação:** quem conhece a situação, a validade e o código é o próprio resgate, então ele valida as próprias transições.
- **GRASP Controlador:** `ResgateService` continua sendo o ponto de entrada dos eventos de sistema vindos da API (`AlunoController`, `EmpresaController`).
- **GRASP Variações Protegidas:** novos estados e regras não alteram controladores nem telas, que dependem só dos eventos.
- **GRASP Invenção Pura:** a expiração por tempo não pertence a nenhuma entidade do domínio; o job existe só para disparar o evento.

### Integração com a arquitetura existente

- `TransacaoResgate` ganha as colunas `situacao`, `validadeCupom` e `utilizadoEm` (`ddl-auto: update`). Resgates antigos recebem `AGUARDANDO_UTILIZACAO`, com validade contada a partir de `dataHora`.
- `ResgateService.resgatar` mantém o bloqueio `findByIdForUpdate` e o envio de e-mail após o commit (`EmailService`). O que muda é a geração do cupom, que passa a ser o evento `gerarCupom`.
- Novas rotas: `POST /api/empresa/resgates/confirmar` (a empresa informa o código) e `POST /api/aluno/resgates/{id}/cancelar`. A tela "Resgates" da empresa e o extrato do aluno passam a mostrar a situação.
- A validade do cupom (padrão: 30 dias) fica em `application.yml` (`moeda.cupom.validade-dias`).
- Decisão de regra: **cancelar devolve as moedas; expirar não devolve**, pois o aluno teve todo o prazo.

---

## Funcionalidade 2.6 — Histórico e reversão de operações (Command)

### Situação atual

O envio (`ProfessorService.enviarMoedas`) e o resgate (`ResgateService.resgatar`) são métodos que alteram saldos na hora. Não há registro de quem pediu cada operação nem de quando ela foi efetivada, não há como cancelar uma operação pendente e não existe estorno. Corrigir um envio errado hoje exigiria editar ou apagar `Transacao`, perdendo o histórico financeiro.

### Problema de projeto

A operação precisa existir como objeto, separado de quem a solicita (professor, aluno, job ou administrador). Só assim ela pode ser registrada, executada agora ou depois, cancelada antes de ser efetivada e revertida por uma operação compensatória, sem apagar a original.

### Responsabilidades

| Responsável | Papel no Command | Responsabilidade |
|---|---|---|
| `OperacaoCommand` | Command | Interface `executar()`, `estornavel()`, `criarEstorno()`, `tipo()`, `parametros()`. |
| `EnviarMoedasCommand`, `ResgatarVantagemCommand` | ConcreteCommand | Guardam os parâmetros e chamam os receptores (`ProfessorService`, `ResgateService`). Dizem se podem ser estornados: um envio só é estornável se o aluno ainda tiver o saldo; um resgate, enquanto o cupom não foi confirmado. |
| `EstornoCommand` | ConcreteCommand | Executa o movimento inverso da operação original. Não pode ser estornado. |
| `GerenciadorOperacoes` | Invoker | Registra, executa (na hora ou agendado), cancela, estorna e lista o histórico. É o único lugar que muda a situação do `RegistroOperacao`. |
| `RegistroOperacao` | — (entidade de histórico) | Tipo, solicitante, parâmetros em JSON, situação, datas, motivo da falha, `Transacao` gerada e o vínculo `operacaoOriginal`/`estorno`. |
| `OperacaoCommandFactory` | — (Criador) | Reconstrói o comando a partir de um registro pendente, para execução agendada ou estorno. |
| `ProfessorController`, `AlunoController`, `AdminController` (novo) | Client | Montam o comando e o entregam ao invocador. |
| `Professor`, `Aluno`, `ProfessorService`, `ResgateService` | Receiver | Continuam aplicando as regras de saldo e os bloqueios de escrita. |

### Justificativa do padrão

- **GoF Command:** transforma a requisição em objeto, o que permite registrar, enfileirar, cancelar e desfazer, exatamente o que a funcionalidade pede. O estorno é o "desfazer" do Command, implementado como **operação compensatória** (`EstornoCommand`) em vez de rollback destrutivo, preservando o histórico.
- **GRASP Indireção:** o invocador fica entre controladores e serviços, desacoplando quem pede de quem executa.
- **GRASP Baixo Acoplamento:** controladores não conhecem as regras de histórico e estorno; o invocador não conhece regras de saldo.
- **GRASP Controlador:** `GerenciadorOperacoes` trata os eventos de sistema "solicitar", "cancelar" e "estornar operação".
- **GRASP Criador:** a fábrica cria os comandos a partir dos dados que já possui (o registro persistido).
- **GRASP Variações Protegidas:** uma nova operação (por exemplo, "bônus da instituição") é só uma nova classe de comando; histórico, cancelamento e estorno passam a valer para ela sem alteração.

### Integração com a arquitetura existente

- Nova tabela `registro_operacao`, com chaves para `transacao`, `usuario` e para si mesma (`operacao_original_id`). As tabelas `transacao_envio` e `transacao_resgate` não mudam; o estorno grava uma nova `Transacao` de valor inverso.
- `ProfessorController.enviar` e `AlunoController.resgatar` passam a chamar `GerenciadorOperacoes.solicitar(...)`. As regras e bloqueios (`findByIdForUpdate`, ordem professor → aluno) continuam nos serviços.
- Execução imediata: `Pendente → Efetivada` (ou `Falhou`) na mesma requisição. Envio agendado: o job `executarPendentes()` executa na data marcada, e até lá o professor pode cancelar.
- Novo papel **ADMINISTRADOR** em `SessaoUsuario.Papel`, com rotas `GET /api/admin/operacoes` e `POST /api/admin/operacoes/{id}/estorno`. Hoje o sistema não tem administrador; ele é necessário porque o estorno é uma operação administrativa.
- **Ligação com a 2.3:** o estorno de um resgate ainda não confirmado dispara `cancelar()` no `TransacaoResgate`. Quem decide se o cupom pode ser cancelado continua sendo o objeto de estado.
