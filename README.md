# Piscicultura PWA MVP — Itapeva – MG

Aplicação web progressiva (PWA) *mobile-first* e *offline-first* voltada à rotina operacional de piscicultura em **Itapeva – MG**. O sistema apoia o acompanhamento de lotes ativos, o registro diário de manejo, o cadastro de encomendas vinculadas ao lote e a consulta de indicadores e alertas de disponibilidade, mantendo funcionamento em áreas rurais com conectividade instável por meio de **Service Workers** e **IndexedDB**. O projeto também contribui para o **ODS 2** (Fome Zero e Agricultura Sustentável) ao favorecer o controle produtivo e a redução de perdas operacionais.

---

## O Que o MVP Resolve

Na operação diária de piscicultura em campo, a falta de sinal móvel ou a dispersão das informações dificultam registrar atividades no momento em que ocorrem, verificar o saldo disponível antes de comprometer encomendas e perceber avisos críticos com rapidez. Este MVP estrutura o fluxo essencial em três frentes integradas:

* **Início e visão de contexto:** exibe o operador autenticado e a unidade em Itapeva – MG, o estado da conexão e da fila de sincronização, o acesso direto ao registro diário e os lotes ativos com seus respectivos saldos vivos estimados.
* **Registro de manejo e encomendas:** permite lançar registros diários do manejo e encomendas associadas a um lote específico, com validação de dados via **Pydantic**, mensagens de erro claras (indicando o problema e como corrigir) e gravação local em **IndexedDB** quando não há rede.
* **Resumo, alertas e sincronização:** consolida os dados do lote (saldo vivo, ração acumulada, custo e disponibilidade), destaca alertas quando as encomendas ultrapassam a disponibilidade estimada e acompanha a fila de sincronização.

---

## Stack Tecnológica

* **Backend e API:** **Python (3.12+)** com **FastAPI**, **Pydantic** para validação de esquemas/regras de entrada e **SQLAlchemy** para modelagem e persistência de dados.
* **PWA e operação *offline*:** **Service Workers** para cache e entrega de recursos/respostas em cenários de rede limitada e **IndexedDB** para armazenamento local e fila pendente de sincronização.
* **Testes automatizados:** **pytest** para testes unitários (regras de negócio, cálculos e validações) e testes de integração (fluxos da API, persistência, alertas e sincronização).
* **Controle de versão e CI:** repositório público no **GitHub** (`piscicultura-pwa-mvp`) com fluxo de **Pull Requests (PR)** e **Integração Contínua (CI)**.

---

## Requisitos de Qualidade e Acessibilidade

* **Confiabilidade offline e desempenho (`RNF03`):** abertura ágil com dados locais em cache e **IndexedDB**, preservando itens pendentes de sincronização sem expor detalhes técnicos ou erros internos ao usuário (`RNF01` / `RNF02`).
* **Acessibilidade em tela móvel (`RNF04`):** design *mobile-first*, contraste adequado para leitura externa, áreas de toque de no mínimo `44x44 px`, foco visível para navegação e comunicação de estados e alertas por texto, ícone e cor — sem depender apenas da cor.
* **Dados e privacidade:** toda a base de demonstração e validação utiliza dados fictícios, sem exposição de credenciais, dados pessoais sensíveis ou ambiente de produção.

---

## Execução Local e Testes

```bash
# Clonar o repositório público
git clone [https://github.com/seu-usuario/piscicultura-pwa-mvp.git](https://github.com/seu-usuario/piscicultura-pwa-mvp.git)

# Entrar no diretório do projeto
cd piscicultura-pwa-mvp

# Criar e ativar ambiente virtual Python (3.12+)
python -m venv .venv
source .venv/bin/activate  # No Windows (PowerShell): .venv\Scripts\Activate.ps1

# Instalar dependências
pip install -r requirements.txt

# Iniciar o servidor da aplicação (FastAPI)
uvicorn app.main:app --reload

# Executar testes automatizados unitários e de integração com pytest
pytest
