-- ============================================================
-- QuizBot — Script de criação das tabelas no Supabase
-- Cole este SQL no SQL Editor do Supabase e clique em "Run"
-- ============================================================

-- Tabela de usuários
CREATE TABLE IF NOT EXISTS usuarios (
    id BIGINT PRIMARY KEY,          -- ID do usuário do Telegram
    nome TEXT,
    criado_em TIMESTAMPTZ DEFAULT NOW()
);

-- Tabela de questões
CREATE TABLE IF NOT EXISTS questoes (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    materia TEXT NOT NULL DEFAULT 'Geral',
    pergunta TEXT NOT NULL,
    alternativas JSONB NOT NULL,    -- lista de strings, ex: ["Opção A", "Opção B"]
    resposta_correta TEXT NOT NULL,
    criado_em TIMESTAMPTZ DEFAULT NOW()
);

-- Tabela de respostas (histórico de quizzes)
CREATE TABLE IF NOT EXISTS respostas (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    questao_id BIGINT NOT NULL REFERENCES questoes(id) ON DELETE CASCADE,
    correta BOOLEAN NOT NULL,
    respondido_em TIMESTAMPTZ DEFAULT NOW()
);

-- Tabela de agendamentos de quiz diário
CREATE TABLE IF NOT EXISTS agenda (
    user_id BIGINT PRIMARY KEY REFERENCES usuarios(id) ON DELETE CASCADE,
    hora INTEGER NOT NULL CHECK (hora BETWEEN 0 AND 23),
    minuto INTEGER NOT NULL CHECK (minuto BETWEEN 0 AND 59)
);

-- Índices para melhorar performance
CREATE INDEX IF NOT EXISTS idx_questoes_user_id ON questoes(user_id);
CREATE INDEX IF NOT EXISTS idx_questoes_materia ON questoes(user_id, materia);
CREATE INDEX IF NOT EXISTS idx_respostas_user_id ON respostas(user_id);
CREATE INDEX IF NOT EXISTS idx_respostas_questao ON respostas(questao_id);

-- ============================================================
-- Row Level Security (RLS) — opcional mas recomendado
-- Desabilite o RLS nas tabelas, pois o bot acessa com a
-- service_role key (que ignora RLS por padrão).
-- Se preferir manter o RLS ativo, use a service_role key.
-- ============================================================
ALTER TABLE usuarios DISABLE ROW LEVEL SECURITY;
ALTER TABLE questoes DISABLE ROW LEVEL SECURITY;
ALTER TABLE respostas DISABLE ROW LEVEL SECURITY;
ALTER TABLE agenda DISABLE ROW LEVEL SECURITY;
