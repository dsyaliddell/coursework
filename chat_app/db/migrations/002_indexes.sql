-- Ускоряет получение списка чатов, в которых участвует конкретный пользователь
CREATE INDEX IF NOT EXISTS idx_chat_members_user_id
    ON chat_members (user_id);

-- Ускоряет поиск и фильтрацию чатов по полю title
CREATE INDEX IF NOT EXISTS idx_chats_title
    ON chats (title);

-- Ускоряет выборку сообщений по автору (sender_id)
CREATE INDEX IF NOT EXISTS idx_messages_sender_id
    ON messages (sender_id);

-- Составной индекс под выборку истории сообщений в чате с сортировкой по убыванию времени
CREATE INDEX IF NOT EXISTS idx_messages_chat_id_created_at_desc
    ON messages (chat_id, created_at DESC);