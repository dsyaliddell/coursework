CREATE INDEX IF NOT EXISTS idx_chat_members_user_id
    ON chat_members (user_id);

CREATE INDEX IF NOT EXISTS idx_chats_title
    ON chats (title);

CREATE INDEX IF NOT EXISTS idx_messages_sender_id
    ON messages (sender_id);

CREATE INDEX IF NOT EXISTS idx_messages_chat_id_created_at_desc
    ON messages (chat_id, created_at DESC);