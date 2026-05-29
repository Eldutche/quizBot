import logging
import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import random
from datetime import time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, ConversationHandler
)
from database import Database

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

try:
    db = Database()
except Exception as e:
    import traceback
    print("ERRO AO CONECTAR NO SUPABASE:", e)
    traceback.print_exc()
    raise

# ── Health check server (exigido pelo Render Free) ───────────
class _HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")
    def log_message(self, *args): pass

def _start_health_server():
    port = int(os.environ.get("PORT", 8080))
    HTTPServer(("0.0.0.0", port), _HealthHandler).serve_forever()

threading.Thread(target=_start_health_server, daemon=True).start()
# ─────────────────────────────────────────────────────────────

# ─────────────────────────────────────────────
# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def parse_questoes_csv(texto: str) -> list[dict]:
    """Parseia questões no formato CSV simples enviadas pelo usuário."""
    questoes = []
    linhas = [l.strip() for l in texto.strip().split("\n") if l.strip()]
    i = 0
    while i < len(linhas):
        if linhas[i].startswith("P:"):
            pergunta = linhas[i][2:].strip()
            alternativas = []
            resposta_correta = None
            materia = "Geral"
            i += 1
            while i < len(linhas) and not linhas[i].startswith("P:"):
                if linhas[i].startswith("M:"):
                    materia = linhas[i][2:].strip()
                elif linhas[i].startswith(("A)", "B)", "C)", "D)")):
                    alternativas.append(linhas[i][2:].strip())
                elif linhas[i].startswith("R:"):
                    resposta_correta = linhas[i][2:].strip()
                i += 1
            if pergunta and len(alternativas) >= 2 and resposta_correta:
                questoes.append({
                    "pergunta": pergunta,
                    "alternativas": alternativas,
                    "resposta_correta": resposta_correta,
                    "materia": materia
                })
        else:
            i += 1
    return questoes


# ─────────────────────────────────────────────
# COMANDOS BÁSICOS
# ─────────────────────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db.registrar_usuario(user.id, user.first_name)
    texto = (
        f"👋 Olá, *{user.first_name}*! Bem-vindo ao *QuizBot* de estudos!\n\n"
        "📚 Aqui você monta seu banco de questões e faz quizzes quando quiser "
        "— ou recebe perguntas automáticas todo dia.\n\n"
        "Use /ajuda para ver todos os comandos."
    )
    await update.message.reply_text(texto, parse_mode="Markdown")


async def ajuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    texto = (
        "📋 *Comandos disponíveis:*\n\n"
        "➕ *Adicionar questões*\n"
        "  /adicionar — Adiciona uma questão pelo bot\n"
        "  /importar — Importa várias questões de uma vez (formato texto)\n\n"
        "🎯 *Quiz*\n"
        "  /quiz — Inicia um quiz agora\n"
        "  /quiz\\_materia — Quiz de uma matéria específica\n\n"
        "⏰ *Automático*\n"
        "  /agendar — Configura quiz diário automático\n"
        "  /cancelar\\_agenda — Cancela o quiz automático\n\n"
        "📊 *Estatísticas*\n"
        "  /stats — Veja seu desempenho\n"
        "  /materias — Lista suas matérias\n\n"
        "🗑️ *Gerenciar*\n"
        "  /listar — Lista questões cadastradas\n"
        "  /remover — Remove uma questão\n\n"
        "📥 *Exportar/Importar arquivo*\n"
        "  /exportar — Exporta seu banco de questões em JSON\n"
    )
    await update.message.reply_text(texto, parse_mode="Markdown")


# ─────────────────────────────────────────────
# ADICIONAR QUESTÃO (conversa passo a passo)
# ─────────────────────────────────────────────

async def adicionar_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["nova_questao"] = {}
    await update.message.reply_text(
        "📚 *Nova questão — Passo 1/4*\n\nQual é a *matéria*? (ex: Cálculo, Direito Civil)",
        parse_mode="Markdown"
    )
    return ADD_MATERIA


