# Banco de dados

Tabelas:
- `guild_config`: uma linha por servidor.
- `bumps`: histórico de confirmações, com `message_id` único.
- `reminders`: agendamentos pendentes, enviados, cancelados ou com falha.

SQLite usa WAL, foreign keys, busy timeout e índices por servidor/horário. A aplicação grava a confirmação, cancela lembretes anteriores e cria o próximo lembrete dentro de uma transação.
