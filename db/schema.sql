CREATE TABLE IF NOT EXISTS guild_settings (
  guild_id     BIGINT PRIMARY KEY,
  student_role BIGINT, teacher_role BIGINT, mod_role BIGINT,
  rules_ch BIGINT, register_ch BIGINT, ask_ch BIGINT, announce_ch BIGINT, staff_ch BIGINT,
  rules_msg BIGINT, panel_msg BIGINT,
  rules_text   TEXT,
  daily_limit  INT NOT NULL DEFAULT 20,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS students (
  guild_id      BIGINT NOT NULL,
  discord_id    BIGINT NOT NULL,
  full_name     TEXT NOT NULL,
  class_name    TEXT NOT NULL,
  registered_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (guild_id, discord_id)
);

CREATE TABLE IF NOT EXISTS teacher_requests (
  message_id BIGINT PRIMARY KEY,
  guild_id   BIGINT NOT NULL,
  user_id    BIGINT NOT NULL,
  full_name  TEXT NOT NULL,
  subjects   TEXT NOT NULL,
  status     TEXT NOT NULL DEFAULT 'pending',   -- pending | approved | rejected
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS users (
  discord_id BIGINT PRIMARY KEY,
  persona    TEXT NOT NULL DEFAULT 'friendly',
  subject    TEXT NOT NULL DEFAULT 'general',
  xp         INT  NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS history (
  id         BIGSERIAL PRIMARY KEY,
  discord_id BIGINT NOT NULL REFERENCES users ON DELETE CASCADE,
  kind       TEXT NOT NULL,
  subject    TEXT NOT NULL,
  question   TEXT NOT NULL,
  answer     TEXT NOT NULL,
  tokens     INT  NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_history_user ON history (discord_id, created_at DESC);

CREATE TABLE IF NOT EXISTS usage_daily (
  discord_id BIGINT NOT NULL,
  day        DATE   NOT NULL DEFAULT current_date,
  requests   INT    NOT NULL DEFAULT 0,
  tokens     INT    NOT NULL DEFAULT 0,
  PRIMARY KEY (discord_id, day)
);
