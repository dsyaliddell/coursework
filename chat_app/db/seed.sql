-- Справочник ролей
INSERT INTO roles (name)
VALUES
    ('guest'),
    ('user'),
    ('admin')
ON CONFLICT (name) DO NOTHING;

-- Добавляем тестовых пользователей (role_id из таблицы roles)
-- Замените <ВАШ_ХЕШ> на результат команды generate_password_hash(...)
INSERT INTO users (email, username, password_hash, role_id, is_blocked)
SELECT
    v.email,
    v.username,
    v.password_hash,
    r.id,
    v.is_blocked
FROM (
    VALUES
        ('admin@example.com', 'admin_user', '111111', 'admin', FALSE),
        ('alice@example.com', 'alice', 'pbkdf2:sha256:600000$seed$alice_placeholder_hash', 'user', FALSE),
        ('max@example.com', 'max', 'pbkdf2:sha256:600000$seed$max_placeholder_hash', 'user', FALSE)
) AS v(email, username, password_hash, role_name, is_blocked)
JOIN roles r ON r.name = v.role_name
ON CONFLICT (email) DO NOTHING;

-- Стартовый групповой чат - Общий чат
INSERT INTO chats (title, is_group, created_by)
SELECT 'Общий чат', TRUE, u.id
FROM users u
WHERE u.username = 'alice'
  AND NOT EXISTS (
      SELECT 1 FROM chats c WHERE c.title = 'Общий чат'
  );

-- Добавляем участников (alice, max, admin_user) в Общий чат
INSERT INTO chat_members (chat_id, user_id)
SELECT c.id, u.id
FROM chats c
JOIN users u ON u.username IN ('alice', 'max', 'admin_user')
WHERE c.title = 'Общий чат'
ON CONFLICT (chat_id, user_id) DO NOTHING;

-- Добавляем стартовые сообщения в Общий чат
INSERT INTO messages (chat_id, sender_id, content)
SELECT c.id, u.id, m.content
FROM chats c
JOIN (
    VALUES
        ('alice', 'Всем привет! Начинаем работу над чатом'),
        ('max', 'Привет! Проверяем подключение')
) AS m(username, content) ON TRUE
JOIN users u ON u.username = m.username
WHERE c.title = 'Общий чат'
  AND NOT EXISTS (
      SELECT 1 FROM messages existing WHERE existing.chat_id = c.id
  );