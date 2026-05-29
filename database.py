import os
import json
import logging
from supabase import create_client, Client

logger = logging.getLogger(__name__)


def _get_client() -> Client:
    url = os.environ["SUPABASE_URL"]
    key = os.environ["SUPABASE_KEY"]
    return create_client(url, key)


class Database:
    def __init__(self):
        # Testa a conexão na inicialização
        try:
            _get_client()
            logger.info("Supabase conectado com sucesso.")
        except Exception as e:
            logger.error(f"Erro ao conectar no Supabase: {e}")
            raise

    # ── Usuários ──────────────────────────────

    def registrar_usuario(self, user_id: int, nome: str):
        sb = _get_client()
        sb.table("usuarios").upsert(
            {"id": user_id, "nome": nome},
            on_conflict="id"
        ).execute()

    # ── Questões ──────────────────────────────

    def salvar_questao(self, user_id: int, questao: dict):
        sb = _get_client()
        sb.table("questoes").insert({
            "user_id": user_id,
            "materia": questao.get("materia", "Geral"),
            "pergunta": questao["pergunta"],
            "alternativas": questao["alternativas"],   # Supabase aceita lista direto (jsonb)
            "resposta_correta": questao["resposta_correta"],
        }).execute()

    def get_questoes(self, user_id: int, materia: str = None) -> list[dict]:
        sb = _get_client()
        query = sb.table("questoes").select("*").eq("user_id", user_id)
        if materia:
            query = query.eq("materia", materia)
        res = query.execute()
        return res.data or []

    def get_questao_por_id(self, questao_id: int) -> dict | None:
        sb = _get_client()
        res = sb.table("questoes").select("*").eq("id", questao_id).single().execute()
        return res.data

    def remover_questao(self, user_id: int, questao_id: int):
        sb = _get_client()
        sb.table("questoes").delete().eq("id", questao_id).eq("user_id", user_id).execute()

    def get_materias(self, user_id: int) -> list[str]:
        sb = _get_client()
        res = sb.table("questoes").select("materia").eq("user_id", user_id).execute()
        return sorted(set(r["materia"] for r in (res.data or [])))

    # ── Respostas / Stats ─────────────────────

    def registrar_resposta(self, user_id: int, questao_id: int, correta: bool):
        sb = _get_client()
        sb.table("respostas").insert({
            "user_id": user_id,
            "questao_id": questao_id,
            "correta": correta,
        }).execute()

    def get_stats(self, user_id: int) -> dict:
        sb = _get_client()
        res = sb.table("respostas").select("correta, questoes(materia)").eq("user_id", user_id).execute()
        rows = res.data or []

        total = len(rows)
        corretas = sum(1 for r in rows if r["correta"])

        # Agrupa por matéria
        por_materia_map: dict[str, dict] = {}
        for r in rows:
            mat = (r.get("questoes") or {}).get("materia", "Geral")
            if mat not in por_materia_map:
                por_materia_map[mat] = {"materia": mat, "total": 0, "corretas": 0}
            por_materia_map[mat]["total"] += 1
            if r["correta"]:
                por_materia_map[mat]["corretas"] += 1

        por_materia = sorted(por_materia_map.values(), key=lambda x: x["total"], reverse=True)

        return {
            "total": total,
            "corretas": corretas,
            "erradas": total - corretas,
            "por_materia": por_materia,
        }

    # ── Agenda ────────────────────────────────

    def salvar_agenda(self, user_id: int, hora: int, minuto: int):
        sb = _get_client()
        sb.table("agenda").upsert(
            {"user_id": user_id, "hora": hora, "minuto": minuto},
            on_conflict="user_id"
        ).execute()

    def remover_agenda(self, user_id: int):
        sb = _get_client()
        sb.table("agenda").delete().eq("user_id", user_id).execute()

    def get_agendas(self) -> list[dict]:
        sb = _get_client()
        res = sb.table("agenda").select("*").execute()
        return res.data or []
