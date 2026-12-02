# 🃏 UNO Web 1v1 (Jogador vs Computador) — Django

Projeto desenvolvido para as avaliações **N1 e N2** da disciplina de **Desenvolvimento Web 1** (Sistemas de Informação), preparado para deploy em produção (Render) e empacotamento mobile (APK Android).  
Trata-se de uma implementação web completa e responsiva do clássico jogo de cartas **UNO** no modo **1 contra 1 (Jogador vs IA do Computador)**, construída com **Python**, **Django**, **SQLite** e **JavaScript (ES6+)**.

---

## 🎯 Funcionalidades e Regras Implementadas

- **Baralho Oficial Completo de 108 Cartas:**
  - 4 cores oficiais: **Vermelho**, **Azul**, **Verde** e **Amarelo**.
  - Cartas numéricas de `0` a `9`.
  - Cartas de ação coloridas:
    - **⊘ Pular Vez (`skip`):** O adversário perde o turno e quem jogou joga novamente.
    - **⇄ Inverter (`reverse`):** Em duelos de 2 jogadores (1v1), equivale a pular a vez do oponente, devolvendo o turno para quem descartou.
    - **+2 Comprar 2 (`draw2`):** O adversário compra 2 cartas imediatamente e perde a vez.
  - Cartas Especiais Pretas (N2):
    - **✦ Coringa (`wild` — 4 cartas):** Pode ser jogado sobre qualquer carta e permite escolher a nova cor ativa da mesa.
    - **+4 Coringa +4 (`wild_draw4` — 4 cartas):** Pode ser jogado sobre qualquer carta, altera a cor ativa da mesa e faz o adversário comprar 4 cartas e perder a vez.
- **Mecânica Oficial de Jogo:**
  - Distribuição inicial de **7 cartas** para o Jogador e **7 cartas** para o Bot, além de **1 carta numérica colorida** inicial no topo do descarte (nunca Coringa ou +4).
  - Validação no servidor (Backend) garantindo que apenas cartas compatíveis com a **cor ativa**, **número/símbolo** ou cartas **Coringa/+4** possam ser descartadas.
  - Modal Seletor de Cores responsivo ao jogar **Coringa** ou **+4**, além de indicador visual da **Cor Atual** na mesa.
  - Interface **Mobile-First** otimizada para smartphones (360px–430px) com rolagem horizontal suave na mão do jogador.
  - **Monte de Compra inteligente:** caso não possua jogada válida, o jogador clica no monte para comprar 1 carta (com reembaralhamento automático do descarte caso o monte se esgote).
  - **IA Estratégica do Bot:** utiliza Coringa e +4 de forma inteligente, escolhendo automaticamente a cor predominante em sua mão (ou aleatória se só possuir coringas) e exibindo a escolha no log da partida.
- **Persistência em Banco de Dados (SQLite):**
  - Registro automático de todas as partidas concluídas através do model `Partida` (`data_hora`, `vencedor`, `turnos` e `cartas_restantes_perdedor`).
  - Painel lateral em tempo real com **Placar Geral acumulado**, taxa de vitórias (%) e histórico detalhado das últimas partidas.

---

## 🏗️ Arquitetura do Projeto

```text
WEB1/
├── core/                           # Aplicação principal do jogo UNO
│   ├── migrations/                 # Migrações do banco de dados SQLite
│   ├── static/core/
│   │   ├── css/style.css           # Estilização moderna das cartas e mesa de jogo
│   │   └── js/game.js              # Consumo da API, animações de turno e efeitos sonoros
│   ├── templates/core/
│   │   └── index.html              # Interface principal responsiva
│   ├── admin.py                    # Configuração do Django Admin para o model Partida
│   ├── models.py                   # Model Partida (histórico e estatísticas no SQLite)
│   ├── tests.py                    # Testes automatizados do motor de jogo e endpoints
│   ├── uno_engine.py               # Motor de regras do UNO, baralho e IA do Bot
│   └── views.py                    # Views e endpoints JSON/API baseados em request.session
├── meu_site/                       # Configurações globais do projeto Django
│   ├── settings.py                 # Configurações do Django, SQLite, pt-br e apps
│   ├── urls.py                     # Roteamento das páginas e endpoints da API
│   └── wsgi.py / asgi.py           # Pontos de entrada para deploy
├── manage.py                       # Utilitário de linha de comando do Django
├── requirements.txt                # Dependências do projeto Python
├── .gitignore                      # Arquivos ignorados pelo Git
└── README.md                       # Documentação do projeto
```

### Endpoints da API (Django Views + Session)

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `GET` | `/` | Renderiza a mesa do jogo UNO e o placar inicial |
| `GET` | `/api/state/` | Retorna o estado atual da partida na sessão (`request.session`) e o placar do SQLite |
| `POST` | `/api/new-game/` | Embaralha um novo baralho e inicia uma nova partida |
| `POST` | `/api/play-card/` | Valida e executa o descarte de uma carta do jogador e aciona o turno do Bot |
| `POST` | `/api/draw-card/` | Compra 1 carta do monte para o jogador |
| `POST` | `/api/pass-turn/` | Passa a vez caso o jogador compre uma carta jogável e decida mantê-la |
| `POST` | `/api/clear-history/` | Limpa o histórico de partidas salvo no banco SQLite |

---

## 🚀 Como Rodar o Projeto Localmente

### 1. Pré-requisitos
- **Python 3.10+** instalado
- **Git** instalado

### 2. Clonar o repositório (ou acessar a pasta do projeto)
```bash
git clone <URL_DO_SEU_REPOSITORIO>
cd WEB1
```

### 3. Criar e ativar o ambiente virtual (`.venv`)

No **Windows (PowerShell)**:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

No **Linux / macOS**:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Instalar as dependências
```bash
pip install -r requirements.txt
```

### 5. Executar as migrações do banco de dados (SQLite)
```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Executar os testes automatizados (Opcional)
```bash
python manage.py test
```

### 7. Iniciar o servidor de desenvolvimento
```bash
python manage.py runserver
```

Acesse no navegador: **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)**

