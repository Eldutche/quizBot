# 📚 QuizBot — Bot de Estudos para o Telegram

Bot de quiz para estudos universitários, 100% gratuito, rodando 24/7 no Render com banco de dados no Supabase.

---

## 🗂️ Arquivos do projeto

```
quiz_bot/
├── bot.py                  # Código principal do bot
├── database.py             # Integração com Supabase
├── requirements.txt        # Dependências Python
├── render.yaml             # Configuração de deploy no Render
├── supabase_schema.sql     # SQL para criar as tabelas
├── .env.example            # Modelo de variáveis de ambiente
├── .gitignore              # Arquivos a ignorar no Git
└── exemplo_questoes.txt    # Exemplo de importação em lote
```

---

## 🚀 Deploy passo a passo

### Passo 1 — Criar o bot no Telegram

1. Abra o Telegram e procure por **@BotFather**
2. Envie `/newbot` e siga as instruções
3. Guarde o **TOKEN** que ele te enviar

---

### Passo 2 — Configurar o Supabase (banco de dados)

1. Acesse [supabase.com](https://supabase.com) e crie uma conta gratuita
2. Crie um **New Project** (escolha um nome e uma senha forte)
3. Aguarde o projeto inicializar (~1 minuto)
4. No menu lateral, vá em **SQL Editor**
5. Cole todo o conteúdo do arquivo `supabase_schema.sql` e clique em **Run**
6. Vá em **Project Settings → API** e anote:
   - **Project URL** → será o `SUPABASE_URL`
   - **service_role** (secret) → será o `SUPABASE_KEY` ⚠️ use a service_role, não a anon

---

### Passo 3 — Subir o código no GitHub

1. Crie um repositório **privado** no [github.com](https://github.com)
2. Suba os arquivos do projeto (exceto `.env`)

```bash
git init
git add .
git commit -m "primeiro commit"
git remote add origin https://github.com/seu-usuario/quiz-bot.git
git push -u origin main
```

---

### Passo 4 — Deploy no Render

1. Acesse [render.com](https://render.com) e crie uma conta gratuita
2. Clique em **New → Background Worker**
3. Conecte sua conta do GitHub e selecione o repositório
4. Render vai detectar o `render.yaml` automaticamente
5. Antes de confirmar, adicione as variáveis de ambiente:

| Variável | Valor |
|---|---|
| `TELEGRAM_TOKEN` | Token do @BotFather |
| `SUPABASE_URL` | URL do seu projeto Supabase |
| `SUPABASE_KEY` | service_role key do Supabase |

6. Clique em **Create Background Worker**
7. Aguarde o build (~2 minutos) — quando aparecer **Live**, o bot está no ar! 🎉

---

## 📋 Comandos do bot

| Comando | Descrição |
|---|---|
| `/start` | Iniciar o bot |
| `/ajuda` | Ver todos os comandos |
| `/adicionar` | Adicionar questão passo a passo |
| `/importar` | Importar várias questões de uma vez |
| `/quiz` | Fazer uma questão aleatória agora |
| `/quiz_materia` | Escolher a matéria do quiz |
| `/agendar` | Configurar quiz automático diário |
| `/cancelar_agenda` | Cancelar o quiz automático |
| `/stats` | Ver seu desempenho |
| `/materias` | Listar suas matérias |
| `/listar` | Listar questões cadastradas |
| `/remover` | Remover uma questão |
| `/exportar` | Exportar banco de questões em JSON |

---

## 📥 Formato de importação em lote

Use `/importar` e envie no formato:

```
M: Cálculo
P: Qual é a derivada de x²?
A) 2x
B) x
C) 2
D) x²
R: 2x

M: Biologia
P: Qual organela faz a respiração celular?
A) Mitocôndria
B) Ribossomo
C) Núcleo
D) Vacúolo
R: Mitocôndria
```

- `M:` → matéria (opcional, padrão: "Geral")
- `P:` → pergunta
- `A)`, `B)`, `C)`... → alternativas (mínimo 2)
- `R:` → resposta correta (texto igual a uma das alternativas)

---

## 💡 Dicas

- Use a **service_role key** do Supabase, não a anon key
- O repositório deve ser **privado** para proteger o `render.yaml`
- O plano gratuito do Render pode ter cold start (~30s de delay após inatividade); o plano Free do Supabase aguenta bem para uso pessoal
- Para testar localmente: copie `.env.example` para `.env`, preencha e rode `python bot.py`