async def adicionar_materia(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["nova_questao"]["materia"] = update.message.text.strip()
    await update.message.reply_text(
        "✏️ *Passo 2/4*\n\nDigite a *pergunta*:",
        parse_mode="Markdown"
    )
    return ADD_PERGUNTA


async def adicionar_pergunta(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["nova_questao"]["pergunta"] = update.message.text.strip()
    await update.message.reply_text(
        "🔤 *Passo 3/4*\n\nDigite as *alternativas*, uma por linha:\n\n"
        "Exemplo:\n`Python é uma linguagem`\n`Java é uma linguagem`\n`HTML é uma linguagem`",
        parse_mode="Markdown"
    )
    return ADD_ALTERNATIVAS


async def adicionar_alternativas(update: Update, context: ContextTypes.DEFAULT_TYPE):
    alternativas = [a.strip() for a in update.message.text.strip().split("\n") if a.strip()]
    if len(alternativas) < 2:
        await update.message.reply_text("⚠️ Digite pelo menos 2 alternativas, uma por linha.")
        return ADD_ALTERNATIVAS

    context.user_data["nova_questao"]["alternativas"] = alternativas
    letras = ["A", "B", "C", "D", "E"]
    lista = "\n".join(f"{letras[i]}) {alt}" for i, alt in enumerate(alternativas))
    await update.message.reply_text(
        f"✅ *Passo 4/4*\n\nQual é a *resposta correta*? Digite exatamente igual:\n\n{lista}",
        parse_mode="Markdown"
    )
    return ADD_RESPOSTA_CORRETA


async def adicionar_resposta(update: Update, context: ContextTypes.DEFAULT_TYPE):
    resposta = update.message.text.strip()
    alternativas = context.user_data["nova_questao"]["alternativas"]

    if resposta not in alternativas:
        lista = "\n".join(f"• {a}" for a in alternativas)
        await update.message.reply_text(
            f"⚠️ Resposta não encontrada nas alternativas. Digite exatamente:\n\n{lista}"
        )
        return ADD_RESPOSTA_CORRETA

    questao = context.user_data["nova_questao"]
    questao["resposta_correta"] = resposta
    db.salvar_questao(update.effective_user.id, questao)

    await update.message.reply_text(
        f"🎉 *Questão salva!*\n\n"
        f"📚 Matéria: {questao['materia']}\n"
        f"❓ {questao['pergunta']}\n"
        f"✅ Resposta: {resposta}\n\n"
        "Use /adicionar para mais ou /quiz para treinar!",
        parse_mode="Markdown"
    )
    context.user_data.pop("nova_questao", None)
    return ConversationHandler.END


async def cancelar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("❌ Operação cancelada.")
    return ConversationHandler.END


# ─────────────────────────────────────────────
# IMPORTAR QUESTÕES EM LOTE (formato texto)
# ─────────────────────────────────────────────

async def importar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    texto = (
        "📥 *Importar questões em lote*\n\n"
        "Envie as questões no seguinte formato:\n\n"
        "`M: Nome da Matéria`\n"
        "`P: Texto da pergunta`\n"
        "`A) Alternativa 1`\n"
        "`B) Alternativa 2`\n"
        "`C) Alternativa 3`\n"
        "`R: Alternativa correta (igual ao texto da alternativa)`\n\n"
        "Você pode enviar várias questões de uma vez, separadas por linha em branco.\n\n"
        "Envie agora:"
    )
    await update.message.reply_text(texto, parse_mode="Markdown")
    context.user_data["aguardando_importacao"] = True


async def receber_importacao(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("aguardando_importacao"):
        return
    context.user_data.pop("aguardando_importacao", None)

    questoes = parse_questoes_csv(update.message.text)
    if not questoes:
        await update.message.reply_text(
            "⚠️ Não encontrei questões no formato correto. Verifique e tente novamente com /importar."
        )
        return

    for q in questoes:
        db.salvar_questao(update.effective_user.id, q)

    await update.message.reply_text(
        f"✅ *{len(questoes)} questão(ões) importada(s) com sucesso!*\n\nUse /quiz para treinar.",
        parse_mode="Markdown"
    )


# ─────────────────────────────────────────────
# QUIZ
# ─────────────────────────────────────────────

def montar_quiz_keyboard(alternativas: list, questao_id: int) -> InlineKeyboardMarkup:
    letras = ["🅐", "🅑", "🅒", "🅓", "🅔"]
    botoes = [
        [InlineKeyboardButton(f"{letras[i]} {alt}", callback_data=f"resp|{questao_id}|{i}")]
        for i, alt in enumerate(alternativas)
    ]
    return InlineKeyboardMarkup(botoes)


async def enviar_questao(update_or_message, context: ContextTypes.DEFAULT_TYPE, questao: dict):
    letras = ["A", "B", "C", "D", "E"]
    texto = (
        f"📚 *{questao['materia']}*\n\n"
        f"❓ {questao['pergunta']}"
    )
    keyboard = montar_quiz_keyboard(questao["alternativas"], questao["id"])

    if hasattr(update_or_message, "message"):
        await update_or_message.message.reply_text(texto, parse_mode="Markdown", reply_markup=keyboard)
    else:
        await update_or_message.reply_text(texto, parse_mode="Markdown", reply_markup=keyboard)


async def quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    questoes = db.get_questoes(user_id)

    if not questoes:
        await update.message.reply_text(
            "📭 Você ainda não tem questões cadastradas!\n\n"
            "Use /adicionar ou /importar para começar."
        )
        return

    questao = random.choice(questoes)
    context.user_data["questao_atual"] = questao
    await enviar_questao(update, context, questao)


async def quiz_materia(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    materias = db.get_materias(user_id)

    if not materias:
        await update.message.reply_text("📭 Nenhuma matéria cadastrada ainda. Use /adicionar.")
        return

    botoes = [[InlineKeyboardButton(m, callback_data=f"materia|{m}")] for m in materias]
    await update.message.reply_text(
        "📚 Escolha a matéria:",
        reply_markup=InlineKeyboardMarkup(botoes)
    )


async def selecionar_materia(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    materia = query.data.split("|", 1)[1]
    user_id = query.from_user.id

    questoes = db.get_questoes(user_id, materia=materia)
    if not questoes:
        await query.edit_message_text(f"📭 Sem questões para *{materia}*.", parse_mode="Markdown")
        return

    questao = random.choice(questoes)
    context.user_data["questao_atual"] = questao

    letras = ["A", "B", "C", "D", "E"]
    texto = f"📚 *{questao['materia']}*\n\n❓ {questao['pergunta']}"
    keyboard = montar_quiz_keyboard(questao["alternativas"], questao["id"])
    await query.edit_message_text(texto, parse_mode="Markdown", reply_markup=keyboard)


async def responder_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    _, questao_id, idx_escolhido = query.data.split("|")
    idx_escolhido = int(idx_escolhido)
    user_id = query.from_user.id

    questao = db.get_questao_por_id(int(questao_id))
    if not questao:
        await query.edit_message_text("⚠️ Questão não encontrada.")
        return

    resposta_escolhida = questao["alternativas"][idx_escolhido]
    correta = resposta_escolhida == questao["resposta_correta"]

    db.registrar_resposta(user_id, int(questao_id), correta)

    if correta:
        resultado = "✅ *Correto!* Muito bem!"
    else:
        resultado = f"❌ *Errado!*\n\nA resposta correta era:\n✅ {questao['resposta_correta']}"

    texto_original = query.message.text
    await query.edit_message_text(
        f"{texto_original}\n\n{resultado}\n\n"
        "Use /quiz para mais uma questão!",
        parse_mode="Markdown"
    )


# ─────────────────────────────────────────────
# AGENDAMENTO
# ─────────────────────────────────────────────

async def agendar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "⏰ *Agendar quiz diário*\n\nEm que horário quer receber as questões?\n\n"
        "Digite no formato HH:MM (ex: `08:00` ou `20:30`)",
        parse_mode="Markdown"
    )
    context.user_data["aguardando_horario"] = True


async def receber_horario(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("aguardando_horario"):
        return
    context.user_data.pop("aguardando_horario", None)

    texto = update.message.text.strip()
    try:
        hora, minuto = [int(x) for x in texto.split(":")]
        assert 0 <= hora <= 23 and 0 <= minuto <= 59
    except:
        await update.message.reply_text("⚠️ Horário inválido. Use o formato HH:MM (ex: 08:00)")
        return

    user_id = update.effective_user.id
    chat_id = update.effective_chat.id

    # Remove job anterior se existir
    jobs_atuais = context.job_queue.get_jobs_by_name(str(user_id))
    for job in jobs_atuais:
        job.schedule_removal()

    context.job_queue.run_daily(
        enviar_quiz_automatico,
        time=time(hour=hora, minute=minuto),
        chat_id=chat_id,
        name=str(user_id),
        data={"user_id": user_id}
    )

    db.salvar_agenda(user_id, hora, minuto)
    await update.message.reply_text(
        f"✅ Quiz diário agendado para *{hora:02d}:{minuto:02d}*!\n\n"
        "Use /cancelar\\_agenda para desativar.",
        parse_mode="Markdown"
    )


async def enviar_quiz_automatico(context: ContextTypes.DEFAULT_TYPE):
    user_id = context.job.data["user_id"]
    chat_id = context.job.chat_id
    questoes = db.get_questoes(user_id)

    if not questoes:
        await context.bot.send_message(chat_id, "📭 Sem questões cadastradas. Use /adicionar!")
        return

    questao = random.choice(questoes)
    texto = f"⏰ *Quiz do dia!*\n\n📚 *{questao['materia']}*\n\n❓ {questao['pergunta']}"
    keyboard = montar_quiz_keyboard(questao["alternativas"], questao["id"])
    await context.bot.send_message(chat_id, texto, parse_mode="Markdown", reply_markup=keyboard)


async def cancelar_agenda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    jobs = context.job_queue.get_jobs_by_name(str(user_id))
    if not jobs:
        await update.message.reply_text("ℹ️ Você não tem quiz automático ativado.")
        return
    for job in jobs:
        job.schedule_removal()
    db.remover_agenda(user_id)
    await update.message.reply_text("✅ Quiz automático cancelado.")


# ─────────────────────────────────────────────
# ESTATÍSTICAS
# ─────────────────────────────────────────────

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    dados = db.get_stats(user_id)

    if dados["total"] == 0:
        await update.message.reply_text("📊 Você ainda não respondeu nenhuma questão. Use /quiz!")
        return

    pct = round((dados["corretas"] / dados["total"]) * 100)
    emoji = "🏆" if pct >= 70 else "📈" if pct >= 50 else "💪"

    texto = (
        f"📊 *Seu desempenho:*\n\n"
        f"✅ Acertos: {dados['corretas']}\n"
        f"❌ Erros: {dados['erradas']}\n"
        f"📝 Total: {dados['total']}\n"
        f"🎯 Aproveitamento: *{pct}%* {emoji}\n\n"
    )

    if dados["por_materia"]:
        texto += "*Por matéria:*\n"
        for m in dados["por_materia"]:
            p = round((m["corretas"] / m["total"]) * 100) if m["total"] else 0
            texto += f"  📚 {m['materia']}: {p}% ({m['corretas']}/{m['total']})\n"

    await update.message.reply_text(texto, parse_mode="Markdown")


# ─────────────────────────────────────────────
# LISTAR / REMOVER / EXPORTAR / MATÉRIAS
# ─────────────────────────────────────────────

async def materias(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    lista = db.get_materias(user_id)
    if not lista:
        await update.message.reply_text("📭 Nenhuma matéria cadastrada ainda.")
        return
    texto = "📚 *Suas matérias:*\n\n" + "\n".join(f"• {m}" for m in lista)
    await update.message.reply_text(texto, parse_mode="Markdown")


async def listar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    questoes = db.get_questoes(user_id)
    if not questoes:
        await update.message.reply_text("📭 Nenhuma questão cadastrada ainda.")
        return

    texto = f"📋 *{len(questoes)} questão(ões) cadastrada(s):*\n\n"
    for i, q in enumerate(questoes[:20], 1):
        texto += f"*{i}.* [{q['materia']}] {q['pergunta'][:60]}{'...' if len(q['pergunta']) > 60 else ''}\n"
    if len(questoes) > 20:
        texto += f"\n_...e mais {len(questoes) - 20} questão(ões)._"

    await update.message.reply_text(texto, parse_mode="Markdown")


async def remover(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    questoes = db.get_questoes(user_id)
    if not questoes:
        await update.message.reply_text("📭 Nenhuma questão para remover.")
        return

    botoes = []
    for q in questoes[:10]:
        label = f"[{q['materia']}] {q['pergunta'][:30]}..."
        botoes.append([InlineKeyboardButton(label, callback_data=f"del|{q['id']}")])

    await update.message.reply_text(
        "🗑️ Qual questão deseja remover?",
        reply_markup=InlineKeyboardMarkup(botoes)
    )


async def confirmar_remocao(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    questao_id = int(query.data.split("|")[1])
    db.remover_questao(update.effective_user.id, questao_id)
    await query.edit_message_text("✅ Questão removida com sucesso!")


async def exportar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    questoes = db.get_questoes(user_id)
    if not questoes:
        await update.message.reply_text("📭 Nenhuma questão para exportar.")
        return

    conteudo = json.dumps(questoes, ensure_ascii=False, indent=2)
    import io
    arquivo = io.BytesIO(conteudo.encode("utf-8"))
    arquivo.name = "questoes.json"
    await update.message.reply_document(
        document=arquivo,
        filename="questoes.json",
        caption=f"📥 Seu banco com {len(questoes)} questão(ões) exportado!"
    )


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def main():
    TOKEN = os.environ.get("TELEGRAM_TOKEN")
    SUPABASE_URL = os.environ.get("SUPABASE_URL")
    SUPABASE_KEY = os.environ.get("SUPABASE_KEY")

    faltando = [k for k, v in {
        "TELEGRAM_TOKEN": TOKEN,
        "SUPABASE_URL": SUPABASE_URL,
        "SUPABASE_KEY": SUPABASE_KEY,
    }.items() if not v]

    if faltando:
        print(f"ERRO: Variaveis nao definidas: {', '.join(faltando)}")
        raise SystemExit(1)

    app = Application.builder().token(TOKEN).build()

    # ConversationHandler para /adicionar
    conv_adicionar = ConversationHandler(
        entry_points=[CommandHandler("adicionar", adicionar_start)],
        states={
            ADD_MATERIA: [MessageHandler(filters.TEXT & ~filters.COMMAND, adicionar_materia)],
            ADD_PERGUNTA: [MessageHandler(filters.TEXT & ~filters.COMMAND, adicionar_pergunta)],
            ADD_ALTERNATIVAS: [MessageHandler(filters.TEXT & ~filters.COMMAND, adicionar_alternativas)],
            ADD_RESPOSTA_CORRETA: [MessageHandler(filters.TEXT & ~filters.COMMAND, adicionar_resposta)],
        },
        fallbacks=[CommandHandler("cancelar", cancelar)],
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("ajuda", ajuda))
    app.add_handler(conv_adicionar)
    app.add_handler(CommandHandler("importar", importar))
    app.add_handler(CommandHandler("quiz", quiz))
    app.add_handler(CommandHandler("quiz_materia", quiz_materia))
    app.add_handler(CommandHandler("agendar", agendar))
    app.add_handler(CommandHandler("cancelar_agenda", cancelar_agenda))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("materias", materias))
    app.add_handler(CommandHandler("listar", listar))
    app.add_handler(CommandHandler("remover", remover))
    app.add_handler(CommandHandler("exportar", exportar))

    app.add_handler(CallbackQueryHandler(selecionar_materia, pattern=r"^materia\|"))
    app.add_handler(CallbackQueryHandler(responder_quiz, pattern=r"^resp\|"))
    app.add_handler(CallbackQueryHandler(confirmar_remocao, pattern=r"^del\|"))

    # Handlers de texto livre (importar e agendar)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receber_importacao))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receber_horario))

    logger.info("Bot iniciado!")

    # Python 3.12+ exige event loop explícito quando há threads ativas
    import asyncio
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    app.run_polling()


if __name__ == "__main__":
    main()
