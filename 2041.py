# -*- coding: utf-8 -*-
"""
Server Setup — Discord bot for «Империум Майнкрафтус»
Python: 3.11+ recommended; discord.py 2.x
The bot creates/uses imperium.db in this folder and never deletes it.
Set DISCORD_TOKEN in the environment, or enter the token when prompted.
"""

import os
import re
import sqlite3
import asyncio
import inspect
import getpass
import traceback
import shutil
from pathlib import Path
from datetime import datetime, timedelta, timezone
from collections import deque
from typing import Optional

import discord
from discord.ext import commands, tasks

# -------------------------- IMPERIUM DESIGN SYSTEM ---------------------
# One visual language for every embed across the bot.
IMPERIUM_GOLD = discord.Color.from_rgb(202, 169, 92)
IMPERIUM_FOOTER = "⚔️ ИМПЕРИУМ МАЙНКРАФТУС  •  СЛУЖБА СЕРВЕРА"


def imperium_embed(*, title=None, description=None, color=None, **kwargs):
    """Create a consistently branded embed; status colors remain meaningful."""
    embed = discord.Embed(
        title=title,
        description=description,
        color=color if color is not None else IMPERIUM_GOLD,
        **kwargs,
    )
    embed.set_footer(text=IMPERIUM_FOOTER)
    return embed


# ----------------------------- CONFIG ---------------------------------

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = str(BASE_DIR / "imperium.db")
PREFIX = "!"
# Set DISCORD_TEST_GUILD_ID to the ID of the TEST server for immediate guild sync.
# If unset, commands are synced globally (Discord propagation may take up to an hour).
_raw_test_guild_id = os.getenv("DISCORD_TEST_GUILD_ID", "").strip()
try:
    COMMAND_SYNC_GUILD_ID = int(_raw_test_guild_id) if _raw_test_guild_id else None
except ValueError as exc:
    raise RuntimeError("DISCORD_TEST_GUILD_ID должен содержать числовой ID тестового сервера.") from exc
commands_synced = False
SPAM_INTERVAL = 60
XP_COOLDOWN = 60
NEWCOMER_XP_ONLY = True

WELCOME_CHANNEL_ID = 1576576038274863274
WELCOME_BANNER_FILENAME = "imperium_welcome.jpg"  # Отдельный баннер только для приветствия
FAREWELL_CHANNEL_ID = 1577555388847628298
APPLICATION_CHANNEL_ID = 1576561166707331205
COMPLAINTS_CHANNEL_ID = 1576561224269824021
TICKETS_CATEGORY_ID = 1576561190782378056
INTERVIEW_HISTORY_CHANNEL_ID = 1576561174961586306
ACCEPTED_APPLICATIONS_CHANNEL_ID = 1576561176974729419
REJECTED_APPLICATIONS_CHANNEL_ID = 1576561178577207408
NEWCOMER_CATEGORY_ID = 1576560963383992380
NEWCOMER_ROLE_ID = 1576560858019135669
MEMBER_ROLE_ID = 1576560852738379917

LOG_ROLE_CHANGES_ID = 1576561205428879472
LOG_DELETED_MESSAGES_ID = 1576561207207526593
LOG_EDITED_MESSAGES_ID = 1576561208423616574
LOG_MOD_ACTIONS_ID = 1576561210122309843
LOG_WARNINGS_ID = 1576561211431063773
LOG_VOICE_ID = 1576561212744011879
LOG_SERVER_CHANGES_ID = 1576561214086058014
LOG_STAFF_ACTIONS_ID = 1576561215449206924
LOG_CHANNEL_IDS = (
    LOG_ROLE_CHANGES_ID, LOG_DELETED_MESSAGES_ID, LOG_EDITED_MESSAGES_ID,
    LOG_MOD_ACTIONS_ID, LOG_WARNINGS_ID, LOG_VOICE_ID,
    LOG_SERVER_CHANGES_ID, LOG_STAFF_ACTIONS_ID,
)
LOG_RETENTION_DAYS = 30
NEWCOMER_TOP_CHANNEL_ID = 1576560998268149900
SCHEDULE_CHANNEL_ID = 1576561137372106772
TOURNAMENTS_CHANNEL_ID = 1576561142422184066
SUGGESTIONS_CHANNEL_ID = 1576561225909801020
POLLS_CHANNEL_ID = 1576561096657997915
CHRONICLE_CHANNEL_ID = 1576561093877170319
MANUAL_RANK_CHRONICLE_CHANNEL_ID = 1576561093877170319  # Ручные повышения/понижения из Discord
AWARD_CHRONICLE_CHANNEL_ID = 1576561093877170319  # Выдача, повышение и снятие наград
GALLERY_CHANNEL_IDS = (1576561265567076447, 1576561267127099573)
RULES_CHANNEL_ID = 1576560966995415092
MEDIA_INFO_CHANNEL_ID = 1576560988696743986
BOT_COMMANDS_CHANNEL_ID = 1576561061480370236  # Постоянная панель справочника команд
PROJECTS_CHANNEL_ID = 1576560994640199781
INFO_PUBLICATION_CHANNEL_IDS = (1576560970812358676, 1576560977233707078)
ALLIANCE_BULLETIN_CHANNEL_ID = 1576561022481862726
XP_PER_5_MESSAGES = 10
DAILY_QUESTS = ((5, 15, "Напишите 5 сообщений"), (10, 30, "Напишите 10 сообщений"), (20, 60, "Напишите 20 сообщений"))
TEMP_VOICE_TRIGGER_ID = 1576561199645196348  # Триггер временных комнат соклановцев
NEWCOMER_TEMP_VOICE_TRIGGER_ID = 1578422230109397022  # Отдельный триггер зоны новичков
TEMP_VOICE_TRIGGER_IDS = (TEMP_VOICE_TRIGGER_ID, NEWCOMER_TEMP_VOICE_TRIGGER_ID)
INTERVIEW_CREATE_ROLE_ID = 1576560844785975306
INTERVIEW_ADMIN_ROLE_ID = 1576560846937530411
INTERVIEW_REVIEWER_ROLE_ID = 1576560849781522515
TEMP_ROOM_ACCESS_ROLE_IDS = {1576560844785975306, 1577706621109539058, 1576560849781522515, 1576560846937530411}

# Имперская иерархия. Скрытая роль используется только для проверки прав и
# никогда не выводится в профилях, журналах или публичных сообщениях.
HIDDEN_AUTH_ROLE_ID = 1576560844785975306
IMPERIAL_ROLE_ID = 1577706621109539058
PRIMARCH_ROLE_ID = 1577714300246560769
REGENT_ROLE_ID = 1577714664815599666
MY_LEVEL_CHANNEL_ID = 1576561031801602208

RANK_ROLES = [
    (1, "Новобранец", 1577675386874109963),
    (2, "Десятник", 1577675372588175484),
    (3, "Сотник", 1577674315284095167),
    (4, "Рядовой", 1577674391674949813),
    (5, "Ратник", 1577675241465839776),
    (6, "Цитис", 1576560944799027341),
    (7, "Ефратор", 1576560942236303490),
    (8, "Капралит", 1576560936960008295),
    (9, "Мл. Сержант", 1576560933847826525),
    (10, "Сержант", 1576560931016671273),
    (11, "Ст. Сержант", 1576560928068083937),
    (12, "Старшинник", 1576560925098512464),
    (13, "Прапорщик", 1576560921718034512),
    (14, "Ст. Прапорщик", 1576560918857392348),
    (15, "Мл. Лейтенант", 1576560916403593359),
    (16, "Лейтенант", 1576560913538879659),
    (17, "Адъютант", 1576560910971965440),
    (18, "Ст. Лейтенант", 1576560907889410139),
    (19, "Ст. Адъютант", 1576560904416272656),
    (20, "Воитель", 1576560901371207780),
    (21, "Капитан", 1576560898267553853),
    (22, "Майор", 1576560895428133026),
    (23, "Подполковник", 1576560892705771691),
    (24, "Полковник", 1576560890197704705),
    (25, "Генерал I ранга", 1576560886963769576),
    (26, "Генерал II ранга", 1576560884137074858),
    (27, "Генерал III ранга", 1576560881066578012),
    (28, "Маршал", 1576560878294270023),
    (29, "Эльд-Маршал", 1576560875190362204),
    (30, "Дэльт-Маршал", 1576560871881179200),
    (31, "Хранитель", 1576560869058281593),
    (32, "Советник", 1576560866189377789),
    (33, "Триарх", 1576560863853289493),
    (34, "Сенатор", 1577712143296495777),
    (35, "Иерарх", 1576560860510425181),
    (36, "Примарх", 1577714300246560769),
    (37, "Регент", 1577714664815599666),
    (38, "Император", 1577706621109539058),
]
RANK_BY_NAME = {name.casefold(): (level, name, role_id) for level, name, role_id in RANK_ROLES}
RANK_BY_ID = {role_id: (level, name) for level, name, role_id in RANK_ROLES}

intents = discord.Intents.default()
intents.guilds = True
intents.members = True
intents.messages = True
intents.message_content = True
intents.voice_states = True
intents.moderation = True

bot = commands.Bot(command_prefix=commands.when_mentioned, intents=intents, help_command=None)
db = sqlite3.connect(DB_PATH, timeout=15)
db.row_factory = sqlite3.Row
db.execute("PRAGMA journal_mode=WAL")
db.execute("PRAGMA foreign_keys=ON")
db.execute("PRAGMA busy_timeout=15000")
db.execute("PRAGMA synchronous=NORMAL")
db.execute("PRAGMA cache_size=-16000")       # приблизительно 16 MiB page cache
db.execute("PRAGMA temp_store=MEMORY")
db.execute("PRAGMA mmap_size=268435456")    # до 256 MiB memory-mapped reads
db.execute("PRAGMA wal_autocheckpoint=1000")

# Message XP is written in batches instead of performing several SQLite writes
# for every single Discord message.
XP_QUEUE_MAXSIZE = 20000
XP_BATCH_MAXSIZE = 500
xp_message_queue = asyncio.Queue(maxsize=XP_QUEUE_MAXSIZE)
xp_top_pending_guilds = set()
xp_worker_task = None
startup_reconciled = False
application_creation_semaphore = asyncio.Semaphore(3)
pending_application_users = set()
rank_command_suppression_until = {}  # (guild_id, member_id) -> UTC expiry


def init_db():
    db.executescript("""
    CREATE TABLE IF NOT EXISTS bot_settings(
        key TEXT PRIMARY KEY, value TEXT
    );
    CREATE TABLE IF NOT EXISTS moderation_events(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, user_id INTEGER,
        moderator_id INTEGER, action TEXT, event_type TEXT NOT NULL DEFAULT 'moderation', reason TEXT, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS applications(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, user_id INTEGER,
        channel_id INTEGER, status TEXT DEFAULT 'pending', answers TEXT,
        reviewer_id INTEGER, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS complaints(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL, accused TEXT NOT NULL, reason TEXT NOT NULL,
        details TEXT NOT NULL, evidence TEXT, channel_id INTEGER,
        status TEXT DEFAULT 'pending', reviewer_id INTEGER, created_at TEXT,
        updated_at TEXT
    );
    CREATE TABLE IF NOT EXISTS warnings(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, user_id INTEGER,
        moderator_id INTEGER, reason TEXT, active INTEGER DEFAULT 1, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS xp(
        guild_id INTEGER, user_id INTEGER, points INTEGER DEFAULT 0,
        level INTEGER DEFAULT 0, updated_at TEXT, PRIMARY KEY(guild_id,user_id)
    );
    CREATE TABLE IF NOT EXISTS temp_rooms(
        guild_id INTEGER, owner_id INTEGER, channel_id INTEGER,
        room_type TEXT NOT NULL DEFAULT 'trigger',
        PRIMARY KEY(guild_id,channel_id)
    );
    CREATE TABLE IF NOT EXISTS events(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, creator_id INTEGER,
        title TEXT, event_time TEXT, message_id INTEGER, status TEXT DEFAULT 'open'
    );
    CREATE TABLE IF NOT EXISTS tournaments(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, creator_id INTEGER,
        title TEXT, winner_id INTEGER, status TEXT DEFAULT 'open'
    );
    CREATE TABLE IF NOT EXISTS suggestions(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, user_id INTEGER,
        text TEXT, status TEXT DEFAULT 'pending'
    );
    CREATE TABLE IF NOT EXISTS polls(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, creator_id INTEGER,
        question TEXT, options TEXT, status TEXT DEFAULT 'open'
    );
    CREATE TABLE IF NOT EXISTS chronicle(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, author_id INTEGER,
        title TEXT, body TEXT, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS gallery(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, author_id INTEGER,
        description TEXT, image_url TEXT, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS xp_daily(
        guild_id INTEGER, user_id INTEGER, day TEXT, messages INTEGER DEFAULT 0,
        quests_claimed TEXT DEFAULT '', PRIMARY KEY(guild_id,user_id,day)
    );
    CREATE TABLE IF NOT EXISTS schedules(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, creator_id INTEGER,
        schedule_date TEXT, body TEXT, message_id INTEGER
    );
    CREATE TABLE IF NOT EXISTS event_participants(
        event_id INTEGER, guild_id INTEGER, user_id INTEGER, status TEXT DEFAULT 'registered',
        attended INTEGER DEFAULT 0, created_at TEXT,
        PRIMARY KEY(event_id,user_id)
    );
    CREATE TABLE IF NOT EXISTS member_stats(
        guild_id INTEGER, user_id INTEGER, joined_at TEXT, message_count INTEGER DEFAULT 0,
        PRIMARY KEY(guild_id,user_id)
    );
    CREATE TABLE IF NOT EXISTS staff_tasks(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, staff_id INTEGER,
        description TEXT, created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS staff_interviews(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, staff_id INTEGER,
        application_id INTEGER, voice_channel_id INTEGER, created_at TEXT
    );
    -- Reserved configuration table for optional future level-to-role rewards.
    -- No roles are assigned by this version; the rank feature remains disabled.
    CREATE TABLE IF NOT EXISTS level_role_rewards(
        guild_id INTEGER, level INTEGER, role_id INTEGER,
        PRIMARY KEY(guild_id,level), UNIQUE(guild_id,role_id)
    );
    CREATE TABLE IF NOT EXISTS anniversary_sent(
        guild_id INTEGER, user_id INTEGER, year INTEGER,
        PRIMARY KEY(guild_id,user_id,year)
    );
    CREATE TABLE IF NOT EXISTS member_departures(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, user_id INTEGER,
        username TEXT, joined_at TEXT, left_at TEXT
    );
    CREATE TABLE IF NOT EXISTS event_reminders(
        event_id INTEGER PRIMARY KEY, sent_at TEXT
    );
    CREATE TABLE IF NOT EXISTS rank_history(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL, rank_name TEXT NOT NULL, rank_level INTEGER NOT NULL,
        actor_id INTEGER NOT NULL, actor_title TEXT NOT NULL, reason TEXT,
        action TEXT NOT NULL DEFAULT 'assigned', created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS member_ranks(
        guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
        rank_name TEXT NOT NULL, rank_level INTEGER NOT NULL, role_id INTEGER NOT NULL,
        updated_at TEXT NOT NULL, PRIMARY KEY(guild_id,user_id)
    );
    CREATE TABLE IF NOT EXISTS award_history(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL, award_id INTEGER NOT NULL, award_name TEXT NOT NULL,
        emoji TEXT NOT NULL, degree INTEGER NOT NULL, actor_id INTEGER NOT NULL,
        actor_title TEXT NOT NULL, reason TEXT, action TEXT NOT NULL,
        created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS member_awards(
        guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL, award_id INTEGER NOT NULL,
        award_name TEXT NOT NULL, emoji TEXT NOT NULL, degree INTEGER NOT NULL,
        updated_at TEXT NOT NULL, PRIMARY KEY(guild_id,user_id,award_id)
    );
    CREATE TABLE IF NOT EXISTS processed_rank_audit_events(
        audit_id INTEGER PRIMARY KEY, processed_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS server_counters(
        guild_id INTEGER PRIMARY KEY, member_channel_id INTEGER, room_channel_id INTEGER, updated_at TEXT
    );
    CREATE TABLE IF NOT EXISTS newcomer_entries(
        guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL, joined_at TEXT NOT NULL,
        PRIMARY KEY(guild_id,user_id)
    );
    CREATE TABLE IF NOT EXISTS info_publications(
        guild_id INTEGER NOT NULL, section TEXT NOT NULL, channel_id INTEGER NOT NULL,
        message_id INTEGER, message_ids TEXT NOT NULL DEFAULT '',
        content TEXT NOT NULL DEFAULT '', image_path TEXT, updated_at TEXT,
        status TEXT NOT NULL DEFAULT 'active',
        PRIMARY KEY(guild_id,section)
    );
    CREATE TABLE IF NOT EXISTS info_publication_events(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
        section TEXT NOT NULL, action TEXT NOT NULL, actor_id INTEGER,
        message_id INTEGER, created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS alliance_ads(
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL, title TEXT NOT NULL,
        description TEXT NOT NULL, invite_url TEXT NOT NULL, image_path TEXT, channel_id INTEGER NOT NULL,
        message_id INTEGER, expires_at TEXT NOT NULL, next_bump_at TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'active', created_by INTEGER NOT NULL, created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS alliance_contacts(
        guild_id INTEGER PRIMARY KEY, channel_id INTEGER NOT NULL, message_id INTEGER,
        content TEXT NOT NULL DEFAULT '', image_path TEXT, updated_at TEXT
    );
    CREATE TABLE IF NOT EXISTS advertising_publications(
        guild_id INTEGER PRIMARY KEY, channel_id INTEGER NOT NULL, message_id INTEGER,
        title TEXT NOT NULL, description TEXT NOT NULL, invite_url TEXT NOT NULL,
        image_path TEXT, updated_at TEXT NOT NULL, updated_by INTEGER
    );
    CREATE TABLE IF NOT EXISTS alliance_ad_events(
        id INTEGER PRIMARY KEY AUTOINCREMENT, ad_id INTEGER NOT NULL,
        guild_id INTEGER NOT NULL, action TEXT NOT NULL, actor_id INTEGER,
        message_id INTEGER, created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS profile_settings(
        guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL, title TEXT, color TEXT,
        PRIMARY KEY(guild_id,user_id)
    );
    """)
    # Migrate legacy bot_settings(setting, value) without losing the old table.
    settings_columns = {
        row["name"] for row in db.execute("PRAGMA table_info(bot_settings)").fetchall()
    }
    if "key" not in settings_columns:
        if {"setting", "value"}.issubset(settings_columns):
            db.execute("BEGIN IMMEDIATE")
            try:
                backup_table = "bot_settings_legacy_backup"
                suffix = 1
                existing_tables = {
                    row[0] for row in db.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    ).fetchall()
                }
                while backup_table in existing_tables:
                    suffix += 1
                    backup_table = f"bot_settings_legacy_backup_{suffix}"

                old_count = db.execute(
                    "SELECT COUNT(*) FROM bot_settings"
                ).fetchone()[0]
                db.execute(
                    f'ALTER TABLE bot_settings RENAME TO "{backup_table}"'
                )
                db.execute(
                    "CREATE TABLE bot_settings(key TEXT PRIMARY KEY, value TEXT)"
                )
                db.execute(
                    f'INSERT INTO bot_settings(key, value) '
                    f'SELECT setting, value FROM "{backup_table}"'
                )
                new_count = db.execute(
                    "SELECT COUNT(*) FROM bot_settings"
                ).fetchone()[0]
                if new_count != old_count:
                    raise RuntimeError(
                        "Миграция bot_settings прервана: количество записей не совпало."
                    )
                db.commit()
            except Exception:
                db.rollback()
                raise
        else:
            raise RuntimeError(
                "Неизвестная структура bot_settings. Автоматическая миграция остановлена, "
                "чтобы не повредить данные."
            )
    elif "value" not in settings_columns:
        raise RuntimeError(
            "В таблице bot_settings отсутствует столбец value; автоматическая миграция остановлена."
        )

    # Safe migrations for databases created by older bot versions.
    migrations = {
        "moderation_events": {
            "guild_id": "INTEGER", "user_id": "INTEGER", "moderator_id": "INTEGER",
            "action": "TEXT", "event_type": "TEXT DEFAULT 'moderation'",
            "reason": "TEXT", "created_at": "TEXT",
        },
        "applications": {
            "guild_id": "INTEGER", "user_id": "INTEGER", "channel_id": "INTEGER",
            "status": "TEXT DEFAULT 'pending'", "answers": "TEXT",
            "reviewer_id": "INTEGER", "created_at": "TEXT",
        },
        "complaints": {
            "guild_id": "INTEGER", "user_id": "INTEGER", "accused": "TEXT DEFAULT ''",
            "reason": "TEXT DEFAULT ''", "details": "TEXT DEFAULT ''", "evidence": "TEXT",
            "channel_id": "INTEGER", "status": "TEXT DEFAULT 'pending'",
            "reviewer_id": "INTEGER", "created_at": "TEXT", "updated_at": "TEXT",
        },
        "warnings": {
            "guild_id": "INTEGER", "user_id": "INTEGER", "moderator_id": "INTEGER",
            "reason": "TEXT", "active": "INTEGER DEFAULT 1", "created_at": "TEXT",
        },
        "xp": {
            "guild_id": "INTEGER", "user_id": "INTEGER", "points": "INTEGER DEFAULT 0",
            "level": "INTEGER DEFAULT 0", "updated_at": "TEXT",
        },
        "temp_rooms": {
            "guild_id": "INTEGER", "owner_id": "INTEGER", "channel_id": "INTEGER",
            "control_message_id": "INTEGER", "is_locked": "INTEGER DEFAULT 0",
            "moderators": "TEXT NOT NULL DEFAULT ''", "allowed_users": "TEXT NOT NULL DEFAULT ''",
            "banned_users": "TEXT NOT NULL DEFAULT ''",
            "room_type": "TEXT NOT NULL DEFAULT 'trigger'",
        },
        "events": {
            "guild_id": "INTEGER", "creator_id": "INTEGER", "title": "TEXT",
            "event_time": "TEXT", "message_id": "INTEGER", "status": "TEXT DEFAULT 'open'",
            "public_number": "INTEGER",
        },
        "tournaments": {
            "guild_id": "INTEGER", "creator_id": "INTEGER", "title": "TEXT",
            "winner_id": "INTEGER", "status": "TEXT DEFAULT 'open'", "public_number": "INTEGER",
            "message_id": "INTEGER",
        },
        "suggestions": {
            "guild_id": "INTEGER", "user_id": "INTEGER", "text": "TEXT",
            "status": "TEXT DEFAULT 'pending'", "message_id": "INTEGER",
        },
        "polls": {
            "guild_id": "INTEGER", "creator_id": "INTEGER", "question": "TEXT",
            "options": "TEXT", "status": "TEXT DEFAULT 'open'", "message_id": "INTEGER",
        },
        "chronicle": {"guild_id": "INTEGER", "author_id": "INTEGER", "title": "TEXT", "body": "TEXT", "created_at": "TEXT"},
        "gallery": {
            "guild_id": "INTEGER", "author_id": "INTEGER", "description": "TEXT",
            "image_url": "TEXT", "created_at": "TEXT", "public_number": "INTEGER",
        },
        "xp_daily": {
            "guild_id": "INTEGER", "user_id": "INTEGER", "day": "TEXT",
            "messages": "INTEGER DEFAULT 0", "quests_claimed": "TEXT DEFAULT ''",
        },
        "schedules": {
            "guild_id": "INTEGER", "creator_id": "INTEGER", "schedule_date": "TEXT",
            "body": "TEXT", "message_id": "INTEGER",
        },
        "event_participants": {
            "event_id": "INTEGER", "guild_id": "INTEGER", "user_id": "INTEGER",
            "status": "TEXT DEFAULT 'registered'", "attended": "INTEGER DEFAULT 0", "created_at": "TEXT",
        },
        "member_stats": {
            "guild_id": "INTEGER", "user_id": "INTEGER", "joined_at": "TEXT",
            "message_count": "INTEGER DEFAULT 0",
        },
        "staff_tasks": {"guild_id": "INTEGER", "staff_id": "INTEGER", "description": "TEXT", "created_at": "TEXT"},
        "staff_interviews": {
            "guild_id": "INTEGER", "staff_id": "INTEGER", "application_id": "INTEGER",
            "voice_channel_id": "INTEGER", "created_at": "TEXT",
        },
        "anniversary_sent": {"guild_id": "INTEGER", "user_id": "INTEGER", "year": "INTEGER"},
        "member_departures": {
            "guild_id": "INTEGER", "user_id": "INTEGER", "username": "TEXT",
            "joined_at": "TEXT", "left_at": "TEXT",
        },
        "event_reminders": {"sent_at": "TEXT"},
        "rank_history": {
            "guild_id": "INTEGER", "user_id": "INTEGER", "rank_name": "TEXT",
            "rank_level": "INTEGER", "actor_id": "INTEGER DEFAULT 0", "actor_title": "TEXT DEFAULT 'Не указано'",
            "reason": "TEXT", "action": "TEXT DEFAULT 'assigned'", "created_at": "TEXT DEFAULT ''",
        },
        "member_ranks": {
            "guild_id": "INTEGER", "user_id": "INTEGER", "rank_name": "TEXT",
            "rank_level": "INTEGER", "role_id": "INTEGER", "updated_at": "TEXT DEFAULT ''",
            "base_nick": "TEXT",
        },
        "award_history": {
            "guild_id": "INTEGER", "user_id": "INTEGER", "award_id": "INTEGER",
            "award_name": "TEXT NOT NULL DEFAULT 'Награда'", "emoji": "TEXT NOT NULL DEFAULT '🏅'",
            "degree": "INTEGER NOT NULL DEFAULT 1", "actor_id": "INTEGER NOT NULL DEFAULT 0",
            "actor_title": "TEXT NOT NULL DEFAULT 'Не указано'", "reason": "TEXT",
            "action": "TEXT NOT NULL DEFAULT 'issued'", "created_at": "TEXT NOT NULL DEFAULT ''",
        },
        "member_awards": {
            "guild_id": "INTEGER", "user_id": "INTEGER", "award_id": "INTEGER",
            "award_name": "TEXT NOT NULL DEFAULT 'Награда'", "emoji": "TEXT NOT NULL DEFAULT '🏅'",
            "degree": "INTEGER NOT NULL DEFAULT 1", "updated_at": "TEXT NOT NULL DEFAULT ''",
            "awarded_at": "TEXT NOT NULL DEFAULT ''",
        },
        "processed_rank_audit_events": {"processed_at": "TEXT NOT NULL DEFAULT ''"},
        "info_publications": {
            "status": "TEXT NOT NULL DEFAULT 'active'",
            "message_ids": "TEXT NOT NULL DEFAULT ''",
        },
    }

    existing_tables = {
        row[0] for row in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    }
    for table, wanted in migrations.items():
        # A migration may refer to a legacy table that is absent in this database.
        # Never let an optional legacy table stop the entire bot from starting.
        if table not in existing_tables:
            print(f"[DB MIGRATION] Таблица {table!r} отсутствует; миграция пропущена.")
            continue
        existing = {row["name"] for row in db.execute(f'PRAGMA table_info("{table}")').fetchall()}
        for column, sql_type in wanted.items():
            if column not in existing:
                db.execute(f'ALTER TABLE "{table}" ADD COLUMN "{column}" {sql_type}')

    # Keep interview voice channels out of the public trigger-room counter.
    if "temp_rooms" in existing_tables and "staff_interviews" in existing_tables:
        db.execute(
            "UPDATE temp_rooms SET room_type='interview' "
            "WHERE EXISTS (SELECT 1 FROM staff_interviews si "
            "WHERE si.guild_id=temp_rooms.guild_id AND si.voice_channel_id=temp_rooms.channel_id)"
        )
        db.commit()

    # Build indexes only after all legacy table columns have been migrated.
    db.executescript("""
    CREATE INDEX IF NOT EXISTS idx_applications_guild_user_status
        ON applications(guild_id, user_id, status);
    CREATE INDEX IF NOT EXISTS idx_complaints_guild_user_status
        ON complaints(guild_id, user_id, status);
    CREATE INDEX IF NOT EXISTS idx_complaints_channel
        ON complaints(guild_id, channel_id);
    CREATE INDEX IF NOT EXISTS idx_events_status_time
        ON events(status, event_time);
    CREATE INDEX IF NOT EXISTS idx_event_participants_event_status
        ON event_participants(event_id, status);
    CREATE INDEX IF NOT EXISTS idx_xp_guild_points
        ON xp(guild_id, points DESC);
    CREATE INDEX IF NOT EXISTS idx_warnings_guild_user_active
        ON warnings(guild_id, user_id, active);
    CREATE INDEX IF NOT EXISTS idx_moderation_guild_created
        ON moderation_events(guild_id, created_at DESC);
    CREATE INDEX IF NOT EXISTS idx_xp_daily_user_day
        ON xp_daily(guild_id, user_id, day);
    CREATE INDEX IF NOT EXISTS idx_gallery_guild_author
        ON gallery(guild_id, author_id, id DESC);
    CREATE INDEX IF NOT EXISTS idx_chronicle_guild_created
        ON chronicle(guild_id, created_at DESC);
    CREATE INDEX IF NOT EXISTS idx_staff_tasks_guild_staff
        ON staff_tasks(guild_id, staff_id, created_at DESC);
    CREATE INDEX IF NOT EXISTS idx_staff_interviews_guild_staff
        ON staff_interviews(guild_id, staff_id, created_at DESC);
    CREATE INDEX IF NOT EXISTS idx_member_stats_guild_user
        ON member_stats(guild_id, user_id);
    CREATE INDEX IF NOT EXISTS idx_temp_rooms_guild_channel
        ON temp_rooms(guild_id, channel_id);
    """)

    # Older databases may already contain duplicate active complaints. Do not
    # make startup fail or delete historical rows just to add this safeguard.
    duplicate_active_complaints = db.execute(
        "SELECT 1 FROM complaints WHERE status IN ('pending','in_progress') "
        "GROUP BY guild_id,user_id HAVING COUNT(*) > 1 LIMIT 1"
    ).fetchone()
    if duplicate_active_complaints is None:
        db.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_complaints_one_active_per_user "
            "ON complaints(guild_id,user_id) WHERE status IN ('pending','in_progress')"
        )
    else:
        print("[DB MIGRATION] Найдены дубли активных жалоб; уникальный индекс пропущен, данные сохранены.")

    # Backfill readable names in legacy rows without touching award IDs,
    # degrees, timestamps, issuers, or any other historical data.
    award_catalog = globals().get("AWARD_BY_ID", {})
    for award_id, definition in award_catalog.items():
        award_name = definition[1]
        db.execute(
            "UPDATE member_awards SET award_name=? "
            "WHERE award_id=? AND (award_name IS NULL OR award_name='' OR award_name='Награда')",
            (award_name, award_id),
        )
        db.execute(
            "UPDATE award_history SET award_name=? "
            "WHERE award_id=? AND (award_name IS NULL OR award_name='' OR award_name='Награда')",
            (award_name, award_id),
        )

    columns = [row["name"] for row in db.execute(
        "PRAGMA table_info(applications)"
    ).fetchall()]

    if "answers" not in columns:
        db.execute(
            "ALTER TABLE applications ADD COLUMN answers TEXT"
        )

    # Safe additive migration for the new Imperial features. Existing rows are untouched.
    temp_columns = {row["name"] for row in db.execute('PRAGMA table_info("temp_rooms")').fetchall()}
    for column, definition in (("moderators", "TEXT NOT NULL DEFAULT ''"),
                               ("allowed_users", "TEXT NOT NULL DEFAULT ''"),
                               ("banned_users", "TEXT NOT NULL DEFAULT ''")):
        if column not in temp_columns:
            db.execute(f'ALTER TABLE temp_rooms ADD COLUMN "{column}" {definition}')
    rank_columns = {row["name"] for row in db.execute('PRAGMA table_info("member_ranks")').fetchall()}
    if "base_nick" not in rank_columns:
        db.execute("ALTER TABLE member_ranks ADD COLUMN base_nick TEXT")
    db.execute("CREATE INDEX IF NOT EXISTS idx_alliance_ads_active_expiry ON alliance_ads(guild_id,status,expires_at)")
    db.execute("CREATE INDEX IF NOT EXISTS idx_newcomer_entries_guild_joined ON newcomer_entries(guild_id,joined_at)")
    db.commit()


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def create_database_backup(target):
    """Create a consistent SQLite backup using a separate thread-owned connection."""
    with sqlite3.connect(DB_PATH, timeout=15) as source:
        source.execute("PRAGMA busy_timeout=15000")
        with sqlite3.connect(target, timeout=15) as destination:
            source.backup(destination, pages=256, sleep=0.05)


def log_channel(guild: discord.Guild, channel_id: int):
    return guild.get_channel(channel_id)


async def send_rank_chronicle_embed(guild, embed, *, channel_id=CHRONICLE_CHANNEL_ID, everyone=False):
    """Reliably publish a rank event; return False without reverting the rank if delivery fails."""
    if guild is None:
        print("[RANK CHRONICLE] Сервер недоступен.")
        return False

    channel = guild.get_channel(channel_id)
    if channel is None:
        try:
            channel = await guild.fetch_channel(channel_id)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException) as exc:
            print(f"[RANK CHRONICLE] Не удалось получить канал {channel_id}: {type(exc).__name__}: {exc}")
            return False

    if not isinstance(channel, discord.TextChannel):
        print(f"[RANK CHRONICLE] Канал {channel_id} не является обычным текстовым каналом.")
        return False

    me = guild.me or (guild.get_member(bot.user.id) if bot.user else None)
    if me is None:
        print("[RANK CHRONICLE] Не удалось определить участника-бота для проверки прав.")
        return False

    perms = channel.permissions_for(me)
    if not (perms.view_channel and perms.send_messages and perms.embed_links):
        print(
            f"[RANK CHRONICLE] Недостаточно прав в канале {channel_id}: "
            f"view={perms.view_channel}, send={perms.send_messages}, embeds={perms.embed_links}"
        )
        return False
    if everyone and not perms.mention_everyone:
        print(f"[RANK CHRONICLE] Нет права упоминать @everyone в канале {channel_id}; отправка без массового упоминания.")

    try:
        allowed = discord.AllowedMentions(everyone=bool(everyone and perms.mention_everyone), users=True, roles=False)
        content = "@everyone" if everyone and perms.mention_everyone else None
        message = await channel.send(content=content, embed=embed, allowed_mentions=allowed)
        return message is not None
    except (discord.Forbidden, discord.HTTPException) as exc:
        print(f"[RANK CHRONICLE] Не удалось отправить запись в {channel_id}: {type(exc).__name__}: {exc}")
        return False


async def send_log(guild, channel_id, text, *, content=None):
    """Send a log and report missing channels/permissions instead of silently dropping it."""
    if guild is None:
        print(f"[LOG] guild отсутствует; канал {channel_id}; запись: {text[:160]!r}")
        return False
    channel = guild.get_channel(channel_id)
    if channel is None:
        try:
            channel = await guild.fetch_channel(channel_id)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException) as exc:
            print(f"[LOG] Не удалось получить канал {channel_id}: {type(exc).__name__}: {exc}")
            return False
    if not isinstance(channel, (discord.TextChannel, discord.Thread)):
        print(f"[LOG] ID {channel_id} найден, но это не текстовый канал ({type(channel).__name__}).")
        return False
    try:
        me = guild.me or guild.get_member(bot.user.id)
        perms = channel.permissions_for(me) if me else None
        if perms and (not perms.view_channel or not perms.send_messages or not perms.embed_links or (content and not perms.mention_everyone)):
            print(f"[LOG] Нет прав в #{channel.name} ({channel_id}): view={perms.view_channel}, send={perms.send_messages}, embeds={perms.embed_links}, mention_everyone={getattr(perms, 'mention_everyone', False)}")
            return False
        embed = imperium_embed(description=text[:4000], color=IMPERIUM_GOLD, timestamp=datetime.now(timezone.utc))
        embed.set_footer(text="Империум Майнкрафтус • Журнал событий")
        allowed_mentions = discord.AllowedMentions(everyone=bool(content), users=False, roles=False)
        await channel.send(content=content, embed=embed, allowed_mentions=allowed_mentions)
        return True
    except (discord.Forbidden, discord.HTTPException) as exc:
        print(f"[LOG] Ошибка отправки в {channel_id}: {type(exc).__name__}: {exc}")
        return False


async def cleanup_old_logs(guild):
    """Delete only this bot's unpinned log messages older than the retention period."""
    if bot.user is None:
        return 0, 0

    cutoff = datetime.now(timezone.utc) - timedelta(days=LOG_RETENTION_DAYS)
    deleted_count = 0
    failed_count = 0

    for channel_id in LOG_CHANNEL_IDS:
        channel = guild.get_channel(channel_id)
        if not isinstance(channel, discord.TextChannel):
            continue
        try:
            async for message in channel.history(limit=None, before=cutoff, oldest_first=True):
                if message.author.id != bot.user.id or message.pinned:
                    continue
                try:
                    await message.delete()
                    deleted_count += 1
                except (discord.Forbidden, discord.HTTPException):
                    failed_count += 1
        except (discord.Forbidden, discord.HTTPException):
            failed_count += 1

    return deleted_count, failed_count


def is_admin():
    async def predicate(ctx):
        return ctx.guild is not None and (
            ctx.author.guild_permissions.manage_guild or
            ctx.author.guild_permissions.administrator or
            any(role.id == INTERVIEW_ADMIN_ROLE_ID for role in ctx.author.roles)
        )
    return commands.check(predicate)


def is_staff():
    async def predicate(ctx):
        if ctx.guild is None:
            return False
        allowed_ids = {INTERVIEW_CREATE_ROLE_ID, INTERVIEW_ADMIN_ROLE_ID, INTERVIEW_REVIEWER_ROLE_ID}
        return ctx.author.guild_permissions.manage_messages or any(
            role.id in allowed_ids for role in ctx.author.roles
        )
    return commands.check(predicate)


def is_staff_member(member):
    allowed_ids = {INTERVIEW_CREATE_ROLE_ID, INTERVIEW_ADMIN_ROLE_ID, INTERVIEW_REVIEWER_ROLE_ID}
    return bool(getattr(member, "guild_permissions", None) and member.guild_permissions.manage_messages) or any(
        role.id in allowed_ids for role in getattr(member, "roles", [])
    )


def newcomer_only(member):
    if not NEWCOMER_XP_ONLY:
        return True
    return any(r.id == NEWCOMER_ROLE_ID for r in member.roles)




async def publish_xp_top(guild):
    """Publish the ten current newcomers; an entry remains until their newcomer role changes."""
    channel = guild.get_channel(NEWCOMER_TOP_CHANNEL_ID)
    if not isinstance(channel, discord.TextChannel):
        return
    rows = db.execute(
        "SELECT n.user_id,n.joined_at,COALESCE(x.level,0) AS level,COALESCE(x.points,0) AS points "
        "FROM newcomer_entries n LEFT JOIN xp x ON x.guild_id=n.guild_id AND x.user_id=n.user_id "
        "WHERE n.guild_id=? ORDER BY COALESCE(x.points,0) DESC,n.joined_at ASC LIMIT 10",
        (guild.id,)
    ).fetchall()
    labels = ("Лидер новичков", "Заместитель лидера", "Старший новобранец")
    embeds = []
    for index, row in enumerate(rows):
        member = guild.get_member(row["user_id"])
        if member is None:
            continue
        joined = row["joined_at"]
        try:
            joined = datetime.fromisoformat(joined).strftime("%d.%m.%Y")
        except (TypeError, ValueError):
            joined = "дата неизвестна"
        label = labels[index] if index < 3 else "Перспективное пополнение"
        embed = imperium_embed(
            title=f"#{index + 1} • {label}",
            description=(f"**{member.display_name}**\n{member.mention}\n\n"
                         f"📅 В Империуме с: **{joined}**\n"
                         f"⭐ Уровень: **{row['level']}**"),
            color=IMPERIUM_GOLD
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embeds.append(embed)
    if not embeds:
        embeds = [imperium_embed(title="🏆 Рейтинг новичков", description="Пока нет участников в рейтинге.", color=IMPERIUM_GOLD)]
    key = f"newcomer_top_message:{guild.id}"
    saved = get_setting(key)
    message = None
    if saved:
        try:
            message = await channel.fetch_message(int(saved))
        except (ValueError, discord.NotFound):
            message = None
        except (discord.Forbidden, discord.HTTPException):
            return
    try:
        if message:
            await message.edit(content="🏆 **ТОП-10 НОВИЧКОВ ИМПЕРИУМА**", embeds=embeds[:10])
        else:
            message = await channel.send(content="🏆 **ТОП-10 НОВИЧКОВ ИМПЕРИУМА**", embeds=embeds[:10])
            set_setting(key, str(message.id))
    except discord.HTTPException as exc:
        print(f"[NEWCOMER TOP] Не удалось обновить рейтинг: {exc!r}")





def get_setting(key, default=""):
    row = db.execute("SELECT value FROM bot_settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(key, value):
    db.execute("INSERT INTO bot_settings(key,value) VALUES(?,?) "
               "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
    db.commit()


# ----------------------------- APPLICATIONS ---------------------------

def can_create_interview_voice(member):
    role_ids = {INTERVIEW_CREATE_ROLE_ID, INTERVIEW_ADMIN_ROLE_ID, INTERVIEW_REVIEWER_ROLE_ID}
    return member.guild_permissions.administrator or any(role.id in role_ids for role in member.roles)


class TicketInterviewView(discord.ui.View):
    """Persistent button shown inside application tickets to create interview voice rooms."""
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Создать собеседование", emoji="🎙️", style=discord.ButtonStyle.primary,
                       custom_id="imperium:ticket:create_interview_voice")
    async def create_interview_voice(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        ticket = interaction.channel
        if guild is None or ticket is None:
            return await interaction.response.send_message("Эта кнопка доступна только на сервере.", ephemeral=True)
        if not can_create_interview_voice(interaction.user):
            return await interaction.response.send_message("У вас нет роли для создания собеседования.", ephemeral=True)
        row = db.execute("SELECT id,user_id,status FROM applications WHERE guild_id=? AND channel_id=?",
                         (guild.id, ticket.id)).fetchone()
        if not row or row["status"] != "pending":
            return await interaction.response.send_message("Эта заявка уже закрыта или не найдена.", ephemeral=True)

        # Avoid creating duplicate interview rooms for the same ticket while one is still active.
        existing = [ch for ch in guild.voice_channels if ch.name.endswith(f"-{row['user_id']}") and ch.category_id == ticket.category_id]
        if existing:
            return await interaction.response.send_message(f"Собеседование уже существует: {existing[0].mention}", ephemeral=True)

        candidate = guild.get_member(row["user_id"])
        if candidate is None:
            try:
                candidate = await guild.fetch_member(row["user_id"])
            except (discord.NotFound, discord.HTTPException):
                candidate = None
        display = re.sub(r"[^a-z0-9а-яё_-]", "-", (candidate.display_name if candidate else str(row["user_id"]).lower()).lower())[:45].strip("-") or str(row["user_id"])
        category = ticket.category
        if category is None:
            return await interaction.response.send_message("У тикета нет категории, в которой можно создать собеседование.", ephemeral=True)
        bot_member = guild.me or await guild.fetch_member(bot.user.id)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False, connect=False),
            bot_member: discord.PermissionOverwrite(view_channel=True, connect=True, send_messages=True, read_message_history=True, manage_channels=True, move_members=True),
            interaction.user: discord.PermissionOverwrite(view_channel=True, connect=True, send_messages=True, read_message_history=True, manage_channels=True, move_members=True),
        }
        if candidate:
            overwrites[candidate] = discord.PermissionOverwrite(view_channel=True, connect=True)
        for role_id in (INTERVIEW_CREATE_ROLE_ID, INTERVIEW_ADMIN_ROLE_ID, INTERVIEW_REVIEWER_ROLE_ID):
            role = guild.get_role(role_id)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, connect=True)
        try:
            voice = await guild.create_voice_channel(
                f"╭・🎙️ Собеседование-{display}-{row['user_id']}"[:95],
                category=category, overwrites=overwrites,
                reason=f"Временное собеседование по заявке #{row['id']}"
            )
            db.execute("INSERT OR REPLACE INTO temp_rooms(guild_id,owner_id,channel_id,room_type) VALUES(?,?,?, 'interview')",
                       (guild.id, interaction.user.id, voice.id))
            db.execute("INSERT INTO staff_interviews(guild_id,staff_id,application_id,voice_channel_id,created_at) VALUES(?,?,?,?,?)",
                       (guild.id, interaction.user.id, row["id"], voice.id, now_iso()))
            db.commit()
            await post_temp_room_panel(voice)
            await interaction.response.send_message(f"Собеседование создано: {voice.mention}\nОно автоматически удалится, когда станет пустым. Также его можно завершить кнопкой ниже.", ephemeral=True)
        except (discord.Forbidden, discord.HTTPException, sqlite3.Error) as exc:
            print(f"Interview voice creation error: {exc!r}")
            await interaction.response.send_message("Не удалось создать голосовую комнату. Проверьте права бота и настройки категории.", ephemeral=True)

    @discord.ui.button(label="Завершить собеседование", emoji="🗑️", style=discord.ButtonStyle.danger,
                       custom_id="imperium:ticket:close_interview_voice")
    async def close_interview_voice(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        ticket = interaction.channel
        if guild is None or ticket is None:
            return await interaction.response.send_message("Эта кнопка доступна только на сервере.", ephemeral=True)
        if not can_create_interview_voice(interaction.user):
            return await interaction.response.send_message("У вас нет роли для завершения собеседования.", ephemeral=True)
        row = db.execute("SELECT id,user_id,status FROM applications WHERE guild_id=? AND channel_id=?",
                         (guild.id, ticket.id)).fetchone()
        if not row:
            return await interaction.response.send_message("Заявка не найдена.", ephemeral=True)
        interview_rows = db.execute(
            "SELECT voice_channel_id FROM staff_interviews WHERE guild_id=? AND application_id=? ORDER BY id DESC",
            (guild.id, row["id"])
        ).fetchall()
        rooms = [guild.get_channel(item["voice_channel_id"]) for item in interview_rows if item["voice_channel_id"]]
        rooms = [room for room in rooms if isinstance(room, discord.VoiceChannel)]
        if not rooms:
            return await interaction.response.send_message("Активная комната собеседования не найдена по сохранённому ID.", ephemeral=True)
        try:
            for room in rooms:
                await room.delete(reason=f"Собеседование завершено сотрудником {interaction.user}")
                db.execute("DELETE FROM temp_rooms WHERE guild_id=? AND channel_id=?", (guild.id, room.id))
            db.commit()
            await interaction.response.send_message("🗑️ Собеседование завершено, временная комната удалена.", ephemeral=True)
        except (discord.Forbidden, discord.HTTPException, sqlite3.Error) as exc:
            print(f"Interview voice close error: {exc!r}")
            await interaction.response.send_message("Не удалось удалить комнату. Проверьте права бота.", ephemeral=True)


class ApplicationModal(discord.ui.Modal, title="Заявка в состав — 1/2"):
    age = discord.ui.TextInput(label="1. Ваш возраст?", max_length=3)
    name = discord.ui.TextInput(label="2. Ваше имя?", max_length=80)
    location = discord.ui.TextInput(label="3. Откуда вы? (страна, город)", max_length=150)
    interest = discord.ui.TextInput(label="4. Что вас заинтересовало?", style=discord.TextStyle.paragraph, max_length=700)
    reason = discord.ui.TextInput(label="5. Почему хотите вступить именно к нам?", style=discord.TextStyle.paragraph, max_length=700)

    async def on_submit(self, interaction: discord.Interaction):
        if interaction.guild is None:
            return await interaction.response.send_message("Заявку можно отправить только на сервере.", ephemeral=True)
        first_answers = {
            "Возраст": self.age.value,
            "Имя": self.name.value,
            "Откуда": self.location.value,
            "Что заинтересовало": self.interest.value,
            "Почему к нам": self.reason.value,
        }
        # Discord не позволяет ответить на отправку Modal другим Modal напрямую.
        # Поэтому сначала показываем ephemeral-кнопку, а уже её interaction открывает второй Modal.
        await interaction.response.send_message(
            "Первая часть заполнена. Нажмите кнопку ниже, чтобы продолжить и ответить на последние 2 вопроса.",
            ephemeral=True,
            view=ApplicationSecondStepView(first_answers)
        )


class ApplicationSecondStepView(discord.ui.View):
    def __init__(self, first_answers):
        super().__init__(timeout=300)
        self.first_answers = first_answers

    @discord.ui.button(label="Продолжить заявку", style=discord.ButtonStyle.primary)
    async def continue_application(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ApplicationModalSecond(self.first_answers))


class ApplicationModalSecond(discord.ui.Modal, title="Заявка в состав — 2/2"):
    laws = discord.ui.TextInput(label="6. Сможете ли соблюдать наши законы?", style=discord.TextStyle.paragraph, max_length=500)
    source = discord.ui.TextInput(label="7. Откуда вы узнали о нас?", style=discord.TextStyle.paragraph, max_length=500)
    telegram = discord.ui.TextInput(label="8. Укажите свой Telegram для связи", placeholder="Например: @username", max_length=100)
    roleplay = discord.ui.TextInput(label="9. Был ли у вас опыт в RolePlay?", style=discord.TextStyle.paragraph, max_length=500)

    def __init__(self, first_answers):
        super().__init__()
        self.first_answers = first_answers

    async def on_submit(self, interaction: discord.Interaction):
        try:
            await interaction.response.defer(ephemeral=True, thinking=True)
        except discord.HTTPException as exc:
            print(f"Application interaction acknowledgement error: {exc!r}")
            return

        channel = None
        app_id = None
        pending_key = None
        pending_acquired = False
        try:
            guild = interaction.guild
            if guild is None:
                return await interaction.followup.send("Заявку можно отправить только на сервере.", ephemeral=True)

            pending_key = (guild.id, interaction.user.id)
            if pending_key in pending_application_users:
                return await interaction.followup.send("Ваша заявка уже обрабатывается. Подождите немного.", ephemeral=True)
            pending_application_users.add(pending_key)
            pending_acquired = True

            existing = db.execute(
                "SELECT id FROM applications WHERE guild_id=? AND user_id=? AND status='pending'",
                (guild.id, interaction.user.id)
            ).fetchone()
            if existing:
                return await interaction.followup.send("У вас уже есть активная заявка.", ephemeral=True)

            category = guild.get_channel(TICKETS_CATEGORY_ID)
            if category is None:
                try:
                    category = await guild.fetch_channel(TICKETS_CATEGORY_ID)
                except discord.HTTPException as exc:
                    print(f"Ticket category lookup failed: {exc!r}")
                    return await interaction.followup.send("Категория заявок не найдена или бот не может её получить. Проверьте ID категории.", ephemeral=True)
            if not isinstance(category, discord.CategoryChannel):
                return await interaction.followup.send("Указанный ID не принадлежит категории Discord. Проверьте ID категории.", ephemeral=True)

            bot_member = guild.me
            if bot_member is None:
                bot_member = await guild.fetch_member(bot.user.id)
            permissions = category.permissions_for(bot_member)
            if not permissions.manage_channels or not permissions.view_channel:
                return await interaction.followup.send("У бота нет прав Manage Channels и/или View Channel в категории тикетов. Проверьте права и наследование категории.", ephemeral=True)

            overwrites = {
                guild.default_role: discord.PermissionOverwrite(view_channel=False),
                interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, attach_files=True, embed_links=True),
                bot_member: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, read_message_history=True),
            }
            staff_role_ids = {INTERVIEW_CREATE_ROLE_ID, INTERVIEW_ADMIN_ROLE_ID, INTERVIEW_REVIEWER_ROLE_ID}
            for role in guild.roles:
                if role.id in staff_role_ids:
                    overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)

            safe_name = re.sub(r"[^a-z0-9а-яё_-]", "-", interaction.user.name.lower())[:70].strip("-") or str(interaction.user.id)
            async with application_creation_semaphore:
                channel = await guild.create_text_channel(
                    f"╭・📩 заявка-{safe_name}"[:90], category=category, overwrites=overwrites,
                    reason=f"Заявка от {interaction.user}"
                )
            final_answers = dict(self.first_answers)
            final_answers["Соблюдение законов"] = self.laws.value
            final_answers["Откуда узнали"] = self.source.value
            final_answers["Telegram для связи"] = self.telegram.value
            final_answers["Опыт в RolePlay"] = self.roleplay.value
            answers = "\n".join(f"{question}: {answer}" for question, answer in final_answers.items())

            app_values = {
                "guild_id": guild.id, "user_id": interaction.user.id,
                "applicant_id": interaction.user.id, "applicant_name": str(interaction.user),
                "username": interaction.user.name, "channel_id": channel.id,
                "status": "pending", "answers": answers, "reviewer_id": None,
                "created_at": now_iso(), "created_at_timestamp": now_iso(),
            }
            app_columns = db.execute("PRAGMA table_info(applications)").fetchall()
            insert_columns, insert_values = [], []
            for col in app_columns:
                name = col["name"]
                if name in app_values:
                    insert_columns.append(name)
                    insert_values.append(app_values[name])
                elif col["notnull"] and col["dflt_value"] is None and name != "id":
                    insert_columns.append(name)
                    insert_values.append("")
            placeholders = ",".join("?" for _ in insert_columns)
            sql = f"INSERT INTO applications ({','.join(insert_columns)}) VALUES ({placeholders})"
            cur = db.execute(sql, insert_values)
            app_id = cur.lastrowid
            db.commit()
            embed = imperium_embed(title=f"Заявка #{app_id}", description=answers[:4000], color=discord.Color.blurple())
            embed.set_footer(text=f"Автор: {interaction.user} • ID: {interaction.user.id}")
            await channel.send(embed=embed, view=ApplicationReviewView(app_id))
            await channel.send("📎 Вы можете прикреплять сюда изображения и файлы — они будут видны проверяющим.")
            await channel.send(embed=imperium_embed(title="🎙️ Собеседование", description="Уполномоченный проверяющий может создать временную голосовую комнату кнопкой ниже. Пустая комната удаляется автоматически.", color=IMPERIUM_GOLD), view=TicketInterviewView())
            await interaction.followup.send(f"Заявка создана: {channel.mention}", ephemeral=True)
        except Exception as exc:
            print("\n--- TICKET CREATION ERROR ---")
            traceback.print_exc()
            print(f"Application creation error: {exc!r}")
            print("--- END TICKET ERROR ---\n")
            if app_id is not None:
                try:
                    db.execute("DELETE FROM applications WHERE id=?", (app_id,))
                    db.commit()
                except sqlite3.Error as db_exc:
                    print(f"Application rollback DB error: {db_exc!r}")
            if channel is not None:
                try:
                    await channel.delete(reason="Откат неудачного создания заявки")
                except discord.HTTPException as delete_exc:
                    print(f"Application rollback channel error: {delete_exc!r}")
            try:
                await interaction.followup.send("Не удалось создать заявку. Проверьте права бота, настройки категории и консоль.", ephemeral=True)
            except discord.HTTPException as followup_exc:
                print(f"Application error reply failed: {followup_exc!r}")
        finally:
            if pending_acquired and pending_key is not None:
                pending_application_users.discard(pending_key)


class ApplyView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Подать заявку", style=discord.ButtonStyle.success, custom_id="imperium:apply")
    async def apply(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ApplicationModal())


def format_application_archive(app_id, member, answers_text, reviewer, decision, created_at=None, candidate_id=None):
    """Build a consistently styled, readable application archive embed."""
    parsed = {}
    for line in (answers_text or "").splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            parsed[key.strip()] = value.strip()

    def pick(*keys, fallback="—"):
        for key in keys:
            value = parsed.get(key)
            if value:
                return value
        return fallback

    candidate_id = candidate_id or getattr(member, "id", None)
    candidate_text = member.mention if member else (f"<@{candidate_id}>" if candidate_id else "Неизвестен")
    stamp = datetime.now(timezone.utc)
    if created_at:
        try:
            stamp = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
            if stamp.tzinfo is None:
                stamp = stamp.replace(tzinfo=timezone.utc)
        except (ValueError, TypeError):
            pass

    decision_colors = {
        "Принята": discord.Color.green(),
        "Отклонена": discord.Color.red(),
        "Закрыта": discord.Color.dark_grey(),
    }
    decision_icons = {"Принята": "✅", "Отклонена": "❌", "Закрыта": "🔒"}
    embed = imperium_embed(
        title=f"📜 Архив собеседования • Заявка №{app_id:03d}",
        description=(f"**Кандидат:** {candidate_text}\n"
                     f"**ID участника:** `{candidate_id or 'неизвестен'}`\n"
                     f"**Итог:** {decision_icons.get(decision, '📌')} **{decision}**"),
        color=decision_colors.get(decision, IMPERIUM_GOLD),
        timestamp=stamp,
    )
    fields = [
        ("👤 Имя", pick("Имя")),
        ("🎂 Возраст", pick("Возраст")),
        ("🌍 Страна и город", pick("Откуда", "Страна и город")),
        ("✨ Что заинтересовало", pick("Что заинтересовало")),
        ("⚔️ Почему хочет вступить", pick("Почему к нам")),
        ("📜 Готовность соблюдать законы", pick("Соблюдение законов")),
        ("🔎 Откуда узнал о нас", pick("Откуда узнали")),
        ("📱 Telegram для связи", pick("Telegram для связи")),
        ("🎭 Опыт в RolePlay", pick("Опыт в RolePlay")),
    ]
    for name, value in fields:
        embed.add_field(name=name, value=(value[:1024] if value else "—"), inline=False)
    embed.add_field(name="🛡️ Проверяющий", value=reviewer.mention if reviewer else "—", inline=True)
    embed.add_field(name="🆔 Номер заявки", value=f"`#{app_id:03d}`", inline=True)
    embed.set_footer(text="Империум Майнкрафтус • Архив заявок")
    return embed


class ApplicationReviewView(discord.ui.View):
    def __init__(self, app_id: int):
        super().__init__(timeout=None)
        self.app_id = app_id
        for child in self.children:
            if isinstance(child, discord.ui.Button):
                child.custom_id = f"imperium:application:{app_id}:{child.label.lower()}"

    async def interaction_check(self, interaction):
        allowed = interaction.guild is not None and can_create_interview_voice(interaction.user)
        if not allowed:
            await interaction.response.send_message("У вас нет прав проверять заявки.", ephemeral=True)
        return allowed

    @discord.ui.button(label="Принять", style=discord.ButtonStyle.success)
    async def accept(self, interaction, button):
        await self.finish(interaction, "accepted")

    @discord.ui.button(label="Отклонить", style=discord.ButtonStyle.danger)
    async def reject(self, interaction, button):
        await self.finish(interaction, "rejected")

    @discord.ui.button(label="Закрыть", style=discord.ButtonStyle.secondary)
    async def close(self, interaction, button):
        row = db.execute(
            "SELECT guild_id,channel_id,status,user_id,answers,created_at FROM applications WHERE id=?",
            (self.app_id,)
        ).fetchone()
        if not row or row["status"] not in ("pending", "accepted", "rejected"):
            return await interaction.response.send_message(
                "Эта заявка уже закрыта или обработана.", ephemeral=True
            )

        guild = interaction.guild
        if guild is None:
            return await interaction.response.send_message(
                "Действие доступно только на сервере.", ephemeral=True
            )
        if row["guild_id"] != guild.id:
            return await interaction.response.send_message(
                "Эта заявка относится к другому серверу.", ephemeral=True
            )

        await interaction.response.defer(ephemeral=True, thinking=True)

        # Сначала удаляем комнату. Статус решения (accepted/rejected) не мешает закрытию.
        channel = guild.get_channel(row["channel_id"])
        if channel is None:
            try:
                channel = await guild.fetch_channel(row["channel_id"])
            except discord.NotFound:
                channel = None  # Комната уже удалена — считаем закрытие успешным.
            except discord.HTTPException as exc:
                print(f"Application channel lookup error: {exc!r}")
                return await interaction.followup.send(
                    "Не удалось проверить комнату тикета. Попробуйте ещё раз.", ephemeral=True
                )

        if channel is not None:
            try:
                await channel.delete(
                    reason=f"Заявка #{self.app_id} закрыта проверяющим {interaction.user}"
                )
            except (discord.Forbidden, discord.HTTPException) as exc:
                print(f"Application channel deletion error: {exc!r}")
                return await interaction.followup.send(
                    "Не удалось удалить комнату тикета. Проверьте право бота «Управлять каналами» "
                    "и положение его роли. Статус заявки не изменён — можно попробовать снова.",
                    ephemeral=True
                )

        # Не перезаписываем итог рассмотрения: accepted/rejected остаются в базе.
        if row["status"] == "pending":
            db.execute(
                "UPDATE applications SET status='closed', reviewer_id=? "
                "WHERE id=? AND status='pending'",
                (interaction.user.id, self.app_id)
            )
            db.commit()

            # Для обычного закрытия без решения создаём архивную запись.
            try:
                candidate = guild.get_member(row["user_id"])
                history = guild.get_channel(INTERVIEW_HISTORY_CHANNEL_ID)
                if history is None:
                    try:
                        history = await guild.fetch_channel(INTERVIEW_HISTORY_CHANNEL_ID)
                    except discord.HTTPException:
                        history = None
                if history:
                    archive_embed = format_application_archive(
                        self.app_id, candidate, row["answers"], interaction.user,
                        "Закрыта", row["created_at"], row["user_id"]
                    )
                    await history.send(embed=archive_embed)
                else:
                    print("Application archive write error: history channel not found")
            except (discord.Forbidden, discord.HTTPException, sqlite3.Error) as exc:
                print(f"Application archive write error: {exc!r}")
                return await interaction.followup.send(
                    "🔒 Комната удалена, заявка закрыта, но запись в историю отправить не удалось.",
                    ephemeral=True
                )

        await interaction.followup.send("🔒 Тикет успешно закрыт, комната удалена.", ephemeral=True)

    async def finish(self, interaction, status):
        row = db.execute("SELECT * FROM applications WHERE id=?", (self.app_id,)).fetchone()
        if not row or row["status"] != "pending":
            return await interaction.response.send_message("Эта заявка уже обработана.", ephemeral=True)
        guild = interaction.guild
        if guild is None:
            return await interaction.response.send_message("Действие доступно только на сервере.", ephemeral=True)

        # Acknowledge early so Discord does not time out during role/channel operations.
        await interaction.response.defer(ephemeral=True)
        member = guild.get_member(row["user_id"])
        if member is None:
            try:
                member = await guild.fetch_member(row["user_id"])
            except (discord.NotFound, discord.HTTPException):
                member = None

        try:
            if status == "accepted" and member:
                role = guild.get_role(MEMBER_ROLE_ID)
                newcomer = guild.get_role(NEWCOMER_ROLE_ID)
                if role:
                    await member.add_roles(role, reason="Заявка принята")
                if newcomer and newcomer in member.roles:
                    await member.remove_roles(newcomer, reason="Заявка принята")

            db.execute("UPDATE applications SET status=?, reviewer_id=? WHERE id=? AND status='pending'", (status, interaction.user.id, self.app_id))
            db.commit()
            if status == "accepted":
                dest = guild.get_channel(ACCEPTED_APPLICATIONS_CHANNEL_ID)
                text = f"✅ Заявка #{self.app_id} принята: {member.mention}" if member else f"✅ Заявка #{self.app_id} принята (пользователь покинул сервер; ID: {row['user_id']})"
            else:
                dest = guild.get_channel(REJECTED_APPLICATIONS_CHANNEL_ID)
                text = f"❌ Заявка #{self.app_id} отклонена (ID пользователя: {row['user_id']})"
            status_label = "Принята" if status == "accepted" else "Отклонена"
            status_color = discord.Color.green() if status == "accepted" else discord.Color.red()
            review_embed = imperium_embed(title=f"{'✅' if status == 'accepted' else '❌'} Заявка {status_label.lower()}", color=status_color, timestamp=datetime.now(timezone.utc))
            review_embed.add_field(name="Номер заявки", value=f"#{self.app_id}", inline=True)
            review_embed.add_field(name="Заявитель", value=member.mention if member else f"ID: {row['user_id']}", inline=True)
            review_embed.add_field(name="Проверяющий", value=interaction.user.mention, inline=True)
            review_embed.add_field(name="Результат", value=status_label, inline=True)
            review_embed.set_footer(text="Империум Майнкрафтус • Заявки")
            if dest:
                await dest.send(embed=review_embed)
            history = guild.get_channel(INTERVIEW_HISTORY_CHANNEL_ID)
            if history:
                await history.send(embed=format_application_archive(self.app_id, member, row["answers"], interaction.user, status_label, row["created_at"], row["user_id"]))
            await send_log(guild, LOG_STAFF_ACTIONS_ID,
                           f"📨 **Заявка №{self.app_id} {status_label.lower()}**\nКандидат: {member.mention if member else f'ID {row['user_id']}'}\nРешение принял: {interaction.user.mention}")
            await interaction.followup.send("Решение сохранено. Действие записано в журнал персонала.", ephemeral=True)
        except (discord.Forbidden, discord.HTTPException, sqlite3.Error) as exc:
            print(f"Application review error: {exc!r}")
            await interaction.followup.send("Не удалось выполнить действие. Проверьте права бота, роли и доступ к каналам.", ephemeral=True)


@bot.hybrid_command(name="панель_заявок")
@is_admin()
async def application_panel(ctx):
    """Publish the decorated Imperial application panel with a bundled banner."""
    channel = ctx.guild.get_channel(APPLICATION_CHANNEL_ID)
    if not isinstance(channel, discord.TextChannel):
        return await ctx.reply("Канал заявок не найден или это не текстовый канал.")

    embed = imperium_embed(
        title="👑  ИМПЕРИУМ МАЙНКРАФТУС  👑",
        description=(
            "```\n"
            "          ✦ ИМПЕРСКИЙ НАБОР ✦\n"
            "       ЕДИНСТВО • ВЕРНОСТЬ • СИЛА\n"
            "```\n"
            "📜 **СВИТОК ПРИЁМА В ИМПЕРИУМ**\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Перед тобой — возможность стать частью Империума,\n"
            "его истории, сообщества и общего дела.\n\n"
            "⚜️ **ПОРЯДОК ПОДАЧИ**\n"
            "`Ⅰ` Нажми кнопку **«Подать заявку»** ниже.\n"
            "`Ⅱ` Ответь на все девять вопросов честно и подробно.\n"
            "`Ⅲ` Дождись решения проверяющего в личном канале.\n\n"
            "🛡️ **ПЕРЕД ПОДАЧЕЙ**\n"
            "• Ознакомься с законами и правилами Империума.\n"
            "• Указывай достоверную информацию.\n"
            "• Не создавай повторную заявку, пока предыдущая\n"
            "  находится на рассмотрении.\n\n"
            "╰┈➤ *Да пребудут с тобой честь и верность.*"
        ),
        color=IMPERIUM_GOLD,
    )
    embed.add_field(
        name="📖 Девять вопросов анкеты",
        value=(
            "Возраст • Имя • Место проживания\n"
            "Интерес • Причина вступления • Законы\n"
            "Источник знакомства • Telegram • Опыт RolePlay"
        ),
        inline=False,
    )
    if ctx.guild.icon:
        embed.set_author(name="👑 Канцелярия Империума", icon_url=ctx.guild.icon.url)
    else:
        embed.set_author(name="👑 Канцелярия Империума")
    embed.set_footer(text="⚜️ Империум Майнкрафтус • Канцелярия набора • ЕДИНСТВО / ВЕРНОСТЬ / СИЛА")
    # A previously configured custom image is kept as a small optional crest;
    # the bundled banner remains the main image and always has a local fallback.
    custom_image_url = get_setting("application_panel_image")
    if custom_image_url and custom_image_url.startswith(("https://", "http://")):
        embed.set_thumbnail(url=custom_image_url)

    # Always attach the bundled image to avoid stale external/CDN URLs.
    banner_path = Path(get_setting("banner_tickets", str(Path(__file__).resolve().parent / "imperium_banner.png")))
    if banner_path.is_file():
        banner_filename = banner_path.name
        banner = discord.File(str(banner_path), filename=banner_filename)
        embed.set_image(url=f"attachment://{banner_filename}")
        await channel.send(embed=embed, view=ApplyView(), file=banner)
    else:
        await channel.send(embed=embed, view=ApplyView())
        await ctx.reply(
            "Панель опубликована, но файл `imperium_banner.png` не найден рядом с Python-файлом. "
            "Распакуй полный архив бота, не отделяя изображение от скрипта."
        )
        return
    await ctx.reply("👑 Новая имперская панель заявок опубликована.", delete_after=8)


@bot.hybrid_command(name="изображение_заявок")
@discord.app_commands.describe(image_url="Прямая ссылка на изображение (необязательно)", image="Изображение с компьютера (необязательно)")
@discord.app_commands.rename(image_url="ссылка_изображения", image="изображение")
async def set_application_panel_image(ctx, *, image_url: str = "", image: Optional[discord.Attachment] = None):
    allowed = (ctx.author.guild_permissions.administrator or ctx.author.guild_permissions.manage_guild or
               any(r.id in (INTERVIEW_ADMIN_ROLE_ID, INTERVIEW_REVIEWER_ROLE_ID) for r in ctx.author.roles))
    if not allowed:
        return await ctx.reply("Изменять изображение могут только администраторы и проверяющие.")
    image_url = image_url.strip()
    # Slash command: use the attachment option. Prefix command: also accept
    # an image attached directly to the command message.
    attachment = image or (ctx.message.attachments[0] if ctx.message and ctx.message.attachments else None)
    if attachment:
        if not attachment.content_type or not attachment.content_type.startswith("image/"):
            return await ctx.reply("Прикрепите файл изображения.")
        target = ctx.guild.get_channel(APPLICATION_CHANNEL_ID)
        if target is None:
            return await ctx.reply("Канал заявок не найден.")
        uploaded = await target.send(file=await attachment.to_file())
        image_url = uploaded.attachments[0].url
    if not image_url.startswith(("https://", "http://")):
        return await ctx.reply("Прикрепите изображение к сообщению или укажите прямую ссылку на картинку.")
    set_setting("application_panel_image", image_url)
    await ctx.reply("Изображение панели сохранено. Теперь используйте `/панель_заявок`, чтобы опубликовать панель с новым изображением.")



# ----------------------------- COMPLAINTS -----------------------------

COMPLAINT_ACTIVE_STATUSES = ("pending", "in_progress")
COMPLAINT_STAFF_ROLE_IDS = {
    INTERVIEW_CREATE_ROLE_ID, INTERVIEW_ADMIN_ROLE_ID, INTERVIEW_REVIEWER_ROLE_ID
}


def can_review_complaints(member):
    if member is None:
        return False
    if getattr(member.guild_permissions, "administrator", False) or getattr(member.guild_permissions, "manage_guild", False):
        return True
    return any(role.id in COMPLAINT_STAFF_ROLE_IDS for role in getattr(member, "roles", ()))


def complaint_status_label(status):
    return {
        "pending": "🟡 Новая",
        "in_progress": "🔵 Рассматривается",
        "resolved": "🟢 Решена",
        "rejected": "🔴 Отклонена",
        "closed": "⚫ Закрыта",
    }.get(status, status)


def build_complaint_embed(complaint_id, author, accused, reason, details, evidence, created_at=None, status="pending"):
    embed = imperium_embed(
        title=f"⚖️ ОБРАЩЕНИЕ №{complaint_id:04d}",
        description=(
            "**Империум Майнкрафтус • Служба рассмотрения обращений**\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Обращение зарегистрировано. Материалы доступны только заявителю и уполномоченному персоналу."
        ),
        color=IMPERIUM_GOLD,
        timestamp=datetime.now(timezone.utc),
    )
    embed.add_field(name="👤 Заявитель", value=f"{author.mention}\n`{author.id}`", inline=True)
    embed.add_field(name="🎯 На кого жалоба", value=discord.utils.escape_markdown(accused)[:500], inline=True)
    embed.add_field(name="📌 Категория", value=discord.utils.escape_markdown(reason)[:500], inline=True)
    embed.add_field(name="📝 Описание ситуации", value=discord.utils.escape_markdown(details)[:3500], inline=False)
    if evidence:
        embed.add_field(name="🔗 Доказательства", value=discord.utils.escape_markdown(evidence)[:1000], inline=False)
    embed.add_field(name="📊 Статус", value=complaint_status_label(status), inline=True)
    embed.set_footer(text="Империум Майнкрафтус • Служебное обращение")
    return embed


class ComplaintModal(discord.ui.Modal, title="Новое обращение • Империум"):
    accused = discord.ui.TextInput(label="На кого подаётся жалоба?", placeholder="Имя или упоминание участника", max_length=100)
    reason = discord.ui.TextInput(label="Причина обращения", placeholder="Нарушение правил, оскорбления, злоупотребление…", max_length=120)
    details = discord.ui.TextInput(label="Подробно опишите ситуацию", style=discord.TextStyle.paragraph, placeholder="Что произошло, когда и при каких обстоятельствах?", max_length=1800)
    evidence = discord.ui.TextInput(label="Ссылки на доказательства (необязательно)", style=discord.TextStyle.paragraph, required=False, placeholder="Ссылки на сообщения, изображения или видео. Файлы можно приложить в тикете.", max_length=700)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)
        guild = interaction.guild
        if guild is None:
            return await interaction.followup.send("Обращения можно отправлять только на сервере.", ephemeral=True)

        existing = db.execute(
            "SELECT id FROM complaints WHERE guild_id=? AND user_id=? AND status IN ('pending','in_progress') LIMIT 1",
            (guild.id, interaction.user.id),
        ).fetchone()
        if existing:
            return await interaction.followup.send(
                f"У вас уже есть незавершённое обращение №{existing['id']:04d}. Дождитесь его рассмотрения.",
                ephemeral=True,
            )

        category = guild.get_channel(TICKETS_CATEGORY_ID)
        if category is None:
            try:
                category = await guild.fetch_channel(TICKETS_CATEGORY_ID)
            except discord.HTTPException:
                category = None
        if not isinstance(category, discord.CategoryChannel):
            return await interaction.followup.send(
                "Категория тикетов не найдена. Проверьте ID категории в настройках бота.", ephemeral=True
            )

        bot_member = guild.me or await guild.fetch_member(bot.user.id)
        perms = category.permissions_for(bot_member)
        if not perms.manage_channels or not perms.view_channel:
            return await interaction.followup.send(
                "Боту нужны права «Управлять каналами» и «Просматривать канал» в категории тикетов.", ephemeral=True
            )

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True,
                attach_files=True, embed_links=True
            ),
            bot_member: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, manage_channels=True,
                read_message_history=True, manage_messages=True
            ),
        }
        for role in guild.roles:
            if role.id in COMPLAINT_STAFF_ROLE_IDS:
                overwrites[role] = discord.PermissionOverwrite(
                    view_channel=True, send_messages=True, read_message_history=True,
                    attach_files=True, embed_links=True
                )

        safe_name = re.sub(r"[^a-z0-9а-яё_-]", "-", interaction.user.name.lower())[:45].strip("-") or str(interaction.user.id)
        channel = None
        complaint_id = None
        try:
            async with application_creation_semaphore:
                channel = await guild.create_text_channel(
                    f"⚖️・жалоба-{safe_name}"[:90], category=category, overwrites=overwrites,
                    reason=f"Новое обращение от {interaction.user}"
                )
            cur = db.execute(
                "INSERT INTO complaints(guild_id,user_id,accused,reason,details,evidence,channel_id,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (guild.id, interaction.user.id, self.accused.value.strip(), self.reason.value.strip(),
                 self.details.value.strip(), self.evidence.value.strip(), channel.id, "pending", now_iso(), now_iso())
            )
            complaint_id = cur.lastrowid
            db.commit()
            embed = build_complaint_embed(
                complaint_id, interaction.user, self.accused.value, self.reason.value,
                self.details.value, self.evidence.value.strip()
            )
            await channel.send(
                content=f"{interaction.user.mention} • <@&{INTERVIEW_REVIEWER_ROLE_ID}> <@&{INTERVIEW_ADMIN_ROLE_ID}>",
                embed=embed, view=ComplaintReviewView(complaint_id),
                allowed_mentions=discord.AllowedMentions(users=True, roles=True, everyone=False),
            )
            await channel.send(
                embed=imperium_embed(
                    title="📎 Дополнительные материалы",
                    description="При необходимости прикрепите сюда скриншоты, файлы или ссылки.\n\n"
                                "**Важно:** отправка жалобы не означает автоматического наказания участника. "
                                "Решение принимает персонал после проверки материалов.",
                    color=IMPERIUM_GOLD,
                )
            )
            await interaction.followup.send(
                f"✅ Обращение **№{complaint_id:04d}** зарегистрировано. Перейдите в приватный канал: {channel.mention}",
                ephemeral=True,
            )
        except Exception as exc:
            print(f"Complaint creation error: {exc!r}")
            if complaint_id is not None:
                db.execute("DELETE FROM complaints WHERE id=?", (complaint_id,))
                db.commit()
            if channel is not None:
                try:
                    await channel.delete(reason="Откат неудачного создания обращения")
                except discord.HTTPException:
                    pass
            await interaction.followup.send(
                "Не удалось создать обращение. Проверьте права бота и настройки категории тикетов.", ephemeral=True
            )


class ComplaintSubmitView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Подать жалобу", style=discord.ButtonStyle.primary, emoji="⚖️", custom_id="imperium:complaint:submit")
    async def submit_complaint(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ComplaintModal())


class ComplaintReviewView(discord.ui.View):
    def __init__(self, complaint_id):
        super().__init__(timeout=None)
        self.complaint_id = int(complaint_id)
        for child in self.children:
            if isinstance(child, discord.ui.Button):
                child.custom_id = f"imperium:complaint:{self.complaint_id}:{child.label.lower().replace(' ', '_')}"

    async def _get_record(self, interaction, allow_finished=False):
        if not can_review_complaints(interaction.user):
            await interaction.response.send_message("У вас нет прав рассматривать обращения.", ephemeral=True)
            return None
        row = db.execute(
            "SELECT * FROM complaints WHERE id=? AND guild_id=?",
            (self.complaint_id, interaction.guild_id),
        ).fetchone()
        if not row:
            await interaction.response.send_message("Обращение не найдено.", ephemeral=True)
            return None
        finished_statuses = ("closed",) if allow_finished else ("resolved", "rejected", "closed")
        if row["status"] in finished_statuses:
            await interaction.response.send_message("Это обращение уже завершено.", ephemeral=True)
            return None
        return row

    async def _set_status(self, interaction, status, label):
        row = await self._get_record(interaction)
        if row is None:
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        db.execute(
            "UPDATE complaints SET status=?, reviewer_id=?, updated_at=? WHERE id=? AND status IN ('pending','in_progress')",
            (status, interaction.user.id, now_iso(), self.complaint_id),
        )
        db.commit()
        channel = interaction.channel
        if channel:
            try:
                embed = imperium_embed(
                    title=f"{label} • Обращение №{self.complaint_id:04d}",
                    description=f"**Ответственный:** {interaction.user.mention}\n**Статус:** {complaint_status_label(status)}",
                    color=discord.Color.green() if status == "resolved" else discord.Color.red() if status == "rejected" else discord.Color.blurple(),
                    timestamp=datetime.now(timezone.utc),
                )
                await channel.send(embed=embed)
                if status in ("resolved", "rejected"):
                    applicant = interaction.guild.get_member(row["user_id"])
                    if applicant:
                        overwrite = channel.overwrites_for(applicant)
                        overwrite.send_messages = False
                        await channel.set_permissions(applicant, overwrite=overwrite)
            except discord.HTTPException as exc:
                print(f"Complaint status update error: {exc!r}")
        await interaction.followup.send(f"Статус обращения обновлён: **{complaint_status_label(status)}**.", ephemeral=True)
        await send_log(interaction.guild, LOG_STAFF_ACTIONS_ID,
                       f"⚖️ Обращение №{self.complaint_id:04d}: **{label}**\nЗаявитель: <@{row['user_id']}>\nПроверяющий: {interaction.user.mention}")

    @discord.ui.button(label="Взять в работу", style=discord.ButtonStyle.primary, emoji="🛡️")
    async def take(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._set_status(interaction, "in_progress", "Принято в работу")

    @discord.ui.button(label="Решена", style=discord.ButtonStyle.success, emoji="✅")
    async def resolve(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._set_status(interaction, "resolved", "Обращение решено")

    @discord.ui.button(label="Отклонить", style=discord.ButtonStyle.danger, emoji="✖️")
    async def reject(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._set_status(interaction, "rejected", "Обращение отклонено")

    @discord.ui.button(label="Закрыть тикет", style=discord.ButtonStyle.secondary, emoji="🔒")
    async def close(self, interaction: discord.Interaction, button: discord.ui.Button):
        row = await self._get_record(interaction, allow_finished=True)
        if row is None:
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        db.execute(
            "UPDATE complaints SET status='closed', reviewer_id=?, updated_at=? WHERE id=?",
            (interaction.user.id, now_iso(), self.complaint_id),
        )
        db.commit()
        try:
            applicant = interaction.guild.get_member(row["user_id"])
            if applicant:
                overwrite = interaction.channel.overwrites_for(applicant)
                overwrite.send_messages = False
                await interaction.channel.set_permissions(applicant, overwrite=overwrite)
            await interaction.channel.edit(name=f"🔒・архив-жалоба-{self.complaint_id:04d}")
            await interaction.channel.send(embed=imperium_embed(
                title="🔒 Обращение закрыто",
                description=f"Тикет закрыт сотрудником {interaction.user.mention}. История и материалы сохранены в канале.",
                color=discord.Color.dark_grey(),
            ))
        except discord.HTTPException as exc:
            print(f"Complaint close error: {exc!r}")
            return await interaction.followup.send("Не удалось закрыть канал. Проверьте права бота.", ephemeral=True)
        await interaction.followup.send("Тикет закрыт и оставлен в архивном виде.", ephemeral=True)
        await send_log(interaction.guild, LOG_STAFF_ACTIONS_ID,
                       f"🔒 Обращение №{self.complaint_id:04d} закрыто: {interaction.user.mention}")


@bot.hybrid_command(name="панель_жалоб")
@is_admin()
async def complaint_panel(ctx):
    channel = ctx.guild.get_channel(COMPLAINTS_CHANNEL_ID)
    if channel is None:
        try:
            channel = await ctx.guild.fetch_channel(COMPLAINTS_CHANNEL_ID)
        except discord.HTTPException:
            channel = None
    if not isinstance(channel, discord.TextChannel):
        return await ctx.reply("Канал подачи жалоб не найден. Проверьте COMPLAINTS_CHANNEL_ID.")

    embed = imperium_embed(
        title="⚖️ СЛУЖБА ОБРАЩЕНИЙ И ЖАЛОБ",
        description=(
            "**ИМПЕРИУМ МАЙНКРАФТУС**\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Если вы столкнулись с нарушением правил или некорректным поведением, "
            "вы можете направить официальное обращение администрации.\n\n"
            "**ПОРЯДОК ПОДАЧИ**\n"
            "`01` Нажмите кнопку **«Подать жалобу»**.\n"
            "`02` Укажите участника и подробно опишите ситуацию.\n"
            "`03` Добавьте ссылки на доказательства или прикрепите файлы в созданном тикете.\n"
            "`04` Дождитесь ответа уполномоченного персонала.\n\n"
            "**ВАЖНО ЗНАТЬ**\n"
            "◆ Обращение увидят только вы и уполномоченный персонал.\n"
            "◆ Одна активная жалоба на пользователя одновременно.\n"
            "◆ Жалоба не приводит к автоматическому наказанию — решение принимается после проверки.\n"
            "◆ Указывайте достоверную информацию и не отправляйте заведомо ложные обращения."
        ),
        color=discord.Color.from_rgb(150, 112, 42),
    )
    embed.add_field(name="🛡️ РАССМОТРЕНИЕ", value="Каждое обращение получает номер, статус и отдельный приватный канал для общения с персоналом.", inline=False)
    embed.set_footer(text="IMPERVM • СЛУЖБА ПОРЯДКА  |  Все обращения рассматриваются персоналом")
    await channel.send(embed=embed, view=ComplaintSubmitView())
    await ctx.reply(f"Панель жалоб опубликована в {channel.mention}.", delete_after=8)



# ----------------------------- MODERATION -----------------------------

async def record_mod(guild, user, moderator, action, reason):
    columns = {row["name"]: row for row in db.execute("PRAGMA table_info(moderation_events)").fetchall()}
    values = {
        "guild_id": guild.id, "user_id": user.id, "moderator_id": moderator.id,
        "action": action, "event_type": "warning" if "предупреж" in action.casefold() else "moderation",
        "reason": reason, "created_at": now_iso(),
    }
    required = [name for name, info in columns.items() if info["notnull"] and info["dflt_value"] is None and name != "id"]
    for name in required:
        values.setdefault(name, "")
    names = [name for name in values if name in columns]
    db.execute(
        f"INSERT INTO moderation_events({','.join(names)}) VALUES({','.join('?' for _ in names)})",
        [values[name] for name in names],
    )
    db.commit()
    await send_log(guild, LOG_MOD_ACTIONS_ID, f"🛡️ **{action}**: {user.mention} • Модератор: {moderator.mention}\nПричина: {reason}")


@bot.hybrid_command(name="очистка_сообщений", aliases=["очистить_сообщения", "очистить"])
@discord.app_commands.rename(amount="количество")
@discord.app_commands.describe(amount="Сколько последних сообщений удалить (от 1 до 100)")
@is_staff()
async def clear_messages(ctx, amount: int):
    if not 1 <= amount <= 100:
        return await ctx.reply("⚠️ Укажите число от 1 до 100.", ephemeral=bool(getattr(ctx, "interaction", None)))

    if not ctx.guild or not ctx.channel:
        return await ctx.reply("Эта команда доступна только на сервере.")

    bot_member = ctx.guild.me
    permissions = ctx.channel.permissions_for(bot_member) if bot_member else None
    if not permissions or not permissions.manage_messages or not permissions.read_message_history:
        return await ctx.reply(
            "❌ Мне нужны права **Управлять сообщениями** и **Читать историю сообщений** в этом канале.",
            ephemeral=bool(getattr(ctx, "interaction", None)),
        )

    is_slash = getattr(ctx, "interaction", None) is not None
    try:
        # Slash interactions must be acknowledged before the potentially slow purge.
        if is_slash and not ctx.interaction.response.is_done():
            await ctx.defer(ephemeral=True)

        # A prefix-command message is part of channel history; a slash command is not.
        deleted = await ctx.channel.purge(limit=amount if is_slash else amount + 1)
        count = len(deleted) if is_slash else max(0, len(deleted) - 1)
        embed = imperium_embed(
            title="🧹 Канал очищен",
            description=f"Удалено сообщений: **{count}**",
            color=discord.Color.green(),
        )
        embed.set_footer(text=f"Выполнил: {ctx.author.display_name}")
        if is_slash:
            await ctx.send(embed=embed, ephemeral=True)
        else:
            await ctx.send(embed=embed, delete_after=6)
    except discord.Forbidden:
        message = "❌ Discord отказал в удалении. Проверьте права бота и доступ к истории сообщений."
        if is_slash and ctx.interaction.response.is_done():
            await ctx.send(message, ephemeral=True)
        else:
            await ctx.reply(message)
    except discord.HTTPException as exc:
        message = f"❌ Не удалось очистить канал: `{exc}`"
        if is_slash and ctx.interaction.response.is_done():
            await ctx.send(message, ephemeral=True)
        else:
            await ctx.reply(message)


@bot.hybrid_command(name="очистить_старые_журналы", aliases=["чисткалога", "очиститьжурналы"])
@is_admin()
async def clear_old_logs_command(ctx):
    await ctx.reply(f"🧹 Начинаю очистку логов старше {LOG_RETENTION_DAYS} дней. Будут затронуты только сообщения бота в 8 каналах журналов; закреплённые сообщения сохраняются.")
    deleted, failed = await cleanup_old_logs(ctx.guild)
    result = f"✅ Очистка завершена. Удалено старых записей: **{deleted}**."
    if failed:
        result += f" Не удалось удалить: **{failed}** (проверьте права бота)."
    await ctx.send(result)


@bot.hybrid_command(name="выдать_предупреждение")
@discord.app_commands.rename(member="участник", reason="причина")
async def issue_warning(ctx, member: discord.Member, *, reason: str):
    """Выдать участнику предупреждение и сохранить его в истории."""
    if not ctx.guild:
        return await ctx.reply("Эта команда доступна только на сервере.")
    if not (ctx.author.guild_permissions.manage_messages or ctx.author.guild_permissions.administrator or is_staff_member(ctx.author)):
        return await ctx.reply("Недостаточно полномочий для выдачи предупреждений.")
    reason = reason.strip()
    if not reason:
        return await ctx.reply("Укажи причину предупреждения.")
    cur = db.execute(
        "INSERT INTO warnings(guild_id,user_id,moderator_id,reason,active,created_at) VALUES(?,?,?,?,1,?)",
        (ctx.guild.id, member.id, ctx.author.id, reason[:1000], now_iso())
    )
    db.commit()
    warning_id = cur.lastrowid
    await send_log(ctx.guild, LOG_WARNINGS_ID,
                   f"⚠️ **Предупреждение №{warning_id}**\nУчастник: {member.mention}\nВыдал: {ctx.author.mention}\nПричина: {reason[:1000]}")
    await ctx.reply(f"⚠️ Участнику {member.mention} выдано предупреждение №**{warning_id}**.")


@bot.hybrid_command(name="список_предупреждений")
@discord.app_commands.rename(member="участник")
async def list_warnings(ctx, member: discord.Member):
    """Показать активные предупреждения участника."""
    if not ctx.guild:
        return await ctx.reply("Эта команда доступна только на сервере.")
    if not (ctx.author.guild_permissions.manage_messages or ctx.author.guild_permissions.administrator or is_staff_member(ctx.author) or ctx.author.id == member.id):
        return await ctx.reply("Недостаточно полномочий для просмотра предупреждений этого участника.")
    rows = db.execute(
        "SELECT id,moderator_id,reason,created_at,active FROM warnings WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT 20",
        (ctx.guild.id, member.id)
    ).fetchall()
    if not rows:
        return await ctx.reply(f"У {member.mention} предупреждений пока нет.")
    lines=[]
    for row in rows:
        moderator = ctx.guild.get_member(row["moderator_id"]) if row["moderator_id"] else None
        state = "активно" if row["active"] else "снято"
        lines.append(f"**№{row['id']}** · {state} · {row['created_at'][:16].replace('T',' ')}\nМодератор: {moderator.mention if moderator else 'неизвестен'}\nПричина: {row['reason'] or '—'}")
    embed = imperium_embed(title=f"⚠️ Предупреждения • {member.display_name}", description="\n\n".join(lines)[:4000], color=discord.Color.orange())
    await ctx.reply(embed=embed)


@bot.hybrid_command(name="снять_предупреждение")
@discord.app_commands.rename(warning_id="номер", reason="причина")
async def remove_warning(ctx, warning_id: int, *, reason: str = "Снято администрацией"):
    """Снять активное предупреждение по его номеру, сохранив историю."""
    if not ctx.guild:
        return await ctx.reply("Эта команда доступна только на сервере.")
    if not (ctx.author.guild_permissions.manage_messages or ctx.author.guild_permissions.administrator or is_staff_member(ctx.author)):
        return await ctx.reply("Недостаточно полномочий для снятия предупреждений.")
    row = db.execute("SELECT user_id,reason FROM warnings WHERE guild_id=? AND id=? AND active=1", (ctx.guild.id, warning_id)).fetchone()
    if not row:
        return await ctx.reply("Активное предупреждение с таким номером не найдено.")
    db.execute("UPDATE warnings SET active=0 WHERE guild_id=? AND id=?", (ctx.guild.id, warning_id))
    db.commit()
    member = ctx.guild.get_member(row["user_id"])
    await send_log(ctx.guild, LOG_WARNINGS_ID,
                   f"✅ **Предупреждение №{warning_id} снято**\nУчастник: {member.mention if member else row['user_id']}\nСнял: {ctx.author.mention}\nПричина снятия: {reason[:800]}")
    await ctx.reply(f"Предупреждение №**{warning_id}** снято. Запись сохранена в истории.")


@bot.hybrid_command(name="помощь_модерации")
@is_staff()
async def moderation_help(ctx):
    await ctx.reply("Команды модерации: `/очистка_сообщений`, `/очистить_старые_журналы`, `/панель_жалоб`, `/панель_заявок`.")


# ----------------------------- SPAM FILTER ----------------------------

recent_messages = {}
spam_strikes = {}
# Per-user rolling windows; state is in memory only and never changes the database.
message_bursts = {}
newcomer_repeat_history = {}
spam_strike_history = {}

NEWCOMER_SPAM_WINDOW_SECONDS = 8
NEWCOMER_SPAM_MAX_MESSAGES = 5
NEWCOMER_REPEAT_WINDOW_SECONDS = 25
NEWCOMER_REPEAT_MAX_MATCHES = 2
NEWCOMER_MAX_MENTIONS = 3
NEWCOMER_TIMEOUT_MINUTES = (2, 5, 15)
SPAM_LINK_PATTERN = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
DISCORD_INVITE_PATTERN = re.compile(r"(?:discord\.gg/|discord(?:app)?\.com/invite/)[\w-]+", re.IGNORECASE)


def is_newcomer_zone_message(message):
    """True for messages in the configured newcomer category, including its threads."""
    channel = message.channel
    category_id = getattr(channel, "category_id", None)
    if category_id is None:
        parent = getattr(channel, "parent", None)
        category_id = getattr(parent, "category_id", None)
    return category_id == NEWCOMER_CATEGORY_ID


def normalize_spam_text(content):
    """Normalize whitespace and punctuation to catch trivial repeated-message variants."""
    return re.sub(r"[^\w]", "", (content or "").casefold(), flags=re.UNICODE)


@bot.event
async def on_message(message):
    if message.author.bot or not message.guild:
        return

    # Staff and moderators can post moderation notices/links without newcomer limits.
    member = message.author if isinstance(message.author, discord.Member) else None
    is_staff = bool(member and (
        member.guild_permissions.administrator
        or member.guild_permissions.manage_messages
        or is_staff_member(member)
    ))
    key = (message.guild.id, message.author.id)
    now = datetime.now(timezone.utc)
    newcomer_zone = is_newcomer_zone_message(message) and not is_staff
    previous = recent_messages.get(key)
    burst = message_bursts.get(key)
    if burst is None:
        burst = deque(maxlen=8)
        message_bursts[key] = burst
    burst.append(now)
    burst_window = NEWCOMER_SPAM_WINDOW_SECONDS if newcomer_zone else 10
    while burst and (now - burst[0]).total_seconds() > burst_window:
        burst.popleft()

    newcomer_history = newcomer_repeat_history.setdefault(key, deque(maxlen=8)) if newcomer_zone else None
    normalized = normalize_spam_text(message.content)
    repeated_count = 0
    if newcomer_zone and normalized:
        while newcomer_history and (now - newcomer_history[0][0]).total_seconds() > NEWCOMER_REPEAT_WINDOW_SECONDS:
            newcomer_history.popleft()
        repeated_count = sum(1 for _stamp, value in newcomer_history if value == normalized)

    is_repeat = (
        previous is not None
        and previous[0] == message.content
        and (now - previous[1]).total_seconds() < 8
        and bool(message.content.strip())
    )
    mass_ping = (
        len(message.mentions) >= (NEWCOMER_MAX_MENTIONS if newcomer_zone else 6)
        or len(message.role_mentions) >= (2 if newcomer_zone else 4)
    )
    rapid_flood = len(burst) >= (NEWCOMER_SPAM_MAX_MESSAGES if newcomer_zone else 8)
    repeated_flood = newcomer_zone and normalized and repeated_count >= NEWCOMER_REPEAT_MAX_MATCHES
    invite_link = newcomer_zone and bool(DISCORD_INVITE_PATTERN.search(message.content))
    excessive_links = newcomer_zone and len(SPAM_LINK_PATTERN.findall(message.content)) >= 2

    violation = is_repeat or mass_ping or rapid_flood or repeated_flood or invite_link or excessive_links
    if violation:
        try:
            await message.delete()
        except (discord.Forbidden, discord.HTTPException):
            pass

        reasons = []
        if invite_link:
            reasons.append("Discord-приглашение в зоне новичков")
        if excessive_links:
            reasons.append("несколько ссылок в одном сообщении")
        if mass_ping:
            reasons.append("массовые упоминания")
        if rapid_flood:
            reasons.append("слишком частые сообщения")
        if repeated_flood or is_repeat:
            reasons.append("повторяющийся текст")

        reason_text = ", ".join(reasons) or "нарушение антиспама"
        if newcomer_zone:
            strikes = spam_strike_history.setdefault(key, deque())
            while strikes and (now - strikes[0]).total_seconds() > 30 * 60:
                strikes.popleft()
            strikes.append(now)
            strike_count = len(strikes)
            spam_strikes[key] = strike_count
            timeout_minutes = (
                NEWCOMER_TIMEOUT_MINUTES[min(strike_count - 2, len(NEWCOMER_TIMEOUT_MINUTES) - 1)]
                if strike_count >= 2 else None
            )
        else:
            # Keep the existing, less strict escalation for everyone outside the newcomer zone.
            spam_strikes[key] = spam_strikes.get(key, 0) + 1
            strike_count = spam_strikes[key]
            timeout_minutes = 5 if strike_count >= 3 else None

        await send_log(
            message.guild, LOG_WARNINGS_ID,
            f"🚫 Антиспам: {message.author.mention} — {reason_text} "
            f"(нарушений: {strike_count}; зона новичков: {'да' if newcomer_zone else 'нет'})"
        )

        if isinstance(message.author, discord.Member) and timeout_minutes:
            try:
                await message.author.timeout(
                    timedelta(minutes=timeout_minutes),
                    reason=f"Антиспам: {reason_text}"
                )
                await send_log(
                    message.guild, LOG_WARNINGS_ID,
                    f"⏳ Автоматический тайм-аут: {message.author.mention} на {timeout_minutes} мин."
                )
                if not newcomer_zone:
                    spam_strikes[key] = 0
            except (discord.Forbidden, discord.HTTPException) as exc:
                print(f"[ANTI-SPAM] Не удалось выдать тайм-аут участнику {message.author.id}: {exc!r}")
        return

    recent_messages[key] = (message.content, now)
    if newcomer_zone and normalized:
        newcomer_history.append((now, normalized))

    # on_message is overridden above, so explicitly preserve prefix/hybrid command processing.
    await bot.process_commands(message)


# ----------------------------- LOGGING --------------------------------

@bot.event
async def on_message_delete(message):
    if message.guild and not message.author.bot:
        channel = log_channel(message.guild, LOG_DELETED_MESSAGES_ID)
        if channel:
            embed = imperium_embed(title="🗑️ Сообщение удалено", color=discord.Color.red(), timestamp=datetime.now(timezone.utc))
            embed.add_field(name="Автор", value=message.author.mention, inline=True)
            embed.add_field(name="Канал", value=message.channel.mention, inline=True)
            embed.add_field(name="Содержание", value=(message.content[:3500] or "[пустое сообщение / вложение]") , inline=False)
            if message.attachments:
                embed.add_field(name="Вложения", value="\n".join(a.url for a in message.attachments)[:1000], inline=False)
            embed.set_footer(text=f"ID сообщения: {message.id} • Империум Майнкрафтус")
            try:
                await channel.send(embed=embed)
            except discord.HTTPException:
                pass

@bot.event
async def on_message_edit(before, after):
    if before.guild and not before.author.bot and before.content != after.content:
        channel = log_channel(before.guild, LOG_EDITED_MESSAGES_ID)
        if channel:
            embed = imperium_embed(title="✏️ Сообщение изменено", color=discord.Color.orange(), timestamp=datetime.now(timezone.utc))
            embed.add_field(name="Автор", value=before.author.mention, inline=True)
            embed.add_field(name="Канал", value=before.channel.mention, inline=True)
            embed.add_field(name="До изменения", value=(before.content[:1500] or "—"), inline=False)
            embed.add_field(name="После изменения", value=(after.content[:1500] or "—"), inline=False)
            embed.set_footer(text=f"ID сообщения: {before.id} • Империум Майнкрафтус")
            try:
                await channel.send(embed=embed)
            except discord.HTTPException:
                pass

async def find_rank_audit_entry(guild, member_id):
    """Retry briefly because Discord may publish the audit entry after the gateway event."""
    if not guild.me or not guild.me.guild_permissions.view_audit_log:
        return None
    for attempt in range(4):
        try:
            async for entry in guild.audit_logs(limit=20, action=discord.AuditLogAction.member_role_update):
                target = getattr(entry, "target", None)
                if getattr(target, "id", None) != member_id:
                    continue
                age = (datetime.now(timezone.utc) - entry.created_at).total_seconds()
                if 0 <= age <= 45:
                    return entry
        except (discord.Forbidden, discord.HTTPException) as exc:
            print(f"[RANK AUDIT] Не удалось прочитать журнал аудита: {type(exc).__name__}: {exc}")
            return None
        if attempt < 3:
            await asyncio.sleep(0.75)
    return None


@bot.event
async def on_member_update(before, after):
    if before.roles == after.roles:
        return

    added_roles = [role for role in after.roles if role not in before.roles]
    removed_roles = [role for role in before.roles if role not in after.roles]
    changed_rank_roles = [role for role in added_roles + removed_roles if role.id in RANK_BY_ID]

    newcomer_role = after.guild.get_role(NEWCOMER_ROLE_ID)
    if newcomer_role and newcomer_role in before.roles and newcomer_role not in after.roles:
        db.execute("DELETE FROM newcomer_entries WHERE guild_id=? AND user_id=?", (after.guild.id, after.id))
        db.commit()
        xp_top_pending_guilds.add(after.guild.id)

    suppression_key = (after.guild.id, after.id)
    suppression_expiry = rank_command_suppression_until.get(suppression_key)
    bot_initiated_rank_change = bool(
        suppression_expiry and suppression_expiry > datetime.now(timezone.utc)
    )
    if suppression_expiry and not bot_initiated_rank_change:
        rank_command_suppression_until.pop(suppression_key, None)

    if changed_rank_roles and not bot_initiated_rank_change:
        audit_entry = await find_rank_audit_entry(after.guild, after.id)
        audit_actor = audit_entry.user if audit_entry else None
        audit_reason = audit_entry.reason if audit_entry else None

        if audit_entry is not None:
            # Persist audit IDs so reconnects/repeated gateway updates cannot duplicate a report.
            inserted = db.execute(
                "INSERT OR IGNORE INTO processed_rank_audit_events(audit_id,processed_at) VALUES(?,?)",
                (audit_entry.id, now_iso()),
            )
            db.commit()
            if inserted.rowcount == 0:
                return
            db.execute(
                "DELETE FROM processed_rank_audit_events WHERE processed_at < ?",
                ((datetime.now(timezone.utc) - timedelta(days=90)).isoformat(),),
            )
            db.commit()

        if audit_actor and bot.user and audit_actor.id == bot.user.id:
            # Command-driven rank changes are already recorded by the command itself.
            return

        before_ranks = [RANK_BY_ID[r.id] + (r.id,) for r in before.roles if r.id in RANK_BY_ID]
        after_ranks = [RANK_BY_ID[r.id] + (r.id,) for r in after.roles if r.id in RANK_BY_ID]
        added_rank_candidates = [RANK_BY_ID[r.id] + (r.id,) for r in added_roles if r.id in RANK_BY_ID]
        previous_rank = max(before_ranks, key=lambda item: item[0]) if before_ranks else None
        # A newly-added role is the intended target even if an old, higher role remains.
        current_rank = (max(added_rank_candidates, key=lambda item: item[0]) if added_rank_candidates
                        else (max(after_ranks, key=lambda item: item[0]) if after_ranks else None))

        actor_id = audit_actor.id if audit_actor else 0
        actor_title = (
            public_authority_title(audit_actor)
            if isinstance(audit_actor, discord.Member)
            else (str(audit_actor) if audit_actor else "Не удалось определить инициатора")
        )
        reason = audit_reason or (
            "Инициатор не определён по журналу аудита Discord"
            if audit_actor is None else "Ручное изменение роли в Discord"
        )

        if current_rank:
            rank_level, rank_name, role_id = current_rank
            # Keep exactly one military-rank role. If a role was manually added, remove the old one.
            stale_roles = [r for r in after.roles if r.id in RANK_BY_ID and r.id != role_id]
            if stale_roles:
                try:
                    await after.remove_roles(*stale_roles, reason="Автоматическая синхронизация воинского звания")
                except (discord.Forbidden, discord.HTTPException) as exc:
                    print(f"[RANK] Не удалось снять старые звания у {after.id}: {exc!r}")
            old_db = db.execute("SELECT base_nick FROM member_ranks WHERE guild_id=? AND user_id=?", (after.guild.id, after.id)).fetchone()
            base_nick = old_db["base_nick"] if old_db and old_db["base_nick"] else (before.nick or before.name)
            if previous_rank:
                previous_suffix = f" • {previous_rank[1]}"
                if base_nick.endswith(previous_suffix):
                    base_nick = base_nick[:-len(previous_suffix)]
            new_nick = f"{base_nick} • {rank_name}"[:32]
            if after.nick != new_nick:
                try: await after.edit(nick=new_nick, reason="Синхронизация никнейма с воинским званием")
                except (discord.Forbidden, discord.HTTPException): pass
            db.execute(
                "INSERT INTO member_ranks(guild_id,user_id,rank_name,rank_level,role_id,updated_at,base_nick) "
                "VALUES(?,?,?,?,?,?,?) ON CONFLICT(guild_id,user_id) DO UPDATE SET "
                "rank_name=excluded.rank_name,rank_level=excluded.rank_level,"
                "role_id=excluded.role_id,updated_at=excluded.updated_at,base_nick=COALESCE(member_ranks.base_nick,excluded.base_nick)",
                (after.guild.id, after.id, rank_name, rank_level, role_id, now_iso(), base_nick),
            )
            action = "changed" if previous_rank and previous_rank[2] != role_id else "assigned"
        elif previous_rank:
            rank_level, rank_name, _role_id = previous_rank
            base_row = db.execute("SELECT base_nick FROM member_ranks WHERE guild_id=? AND user_id=?", (after.guild.id, after.id)).fetchone()
            base_nick = base_row["base_nick"] if base_row and base_row["base_nick"] else (before.nick or before.name)
            old_suffix = f" • {rank_name}"
            if base_nick.endswith(old_suffix):
                base_nick = base_nick[:-len(old_suffix)]
            if after.nick != base_nick:
                try: await after.edit(nick=base_nick, reason="Синхронизация никнейма после снятия звания")
                except (discord.Forbidden, discord.HTTPException): pass
            db.execute("DELETE FROM member_ranks WHERE guild_id=? AND user_id=?", (after.guild.id, after.id))
            action = "removed"
        else:
            action = None

        if action:
            db.execute(
                "INSERT INTO rank_history(guild_id,user_id,rank_name,rank_level,actor_id,actor_title,reason,action,created_at) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (after.guild.id, after.id, rank_name, rank_level, actor_id, actor_title, reason, action, now_iso()),
            )
            db.commit()
            old_name = previous_rank[1] if previous_rank else "Звание отсутствовало"
            new_name = current_rank[1] if current_rank else "Звание снято"
            actor_name = audit_actor.display_name if isinstance(audit_actor, discord.Member) else (str(audit_actor) if audit_actor else "Не удалось определить")
            actor_mention = audit_actor.mention if audit_actor else "Инициатор не определён по журналу аудита"
            is_promotion = bool(current_rank and (not previous_rank or current_rank[0] > previous_rank[0]))
            is_demotion = bool(previous_rank and (not current_rank or current_rank[0] < previous_rank[0]))
            if is_promotion:
                title = "⚜️ Новый этап службы"
                label = "ПОВЫШЕНИЕ"
                default_reason = "За верную службу, проявленные заслуги и вклад в развитие Империума."
                color = discord.Color.from_rgb(202, 169, 92)
            elif is_demotion:
                title = "⚖️ Изменение военного положения"
                label = "ПОНИЖЕНИЕ"
                default_reason = "За нарушение дисциплины или проступки перед Империумом."
                color = discord.Color.from_rgb(190, 90, 75)
            else:
                title = "⚜️ Изменение воинского звания"
                label = "ИЗМЕНЕНИЕ"
                default_reason = "Ручное изменение звания на сервере."
                color = IMPERIUM_GOLD
            reason_text = audit_reason or default_reason
            badge_line = "🟢 **ПОВЫШЕНИЕ**" if is_promotion else ("🔻 **ПОНИЖЕНИЕ**" if is_demotion else "⚜️ **ИЗМЕНЕНИЕ ЗВАНИЯ**")
            embed = imperium_embed(title="⚜️ ИМПЕРСКАЯ ХРОНИКА", description=f"{badge_line}\n\n**{title}**", color=color, timestamp=datetime.now(timezone.utc))
            embed.add_field(name="👤 Участник", value=f"{after.mention} (`{after.display_name}`)", inline=False)
            embed.add_field(name="🏅 Звание", value=f"{old_name} → **{new_name}**", inline=False)
            embed.add_field(name="📜 Основание", value=reason_text[:1000], inline=False)
            actor_member = audit_actor if isinstance(audit_actor, discord.Member) else (after.guild.get_member(audit_actor.id) if audit_actor else None)
            actor_rank = public_authority_title(actor_member) if actor_member else "Звание не определено"
            embed.add_field(name="👑 Решение вынес", value=f"{actor_mention} (`{actor_name}`)\n**Звание:** {actor_rank}", inline=False)
            embed.set_footer(text="Единство • Верность • Честь")
            sent = await send_rank_chronicle_embed(
                after.guild, embed, channel_id=MANUAL_RANK_CHRONICLE_CHANNEL_ID
            )
            if not sent:
                print(
                    f"[RANK CHRONICLE] Ручное изменение звания участника {after.id} "
                    "сохранено в БД, но сообщение не опубликовано."
                )
            staff_report = f"Ручное изменение звания: {after.mention} ({after.display_name}), {old_name} → {new_name}. Решение вынес: {actor_name}. Основание: {reason_text}"
            await send_log(after.guild, LOG_STAFF_ACTIONS_ID, staff_report)

    added = [role.mention for role in added_roles]
    removed = [role.mention for role in removed_roles]
    await send_log(after.guild, LOG_ROLE_CHANGES_ID,
                   f"Роли {after.mention}\nДобавлены: {', '.join(added) or '—'}\nСняты: {', '.join(removed) or '—'}")


@bot.event
async def on_guild_update(before, after):
    changes = []
    for attr, label in (("name", "Название сервера"), ("description", "Описание"), ("verification_level", "Уровень проверки"), ("default_notifications", "Уведомления по умолчанию"), ("explicit_content_filter", "Фильтр контента"), ("afk_timeout", "Тайм-аут AFK")):
        old, new = getattr(before, attr, None), getattr(after, attr, None)
        if old != new:
            changes.append(f"**{label}:** `{old}` → `{new}`")
    if before.icon != after.icon:
        changes.append("**Иконка сервера:** изменена")
    if changes:
        await send_log(after, LOG_SERVER_CHANGES_ID, "🏛️ **Изменения настроек сервера**\n" + "\n".join(changes))


@bot.event
async def on_guild_channel_create(channel):
    await send_log(channel.guild, LOG_SERVER_CHANGES_ID, f"➕ **Создан канал** {channel.mention} · тип: `{type(channel).__name__}` · категория: {channel.category.name if getattr(channel, 'category', None) else '—'}")


@bot.event
async def on_guild_channel_delete(channel):
    await send_log(channel.guild, LOG_SERVER_CHANGES_ID, f"➖ **Удалён канал** `#{channel.name}` · ID `{channel.id}` · тип: `{type(channel).__name__}`")


@bot.event
async def on_guild_channel_update(before, after):
    changes = []
    for attr, label in (("name", "Название"), ("topic", "Тема"), ("slowmode_delay", "Медленный режим"), ("nsfw", "NSFW"), ("category_id", "Категория"), ("bitrate", "Битрейт"), ("user_limit", "Лимит пользователей")):
        old, new = getattr(before, attr, None), getattr(after, attr, None)
        if old != new:
            changes.append(f"**{label}:** `{old}` → `{new}`")
    if changes:
        await send_log(after.guild, LOG_SERVER_CHANGES_ID, f"📝 **Изменён канал** {after.mention}\n" + "\n".join(changes))


@bot.event
async def on_guild_role_create(role):
    await send_log(role.guild, LOG_SERVER_CHANGES_ID, f"🟢 **Создана роль** {role.mention} · ID `{role.id}`")


@bot.event
async def on_guild_role_delete(role):
    await send_log(role.guild, LOG_SERVER_CHANGES_ID, f"🔴 **Удалена роль** `{role.name}` · ID `{role.id}`")


@bot.event
async def on_guild_role_update(before, after):
    changes = []
    for attr, label in (("name", "Название"), ("color", "Цвет"), ("hoist", "Отображение отдельно"), ("mentionable", "Упоминание"), ("permissions", "Разрешения")):
        old, new = getattr(before, attr), getattr(after, attr)
        if old != new:
            changes.append(f"**{label}:** `{old}` → `{new}`")
    if changes:
        await send_log(after.guild, LOG_SERVER_CHANGES_ID, f"🛡️ **Изменена роль** {after.mention}\n" + "\n".join(changes))


@bot.event
async def on_command_completion(ctx):
    if not ctx.guild or not ctx.command:
        return
    actor = ctx.author
    staff = (actor.guild_permissions.administrator or actor.guild_permissions.manage_guild or
             actor.guild_permissions.manage_messages or can_create_interview_voice(actor))
    if staff:
        raw_message = getattr(ctx, "message", None)
        args = (raw_message.content or "")[:900] if raw_message else "Параметры переданы через slash-интерфейс"
        channel_label = ctx.channel.mention if ctx.channel else "личные сообщения"
        await send_log(ctx.guild, LOG_STAFF_ACTIONS_ID,
                       f"📋 **Команда персонала выполнена**\nСотрудник: {actor.mention}\nКоманда: `/{ctx.command.name}`\nКанал: {channel_label}\nВвод: `{args}`")

class RoomRenameModal(discord.ui.Modal, title="Изменить название комнаты"):
    name = discord.ui.TextInput(label="Новое название", max_length=95, required=True)

    def __init__(self, channel_id: int):
        super().__init__(timeout=120)
        self.channel_id = channel_id

    async def on_submit(self, interaction: discord.Interaction):
        channel = interaction.guild.get_channel(self.channel_id) if interaction.guild else None
        row = db.execute("SELECT owner_id FROM temp_rooms WHERE guild_id=? AND channel_id=?",
                         (interaction.guild_id, self.channel_id)).fetchone() if interaction.guild else None
        if not isinstance(channel, discord.VoiceChannel) or not row:
            return await interaction.response.send_message("Комната больше не существует.", ephemeral=True)
        if not is_temp_room_manager(row, interaction.user.id):
            return await interaction.response.send_message("Это действие доступно владельцу и модераторам комнаты.", ephemeral=True)
        try:
            await channel.edit(name=str(self.name).strip()[:95], reason=f"Название изменено владельцем {interaction.user}")
            await interaction.response.send_message("Название комнаты изменено.", ephemeral=True)
        except discord.HTTPException:
            await interaction.response.send_message("Не удалось изменить название. Проверьте права бота.", ephemeral=True)


class RoomLimitModal(discord.ui.Modal, title="Установить лимит участников"):
    limit = discord.ui.TextInput(label="Лимит (0 — без ограничений)", placeholder="Например: 10", max_length=2, required=True)

    def __init__(self, channel_id: int):
        super().__init__(timeout=120)
        self.channel_id = channel_id

    async def on_submit(self, interaction: discord.Interaction):
        channel = interaction.guild.get_channel(self.channel_id) if interaction.guild else None
        row = db.execute("SELECT owner_id FROM temp_rooms WHERE guild_id=? AND channel_id=?",
                         (interaction.guild_id, self.channel_id)).fetchone() if interaction.guild else None
        if not isinstance(channel, discord.VoiceChannel) or not row:
            return await interaction.response.send_message("Комната больше не существует.", ephemeral=True)
        if row["owner_id"] != interaction.user.id:
            return await interaction.response.send_message("Изменить лимит может только владелец комнаты.", ephemeral=True)
        try:
            value = int(str(self.limit).strip())
            if not 0 <= value <= 99:
                raise ValueError
        except ValueError:
            return await interaction.response.send_message("Укажите число от 0 до 99.", ephemeral=True)
        try:
            await channel.edit(user_limit=value, reason=f"Лимит изменён владельцем {interaction.user}")
            await interaction.response.send_message("Лимит комнаты обновлён.", ephemeral=True)
        except discord.HTTPException:
            await interaction.response.send_message("Не удалось изменить лимит. Проверьте права бота.", ephemeral=True)


class RoomKickSelect(discord.ui.UserSelect):
    def __init__(self, channel_id: int):
        super().__init__(placeholder="Выберите участника комнаты", min_values=1, max_values=1)
        self.channel_id = channel_id

    async def callback(self, interaction: discord.Interaction):
        guild = interaction.guild
        channel = guild.get_channel(self.channel_id) if guild else None
        row = db.execute("SELECT owner_id,moderators FROM temp_rooms WHERE guild_id=? AND channel_id=?",
                         (guild.id, self.channel_id)).fetchone() if guild else None
        if not isinstance(channel, discord.VoiceChannel) or not row:
            return await interaction.response.send_message("Комната больше не существует.", ephemeral=True)
        actor = guild.get_member(interaction.user.id)
        target = guild.get_member(self.values[0].id)
        if not is_temp_room_manager(row, interaction.user.id):
            return await interaction.response.send_message("Выгонять участников может владелец или модератор комнаты.", ephemeral=True)
        if actor is None or actor.voice is None or actor.voice.channel != channel:
            return await interaction.response.send_message("Вы должны находиться в этой комнате.", ephemeral=True)
        if target is None or target.voice is None or target.voice.channel != channel:
            return await interaction.response.send_message("Выбранный участник уже не находится в этой комнате.", ephemeral=True)
        if target.id == actor.id:
            return await interaction.response.send_message("Нельзя выгнать самого себя этой кнопкой.", ephemeral=True)
        # Universal Discord hierarchy rule: equal or lower top role is allowed.
        if target.top_role.position > actor.top_role.position:
            return await interaction.response.send_message(
                f"Нельзя выгнать {target.mention}: его высшая роль выше вашей в иерархии Discord.", ephemeral=True)
        bot_member = guild.me or guild.get_member(bot.user.id)
        if bot_member is None or not bot_member.guild_permissions.move_members:
            return await interaction.response.send_message("Боту не хватает серверного права «Перемещать участников».", ephemeral=True)
        if target.top_role.position >= bot_member.top_role.position:
            return await interaction.response.send_message("Бот не может переместить этого участника: его роль выше или равна роли бота.", ephemeral=True)
        try:
            await target.move_to(None, reason=f"Удалён из временной комнаты участником {actor}")
            await interaction.response.send_message(f"{target.mention} отключён от голосовой комнаты.", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("Discord запретил отключить участника. Проверьте иерархию ролей и право бота «Перемещать участников».", ephemeral=True)
        except discord.HTTPException:
            await interaction.response.send_message("Не удалось отключить участника из-за ошибки Discord.", ephemeral=True)


class RoomKickSelectView(discord.ui.View):
    def __init__(self, channel_id: int):
        super().__init__(timeout=60)
        self.add_item(RoomKickSelect(channel_id))


async def set_temp_room_lock(channel: discord.VoiceChannel, owner_id: int, locked: bool):
    """Lock/unlock a registered temporary voice room without affecting other channels."""
    guild = channel.guild
    overwrites = dict(channel.overwrites)
    overwrites[guild.default_role] = discord.PermissionOverwrite(
        view_channel=True, connect=not locked, send_messages=True, read_message_history=True
    )
    owner = guild.get_member(owner_id)
    if owner:
        overwrites[owner] = discord.PermissionOverwrite(
            view_channel=True, connect=True, send_messages=True, read_message_history=True,
            manage_channels=True, move_members=True
        )
    for role_id in TEMP_ROOM_ACCESS_ROLE_IDS:
        role = guild.get_role(role_id)
        if role:
            overwrites[role] = discord.PermissionOverwrite(
                view_channel=True, connect=True, send_messages=True, read_message_history=True
            )
    await channel.edit(overwrites=overwrites, reason=f"Временная комната {'закрыта' if locked else 'открыта'} владельцем {owner_id}")
    db.execute("UPDATE temp_rooms SET is_locked=? WHERE guild_id=? AND channel_id=?", (1 if locked else 0, guild.id, channel.id))
    db.commit()


def is_temp_room_manager(row, user_id):
    if not row:
        return False
    moderators = set(filter(None, (row["moderators"] or "").split(","))) if "moderators" in row.keys() else set()
    return row["owner_id"] == user_id or str(user_id) in moderators


class TempRoomControlView(discord.ui.View):
    """Persistent controls posted in the built-in chat of each temporary voice room."""
    def __init__(self):
        super().__init__(timeout=None)

    async def _get_room(self, interaction: discord.Interaction):
        channel = interaction.channel
        if not isinstance(channel, discord.VoiceChannel):
            await interaction.response.send_message("Эта панель работает только в чате временной голосовой комнаты.", ephemeral=True)
            return None, None
        row = db.execute("SELECT owner_id,moderators FROM temp_rooms WHERE guild_id=? AND channel_id=?",
                         (channel.guild.id, channel.id)).fetchone()
        if not row:
            await interaction.response.send_message("Эта комната не зарегистрирована как временная.", ephemeral=True)
            return None, None
        return channel, row

    @discord.ui.button(label="Поднять комнату", emoji="⬆️", style=discord.ButtonStyle.secondary,
                       custom_id="imperium:temp_room:raise")
    async def raise_room(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel, row = await self._get_room(interaction)
        if channel is None:
            return
        if not is_temp_room_manager(row, interaction.user.id):
            return await interaction.response.send_message("Это действие доступно владельцу и модераторам комнаты.", ephemeral=True)
        siblings = sorted((c for c in channel.category.voice_channels if c.id != channel.id), key=lambda c: c.position)
        if not siblings or channel.position <= min(c.position for c in siblings):
            return await interaction.response.send_message("Комната уже находится выше остальных голосовых каналов этой категории.", ephemeral=True)
        try:
            await channel.edit(position=max(0, channel.position - 1), reason=f"Комната поднята владельцем {interaction.user}")
            await interaction.response.send_message("Комната поднята выше в списке каналов категории.", ephemeral=True)
        except discord.HTTPException:
            await interaction.response.send_message("Не удалось изменить позицию комнаты. Проверьте право бота «Управление каналами».", ephemeral=True)

    @discord.ui.button(label="Установить лимит", emoji="👥", style=discord.ButtonStyle.secondary,
                       custom_id="imperium:temp_room:limit")
    async def set_limit(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel, row = await self._get_room(interaction)
        if channel is None:
            return
        if row["owner_id"] != interaction.user.id:
            return await interaction.response.send_message("Изменить лимит может только владелец комнаты.", ephemeral=True)
        await interaction.response.send_modal(RoomLimitModal(channel.id))

    @discord.ui.button(label="Изменить название", emoji="✏️", style=discord.ButtonStyle.secondary,
                       custom_id="imperium:temp_room:rename")
    async def rename_room(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel, row = await self._get_room(interaction)
        if channel is None:
            return
        if row["owner_id"] != interaction.user.id:
            return await interaction.response.send_message("Переименовать комнату может только её владелец.", ephemeral=True)
        await interaction.response.send_modal(RoomRenameModal(channel.id))

    @discord.ui.button(label="Выгнать участника", emoji="🚪", style=discord.ButtonStyle.danger,
                       custom_id="imperium:temp_room:kick")
    async def kick_member(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel, row = await self._get_room(interaction)
        if channel is None:
            return
        actor = interaction.guild.get_member(interaction.user.id)
        if actor is None or actor.voice is None or actor.voice.channel != channel:
            return await interaction.response.send_message("Чтобы использовать эту кнопку, нужно находиться в комнате.", ephemeral=True)
        await interaction.response.send_message("Выберите участника, которого нужно отключить. Действует иерархия высших ролей Discord: равная или более низкая роль разрешена.", view=RoomKickSelectView(channel.id), ephemeral=True)

    @discord.ui.button(label="Закрыть комнату", emoji="🔒", style=discord.ButtonStyle.danger,
                       custom_id="imperium:temp_room:lock")
    async def lock_room(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel, row = await self._get_room(interaction)
        if channel is None:
            return
        if not is_temp_room_manager(row, interaction.user.id):
            return await interaction.response.send_message("Это действие доступно владельцу и модераторам комнаты.", ephemeral=True)
        try:
            await set_temp_room_lock(channel, row["owner_id"], True)
            await interaction.response.send_message("🔒 Комната закрыта. Войти могут владелец и уполномоченные роли.", ephemeral=True)
        except discord.HTTPException:
            await interaction.response.send_message("Не удалось закрыть комнату. Проверьте право бота «Управление каналами».", ephemeral=True)

    @discord.ui.button(label="Открыть комнату", emoji="🔓", style=discord.ButtonStyle.success,
                       custom_id="imperium:temp_room:unlock")
    async def unlock_room(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel, row = await self._get_room(interaction)
        if channel is None:
            return
        if not is_temp_room_manager(row, interaction.user.id):
            return await interaction.response.send_message("Это действие доступно владельцу и модераторам комнаты.", ephemeral=True)
        try:
            await set_temp_room_lock(channel, row["owner_id"], False)
            await interaction.response.send_message("🔓 Комната снова открыта для участников сервера.", ephemeral=True)
        except discord.HTTPException:
            await interaction.response.send_message("Не удалось открыть комнату. Проверьте право бота «Управление каналами».", ephemeral=True)


async def post_temp_room_panel(channel: discord.VoiceChannel):
    embed = imperium_embed(
        title="🔊 Управление временной комнатой",
        description=(
            "Используйте кнопки ниже для управления комнатой.\n\n"
            "⬆️ **Поднять комнату** — переместить её выше в категории.\n"
            "👥 **Установить лимит** — задать число участников (0 — без лимита).\n"
            "✏️ **Изменить название** — переименовать комнату.\n"
            "🚪 **Выгнать участника** — отключить участника с равной или более низкой высшей ролью.\n"
            "🔒 **Закрыть / открыть комнату** — управлять доступом к комнате."
        ), color=IMPERIUM_GOLD)
    room_banner = Path(get_setting("banner_temp_rooms", "")) if get_setting("banner_temp_rooms", "") else None
    if room_banner and room_banner.is_file():
        filename = room_banner.name
        embed.set_image(url=f"attachment://{filename}")
        message = await channel.send(embed=embed, view=TempRoomControlView(), file=discord.File(str(room_banner), filename=filename))
    else:
        message = await channel.send(embed=embed, view=TempRoomControlView())
    db.execute("UPDATE temp_rooms SET control_message_id=? WHERE guild_id=? AND channel_id=?",
               (message.id, channel.guild.id, channel.id))
    db.commit()
    return message


@bot.event
async def on_voice_state_update(member, before, after):
    if before.channel != after.channel:
        await send_log(member.guild, LOG_VOICE_ID,
                       f"🔊 {member.mention}: {before.channel.name if before.channel else 'не в канале'} → {after.channel.name if after.channel else 'не в канале'}")
    if after.channel and after.channel.id in TEMP_VOICE_TRIGGER_IDS and before.channel != after.channel and not member.bot:
        category = after.channel.category
        if category is None:
            return
        channel = None
        try:
            channel = await member.guild.create_voice_channel(
                f"Комната {member.display_name}"[:95], category=category,
                overwrites={
                    member.guild.default_role: discord.PermissionOverwrite(connect=True, view_channel=True, send_messages=True, read_message_history=True),
                    member: discord.PermissionOverwrite(connect=True, view_channel=True, send_messages=True, read_message_history=True, manage_channels=True, move_members=True),
                }
            )
            db.execute("INSERT OR REPLACE INTO temp_rooms(guild_id,owner_id,channel_id) VALUES(?,?,?)",
                       (member.guild.id, member.id, channel.id))
            db.commit()
            await post_temp_room_panel(channel)
            await member.move_to(channel)
        except (discord.Forbidden, discord.HTTPException, sqlite3.Error) as exc:
            print(f"Не удалось создать временную комнату для {member} из триггера {after.channel.id}: {type(exc).__name__}: {exc}")
            if channel is not None:
                db.execute("DELETE FROM temp_rooms WHERE guild_id=? AND channel_id=?",
                           (member.guild.id, channel.id))
                db.commit()
                try:
                    await channel.delete(reason="Откат неудачного создания временной комнаты")
                except discord.HTTPException:
                    pass
    if before.channel:
        row = db.execute("SELECT owner_id FROM temp_rooms WHERE guild_id=? AND channel_id=?",
                         (member.guild.id, before.channel.id)).fetchone()
        if row and len(before.channel.members) == 0:
            db.execute("DELETE FROM temp_rooms WHERE guild_id=? AND channel_id=?", (member.guild.id, before.channel.id))
            db.commit()
            try:
                await before.channel.delete(reason="Временная комната пуста")
            except discord.HTTPException:
                pass
    try:
        await update_server_counters(member.guild)
    except (discord.Forbidden, discord.HTTPException, sqlite3.Error) as exc:
        print(f"[COUNTERS] Не удалось оперативно обновить счётчики после изменения голоса: {exc!r}")


@bot.hybrid_command(name="переименовать_комнату")
@discord.app_commands.rename(name="название")
async def rename_room(ctx, *, name: str):
    channel = ctx.author.voice.channel if ctx.guild and ctx.author.voice else None
    if channel is None:
        return await ctx.reply("Сначала зайдите в свою временную голосовую комнату.")
    row = db.execute("SELECT owner_id FROM temp_rooms WHERE guild_id=? AND channel_id=?",
                     (ctx.guild.id, channel.id)).fetchone()
    if not row or row["owner_id"] != ctx.author.id:
        return await ctx.reply("Команду может использовать только владелец своей временной комнаты.")
    name = name.strip()
    if not name:
        return await ctx.reply("Название не должно быть пустым.")
    try:
        await channel.edit(name=name[:95])
    except discord.HTTPException:
        return await ctx.reply("Не удалось изменить название комнаты. Проверьте права бота.")
    await ctx.reply("Название изменено.")


@bot.hybrid_command(name="лимит_комнаты")
@discord.app_commands.rename(limit="лимит")
async def room_limit(ctx, limit: int):
    if not 0 <= limit <= 99:
        return await ctx.reply("Лимит должен быть от 0 до 99 (0 — без лимита).")
    channel = ctx.author.voice.channel if ctx.author.voice else None
    row = db.execute("SELECT owner_id FROM temp_rooms WHERE guild_id=? AND channel_id=?",
                     (ctx.guild.id, channel.id if channel else 0)).fetchone()
    if not row or row["owner_id"] != ctx.author.id:
        return await ctx.reply("Вы должны находиться в своей временной комнате.")
    await channel.edit(user_limit=limit)
    await ctx.reply("Лимит обновлён.")


# ---------------------- IMPERIAL CONTENT / COUNTERS -------------------

BANNER_DIR = BASE_DIR / "assets" / "banners"
BANNER_DIR.mkdir(parents=True, exist_ok=True)
INFO_CHANNELS = {
    "rules": ("Правила", RULES_CHANNEL_ID),
    "media": ("Медиа", MEDIA_INFO_CHANNEL_ID),
    "projects": ("Проекты", PROJECTS_CHANNEL_ID),
    "platforms": ("Официальные площадки", MEDIA_INFO_CHANNEL_ID),
    # Два отдельных канала, ранее переданных для публикаций:
    "news": ("Новости", 1576561265567076447),
    "information": ("Информация", 1576561267127099573),
}


def has_imperial_admin(member):
    """Only the current Emperor or the hidden authorization role can manage Imperial publications."""
    role_ids = {role.id for role in getattr(member, "roles", [])}
    return bool(role_ids & {IMPERIAL_ROLE_ID, HIDDEN_AUTH_ROLE_ID})


def profile_level_title(level):
    unlocks = ((10, "Гордость Империума"), (8, "Ветеран общения"),
               (5, "Проверенный участник"), (3, "Осваивающийся"), (1, "Новичок"))
    return next((title for threshold, title in unlocks if level >= threshold), "Новобранец")


def profile_color(guild_id, user_id):
    row = db.execute("SELECT color FROM profile_settings WHERE guild_id=? AND user_id=?", (guild_id, user_id)).fetchone()
    if row and row["color"] and re.fullmatch(r"#[0-9A-Fa-f]{6}", row["color"]):
        return discord.Color(int(row["color"][1:], 16))
    return IMPERIUM_GOLD


async def save_attachment(attachment, target_name, *, png_only=False):
    if attachment is None:
        raise ValueError("Прикрепите файл изображения.")
    content_type = (attachment.content_type or "").lower()
    suffix = Path(attachment.filename).suffix.lower()
    allowed = {".png"} if png_only else {".png", ".jpg", ".jpeg", ".webp"}
    if suffix not in allowed or (content_type and not content_type.startswith("image/")):
        raise ValueError("Поддерживаются только файлы PNG." if png_only else "Поддерживаются PNG, JPG и WEBP.")
    if attachment.size > 8 * 1024 * 1024:
        raise ValueError("Размер изображения не должен превышать 8 МБ.")
    data = await attachment.read()
    if not data:
        raise ValueError("Не удалось прочитать изображение.")
    if png_only and not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Файл должен быть настоящим PNG-изображением.")
    extension = suffix if suffix in allowed else ".png"
    path = BANNER_DIR / f"{target_name}{extension}"
    path.write_bytes(data)
    return str(path)


async def ensure_server_counters(guild):
    row = db.execute("SELECT member_channel_id,room_channel_id FROM server_counters WHERE guild_id=?", (guild.id,)).fetchone()
    member_channel = guild.get_channel(row["member_channel_id"]) if row and row["member_channel_id"] else None
    room_channel = guild.get_channel(row["room_channel_id"]) if row and row["room_channel_id"] else None
    overwrite = {guild.default_role: discord.PermissionOverwrite(connect=False, speak=False)}
    if not isinstance(member_channel, discord.VoiceChannel):
        member_channel = await guild.create_voice_channel("👥 0", overwrites=overwrite, reason="Счётчик участников Империума")
    if not isinstance(room_channel, discord.VoiceChannel):
        room_channel = await guild.create_voice_channel("🔊 0", overwrites=overwrite, reason="Счётчик активных комнат Империума")
    db.execute("INSERT INTO server_counters(guild_id,member_channel_id,room_channel_id,updated_at) VALUES(?,?,?,?) "
               "ON CONFLICT(guild_id) DO UPDATE SET member_channel_id=excluded.member_channel_id,room_channel_id=excluded.room_channel_id,updated_at=excluded.updated_at",
               (guild.id, member_channel.id, room_channel.id, now_iso()))
    db.commit()
    await update_server_counters(guild)


async def update_server_counters(guild):
    row = db.execute("SELECT member_channel_id,room_channel_id FROM server_counters WHERE guild_id=?", (guild.id,)).fetchone()
    if not row:
        return
    member_channel = guild.get_channel(row["member_channel_id"])
    room_channel = guild.get_channel(row["room_channel_id"])
    # Recreate deleted counter channels instead of silently leaving counters frozen.
    if not isinstance(member_channel, discord.VoiceChannel) or not isinstance(room_channel, discord.VoiceChannel):
        await ensure_server_counters(guild)
        return
    # Guild.member_count is Discord's gateway-maintained total and includes
    # bots. Use the approximate REST count only as a fallback; never prefer
    # the approximate value over the available gateway count.
    member_count = guild.member_count
    if member_count is None:
        try:
            partial_guild = await bot.fetch_guild(guild.id, with_counts=True)
            member_count = getattr(partial_guild, "approximate_member_count", None)
        except (discord.Forbidden, discord.HTTPException) as exc:
            print(f"[COUNTERS] Не удалось получить число участников через API: {exc!r}")
    if member_count is None:
        member_count = len(guild.members)
    active_rooms = 0
    for item in db.execute("SELECT channel_id FROM temp_rooms WHERE guild_id=? AND room_type='trigger'", (guild.id,)).fetchall():
        channel = guild.get_channel(item["channel_id"])
        if channel is None:
            try:
                channel = await guild.fetch_channel(item["channel_id"])
            except discord.NotFound:
                # Only a confirmed missing channel is stale. A permissions or
                # transient API error must not erase a valid room from the registry.
                db.execute("DELETE FROM temp_rooms WHERE guild_id=? AND channel_id=?", (guild.id, item["channel_id"]))
                continue
            except (discord.Forbidden, discord.HTTPException) as exc:
                print(f"[COUNTERS] Не удалось проверить комнату {item['channel_id']}: {exc!r}")
                continue
        if isinstance(channel, discord.VoiceChannel):
            # Count existing trigger-created rooms, including currently empty rooms.
            active_rooms += 1
    db.commit()
    try:
        if isinstance(member_channel, discord.VoiceChannel) and member_channel.name != f"👥 {member_count}":
            await member_channel.edit(name=f"👥 {member_count}")
        if isinstance(room_channel, discord.VoiceChannel) and room_channel.name != f"🔊 {active_rooms}":
            await room_channel.edit(name=f"🔊 {active_rooms}")
    except discord.HTTPException as exc:
        print(f"[COUNTERS] Не удалось обновить счётчики сервера {guild.id}: {exc!r}")


@tasks.loop(minutes=1)
async def refresh_server_counters():
    for guild in bot.guilds:
        try:
            if not db.execute("SELECT 1 FROM server_counters WHERE guild_id=?", (guild.id,)).fetchone():
                await ensure_server_counters(guild)
            else:
                await update_server_counters(guild)
        except (discord.Forbidden, discord.HTTPException) as exc:
            print(f"[COUNTERS] Ошибка сервера {guild.id}: {exc!r}")


@bot.hybrid_command(name="создать_счётчики")
async def create_server_counters(ctx):
    if not ctx.guild or not has_imperial_admin(ctx.author):
        return await ctx.reply("Эту команду могут использовать только Император и уполномоченная роль.")
    await ensure_server_counters(ctx.guild)
    await ctx.reply("✅ Счётчики участников и активных голосовых комнат созданы и сохранены.")


@bot.hybrid_command(name="установить_баннер")
@discord.app_commands.describe(target="Раздел, для которого устанавливается изображение", image="PNG/JPG/WEBP изображение")
@discord.app_commands.rename(target="раздел", image="изображение")
@discord.app_commands.choices(target=[
    discord.app_commands.Choice(name="Приветствие", value="welcome"),
    discord.app_commands.Choice(name="Заявки / тикеты", value="tickets"),
    discord.app_commands.Choice(name="Меню голосовых комнат", value="temp_rooms"),
])
async def set_imperial_banner(ctx, target: str, image: discord.Attachment):
    if not ctx.guild or not has_imperial_admin(ctx.author):
        return await ctx.reply("Устанавливать баннеры могут только Император и уполномоченная роль.")
    try:
        path = await save_attachment(image, f"banner_{target}", png_only=(target == "temp_rooms"))
    except ValueError as exc:
        return await ctx.reply(str(exc))
    set_setting(f"banner_{target}", path)
    await ctx.reply(f"✅ Изображение для раздела сохранено: `{target}`. Оно будет использоваться при следующей публикации/обновлении панели.")


@bot.hybrid_command(name="установить_картинку_комнаты")
@discord.app_commands.rename(image="изображение")
async def set_room_menu_image(ctx, image: discord.Attachment):
    if not ctx.guild or not has_imperial_admin(ctx.author):
        return await ctx.reply("Устанавливать изображение меню комнат могут только Император и уполномоченная роль.")
    try:
        path = await save_attachment(image, "banner_temp_rooms", png_only=True)
    except ValueError as exc:
        return await ctx.reply(str(exc))
    set_setting("banner_temp_rooms", path)
    await ctx.reply("✅ PNG-изображение меню временных комнат сохранено.")


def split_publication_text(text, limit=3800):
    """Split long publication text into readable Discord embed-sized parts."""
    text = (text or "").strip()
    if not text:
        raise ValueError("Текст публикации пуст. Введите текст или приложите TXT-файл.")
    parts = []
    while text:
        if len(text) <= limit:
            parts.append(text)
            break
        cut = text.rfind("\n", 0, limit + 1)
        if cut < limit // 2:
            cut = text.rfind(" ", 0, limit + 1)
        if cut < limit // 2:
            cut = limit
        parts.append(text[:cut].rstrip())
        text = text[cut:].lstrip()
    return parts


async def publish_info_section(guild, section, content, attachment=None, text_file=None):
    label, channel_id = INFO_CHANNELS[section]
    channel = guild.get_channel(channel_id)
    if not isinstance(channel, discord.TextChannel):
        raise RuntimeError(f"Канал публикации «{label}» не найден или не является текстовым.")

    if text_file is not None:
        if not text_file.filename.lower().endswith(".txt"):
            raise ValueError("Для длинного текста приложи файл в формате .txt (UTF-8).")
        if text_file.size > 1_000_000:
            raise ValueError("TXT-файл слишком большой. Максимальный размер — 1 МБ.")
        try:
            content = (await text_file.read()).decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("Не удалось прочитать TXT-файл. Сохрани его в кодировке UTF-8.") from exc

    content = (content or "").strip()
    if not content:
        raise ValueError("Укажи текст публикации или приложи TXT-файл.")
    if len(content) > 100_000:
        raise ValueError("Публикация слишком большая: максимум 100 000 символов.")
    chunks = split_publication_text(content)

    row = db.execute(
        "SELECT channel_id,message_id,message_ids,image_path FROM info_publications WHERE guild_id=? AND section=?",
        (guild.id, section),
    ).fetchone()
    old_ids = []
    if row:
        try:
            old_ids = [int(value) for value in (row["message_ids"] or "").split(",") if value.strip()]
        except (TypeError, ValueError):
            old_ids = []
        if not old_ids and row["message_id"]:
            old_ids = [int(row["message_id"])]

    old_channel_id = row["channel_id"] if row else None
    old_channel = guild.get_channel(old_channel_id) if old_channel_id else None
    reusable = []
    if old_channel_id == channel_id and old_channel is not None:
        for message_id in old_ids:
            try:
                reusable.append(await channel.fetch_message(message_id))
            except discord.NotFound:
                continue
    else:
        # Posts cannot be moved between channels. Remove every message of the previous version.
        if old_channel is not None:
            for message_id in old_ids:
                try:
                    await old_channel.get_partial_message(message_id).delete()
                except discord.NotFound:
                    pass
                except discord.HTTPException as exc:
                    raise RuntimeError(f"Не удалось убрать старую публикацию из прежнего канала: {exc}") from exc

    image_path = row["image_path"] if row else None
    if attachment:
        image_path = await save_attachment(attachment, f"info_{section}")

    published_messages = []
    for index, chunk in enumerate(chunks):
        part_title = f"⚜️ ИМПЕРИУМ МАЙНКРАФТУС • {label.upper()}"
        if len(chunks) > 1:
            part_title += f" • ЧАСТЬ {index + 1}/{len(chunks)}"
        embed = imperium_embed(title=part_title, description=chunk, color=IMPERIUM_GOLD)
        file = None
        if index == 0 and image_path and Path(image_path).is_file():
            filename = Path(image_path).name
            embed.set_image(url=f"attachment://{filename}")
            file = discord.File(image_path, filename=filename)

        if index < len(reusable):
            message = reusable[index]
            await message.edit(embed=embed, attachments=[file] if file else [], view=None)
        else:
            message = await channel.send(embed=embed, file=file) if file else await channel.send(embed=embed)
        published_messages.append(message)

    # Remove obsolete continuation messages if the new version is shorter.
    for obsolete in reusable[len(chunks):]:
        try:
            await obsolete.delete()
        except discord.NotFound:
            pass

    message_ids = ",".join(str(message.id) for message in published_messages)
    first_message = published_messages[0]
    db.execute(
        "INSERT INTO info_publications(guild_id,section,channel_id,message_id,message_ids,content,image_path,updated_at,status) "
        "VALUES(?,?,?,?,?,?,?,?, 'active') "
        "ON CONFLICT(guild_id,section) DO UPDATE SET channel_id=excluded.channel_id,"
        "message_id=excluded.message_id,message_ids=excluded.message_ids,content=excluded.content,"
        "image_path=excluded.image_path,updated_at=excluded.updated_at,status='active'",
        (guild.id, section, channel_id, first_message.id, message_ids, content, image_path, now_iso()),
    )
    db.commit()
    return first_message, len(published_messages)


@bot.hybrid_command(name="опубликовать_информацию")
@discord.app_commands.describe(
    section="Выбери раздел — бот сам опубликует текст в привязанном к нему канале",
    content="Текст публикации; можно оставить пустым, если прикрепляешь TXT-файл",
    image="Необязательное изображение с компьютера",
    text_file="Необязательный TXT-файл UTF-8 с полным текстом публикации",
)
@discord.app_commands.rename(section="раздел", content="текст", image="изображение", text_file="текстовый_файл")
@discord.app_commands.choices(section=[
    discord.app_commands.Choice(name="Правила", value="rules"),
    discord.app_commands.Choice(name="Медиа", value="media"),
    discord.app_commands.Choice(name="Проекты", value="projects"),
    discord.app_commands.Choice(name="Официальные площадки", value="platforms"),
    discord.app_commands.Choice(name="Новости", value="news"),
    discord.app_commands.Choice(name="Информация", value="information"),
])
async def publish_information(
    ctx, section: str, content: str = "",
    image: Optional[discord.Attachment] = None,
    text_file: Optional[discord.Attachment] = None,
):
    if not ctx.guild or not has_imperial_admin(ctx.author):
        return await ctx.reply("Публиковать официальную информацию могут только Император и уполномоченная роль.")
    try:
        message, part_count = await publish_info_section(
            ctx.guild, section, content, image, text_file
        )
    except (ValueError, RuntimeError, discord.HTTPException) as exc:
        return await ctx.reply(f"Не удалось обновить публикацию: {exc}")
    db.execute("INSERT INTO info_publication_events(guild_id,section,action,actor_id,message_id,created_at) VALUES(?,?,?,?,?,?)",
               (ctx.guild.id, section, "published_or_edited", ctx.author.id, message.id, now_iso()))
    db.commit()
    suffix = f" Публикация разбита на {part_count} последовательных сообщений." if part_count > 1 else ""
    await ctx.reply(f"✅ Публикация обновлена: {message.jump_url}.{suffix}")


@bot.hybrid_command(name="панель_медиа")
async def media_admin_panel(ctx):
    if not ctx.guild or not has_imperial_admin(ctx.author):
        return await ctx.reply("Панель медиа доступна только Императору и уполномоченной роли.", ephemeral=bool(getattr(ctx, "interaction", None)))
    rows = db.execute(
        "SELECT section,message_id,updated_at,status FROM info_publications WHERE guild_id=? AND section IN ('media','platforms') ORDER BY section",
        (ctx.guild.id,)
    ).fetchall()
    labels = {"media": "Официальная публикация медиа", "platforms": "Официальные площадки"}
    lines = [f"**{labels.get(r['section'], r['section'])}** — " + (f"сообщение `{r['message_id']}`" if r['message_id'] else "не опубликовано") + f" · статус: _{('опубликовано' if r['status'] == 'active' else 'снято вручную')}_" + (f" · обновлено `{r['updated_at'][:10]}`" if r['updated_at'] else "") for r in rows]
    if not lines:
        lines = ["Официальные публикации медиа пока не созданы."]
    embed = imperium_embed(
        title="🎞️ ПАНЕЛЬ ОФИЦИАЛЬНЫХ МЕДИА",
        description="\n".join(lines) + "\n\n**Создать или обновить публикацию:** `/опубликовать_информацию` → выбери раздел. Бот сам отправит текст в соответствующий канал. Изображение можно приложить с компьютера по желанию; длинный текст можно передать TXT-файлом UTF-8. Повторный вызов обновляет публикацию.\n**Снять публикацию:** `/снять_информацию`.",
        color=IMPERIUM_GOLD,
    )
    await ctx.reply(embed=embed, ephemeral=bool(getattr(ctx, "interaction", None)))


class ConfirmInfoUnpublishView(discord.ui.View):
    def __init__(self, guild_id: int, section: str, requester_id: int):
        super().__init__(timeout=90)
        self.guild_id = guild_id
        self.section = section
        self.requester_id = requester_id

    @discord.ui.button(label="Подтвердить снятие", style=discord.ButtonStyle.danger, emoji="🗑️")
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.requester_id:
            return await interaction.response.send_message("Подтвердить действие может только автор запроса.", ephemeral=True)
        if not interaction.guild or not has_imperial_admin(interaction.user):
            return await interaction.response.send_message("Недостаточно полномочий.", ephemeral=True)
        row = db.execute("SELECT channel_id,message_id,message_ids,status FROM info_publications WHERE guild_id=? AND section=?",
                         (self.guild_id, self.section)).fetchone()
        if not row or row["status"] != "active":
            return await interaction.response.edit_message(content="Активная публикация уже отсутствует.", embed=None, view=None)
        channel = interaction.guild.get_channel(row["channel_id"])
        if channel:
            try:
                ids = [int(value) for value in (row["message_ids"] or "").split(",") if value.strip()]
            except (TypeError, ValueError):
                ids = []
            if not ids and row["message_id"]:
                ids = [int(row["message_id"])]
            for message_id in ids:
                try:
                    await channel.get_partial_message(message_id).delete()
                except discord.NotFound:
                    pass
                except discord.HTTPException as exc:
                    return await interaction.response.send_message(f"Не удалось снять публикацию: {exc}", ephemeral=True)
        db.execute("UPDATE info_publications SET status='manual_removed',updated_at=? WHERE guild_id=? AND section=?",
                   (now_iso(), self.guild_id, self.section))
        db.execute("INSERT INTO info_publication_events(guild_id,section,action,actor_id,message_id,created_at) VALUES(?,?,?,?,?,?)",
                   (self.guild_id, self.section, "manual_removed", interaction.user.id, row["message_id"], now_iso()))
        db.commit()
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(content="Публикация снята вручную. Статус сохранён, автоматического повторного размещения не будет.", embed=None, view=self)
        await send_log(interaction.guild, LOG_STAFF_ACTIONS_ID,
                       f"Официальная публикация `{self.section}` вручную снята пользователем {interaction.user.mention}.")

    @discord.ui.button(label="Отмена", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.requester_id:
            return await interaction.response.send_message("Отменить действие может только автор запроса.", ephemeral=True)
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(content="Снятие публикации отменено.", embed=None, view=self)


@bot.hybrid_command(name="снять_информацию")
@discord.app_commands.choices(section=[
    discord.app_commands.Choice(name="Правила", value="rules"),
    discord.app_commands.Choice(name="Медиа", value="media"),
    discord.app_commands.Choice(name="Проекты", value="projects"),
    discord.app_commands.Choice(name="Официальные площадки", value="platforms"),
    discord.app_commands.Choice(name="Новости", value="news"),
    discord.app_commands.Choice(name="Информация", value="information"),
])
async def unpublish_information(ctx, section: str):
    if not ctx.guild or not has_imperial_admin(ctx.author):
        return await ctx.reply("Недостаточно полномочий.")
    row = db.execute("SELECT status FROM info_publications WHERE guild_id=? AND section=?", (ctx.guild.id, section)).fetchone()
    if not row or row["status"] != "active":
        return await ctx.reply("Активной публикации для этого раздела нет.")
    view = ConfirmInfoUnpublishView(ctx.guild.id, section, ctx.author.id)
    await ctx.reply(
        f"⚠️ Подтвердите снятие публикации «{INFO_CHANNELS[section][0]}». Сообщение будет удалено, а запись останется в истории.",
        view=view, ephemeral=bool(getattr(ctx, "interaction", None))
    )

class AllianceAdLinkView(discord.ui.View):
    def __init__(self, url):
        super().__init__(timeout=None)
        self.add_item(discord.ui.Button(label="Перейти на сервер", style=discord.ButtonStyle.link, url=url, emoji="🔗"))


def alliance_ad_embed(row):
    embed = imperium_embed(title=f"📢 {row['title']}", description=row["description"], color=IMPERIUM_GOLD)
    embed.add_field(name="Срок размещения до", value=row["expires_at"][:16].replace("T", " "), inline=False)
    embed.set_footer(text=f"Союзный вестник Империума • Публикация №{row['id']}")
    image_path = row["image_path"]
    if image_path and Path(image_path).is_file():
        embed.set_image(url=f"attachment://{Path(image_path).name}")
    return embed


async def send_alliance_ad(guild, row):
    channel = guild.get_channel(row["channel_id"])
    if not isinstance(channel, discord.TextChannel):
        return None
    embed = alliance_ad_embed(row)
    image_path = row["image_path"]
    file = discord.File(image_path, filename=Path(image_path).name) if image_path and Path(image_path).is_file() else None
    return await channel.send(embed=embed, view=AllianceAdLinkView(row["invite_url"]), file=file) if file else await channel.send(embed=embed, view=AllianceAdLinkView(row["invite_url"]))


@bot.hybrid_command(name="опубликовать_рекламу")
@discord.app_commands.rename(title="заголовок", description="текст", invite_url="ссылка", image="баннер")
@discord.app_commands.describe(title="Заголовок рекламного сообщения", description="Текст публикации", invite_url="Ссылка для перехода", image="Необязательное изображение")
async def publish_or_update_advertisement(ctx, title: str, description: str, invite_url: str, image: Optional[discord.Attachment] = None):
    """Создать основной рекламный пост или отредактировать уже опубликованный."""
    if not ctx.guild or not has_imperial_admin(ctx.author):
        return await ctx.reply("Публиковать рекламу могут только Император и уполномоченная роль.")
    if not invite_url.strip().startswith("https://"):
        return await ctx.reply("Ссылка должна начинаться с https://.")
    channel = ctx.guild.get_channel(ALLIANCE_BULLETIN_CHANNEL_ID)
    if not isinstance(channel, discord.TextChannel):
        return await ctx.reply("Канал союзного вестника не найден или недоступен.")
    existing = db.execute("SELECT * FROM advertising_publications WHERE guild_id=?", (ctx.guild.id,)).fetchone()
    image_path = existing["image_path"] if existing else None
    if image:
        try:
            image_path = await save_attachment(image, f"main_ad_{ctx.guild.id}")
        except ValueError as exc:
            return await ctx.reply(str(exc))
    embed = imperium_embed(title=f"📢 {title[:240]}", description=description[:3500], color=IMPERIUM_GOLD)
    embed.set_footer(text="Союзный вестник Империума")
    file = discord.File(image_path, filename=Path(image_path).name) if image_path and Path(image_path).is_file() else None
    if file:
        embed.set_image(url=f"attachment://{Path(image_path).name}")
    view = AllianceAdLinkView(invite_url.strip())
    message = None
    if existing and existing["message_id"]:
        try:
            message = await channel.fetch_message(existing["message_id"])
            await message.edit(content=None, embed=embed, view=view, attachments=([file] if file else []))
        except discord.NotFound:
            message = None
        except discord.Forbidden:
            return await ctx.reply("Нет прав на редактирование прежней рекламной публикации.")
        except discord.HTTPException as exc:
            return await ctx.reply(f"Не удалось обновить рекламную публикацию: {exc}")
    if message is None:
        try:
            message = await channel.send(embed=embed, view=view, file=file) if file else await channel.send(embed=embed, view=view)
        except (discord.Forbidden, discord.HTTPException) as exc:
            return await ctx.reply(f"Не удалось отправить рекламную публикацию: {exc}")
    db.execute("INSERT INTO advertising_publications(guild_id,channel_id,message_id,title,description,invite_url,image_path,updated_at,updated_by) VALUES(?,?,?,?,?,?,?,?,?) "
               "ON CONFLICT(guild_id) DO UPDATE SET channel_id=excluded.channel_id,message_id=excluded.message_id,title=excluded.title,description=excluded.description,invite_url=excluded.invite_url,image_path=excluded.image_path,updated_at=excluded.updated_at,updated_by=excluded.updated_by",
               (ctx.guild.id, channel.id, message.id, title[:240], description[:3500], invite_url.strip(), image_path, now_iso(), ctx.author.id))
    db.commit()
    action = "обновлена" if existing and existing["message_id"] == message.id else "опубликована"
    await ctx.reply(f"✅ Рекламная публикация {action}: {message.jump_url}")


@bot.hybrid_command(name="панель_союзников")
async def alliance_admin_panel(ctx):
    if not ctx.guild or not has_imperial_admin(ctx.author):
        return await ctx.reply("Панель доступна только Императору и уполномоченной роли.", ephemeral=bool(getattr(ctx, "interaction", None)))
    rows = db.execute("SELECT id,title,expires_at,status FROM alliance_ads WHERE guild_id=? ORDER BY id DESC LIMIT 25", (ctx.guild.id,)).fetchall()
    status_labels = {"active": "активна", "manual_removed": "снята вручную", "expired": "срок истёк", "failed": "ошибка публикации"}
    lines = [f"**№{r['id']}** — {r['title']} · до `{r['expires_at'][:10]}` · _{status_labels.get(r['status'], r['status'])}_" for r in rows]
    embed = imperium_embed(title="📢 Панель союзного вестника", description=("\n".join(lines) if lines else "Активных публикаций пока нет.") + "\n\nСоздание: `/создать_союзную_рекламу`\nИзменение: `/изменить_союзную_рекламу`\nСнятие: `/снять_союзную_рекламу`\nКонтактный пост: `/контакты_сотрудничества`", color=IMPERIUM_GOLD)
    await ctx.reply(embed=embed, ephemeral=bool(getattr(ctx, "interaction", None)))


@bot.hybrid_command(name="создать_союзную_рекламу")
@discord.app_commands.describe(title="Название сервера", description="Краткое описание", invite_url="Ссылка-приглашение", duration="Срок размещения", image="Необязательный баннер")
@discord.app_commands.choices(duration=[discord.app_commands.Choice(name="24 часа", value="24"), discord.app_commands.Choice(name="7 дней", value="168")])
@discord.app_commands.rename(title="название", description="описание", invite_url="ссылка_приглашения", duration="срок", image="изображение")
async def create_alliance_ad(ctx, title: str, description: str, invite_url: str, duration: str, image: Optional[discord.Attachment] = None):
    if not ctx.guild or not has_imperial_admin(ctx.author):
        return await ctx.reply("Создавать публикации могут только Император и уполномоченная роль.")
    if not re.match(r"^https://", invite_url.strip(), re.I):
        return await ctx.reply("Укажите действующую HTTPS-ссылку приглашения.")
    duplicate = db.execute(
        "SELECT id,title FROM alliance_ads WHERE guild_id=? AND invite_url=? AND status='active'",
        (ctx.guild.id, invite_url.strip())
    ).fetchone()
    if duplicate:
        return await ctx.reply(f"Такая ссылка уже размещена в активной публикации №{duplicate['id']} — **{duplicate['title']}**. Отредактируйте существующую запись вместо создания дубля.")
    channel = ctx.guild.get_channel(ALLIANCE_BULLETIN_CHANNEL_ID)
    if not isinstance(channel, discord.TextChannel):
        return await ctx.reply("Канал союзного вестника не найден.")
    image_path = None
    if image:
        try:
            image_path = await save_attachment(image, f"alliance_{ctx.guild.id}_{int(datetime.now().timestamp())}")
        except ValueError as exc:
            return await ctx.reply(str(exc))
    now = datetime.now(timezone.utc)
    expires = now + timedelta(hours=int(duration))
    cur = db.execute("INSERT INTO alliance_ads(guild_id,title,description,invite_url,image_path,channel_id,expires_at,next_bump_at,status,created_by,created_at) VALUES(?,?,?,?,?,?,?,?, 'active',?,?)",
                     (ctx.guild.id, title[:180], description[:2500], invite_url.strip(), image_path, channel.id, expires.isoformat(), (now + timedelta(days=1)).isoformat(), ctx.author.id, now.isoformat()))
    ad_id = cur.lastrowid
    db.commit()
    row = db.execute("SELECT * FROM alliance_ads WHERE id=?", (ad_id,)).fetchone()
    try:
        message = await send_alliance_ad(ctx.guild, row)
        if message is None:
            raise RuntimeError("Канал союзного вестника недоступен.")
    except (discord.HTTPException, RuntimeError) as exc:
        db.execute("UPDATE alliance_ads SET status='failed' WHERE id=?", (ad_id,)); db.commit()
        return await ctx.reply(f"Запись создана в базе, но публикация не отправлена: {exc}")
    db.execute("UPDATE alliance_ads SET message_id=? WHERE id=?", (message.id, ad_id))
    db.execute("INSERT INTO alliance_ad_events(ad_id,guild_id,action,actor_id,message_id,created_at) VALUES(?,?,?,?,?,?)",
               (ad_id, ctx.guild.id, "created", ctx.author.id, message.id, now_iso()))
    db.commit()
    await ctx.reply(f"✅ Союзная публикация №{ad_id} размещена: {message.jump_url}")


@bot.hybrid_command(name="изменить_союзную_рекламу")
@discord.app_commands.rename(ad_id="номер_публикации", title="название", description="описание", invite_url="ссылка_приглашения", duration="срок", image="изображение")
@discord.app_commands.choices(duration=[discord.app_commands.Choice(name="24 часа", value="24"), discord.app_commands.Choice(name="7 дней", value="168")])
async def edit_alliance_ad(ctx, ad_id: int, title: str, description: str, invite_url: str, duration: str, image: Optional[discord.Attachment] = None):
    if not ctx.guild or not has_imperial_admin(ctx.author):
        return await ctx.reply("Недостаточно полномочий.")
    row = db.execute("SELECT * FROM alliance_ads WHERE id=? AND guild_id=? AND status='active'", (ad_id, ctx.guild.id)).fetchone()
    if not row:
        return await ctx.reply("Активная публикация с таким номером не найдена.")
    if not invite_url.startswith("https://"):
        return await ctx.reply("Ссылка должна начинаться с https://")
    image_path = row["image_path"]
    if image:
        try:
            image_path = await save_attachment(image, f"alliance_{ctx.guild.id}_{ad_id}")
        except ValueError as exc:
            return await ctx.reply(str(exc))
    now = datetime.now(timezone.utc)
    expires = now + timedelta(hours=int(duration))
    db.execute("UPDATE alliance_ads SET title=?,description=?,invite_url=?,image_path=?,expires_at=?,next_bump_at=? WHERE id=?",
               (title[:180], description[:2500], invite_url, image_path, expires.isoformat(), (now + timedelta(days=1)).isoformat(), ad_id))
    db.commit()
    updated = db.execute("SELECT * FROM alliance_ads WHERE id=?", (ad_id,)).fetchone()
    channel = ctx.guild.get_channel(updated["channel_id"])
    old_message = None
    if channel and updated["message_id"]:
        try:
            old_message = await channel.fetch_message(updated["message_id"])
        except discord.NotFound:
            old_message = None
    if old_message:
        embed = alliance_ad_embed(updated)
        image_path = updated["image_path"]
        file = discord.File(image_path, filename=Path(image_path).name) if image_path and Path(image_path).is_file() else None
        message = await old_message.edit(
            embed=embed,
            view=AllianceAdLinkView(updated["invite_url"]),
            attachments=[file] if file else [],
        )
    else:
        message = await send_alliance_ad(ctx.guild, updated)
        if message is None:
            return await ctx.reply("Канал союзного вестника недоступен; публикация сохранена в базе и будет восстановлена после проверки канала.")
    db.execute("UPDATE alliance_ads SET message_id=? WHERE id=?", (message.id, ad_id))
    db.execute("INSERT INTO alliance_ad_events(ad_id,guild_id,action,actor_id,message_id,created_at) VALUES(?,?,?,?,?,?)",
               (ad_id, ctx.guild.id, "edited", ctx.author.id, message.id, now_iso()))
    db.commit()
    await ctx.reply(f"✅ Публикация №{ad_id} обновлена: {message.jump_url}")


class ConfirmAllianceUnpublishView(discord.ui.View):
    def __init__(self, guild_id: int, ad_id: int, requester_id: int):
        super().__init__(timeout=90)
        self.guild_id = guild_id
        self.ad_id = ad_id
        self.requester_id = requester_id

    @discord.ui.button(label="Подтвердить снятие", style=discord.ButtonStyle.danger, emoji="🗑️")
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.requester_id:
            return await interaction.response.send_message("Подтвердить действие может только автор запроса.", ephemeral=True)
        if not interaction.guild or not has_imperial_admin(interaction.user):
            return await interaction.response.send_message("Недостаточно полномочий.", ephemeral=True)
        row = db.execute("SELECT * FROM alliance_ads WHERE id=? AND guild_id=? AND status='active'",
                         (self.ad_id, self.guild_id)).fetchone()
        if not row:
            return await interaction.response.edit_message(content="Активная публикация уже отсутствует.", embed=None, view=None)
        channel = interaction.guild.get_channel(row["channel_id"])
        if channel and row["message_id"]:
            try:
                await (await channel.fetch_message(row["message_id"])).delete()
            except discord.NotFound:
                pass
            except discord.HTTPException as exc:
                return await interaction.response.send_message(f"Не удалось удалить сообщение: {exc}", ephemeral=True)
        db.execute("UPDATE alliance_ads SET status='manual_removed' WHERE id=?", (self.ad_id,))
        db.execute("INSERT INTO alliance_ad_events(ad_id,guild_id,action,actor_id,message_id,created_at) VALUES(?,?,?,?,?,?)",
                   (self.ad_id, self.guild_id, "manual_removed", interaction.user.id, row["message_id"], now_iso()))
        db.commit()
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(content=f"Публикация №{self.ad_id} снята вручную. Она не будет восстановлена автоматически.", embed=None, view=self)
        await send_log(interaction.guild, LOG_STAFF_ACTIONS_ID,
                       f"Союзная публикация №{self.ad_id} снята пользователем {interaction.user.mention}.")

    @discord.ui.button(label="Отмена", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.requester_id:
            return await interaction.response.send_message("Отменить действие может только автор запроса.", ephemeral=True)
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(content="Снятие союзной публикации отменено.", embed=None, view=self)


@bot.hybrid_command(name="снять_союзную_рекламу")
@discord.app_commands.rename(ad_id="номер_публикации")
async def unpublish_alliance_ad(ctx, ad_id: int):
    if not ctx.guild or not has_imperial_admin(ctx.author):
        return await ctx.reply("Недостаточно полномочий.")
    row = db.execute("SELECT title FROM alliance_ads WHERE id=? AND guild_id=? AND status='active'", (ad_id, ctx.guild.id)).fetchone()
    if not row:
        return await ctx.reply("Активная публикация не найдена.")
    view = ConfirmAllianceUnpublishView(ctx.guild.id, ad_id, ctx.author.id)
    await ctx.reply(
        f"⚠️ Подтвердите снятие союзной публикации №{ad_id} — **{row['title']}**.",
        view=view, ephemeral=bool(getattr(ctx, "interaction", None))
    )

@bot.hybrid_command(name="контакты_сотрудничества")
@discord.app_commands.rename(content="текст", image="изображение")
async def publish_alliance_contacts(ctx, content: str, image: Optional[discord.Attachment] = None):
    if not ctx.guild or not has_imperial_admin(ctx.author):
        return await ctx.reply("Изменять контактную публикацию могут только Император и уполномоченная роль.")
    channel = ctx.guild.get_channel(ALLIANCE_BULLETIN_CHANNEL_ID)
    if not isinstance(channel, discord.TextChannel):
        return await ctx.reply("Канал союзного вестника не найден.")
    row = db.execute("SELECT * FROM alliance_contacts WHERE guild_id=?", (ctx.guild.id,)).fetchone()
    image_path = row["image_path"] if row else None
    if image:
        try: image_path = await save_attachment(image, f"alliance_contacts_{ctx.guild.id}")
        except ValueError as exc: return await ctx.reply(str(exc))
    embed = imperium_embed(title="🤝 ИМПЕРИУМ МАЙНКРАФТУС • ОТКРЫТЫ К СОТРУДНИЧЕСТВУ", description=content[:4000], color=IMPERIUM_GOLD)
    embed.set_footer(text="Для рекламы и сотрудничества напишите представителям в личные сообщения.")
    file = None
    if image_path and Path(image_path).is_file():
        filename = Path(image_path).name; embed.set_image(url=f"attachment://{filename}"); file = discord.File(image_path, filename=filename)
    old_message = None
    if row and row["message_id"]:
        try: old_message = await channel.fetch_message(row["message_id"])
        except discord.NotFound: pass
    if old_message:
        await old_message.edit(embed=embed, attachments=[file] if file else [], view=None)
        message = old_message
    else:
        message = await channel.send(embed=embed, file=file) if file else await channel.send(embed=embed)
    db.execute("INSERT INTO alliance_contacts(guild_id,channel_id,message_id,content,image_path,updated_at) VALUES(?,?,?,?,?,?) "
               "ON CONFLICT(guild_id) DO UPDATE SET channel_id=excluded.channel_id,message_id=excluded.message_id,content=excluded.content,image_path=excluded.image_path,updated_at=excluded.updated_at",
               (ctx.guild.id, channel.id, message.id, content, image_path, now_iso()))
    db.commit()
    await ctx.reply(f"✅ Контактная публикация обновлена: {message.jump_url}")


@tasks.loop(minutes=15)
async def alliance_ad_maintenance():
    now = datetime.now(timezone.utc)
    rows = db.execute("SELECT * FROM alliance_ads WHERE status='active'").fetchall()
    for row in rows:
        guild = bot.get_guild(row["guild_id"])
        if guild is None:
            continue
        try:
            expires = datetime.fromisoformat(row["expires_at"])
            if expires <= now:
                channel = guild.get_channel(row["channel_id"])
                if channel and row["message_id"]:
                    try: await (await channel.fetch_message(row["message_id"])).delete()
                    except discord.NotFound: pass
                db.execute("UPDATE alliance_ads SET status='expired' WHERE id=?", (row["id"]))
                db.execute("INSERT INTO alliance_ad_events(ad_id,guild_id,action,actor_id,message_id,created_at) VALUES(?,?,?,?,?,?)",
                           (row["id"], row["guild_id"], "expired", None, row["message_id"], now_iso()))
                db.commit()
                continue
            bump = datetime.fromisoformat(row["next_bump_at"])
            if bump <= now:
                channel = guild.get_channel(row["channel_id"])
                if channel and row["message_id"]:
                    try: await (await channel.fetch_message(row["message_id"])).delete()
                    except discord.NotFound: pass
                fresh = await send_alliance_ad(guild, row)
                if fresh:
                    db.execute("UPDATE alliance_ads SET message_id=?,next_bump_at=? WHERE id=?",
                               (fresh.id, (now + timedelta(days=1)).isoformat(), row["id"]))
                    db.execute("INSERT INTO alliance_ad_events(ad_id,guild_id,action,actor_id,message_id,created_at) VALUES(?,?,?,?,?,?)",
                               (row["id"], row["guild_id"], "bumped", None, fresh.id, now_iso()))
                    db.commit()
        except (ValueError, discord.Forbidden, discord.HTTPException) as exc:
            print(f"[ALLIANCE ADS] Ошибка публикации №{row['id']}: {exc!r}")



# ----------------------------- XP / LEVELS ----------------------------

xp_last = {}

@bot.event
async def on_member_join(member):
    role = member.guild.get_role(NEWCOMER_ROLE_ID)
    newcomer_applied = False
    if role and not member.bot:
        try:
            await member.add_roles(role, reason="Автоматическая роль новичка")
            newcomer_applied = True
        except (discord.Forbidden, discord.HTTPException) as exc:
            print(f"[NEWCOMER] Не удалось выдать роль новичка участнику {member.id}: {exc!r}")
    channel = member.guild.get_channel(WELCOME_CHANNEL_ID)
    joined_stamp = (member.joined_at or datetime.now(timezone.utc)).isoformat()
    db.execute("INSERT OR IGNORE INTO member_stats(guild_id,user_id,joined_at,message_count) VALUES(?,?,?,0)",
               (member.guild.id, member.id, joined_stamp))
    # add_roles() may not refresh the cached Member.roles immediately; trust the
    # successful API response and record the newcomer now, not on next restart.
    if newcomer_applied:
        db.execute("INSERT OR IGNORE INTO newcomer_entries(guild_id,user_id,joined_at) VALUES(?,?,?)",
                   (member.guild.id, member.id, joined_stamp))
        xp_top_pending_guilds.add(member.guild.id)
    db.commit()
    if channel:
        welcome = imperium_embed(
            title="⚜️ Добро пожаловать в Империум",
            description=(
                f"**{member.mention}**, рады приветствовать тебя в **Империум Майнкрафтус**.\n"
                "Ознакомься с законами, прояви уважение к участникам и найди своё место в нашем сообществе.\n\n"
                "*ЕДИНСТВО • ВЕРНОСТЬ • ЧЕСТЬ*"
            ),
            color=IMPERIUM_GOLD,
            timestamp=datetime.now(timezone.utc),
        )
        if member.guild.icon:
            welcome.set_author(name="ИМПЕРИУМ МАЙНКРАФТУС", icon_url=member.guild.icon.url)
        else:
            welcome.set_author(name="ИМПЕРИУМ МАЙНКРАФТУС")
        welcome.set_thumbnail(url=member.display_avatar.url)
        # Отдельная картинка приветствия. Изображение панели заявок/тикетов не затрагивается.
        welcome_banner_path = Path(get_setting("banner_welcome", str(Path(__file__).resolve().parent / WELCOME_BANNER_FILENAME)))
        if welcome_banner_path.is_file():
            welcome_filename = welcome_banner_path.name
            welcome.set_image(url=f"attachment://{welcome_filename}")
            welcome_file = discord.File(str(welcome_banner_path), filename=welcome_filename)
            await channel.send(embed=welcome, file=welcome_file)
        else:
            print(f"[WELCOME] Не найден файл баннера приветствия: {welcome_banner_path}")
            await channel.send(embed=welcome)
    try:
        await update_server_counters(member.guild)
    except (discord.Forbidden, discord.HTTPException, sqlite3.Error) as exc:
        print(f"[COUNTERS] Не удалось обновить число участников после входа: {exc!r}")


@bot.event
async def on_member_remove(member):
    """Публикует уведомление, когда участник действительно покидает сервер."""
    left_at = datetime.now(timezone.utc)
    joined_at = member.joined_at
    db.execute("DELETE FROM newcomer_entries WHERE guild_id=? AND user_id=?", (member.guild.id, member.id))
    xp_top_pending_guilds.add(member.guild.id)
    db.execute(
        "INSERT INTO member_departures(guild_id,user_id,username,joined_at,left_at) VALUES(?,?,?,?,?)",
        (member.guild.id, member.id, str(member), joined_at.isoformat() if joined_at else None, left_at.isoformat())
    )
    db.commit()
    try:
        await update_server_counters(member.guild)
    except (discord.Forbidden, discord.HTTPException, sqlite3.Error) as exc:
        print(f"[COUNTERS] Не удалось обновить число участников после выхода: {exc!r}")

    channel = member.guild.get_channel(FAREWELL_CHANNEL_ID)
    if channel is None:
        return

    total_left = db.execute(
        "SELECT COUNT(*) AS total FROM member_departures WHERE guild_id=?",
        (member.guild.id,)
    ).fetchone()["total"]

    embed = imperium_embed(
        title="👋 Участник покинул Империум",
        description=f"**{discord.utils.escape_markdown(member.display_name)}** покинул сервер.",
        color=discord.Color.dark_grey(),
        timestamp=left_at
    )
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.add_field(name="Дата вступления", value=discord.utils.format_dt(joined_at, style="D") if joined_at else "Неизвестна", inline=True)
    embed.add_field(name="Дата выхода", value=discord.utils.format_dt(left_at, style="D"), inline=True)
    embed.add_field(name="Всего выходов", value=str(total_left), inline=True)
    embed.set_footer(text=f"Участник ID: {member.id}")
    try:
        await channel.send(embed=embed)
    except (discord.Forbidden, discord.HTTPException) as exc:
        print(f"Не удалось отправить прощание для {member.id}: {exc}")


@bot.event
async def on_message_without_commands(message):
    pass


@bot.listen("on_message")
async def xp_message_listener(message):
    if not message.guild or message.author.bot or not isinstance(message.author, discord.Member):
        return
    if len(message.content.strip()) < 3:
        return

    joined_at = (message.author.joined_at or datetime.now(timezone.utc)).isoformat()
    is_newcomer = newcomer_only(message.author)
    day = datetime.now(timezone.utc).date().isoformat()
    item = (message.guild.id, message.author.id, joined_at, is_newcomer, day)
    try:
        xp_message_queue.put_nowait(item)
    except asyncio.QueueFull:
        # Under extreme load, preserve the event by applying it immediately rather
        # than silently dropping XP. This path should be exceptional and logged.
        print("WARNING: XP queue is full; processing one message synchronously.")
        await process_xp_batch([item])


async def process_xp_batch(batch):
    """Apply a batch of message counters and XP changes in one SQLite transaction."""
    grouped = {}
    for guild_id, user_id, joined_at, is_newcomer, day in batch:
        key = (guild_id, user_id, joined_at, is_newcomer, day)
        grouped[key] = grouped.get(key, 0) + 1

    awarded_guilds = set()
    try:
        for (guild_id, user_id, joined_at, is_newcomer, day), count in grouped.items():
            db.execute(
                "INSERT OR IGNORE INTO member_stats(guild_id,user_id,joined_at,message_count) VALUES(?,?,?,0)",
                (guild_id, user_id, joined_at)
            )
            db.execute(
                "UPDATE member_stats SET message_count=message_count+? WHERE guild_id=? AND user_id=?",
                (count, guild_id, user_id)
            )

            if not is_newcomer:
                continue

            db.execute(
                "INSERT OR IGNORE INTO xp_daily(guild_id,user_id,day,messages,quests_claimed) VALUES(?,?,?,0,'')",
                (guild_id, user_id, day)
            )
            daily = db.execute(
                "SELECT messages,quests_claimed FROM xp_daily WHERE guild_id=? AND user_id=? AND day=?",
                (guild_id, user_id, day)
            ).fetchone()
            old_messages = int(daily["messages"])
            new_messages = old_messages + count
            awarded = (new_messages // 5 - old_messages // 5) * XP_PER_5_MESSAGES
            claimed = set(filter(None, (daily["quests_claimed"] or "").split(",")))

            for threshold, reward, _label in DAILY_QUESTS:
                threshold_key = str(threshold)
                if old_messages < threshold <= new_messages and threshold_key not in claimed:
                    claimed.add(threshold_key)
                    awarded += reward

            db.execute(
                "UPDATE xp_daily SET messages=?,quests_claimed=? WHERE guild_id=? AND user_id=? AND day=?",
                (new_messages, ",".join(sorted(claimed)), guild_id, user_id, day)
            )

            if awarded:
                old_xp = db.execute(
                    "SELECT points FROM xp WHERE guild_id=? AND user_id=?",
                    (guild_id, user_id)
                ).fetchone()
                points = (int(old_xp["points"]) if old_xp else 0) + awarded
                level = int((points / 100) ** 0.5)
                db.execute(
                    "INSERT INTO xp(guild_id,user_id,points,level,updated_at) VALUES(?,?,?,?,?) "
                    "ON CONFLICT(guild_id,user_id) DO UPDATE SET points=excluded.points,level=excluded.level,updated_at=excluded.updated_at",
                    (guild_id, user_id, points, level, now_iso())
                )
                awarded_guilds.add(guild_id)
        db.commit()
    except Exception:
        db.rollback()
        raise

    # Do not edit the public leaderboard for every XP award. A separate task
    # refreshes each affected guild at most once per minute.
    xp_top_pending_guilds.update(awarded_guilds)


async def xp_queue_worker():
    while not bot.is_closed():
        first = await xp_message_queue.get()
        batch = [first]
        await asyncio.sleep(1.0)  # gather a short burst into one DB transaction
        while len(batch) < XP_BATCH_MAXSIZE:
            try:
                batch.append(xp_message_queue.get_nowait())
            except asyncio.QueueEmpty:
                break
        try:
            await process_xp_batch(batch)
        except Exception:
            traceback.print_exc()
            # Retry once through the queue; don't discard earned-message events.
            for item in batch:
                await xp_message_queue.put(item)
            await asyncio.sleep(2)
        finally:
            for _ in batch:
                xp_message_queue.task_done()


@tasks.loop(seconds=60)
async def refresh_xp_leaderboards():
    pending = list(xp_top_pending_guilds)
    for guild_id in pending:
        guild = bot.get_guild(guild_id)
        if guild is None:
            xp_top_pending_guilds.discard(guild_id)
            continue
        await publish_xp_top(guild)
        xp_top_pending_guilds.discard(guild_id)
        await asyncio.sleep(0.5)


@bot.hybrid_command(name="уровень")
@discord.app_commands.rename(member="участник")
async def level_command(ctx, member: Optional[discord.Member] = None):
    if ctx.guild and ctx.channel.id != MY_LEVEL_CHANNEL_ID:
        return await ctx.reply(f"Команда `/уровень` доступна только в <#{MY_LEVEL_CHANNEL_ID}>.", delete_after=12)
    member = member or ctx.author
    row = db.execute("SELECT points,level FROM xp WHERE guild_id=? AND user_id=?", (ctx.guild.id, member.id)).fetchone()
    await ctx.reply(f"Уровень {member.mention}: **{row['level'] if row else 0}** • Опыт: **{row['points'] if row else 0}**")

@bot.hybrid_command(name="топ_новичков")
async def newcomer_top(ctx):
    await publish_xp_top(ctx.guild)
    await ctx.reply(f"Рейтинг новичков опубликован в <#{NEWCOMER_TOP_CHANNEL_ID}>.")

@bot.hybrid_command(name="ежедневные_задания")
async def daily_quests(ctx):
    day=datetime.now(timezone.utc).date().isoformat()
    row=db.execute("SELECT messages,quests_claimed FROM xp_daily WHERE guild_id=? AND user_id=? AND day=?",(ctx.guild.id,ctx.author.id,day)).fetchone()
    count=row["messages"] if row else 0
    claimed=set(filter(None,(row["quests_claimed"] if row else "").split(",")))
    lines=[]
    for threshold,reward,label in DAILY_QUESTS:
        status="<:done:> Выполнено" if str(threshold) in claimed else f"{min(count,threshold)}/{threshold} сообщений"
        lines.append(f"• **{label}** — {reward} XP · {status}")
    embed=imperium_embed(title="📜 Ежедневные квесты",description="\n".join(lines),color=IMPERIUM_GOLD)
    embed.set_footer(text="Квесты обновляются ежедневно • XP начисляется автоматически")
    await ctx.reply(embed=embed)


@bot.hybrid_command(name="настроить_опыт")
@discord.app_commands.rename(member="участник", amount="количество")
@is_staff()
async def set_xp(ctx, member: discord.Member, amount: int):
    if amount < 0 or amount > 1_000_000:
        return await ctx.reply("Количество опыта должно быть от 0 до 1 000 000.")
    level = int((amount / 100) ** 0.5)
    db.execute("INSERT INTO xp(guild_id,user_id,points,level,updated_at) VALUES(?,?,?,?,?) "
               "ON CONFLICT(guild_id,user_id) DO UPDATE SET points=excluded.points,level=excluded.level,updated_at=excluded.updated_at",
               (ctx.guild.id, member.id, amount, level, now_iso()))
    db.commit()
    await ctx.reply(f"Опыт {member.mention} установлен: {amount}.")


# ----------------------------- EVENTS / SUGGESTIONS / POLLS ----------

@bot.hybrid_command(name="создать_событие")
@discord.app_commands.rename(date="дата", time="время", title="название")
@is_staff()
async def create_event(ctx, date: str, time: str, *, title: str):
    try:
        parsed = datetime.strptime(f"{date} {time}", "%d.%m.%Y %H:%M")
    except ValueError:
        return await ctx.reply("Формат даты: `/создать_событие 25.12.2026 18:30 Название`")
    channel = ctx.guild.get_channel(SCHEDULE_CHANNEL_ID)
    if not channel:
        return await ctx.reply("Канал расписания не найден.")
    cur = db.execute("INSERT INTO events(guild_id,creator_id,title,event_time) VALUES(?,?,?,?)",
                     (ctx.guild.id, ctx.author.id, title, parsed.isoformat()))
    db.commit()
    embed = imperium_embed(title=f"📅 Событие #{cur.lastrowid}: {title}",
                          description=f"Дата и время: **{parsed.strftime('%d.%m.%Y %H:%M')}**")
    msg = await channel.send(embed=embed, view=EventSignupView(cur.lastrowid))
    db.execute("UPDATE events SET message_id=? WHERE id=?", (msg.id, cur.lastrowid))
    db.commit()
    await ctx.reply(f"Событие #{cur.lastrowid} опубликовано.")

@bot.hybrid_command(name="закрыть_событие")
@discord.app_commands.rename(event_id="номер_события")
@is_staff()
async def close_event(ctx, event_id: int):
    cur = db.execute("UPDATE events SET status='closed' WHERE id=? AND guild_id=? AND status='open'",
                     (event_id, ctx.guild.id))
    db.commit()
    await ctx.reply("Событие закрыто." if cur.rowcount else "Открытое событие не найдено.")

@bot.hybrid_command(name="создать_турнир")
@discord.app_commands.rename(tournament_number="номер_турнира", title="название")
@is_staff()
async def create_tournament(ctx, tournament_number: int, *, title: str):
    if tournament_number < 1: return await ctx.reply("Номер турнира должен быть положительным числом.")
    exists=db.execute("SELECT id FROM tournaments WHERE guild_id=? AND public_number=?",(ctx.guild.id,tournament_number)).fetchone()
    if exists: return await ctx.reply("Такой номер турнира уже используется.")
    cur=db.execute("INSERT INTO tournaments(guild_id,creator_id,title,public_number) VALUES(?,?,?,?)",(ctx.guild.id,ctx.author.id,title,tournament_number)); db.commit()
    channel=ctx.guild.get_channel(TOURNAMENTS_CHANNEL_ID)
    if not channel: return await ctx.reply("Канал турниров не найден.")
    embed=imperium_embed(title=f"🏅 Турнир №{tournament_number}",description=f"**{title}**\n\nОрганизатор: {ctx.author.mention}\nСтатус: 🟢 Регистрация открыта",color=IMPERIUM_GOLD)
    embed.set_footer(text="Империум Майнкрафтус • Турниры")
    msg=await channel.send(embed=embed)
    db.execute("UPDATE tournaments SET message_id=? WHERE id=?",(msg.id,cur.lastrowid)); db.commit()
    await ctx.reply(f"Турнир №{tournament_number} создан и опубликован.")

@bot.hybrid_command(name="закрыть_турнир")
@discord.app_commands.rename(tournament_number="номер_турнира")
@is_staff()
async def close_tournament(ctx, tournament_number: int):
    row=db.execute("SELECT * FROM tournaments WHERE guild_id=? AND public_number=? AND status='open'",(ctx.guild.id,tournament_number)).fetchone()
    if not row: return await ctx.reply("Открытый турнир с таким номером не найден.")
    db.execute("UPDATE tournaments SET status='closed' WHERE id=?",(row["id"],)); db.commit()
    await ctx.reply(f"Турнир №{tournament_number} закрыт. Теперь назначьте победителя: `/tournament_winner {tournament_number} @участник`.")

@bot.hybrid_command(name="победитель_турнира")
@discord.app_commands.rename(tournament_number="номер_турнира", member="участник")
@is_staff()
async def tournament_winner(ctx, tournament_number: int, member: discord.Member):
    row=db.execute("SELECT * FROM tournaments WHERE guild_id=? AND public_number=?",(ctx.guild.id,tournament_number)).fetchone()
    if not row: return await ctx.reply("Турнир с таким номером не найден.")
    db.execute("UPDATE tournaments SET winner_id=?,status='closed' WHERE id=?",(member.id,row["id"])); db.commit()
    channel=ctx.guild.get_channel(TOURNAMENTS_CHANNEL_ID)
    published=False
    if channel and row["message_id"]:
        try:
            msg=await channel.fetch_message(row["message_id"])
            embed=msg.embeds[0] if msg.embeds else imperium_embed(title=f"🏅 Турнир №{tournament_number}")
            embed.color=discord.Color.green(); embed.add_field(name="🏆 Победитель",value=member.mention,inline=False); embed.add_field(name="Статус",value="Завершён",inline=True)
            await msg.edit(embed=embed); published=True
        except (discord.NotFound,discord.Forbidden,discord.HTTPException): pass
    if channel and not published:
        await channel.send(embed=imperium_embed(title=f"🏆 Итоги турнира №{tournament_number}",description=f"Победитель: {member.mention}\n**{row['title']}**",color=discord.Color.green()))
        published=True
    await ctx.reply(f"Победитель турнира №{tournament_number}: {member.mention}. Итог опубликован в канале турниров.")


@bot.hybrid_command(name="предложение")
@discord.app_commands.rename(text="текст")
async def suggestion(ctx, *, text: str):
    cur = db.execute("INSERT INTO suggestions(guild_id,user_id,text) VALUES(?,?,?)",
                     (ctx.guild.id, ctx.author.id, text))
    db.commit()
    channel = ctx.guild.get_channel(SUGGESTIONS_CHANNEL_ID)
    if channel:
        embed = imperium_embed(title=f"💡 Предложение #{cur.lastrowid}", description=text[:4000], color=discord.Color.blue())
        embed.set_author(name=f"Автор: {ctx.author.display_name}")
        embed.set_footer(text="Империум Майнкрафтус • Предложения")
        msg=await channel.send(embed=embed)
        db.execute("UPDATE suggestions SET message_id=? WHERE id=?",(msg.id,cur.lastrowid)); db.commit()
    await ctx.reply(f"Предложение #{cur.lastrowid} отправлено.")

@bot.hybrid_command(name="решение_по_предложению")
@discord.app_commands.rename(suggestion_id="номер_предложения", decision="решение")
@is_staff()
async def suggestion_decision(ctx, suggestion_id: int, decision: str):
    if decision not in {"принято", "отклонено"}:
        return await ctx.reply("Укажите `принято` или `отклонено`.")
    row=db.execute("SELECT * FROM suggestions WHERE id=? AND guild_id=?",(suggestion_id,ctx.guild.id)).fetchone()
    if not row: return await ctx.reply("Предложение не найдено.")
    db.execute("UPDATE suggestions SET status=? WHERE id=? AND guild_id=?",(decision,suggestion_id,ctx.guild.id)); db.commit()
    channel=ctx.guild.get_channel(SUGGESTIONS_CHANNEL_ID)
    if channel and row["message_id"]:
        try:
            msg=await channel.fetch_message(row["message_id"]); embed=msg.embeds[0] if msg.embeds else imperium_embed(title=f"Предложение #{suggestion_id}")
            embed.add_field(name="Решение",value="✅ Принято" if decision=="принято" else "❌ Отклонено",inline=False); await msg.edit(embed=embed)
        except (discord.NotFound,discord.Forbidden,discord.HTTPException): pass
    await ctx.reply("Решение сохранено и опубликовано.")

@bot.hybrid_command(name="создать_опрос")
@discord.app_commands.rename(raw="текст_опроса")
@is_staff()
async def create_poll(ctx, *, raw: str):
    parts = [p.strip() for p in raw.split("|")]
    if len(parts) < 3 or len(parts) > 6 or any(not p for p in parts):
        return await ctx.reply("Формат: `/создать_опрос Вопрос | Вариант 1 | Вариант 2` (до 5 вариантов)")
    if len(parts[0]) > 250 or any(len(option) > 250 for option in parts[1:]):
        return await ctx.reply("Вопрос и варианты должны быть не длиннее 250 символов каждый.")
    question, options = parts[0], parts[1:]
    cur = db.execute("INSERT INTO polls(guild_id,creator_id,question,options) VALUES(?,?,?,?)",
                     (ctx.guild.id, ctx.author.id, question, "\n".join(options)))
    db.commit()
    channel = ctx.guild.get_channel(POLLS_CHANNEL_ID)
    if channel:
        emoji_list=["1️⃣","2️⃣","3️⃣","4️⃣","5️⃣"]
        embed = imperium_embed(title="🗳️ Голосование", description=f"**{question}**\n\n"+"\n".join(f"{emoji_list[i]} — {option}" for i,option in enumerate(options)),color=discord.Color.blurple())
        embed.set_footer(text="Выберите реакцию, соответствующую вашему варианту")
        msg=await channel.send(embed=embed)
        for emoji in emoji_list[:len(options)]:
            try: await msg.add_reaction(emoji)
            except discord.HTTPException: pass
        db.execute("UPDATE polls SET message_id=? WHERE id=?",(msg.id,cur.lastrowid)); db.commit()
    await ctx.reply("Опрос опубликован с понятными вариантами и реакциями.")


# ----------------------------- CHRONICLE / GALLERY --------------------

@bot.hybrid_command(name="добавить_летопись")
@discord.app_commands.rename(raw="текст_записи")
@is_staff()
async def add_chronicle(ctx, *, raw: str):
    title, sep, body = raw.partition("\n")
    if not sep or not title.strip() or not body.strip():
        return await ctx.reply("Формат: `/add_chronicle Название` и на следующей строке описание.")

    channel = ctx.guild.get_channel(CHRONICLE_CHANNEL_ID)
    if channel is None:
        return await ctx.reply("Канал летописи не найден по заданному ID. Проверьте CHRONICLE_CHANNEL_ID.")
    if not isinstance(channel, discord.TextChannel):
        return await ctx.reply("Канал летописи должен быть текстовым.")

    embed = imperium_embed(title=title.strip()[:256], description=body.strip()[:4000], color=IMPERIUM_GOLD)
    embed.set_footer(text=f"Запись летописи • Автор: {ctx.author}")
    try:
        await channel.send(embed=embed)
    except (discord.Forbidden, discord.HTTPException) as exc:
        print(f"Chronicle publish error: {exc!r}")
        return await ctx.reply("Не удалось опубликовать запись. Проверьте права бота на просмотр канала, отправку сообщений и встраивание ссылок.")

    cur = db.execute("INSERT INTO chronicle(guild_id,author_id,title,body,created_at) VALUES(?,?,?,?,?)",
                     (ctx.guild.id, ctx.author.id, title[:150], body, now_iso()))
    db.commit()
    await ctx.reply(f"Запись #{cur.lastrowid} опубликована в канале `{channel.name}`.")

@bot.hybrid_command(name="летопись")
async def chronicle_list(ctx):
    rows = db.execute("SELECT id,title,created_at FROM chronicle WHERE guild_id=? ORDER BY id DESC LIMIT 10",
                      (ctx.guild.id,)).fetchall()
    if not rows:
        return await ctx.reply("Записей пока нет.")
    await ctx.reply("\n".join(f"#{r['id']} — {r['title']} ({r['created_at'][:10]})" for r in rows))

@bot.hybrid_command(name="добавить_работу")
@discord.app_commands.rename(description="описание")
async def add_gallery(ctx, *, description: str):
    attachments=[a for a in ctx.message.attachments if a.content_type and a.content_type.startswith("image/") and a.size<=10*1024*1024]
    if not attachments: return await ctx.reply("Прикрепите изображение размером не более 10 МБ.")
    cur=db.execute("INSERT INTO gallery(guild_id,author_id,description,image_url,created_at) VALUES(?,?,?,?,?)",(ctx.guild.id,ctx.author.id,description,attachments[0].url,now_iso())); db.commit()
    number=cur.lastrowid; sent=[]
    for channel_id in GALLERY_CHANNEL_IDS:
        channel=ctx.guild.get_channel(channel_id)
        if channel:
            embed=imperium_embed(title=f"🖼️ Работа №{number}",description=description[:4000],color=IMPERIUM_GOLD); embed.set_image(url=attachments[0].url); embed.set_footer(text=f"Автор: {ctx.author.display_name} • Империум Майнкрафтус")
            try: await channel.send(embed=embed); sent.append(channel.mention)
            except discord.HTTPException: pass
    if not sent: return await ctx.reply("Работа сохранена в базе, но не опубликована: проверьте ID каналов и права бота.")
    await ctx.reply(f"✅ Работа №{number} опубликована: {', '.join(sent)}")

@bot.hybrid_command(name="галерея")
@discord.app_commands.rename(member="участник")
async def my_gallery(ctx, member: Optional[discord.Member] = None):
    member=member or ctx.author
    rows=db.execute("SELECT id,description,created_at FROM gallery WHERE guild_id=? AND author_id=? ORDER BY id DESC LIMIT 10",(ctx.guild.id,member.id)).fetchall()
    if not rows: return await ctx.reply("Работ не найдено.")
    embed=imperium_embed(title=f"🖼️ Работы {member.display_name}",description="\n".join(f"**№{r['id']}** — {r['description'][:140]}" for r in rows),color=IMPERIUM_GOLD)
    await ctx.reply(embed=embed)

@bot.hybrid_command(name="очистить_галерею")
@discord.app_commands.rename(member="участник")
@is_staff()
async def reset_gallery(ctx, member: discord.Member):
    cur=db.execute("DELETE FROM gallery WHERE guild_id=? AND author_id=?",(ctx.guild.id,member.id)); db.commit()
    await ctx.reply(f"Удалено записей работ участника {member.mention}: **{cur.rowcount}**. Уже опубликованные сообщения в каналах галереи не удалены.")

@bot.hybrid_command(name="перенумеровать_галерею")
@discord.app_commands.rename(old_number="старый_номер", new_number="новый_номер")
@is_staff()
async def renumber_gallery(ctx, old_number: int, new_number: int):
    if new_number<1: return await ctx.reply("Номер должен быть положительным.")
    conflict=db.execute("SELECT id FROM gallery WHERE id=? AND guild_id=?",(new_number,ctx.guild.id)).fetchone()
    row=db.execute("SELECT id FROM gallery WHERE id=? AND guild_id=?",(old_number,ctx.guild.id)).fetchone()
    if not row: return await ctx.reply("Работа не найдена.")
    if conflict: return await ctx.reply("Новый номер уже занят. Выберите другой.")
    # SQLite primary keys are updated only after conflict validation.
    db.execute("UPDATE gallery SET id=? WHERE id=? AND guild_id=?",(new_number,old_number,ctx.guild.id)); db.commit()
    await ctx.reply(f"Номер работы изменён: **{old_number} → {new_number}**. Существующая публикация в Discord не переименуется автоматически.")

@bot.hybrid_command(name="опубликовать_расписание")
@discord.app_commands.rename(date="дата", body="описание")
@is_staff()
async def publish_schedule(ctx, date: str, *, body: str):
    try: parsed=datetime.strptime(date,"%d.%m.%Y")
    except ValueError: return await ctx.reply("Формат: `/publish_schedule 15.12.2026 Текст расписания`.")
    channel=ctx.guild.get_channel(SCHEDULE_CHANNEL_ID)
    if not channel: return await ctx.reply("Канал расписания не найден.")
    embed=imperium_embed(title=f"📅 Расписание на {parsed.strftime('%d.%m.%Y')}",description=body[:4000],color=IMPERIUM_GOLD); embed.set_footer(text=f"Опубликовал(а): {ctx.author.display_name}")
    msg=await channel.send(embed=embed)
    db.execute("INSERT INTO schedules(guild_id,creator_id,schedule_date,body,message_id) VALUES(?,?,?,?,?)",(ctx.guild.id,ctx.author.id,parsed.strftime("%Y-%m-%d"),body,msg.id)); db.commit()
    await ctx.reply(f"Расписание на {date} опубликовано в {channel.mention}.")


# ----------------------------- X10 COMMUNITY SYSTEMS -----------------

class EventSignupView(discord.ui.View):
    """Signup controls for a published event. The event id is stored in custom_id."""
    def __init__(self, event_id: int):
        super().__init__(timeout=None)
        self.event_id = event_id
        self.signup.custom_id = f"imperium:event:{event_id}:signup"
        self.leave.custom_id = f"imperium:event:{event_id}:leave"

    async def _refresh(self, interaction):
        row = db.execute("SELECT title,event_time,status FROM events WHERE id=? AND guild_id=?",
                         (self.event_id, interaction.guild_id)).fetchone()
        if not row or row["status"] != "open":
            return await interaction.response.send_message("Запись на это событие закрыта.", ephemeral=True)
        return row

    @discord.ui.button(label="Записаться", style=discord.ButtonStyle.success)
    async def signup(self, interaction: discord.Interaction, button: discord.ui.Button):
        row = await self._refresh(interaction)
        if not row: return
        db.execute("INSERT INTO event_participants(event_id,guild_id,user_id,status,created_at) VALUES(?,?,?,'registered',?) "
                   "ON CONFLICT(event_id,user_id) DO UPDATE SET status='registered'",
                   (self.event_id, interaction.guild_id, interaction.user.id, now_iso()))
        db.commit()
        count = db.execute("SELECT COUNT(*) n FROM event_participants WHERE event_id=? AND status='registered'", (self.event_id,)).fetchone()["n"]
        await interaction.response.send_message(f"Вы записаны на **{row['title']}**. Участников: **{count}**.", ephemeral=True)

    @discord.ui.button(label="Отменить запись", style=discord.ButtonStyle.secondary)
    async def leave(self, interaction: discord.Interaction, button: discord.ui.Button):
        row = await self._refresh(interaction)
        if not row: return
        db.execute("UPDATE event_participants SET status='cancelled' WHERE event_id=? AND user_id=?",
                   (self.event_id, interaction.user.id)); db.commit()
        await interaction.response.send_message("Ваша запись отменена.", ephemeral=True)


class AdminDashboardView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=180)

    async def interaction_check(self, interaction):
        if not interaction.guild or not (interaction.user.guild_permissions.administrator or
            interaction.user.guild_permissions.manage_guild or can_create_interview_voice(interaction.user)):
            await interaction.response.send_message("Панель доступна только администрации и проверяющим.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Заявки", style=discord.ButtonStyle.primary, emoji="📨")
    async def applications(self, interaction, button):
        rows=db.execute("SELECT status,COUNT(*) n FROM applications WHERE guild_id=? GROUP BY status",(interaction.guild_id,)).fetchall()
        text="\n".join(f"**{r['status']}** — {r['n']}" for r in rows) or "Заявок пока нет."
        await interaction.response.send_message(embed=imperium_embed(title="📨 Статистика заявок",description=text,color=IMPERIUM_GOLD),ephemeral=True)

    @discord.ui.button(label="Модерация", style=discord.ButtonStyle.secondary, emoji="🛡️")
    async def moderation(self, interaction, button):
        warnings=db.execute("SELECT COUNT(*) n FROM warnings WHERE guild_id=? AND active=1",(interaction.guild_id,)).fetchone()["n"]
        actions=db.execute("SELECT COUNT(*) n FROM moderation_events WHERE guild_id=?",(interaction.guild_id,)).fetchone()["n"]
        embed = imperium_embed(title="🛡️ Состояние модерации", description="Сводка дисциплинарных событий сервера.", color=IMPERIUM_GOLD)
        embed.add_field(name="Активные предупреждения", value=f"**{warnings}**\nПредупреждения, которые ещё не сняты.", inline=True)
        embed.add_field(name="Всего записей модерации", value=f"**{actions}**\nВсе сохранённые действия модераторов.", inline=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="Активность", style=discord.ButtonStyle.success, emoji="📊")
    async def activity(self, interaction, button):
        members=db.execute("SELECT COUNT(*) n FROM member_stats WHERE guild_id=?",(interaction.guild_id,)).fetchone()["n"]
        tasks_count=db.execute("SELECT COUNT(*) n FROM staff_tasks WHERE guild_id=?",(interaction.guild_id,)).fetchone()["n"]
        embed = imperium_embed(title="📊 Активность и работа персонала", color=IMPERIUM_GOLD)
        embed.add_field(name="Участники с профилем", value=f"**{members}**\nУчастники, для которых сохранена статистика.", inline=True)
        embed.add_field(name="Задачи персонала", value=f"**{tasks_count}**\nЗадачи, зафиксированные сотрудниками через бота.", inline=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="Участники", style=discord.ButtonStyle.secondary, emoji="👥")
    async def participants(self, interaction, button):
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        total = guild.member_count or len(guild.members)  # includes bots
        newcomers = sum(1 for m in guild.members if not m.bot and any(r.id == NEWCOMER_ROLE_ID for r in m.roles))
        members = sum(1 for m in guild.members if not m.bot and any(r.id == MEMBER_ROLE_ID for r in m.roles))
        counts_source = "кэш участников"
        # If the Members intent is enabled, fetch the complete member list so
        # role totals are not silently understated by an incomplete cache.
        try:
            newcomers = 0
            members = 0
            async for m in guild.fetch_members(limit=None):
                if not m.bot:
                    role_ids = {r.id for r in m.roles}
                    newcomers += NEWCOMER_ROLE_ID in role_ids
                    members += MEMBER_ROLE_ID in role_ids
            counts_source = "полный список участников Discord"
        except (discord.Forbidden, discord.HTTPException) as exc:
            print(f"[ADMIN DASHBOARD] Не удалось загрузить полный список участников: {exc!r}")
        embed = imperium_embed(title="👥 Состав сервера", color=IMPERIUM_GOLD)
        embed.add_field(name="Всего участников", value=f"**{total}**", inline=True)
        embed.add_field(name="Новички", value=f"**{newcomers}**", inline=True)
        embed.add_field(name="Основной состав", value=f"**{members}**", inline=True)
        embed.set_footer(text=f"Подсчёт ролей: {counts_source}. Общее число включает ботов.")
        await interaction.followup.send(embed=embed, ephemeral=True)

    @discord.ui.button(label="Обновить рейтинг новичков", style=discord.ButtonStyle.primary, emoji="🏆")
    async def rankings(self, interaction, button):
        await interaction.response.defer(ephemeral=True)
        await publish_xp_top(interaction.guild)
        await interaction.followup.send("Рейтинг новичков обновлён.",ephemeral=True)


@bot.hybrid_command(name="панель_администратора")
@is_staff()
async def admin_dashboard(ctx):
    embed = imperium_embed(
        title="⚔️ Центр управления Империумом",
        description=("Выберите нужный раздел. Каждая кнопка открывает подробную сводку, "
                     "доступную только вам. Панель предназначена для оперативного контроля работы сервера и персонала."),
        color=IMPERIUM_GOLD,
    )
    embed.add_field(name="📨 Заявки", value="Количество заявок по статусам: ожидают рассмотрения, приняты, отклонены. Используйте этот раздел, чтобы увидеть текущую нагрузку проверяющих.", inline=False)
    embed.add_field(name="🛡️ Модерация", value="Показывает число активных предупреждений и сохранённых событий модерации. Помогает контролировать дисциплинарные меры.", inline=False)
    embed.add_field(name="📊 Активность", value="Отображает число участников с профилями и количество зафиксированных задач персонала.", inline=False)
    embed.add_field(name="👥 Участники", value="Сводка по общему числу участников, новичкам и основному составу.", inline=False)
    embed.add_field(name="🏆 Обновить рейтинг новичков", value="Заново публикует актуальный рейтинг новичков.", inline=False)
    embed.set_footer(text="Сводки конфиденциальны и видны только сотруднику, открывшему панель.")
    await ctx.reply(embed=embed, view=AdminDashboardView())


class ProfilePanelView(discord.ui.View):
    """One persistent profile entry point in the configured profile channel."""
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Мой профиль", emoji="🪪", style=discord.ButtonStyle.primary,
                       custom_id="imperium:profile:open")
    async def open_profile(self, interaction: discord.Interaction, button: discord.ui.Button):
        member = interaction.user
        guild = interaction.guild
        if guild is None or not isinstance(member, discord.Member):
            return await interaction.response.send_message("Профиль доступен только на сервере.", ephemeral=True)
        xp_row = db.execute("SELECT points,level FROM xp WHERE guild_id=? AND user_id=?", (guild.id, member.id)).fetchone()
        stats = db.execute("SELECT joined_at,message_count FROM member_stats WHERE guild_id=? AND user_id=?", (guild.id, member.id)).fetchone()
        rank = max((RANK_BY_ID[r.id] for r in member.roles if r.id in RANK_BY_ID), key=lambda item: item[0], default=None)
        awards = db.execute("SELECT emoji,award_name,degree FROM member_awards WHERE guild_id=? AND user_id=? ORDER BY award_id", (guild.id, member.id)).fetchall()
        points = xp_row["points"] if xp_row else 0
        level = xp_row["level"] if xp_row else 0
        messages = stats["message_count"] if stats else 0
        joined = member.joined_at.strftime("%d.%m.%Y") if member.joined_at else "неизвестно"
        progress_floor = level * level * 100
        progress_next = (level + 1) * (level + 1) * 100
        progress = 0 if progress_next <= progress_floor else max(0, min(10, int((points - progress_floor) / (progress_next - progress_floor) * 10)))
        xp_bar = "▰" * progress + "▱" * (10 - progress)
        profile_row = db.execute("SELECT title FROM profile_settings WHERE guild_id=? AND user_id=?", (guild.id, member.id)).fetchone()
        unlocked_title = profile_row["title"] if profile_row and profile_row["title"] else profile_level_title(level)
        embed = imperium_embed(title=f"🪪 Досье участника • {member.display_name}", color=profile_color(guild.id, member.id))
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="⭐ Уровень и опыт", value=f"**Уровень {level}** · {points} XP\n`{xp_bar}`\n**{progress * 10}%** до уровня {level + 1}", inline=True)
        embed.add_field(name="Титул", value=f"**{unlocked_title}**", inline=True)
        embed.add_field(name="Сообщения", value=f"**{messages}**", inline=True)
        embed.add_field(name="На сервере с", value=joined, inline=True)
        embed.add_field(name="Имперское звание", value=f"**{rank[1]}**" if rank else "Звание отсутствует", inline=False)
        embed.add_field(name="Награды", value="\n".join(f"{a['emoji']} **{a['award_name']}** — {a['degree']} степень" for a in awards[:12]) if awards else "Наград пока нет", inline=False)
        embed.set_footer(text="Империум Майнкрафтус • Личное досье")
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def ensure_profile_panel(guild: discord.Guild):
    channel = guild.get_channel(MY_LEVEL_CHANNEL_ID)
    if not isinstance(channel, discord.TextChannel):
        return False
    key = f"profile_panel_message:{guild.id}"
    row = db.execute("SELECT value FROM bot_settings WHERE key=?", (key,)).fetchone()
    if row:
        try:
            await channel.fetch_message(int(row["value"]))
            return True
        except (ValueError, discord.NotFound):
            pass
        except (discord.Forbidden, discord.HTTPException):
            return False
    embed = imperium_embed(title="🪪 ЛИЧНЫЙ ПРОФИЛЬ", description="Нажмите кнопку ниже, чтобы открыть своё актуальное досье. Уровень и опыт не влияют на воинское звание или права.", color=IMPERIUM_GOLD)
    message = await channel.send(embed=embed, view=ProfilePanelView())
    db.execute("INSERT INTO bot_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(message.id)))
    db.commit()
    return True


@bot.hybrid_command(name="профиль", aliases=["проф"])
@discord.app_commands.rename(member="участник")
async def member_profile(ctx, member: Optional[discord.Member] = None):
    if ctx.guild is None:
        return await ctx.reply("Профиль доступен только на сервере.")
    if ctx.channel.id != MY_LEVEL_CHANNEL_ID:
        return await ctx.reply(f"Команда `/профиль` доступна только в <#{MY_LEVEL_CHANNEL_ID}>.", delete_after=12)
    member=member or ctx.author
    xp=db.execute("SELECT points,level FROM xp WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)).fetchone()
    stats=db.execute("SELECT joined_at,message_count FROM member_stats WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)).fetchone()
    joined=member.joined_at.strftime("%d.%m.%Y") if member.joined_at else "неизвестно"
    points=xp["points"] if xp else 0
    level=xp["level"] if xp else 0
    messages=stats["message_count"] if stats else 0
    achievements=[]
    if messages>=1: achievements.append("💬 Первое слово")
    if messages>=100: achievements.append("🗣️ Активный собеседник")
    if messages>=500: achievements.append("📣 Голос сообщества")
    if points>=100: achievements.append("⭐ Первые 100 XP")
    if points>=1000: achievements.append("🏅 Тысяча опыта")
    progress_floor = level * level * 100
    progress_next = (level + 1) * (level + 1) * 100
    progress = 0 if progress_next <= progress_floor else max(0, min(10, int((points - progress_floor) / (progress_next - progress_floor) * 10)))
    xp_bar = "▰" * progress + "▱" * (10 - progress)
    profile_row = db.execute("SELECT title FROM profile_settings WHERE guild_id=? AND user_id=?", (ctx.guild.id, member.id)).fetchone()
    unlocked_title = profile_row["title"] if profile_row and profile_row["title"] else profile_level_title(level)
    embed=imperium_embed(title=f"🪪 Досье участника • {member.display_name}",color=profile_color(ctx.guild.id, member.id))
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.add_field(name="⭐ Уровень и опыт",value=f"**Уровень {level}** · {points} XP\n`{xp_bar}`\n**{progress * 10}%** до уровня {level + 1}",inline=True)
    embed.add_field(name="Титул",value=f"**{unlocked_title}**",inline=True)
    embed.add_field(name="Сообщения",value=f"**{messages}**",inline=True)
    embed.add_field(name="На сервере с",value=joined,inline=True)
    rank = db.execute("SELECT rank_name,rank_level,role_id FROM member_ranks WHERE guild_id=? AND user_id=?",
                      (ctx.guild.id, member.id)).fetchone()
    # The Discord role is the live source of truth if an older bot version did
    # not write the member_ranks row or the database row became stale.
    live_rank = max((RANK_BY_ID[r.id] for r in member.roles if r.id in RANK_BY_ID),
                    key=lambda item: item[0], default=None)
    if live_rank:
        live_level, live_name = live_rank
        if not rank or rank["rank_level"] != live_level:
            role_id = next((r.id for r in member.roles if r.id in RANK_BY_ID and RANK_BY_ID[r.id][0] == live_level), 0)
            db.execute("INSERT INTO member_ranks(guild_id,user_id,rank_name,rank_level,role_id,updated_at) VALUES(?,?,?,?,?,?) "
                       "ON CONFLICT(guild_id,user_id) DO UPDATE SET rank_name=excluded.rank_name,rank_level=excluded.rank_level,role_id=excluded.role_id,updated_at=excluded.updated_at",
                       (ctx.guild.id, member.id, live_name, live_level, role_id, now_iso()))
            db.commit()
            rank_name = live_name
        else:
            rank_name = rank["rank_name"]
    else:
        rank_name = rank["rank_name"] if rank else None
    awards = db.execute("SELECT emoji,award_name,degree FROM member_awards WHERE guild_id=? AND user_id=? ORDER BY award_id",
                        (ctx.guild.id, member.id)).fetchall()
    embed.add_field(name="Имперское звание", value=f"**{rank_name}**" if rank_name else "Звание отсутствует", inline=False)
    embed.add_field(name="Награды", value="\n".join(f"{a['emoji']} **{a['award_name']}** — {a['degree']} степень" for a in awards[:12]) if awards else "Наград пока нет", inline=False)
    embed.add_field(name="Достижения",value="\n".join(achievements) if achievements else "Пока нет — всё впереди!",inline=False)
    embed.set_footer(text="Империум Майнкрафтус • Личное досье участника")
    await ctx.reply(embed=embed)


@bot.hybrid_command(name="достижения")
@discord.app_commands.rename(member="участник")
async def member_achievements(ctx, member: Optional[discord.Member] = None):
    member=member or ctx.author
    # Reuse the profile's transparent, threshold-based achievement rules.
    xp=db.execute("SELECT points FROM xp WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)).fetchone()
    st=db.execute("SELECT message_count FROM member_stats WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)).fetchone()
    messages=st["message_count"] if st else 0; points=xp["points"] if xp else 0
    items=[(messages>=1,"💬 Первое слово"),(messages>=100,"🗣️ Активный собеседник"),(messages>=500,"📣 Голос сообщества"),(points>=100,"⭐ Первые 100 XP"),(points>=1000,"🏅 Тысяча опыта")]
    unlocked=[name for ok,name in items if ok]
    await ctx.reply(embed=imperium_embed(title=f"🏅 Достижения • {member.display_name}",description="\n".join(unlocked) if unlocked else "Пока нет открытых достижений.",color=IMPERIUM_GOLD))


@bot.hybrid_command(name="установить_титул")
async def set_profile_title(ctx, *, title: str):
    if not ctx.guild:
        return await ctx.reply("Команда доступна только на сервере.")
    row = db.execute("SELECT level FROM xp WHERE guild_id=? AND user_id=?", (ctx.guild.id, ctx.author.id)).fetchone()
    level = row["level"] if row else 0
    available = {profile_level_title(value) for value in (1, 3, 5, 8, 10) if level >= value}
    if title not in available:
        return await ctx.reply("Этот титул ещё не открыт. Титулы открываются по мере роста уровня.")
    db.execute("INSERT INTO profile_settings(guild_id,user_id,title) VALUES(?,?,?) ON CONFLICT(guild_id,user_id) DO UPDATE SET title=excluded.title", (ctx.guild.id, ctx.author.id, title))
    db.commit()
    await ctx.reply(f"✨ Титул профиля изменён на **{title}**.")


@bot.hybrid_command(name="цвет_профиля")
@discord.app_commands.rename(hex_color="цвет_hex")
async def set_profile_color(ctx, hex_color: str):
    if not ctx.guild:
        return await ctx.reply("Команда доступна только на сервере.")
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", hex_color):
        return await ctx.reply("Укажите цвет в формате `#D6A95C`.")
    level_row = db.execute("SELECT level FROM xp WHERE guild_id=? AND user_id=?", (ctx.guild.id, ctx.author.id)).fetchone()
    if not level_row or level_row["level"] < 3:
        return await ctx.reply("Цветовое оформление открывается с 3-го уровня.")
    db.execute("INSERT INTO profile_settings(guild_id,user_id,color) VALUES(?,?,?) ON CONFLICT(guild_id,user_id) DO UPDATE SET color=excluded.color", (ctx.guild.id, ctx.author.id, hex_color))
    db.commit()
    await ctx.reply("🎨 Цвет профиля сохранён.")


@bot.hybrid_command(name="передать_комнату")
@discord.app_commands.rename(member="новый_владелец")
async def transfer_temp_room(ctx, member: discord.Member):
    channel = ctx.author.voice.channel if ctx.guild and ctx.author.voice else None
    row = db.execute("SELECT owner_id FROM temp_rooms WHERE guild_id=? AND channel_id=?", (ctx.guild.id if ctx.guild else 0, channel.id if channel else 0)).fetchone()
    if not row or row["owner_id"] != ctx.author.id:
        return await ctx.reply("Передать комнату может только её текущий владелец.")
    if member.bot or member.id == ctx.author.id:
        return await ctx.reply("Выберите другого участника сервера.")
    old_owner = ctx.guild.get_member(row["owner_id"])
    if old_owner:
        await channel.set_permissions(old_owner, overwrite=None)
    await channel.set_permissions(member, view_channel=True, connect=True, send_messages=True, read_message_history=True, manage_channels=True, move_members=True)
    db.execute("UPDATE temp_rooms SET owner_id=? WHERE guild_id=? AND channel_id=?", (member.id, ctx.guild.id, channel.id)); db.commit()
    await ctx.reply(f"👑 Владение комнатой передано {member.mention}.")


@bot.hybrid_command(name="добавить_модератора_комнаты")
@discord.app_commands.rename(member="участник")
async def add_room_moderator(ctx, member: discord.Member):
    channel = ctx.author.voice.channel if ctx.guild and ctx.author.voice else None
    row = db.execute("SELECT owner_id,moderators FROM temp_rooms WHERE guild_id=? AND channel_id=?", (ctx.guild.id if ctx.guild else 0, channel.id if channel else 0)).fetchone()
    if not row or row["owner_id"] != ctx.author.id:
        return await ctx.reply("Назначать модераторов может только владелец своей комнаты.")
    ids = set(filter(None, (row["moderators"] or "").split(","))); ids.add(str(member.id))
    db.execute("UPDATE temp_rooms SET moderators=? WHERE guild_id=? AND channel_id=?", (",".join(sorted(ids)), ctx.guild.id, channel.id)); db.commit()
    await channel.set_permissions(member, view_channel=True, connect=True, send_messages=True, read_message_history=True)
    await ctx.reply(f"🛡️ {member.mention} назначен модератором комнаты.")


@bot.hybrid_command(name="дать_доступ_в_комнату")
@discord.app_commands.rename(member="участник")
async def allow_temp_room_member(ctx, member: discord.Member):
    channel = ctx.author.voice.channel if ctx.guild and ctx.author.voice else None
    row = db.execute("SELECT owner_id,moderators,allowed_users FROM temp_rooms WHERE guild_id=? AND channel_id=?", (ctx.guild.id if ctx.guild else 0, channel.id if channel else 0)).fetchone()
    if not row or not is_temp_room_manager(row, ctx.author.id):
        return await ctx.reply("Выдать доступ может владелец или модератор комнаты.")
    ids = set(filter(None, (row["allowed_users"] or "").split(","))); ids.add(str(member.id))
    db.execute("UPDATE temp_rooms SET allowed_users=? WHERE guild_id=? AND channel_id=?", (",".join(sorted(ids)), ctx.guild.id, channel.id)); db.commit()
    await channel.set_permissions(member, view_channel=True, connect=True, send_messages=True, read_message_history=True)
    await ctx.reply(f"🔑 {member.mention} получил доступ к комнате.")


@bot.hybrid_command(name="забрать_доступ_из_комнаты")
@discord.app_commands.rename(member="участник")
async def revoke_temp_room_member(ctx, member: discord.Member):
    channel = ctx.author.voice.channel if ctx.guild and ctx.author.voice else None
    row = db.execute("SELECT owner_id,moderators,allowed_users FROM temp_rooms WHERE guild_id=? AND channel_id=?", (ctx.guild.id if ctx.guild else 0, channel.id if channel else 0)).fetchone()
    if not row or not is_temp_room_manager(row, ctx.author.id):
        return await ctx.reply("Управлять доступом может владелец или модератор комнаты.")
    ids = set(filter(None, (row["allowed_users"] or "").split(","))); ids.discard(str(member.id))
    db.execute("UPDATE temp_rooms SET allowed_users=? WHERE guild_id=? AND channel_id=?", (",".join(sorted(ids)), ctx.guild.id, channel.id)); db.commit()
    await channel.set_permissions(member, overwrite=None)
    await ctx.reply(f"🔒 Индивидуальный доступ {member.mention} отозван.")


@bot.hybrid_command(name="заблокировать_в_комнате")
@discord.app_commands.rename(member="участник")
async def ban_from_temp_room(ctx, member: discord.Member):
    channel = ctx.author.voice.channel if ctx.guild and ctx.author.voice else None
    row = db.execute("SELECT owner_id,banned_users FROM temp_rooms WHERE guild_id=? AND channel_id=?", (ctx.guild.id if ctx.guild else 0, channel.id if channel else 0)).fetchone()
    if not row or row["owner_id"] != ctx.author.id:
        return await ctx.reply("Блокировать доступ может только владелец комнаты.")
    ids = set(filter(None, (row["banned_users"] or "").split(","))); ids.add(str(member.id))
    db.execute("UPDATE temp_rooms SET banned_users=? WHERE guild_id=? AND channel_id=?", (",".join(sorted(ids)), ctx.guild.id, channel.id)); db.commit()
    await channel.set_permissions(member, connect=False, view_channel=True)
    if member.voice and member.voice.channel == channel:
        await member.move_to(None, reason="Заблокирован доступ к временной комнате")
    await ctx.reply(f"⛔ Доступ {member.mention} к комнате заблокирован.")


@bot.hybrid_command(name="разблокировать_в_комнате")
@discord.app_commands.rename(member="участник")
async def unban_from_temp_room(ctx, member: discord.Member):
    channel = ctx.author.voice.channel if ctx.guild and ctx.author.voice else None
    row = db.execute("SELECT owner_id,banned_users FROM temp_rooms WHERE guild_id=? AND channel_id=?", (ctx.guild.id if ctx.guild else 0, channel.id if channel else 0)).fetchone()
    if not row or row["owner_id"] != ctx.author.id:
        return await ctx.reply("Управлять доступом может только владелец комнаты.")
    ids = set(filter(None, (row["banned_users"] or "").split(","))); ids.discard(str(member.id))
    db.execute("UPDATE temp_rooms SET banned_users=? WHERE guild_id=? AND channel_id=?", (",".join(sorted(ids)), ctx.guild.id, channel.id)); db.commit()
    await channel.set_permissions(member, overwrite=None)
    await ctx.reply(f"✅ Ограничение доступа для {member.mention} снято.")



@bot.hybrid_command(name="записать_задачу")
@discord.app_commands.rename(description="описание_задачи")
@is_staff()
async def log_staff_task(ctx, *, description: str):
    db.execute("INSERT INTO staff_tasks(guild_id,staff_id,description,created_at) VALUES(?,?,?,?)",(ctx.guild.id,ctx.author.id,description[:500],now_iso())); db.commit()
    await ctx.reply("✅ Задача записана в статистику персонала.")


@bot.hybrid_command(name="статистика_персонала")
@discord.app_commands.rename(member="участник")
@is_staff()
async def staff_statistics(ctx, member: Optional[discord.Member] = None):
    if member:
        app_count=db.execute("SELECT COUNT(*) n FROM applications WHERE guild_id=? AND reviewer_id=? AND status IN ('accepted','rejected','closed')",(ctx.guild.id,member.id)).fetchone()["n"]
        task_count=db.execute("SELECT COUNT(*) n FROM staff_tasks WHERE guild_id=? AND staff_id=?",(ctx.guild.id,member.id)).fetchone()["n"]
        interview_count=db.execute("SELECT COUNT(*) n FROM staff_interviews WHERE guild_id=? AND staff_id=?",(ctx.guild.id,member.id)).fetchone()["n"]
        mod_count=db.execute("SELECT COUNT(*) n FROM moderation_events WHERE guild_id=? AND moderator_id=?",(ctx.guild.id,member.id)).fetchone()["n"]
        desc=f"Обработано заявок: **{app_count}**\nСоздано комнат собеседований: **{interview_count}**\nВыполнено задач: **{task_count}**\nДействий модерации: **{mod_count}**"
        title=f"📊 Работа сотрудника • {member.display_name}"
    else:
        rows=db.execute("SELECT staff_id,COUNT(*) n FROM staff_tasks WHERE guild_id=? GROUP BY staff_id ORDER BY n DESC LIMIT 10",(ctx.guild.id,)).fetchall()
        desc="\n".join(f"<@{r['staff_id']}> — **{r['n']}** задач" for r in rows) or "Пока нет записанных задач."
        title="📊 Активность персонала"
    await ctx.reply(embed=imperium_embed(title=title,description=desc,color=IMPERIUM_GOLD))


@bot.hybrid_command(name="список_участников")
@discord.app_commands.rename(event_id="номер_события")
@is_staff()
async def event_roster(ctx, event_id: int):
    row=db.execute("SELECT title FROM events WHERE id=? AND guild_id=?",(event_id,ctx.guild.id)).fetchone()
    if not row: return await ctx.reply("Событие не найдено.")
    people=db.execute("SELECT user_id,attended FROM event_participants WHERE event_id=? AND status='registered' ORDER BY created_at",(event_id,)).fetchall()
    lines=[f"{'✅' if r['attended'] else '📝'} <@{r['user_id']}>" for r in people]
    await ctx.reply(embed=imperium_embed(title=f"📋 Запись на событие #{event_id}: {row['title']}",description="\n".join(lines) if lines else "Пока никто не записался.",color=IMPERIUM_GOLD))


@bot.hybrid_command(name="отметить_посещение")
@discord.app_commands.rename(event_id="номер_события", member="участник")
@is_staff()
async def mark_event_attendance(ctx, event_id: int, member: discord.Member):
    cur=db.execute("UPDATE event_participants SET attended=1 WHERE event_id=? AND guild_id=? AND user_id=? AND status='registered'",(event_id,ctx.guild.id,member.id)); db.commit()
    await ctx.reply("✅ Присутствие отмечено." if cur.rowcount else "Участник не записан на это событие.")


@bot.hybrid_command(name="резервная_копия")
@is_admin()
async def backup_database(ctx):
    try:
        db.commit()
        backup_dir=BASE_DIR / "backups"; backup_dir.mkdir(exist_ok=True)
        target=backup_dir / f"imperium_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.db"
        await asyncio.to_thread(create_database_backup, target)
        await ctx.reply(f"✅ Резервная копия создана: `{target.as_posix()}`. Скачайте её с хостинга и храните отдельно.")
    except Exception as exc:
        await ctx.reply(f"Не удалось создать резервную копию: `{type(exc).__name__}`.")


@tasks.loop(hours=24)
async def automatic_backup():
    try:
        db.commit()
        backup_dir=BASE_DIR / "backups"; backup_dir.mkdir(exist_ok=True)
        target=backup_dir / f"imperium_auto_{datetime.now(timezone.utc).strftime('%Y%m%d')}.db"
        await asyncio.to_thread(create_database_backup, target)
        # Retain the newest 14 automatic copies.
        files=sorted(backup_dir.glob("imperium_auto_*.db"),key=lambda x:x.stat().st_mtime,reverse=True)
        for old in files[14:]: old.unlink(missing_ok=True)
    except Exception:
        traceback.print_exc()


@tasks.loop(hours=24)
async def monthly_log_cleanup():
    now = datetime.now(timezone.utc)
    if now.day != 1:
        return

    month_key = now.strftime("%Y-%m")
    if get_setting("last_log_cleanup_month") == month_key:
        return

    total_deleted = 0
    total_failed = 0
    for guild in bot.guilds:
        deleted, failed = await cleanup_old_logs(guild)
        total_deleted += deleted
        total_failed += failed

    # Retry on the next daily run if Discord permissions/API errors occurred.
    if total_failed == 0:
        set_setting("last_log_cleanup_month", month_key)

    print(f"Monthly log cleanup: deleted={total_deleted}, failed={total_failed}")


@tasks.loop(hours=24)
async def anniversary_check():
    today=datetime.now(timezone.utc).date()
    for guild in bot.guilds:
        channel=guild.get_channel(WELCOME_CHANNEL_ID)
        if not channel: continue
        for member in guild.members:
            if member.bot or not member.joined_at: continue
            joined=member.joined_at.date()
            if joined.month==today.month and joined.day==today.day and joined.year<today.year:
                exists=db.execute("SELECT 1 FROM anniversary_sent WHERE guild_id=? AND user_id=? AND year=?",(guild.id,member.id,today.year)).fetchone()
                if not exists:
                    try:
                        await channel.send(f"🎉 Сегодня годовщина вступления {member.mention} в Империум! Уже **{today.year-joined.year}** лет с нами. Спасибо, что вы часть сообщества!")
                        db.execute("INSERT OR IGNORE INTO anniversary_sent(guild_id,user_id,year) VALUES(?,?,?)",(guild.id,member.id,today.year)); db.commit()
                    except discord.HTTPException: pass


@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound): return
    if isinstance(error, commands.CheckFailure): return await ctx.reply("У вас недостаточно прав для этой команды.")
    if isinstance(error, commands.MissingRequiredArgument): return await ctx.reply(f"Не хватает аргумента: `{error.param.name}`. Используйте `/помощь`.")
    if isinstance(error, commands.BadArgument): return await ctx.reply("Не удалось распознать аргумент. Проверьте упоминание участника и числа.")
    if isinstance(error, commands.CommandOnCooldown): return await ctx.reply(f"Подождите {error.retry_after:.1f} сек.")
    detail=''.join(traceback.format_exception(type(error), error, error.__traceback__))[-3500:]
    print(f"Command error: {detail}")
    if ctx.guild:
        await send_log(ctx.guild, LOG_MOD_ACTIONS_ID, f"⚠️ Ошибка команды `{ctx.command}` у {ctx.author.mention}\n```py\n{detail[:3000]}\n```")
    try: await ctx.reply("Произошла ошибка команды. Подробности записаны в журнал.")
    except discord.HTTPException: pass


@tasks.loop(minutes=1)
async def event_reminder_check():
    now=datetime.now()
    upcoming=db.execute("SELECT id,guild_id,title,event_time FROM events WHERE status='open'").fetchall()
    for event in upcoming:
        try: event_time=datetime.fromisoformat(event["event_time"])
        except (TypeError,ValueError): continue
        if not (now <= event_time <= now+timedelta(minutes=15)): continue
        already=db.execute("SELECT 1 FROM event_reminders WHERE event_id=?",(event["id"],)).fetchone()
        if already: continue
        guild=bot.get_guild(event["guild_id"])
        if not guild: continue
        channel=guild.get_channel(SCHEDULE_CHANNEL_ID)
        members=db.execute("SELECT user_id FROM event_participants WHERE event_id=? AND status='registered'",(event["id"],)).fetchall()
        mentions=" ".join(f"<@{r['user_id']}>" for r in members)
        if channel:
            try:
                await channel.send(f"⏰ Напоминание: **{event['title']}** начнётся через 15 минут!\n{mentions}"[:1900])
            except discord.HTTPException: continue
        db.execute("INSERT OR IGNORE INTO event_reminders(event_id,sent_at) VALUES(?,?)",(event["id"],now_iso()))
        db.commit()


# ------------------------ IMPERIAL RANKS & AWARDS -----------------------

AWARDS = [
    (1,"Клановый Орден Верности","🎖",7),(2,'Клановый Орден «Воевода»',"🥉🥈🥇",3),
    (3,'Клановый Орден «Билдер»',"🏗",17),(4,"Клановая Награда Игромана","🏆",15),
    (5,"Значки Титулы КИ","📃",7),(6,"Защитник Клана","🛡",10),(7,"Воин Клана","🗡",10),
    (8,"Клановый Милиционер","🛂",7),(9,"Клановый Спонсор","💴💵💶💷💳💰",6),
    (10,"Клановый Миротворец","🌏",7),(11,"Активист Клана","🏅",17),
    (12,"Клановый Мудрец","📝📗📘📙📕📓📔",7),(13,"Клановый Аркесирант","🎼",12),
    (14,"Клановый Фотограф","📸",12),(15,"Великий Высший Клановый Орден Благочестия","🏛",3),
    (16,"Клановый Орден Чести","🔆",7),(17,"Клановый Оператор","🎥",12),
    (18,"Клановый Экспедиционер","🗺",9),(19,"Клановый Интеллигент","🟢🟡🟠🔴🔵🟣⚪",7),
    (20,"Клановый Игроман","💫",17),(21,"Клановый Коллекционер","🪙",25),
    (22,"Труженник Клана","⚒️",17),(23,"Кланового Мужества","✴️",5),
    (24,"Кланового Лидерства","⚜️",9),(25,"За Спасение Клана","⛑",3),
    (26,"За Победу над Врагом Клана","🪖",3),(27,"Дизайнер Клана","🕍",12),
    (28,"Клановой Власти","👑",3),(29,"ЗВУС — За Выдающиеся Умственные Способности","🧠",5),
    (30,"ИПДГК — Избранник Получивший Доверие Главы Клана","⛰",3),
    (31,"ИПДСК — Избранник Получивший Доверие Создателя Клана","🏔",3),
    (32,"За Смелость Инициативы","✳️",12),(33,"За Клановое Содружество","❇️",7),
    (34,"Клановый Просветитель","☦️",10),(35,"Орден Алой Звезды","🌟",1),
    (36,"ЗИСГ — За Искупление Своих Грехов","🔅",3),(37,"Художник Клана","🎨",12),
    (38,"Клановый Олимпиец","⚡️",12),(39,"Клановый Механик","⚙️",12),
    (40,"Образцовый Соклановец","©️",3),(41,"Добытчик Клана","💼",7),
    (42,"Ветеран Клановой Войны","⚔️",7),(43,"Опора Клана","🪨",7),
    (44,"Хранитель Клана","⏳",7),(45,"Гвардеец Клана","🔱",3),
    (46,"Клановый Патриот","🚩",7),(47,"Производитель Мини-Игр","🧱",5),
    (48,"Клановый Политик","🌐",7),(49,"Защитник Единства","👨‍👨‍👦‍👦",5),
    (50,"Клановой Ответственности","💠",3),
]
AWARD_BY_ID = {item[0]: item for item in AWARDS}
SPECIAL_AWARD_NAMES = {5: ["Ассистент КИ", "Ведущий КИ", "Ведующий КИ", "Соавтор КИ", "Разработчик КИ", "Автор КИ", "Владелец КИ"]}
SPECIAL_AWARD_EMOJI = {
    2: ["🥉","🥈","🥇"], 5: ["📃","📄","📑","📜","📒","📖","📚"],
    9: ["💴","💵","💶","💷","💳","💰"],
    12: ["📝","📗","📘","📙","📕","📓","📔"],
    19: ["🟢","🟡","🟠","🔴","🔵","🟣","⚪"],
}

def public_authority_title(member):
    roles = {r.id for r in member.roles}
    # Attribute an action to the highest public rank the issuer actually has.
    # The hidden authorization role is never exposed in public output.
    for level, name, role_id in reversed(RANK_ROLES):
        if role_id in roles:
            return name
    if HIDDEN_AUTH_ROLE_ID in roles:
        return "Уполномоченный представитель"
    return member.display_name

def can_manage_ranks(member):
    roles={r.id for r in member.roles}
    return bool(roles & {HIDDEN_AUTH_ROLE_ID,PRIMARCH_ROLE_ID,REGENT_ROLE_ID,IMPERIAL_ROLE_ID})

def can_manage_awards(member):
    return can_manage_ranks(member)

def current_rank_level(member):
    levels=[RANK_BY_ID[r.id][0] for r in member.roles if r.id in RANK_BY_ID]
    return max(levels, default=0)

@bot.hybrid_command(name="выдать_звание")
@discord.app_commands.rename(member="участник", rank_and_reason="звание_и_причина", silent="тихо", as_system="от_имени_системы")
async def assign_rank(ctx, member: discord.Member, *, rank_and_reason: str, silent: bool = False, as_system: bool = False):
    if not can_manage_ranks(ctx.author):
        return await ctx.reply("Недостаточно полномочий для изменения званий.")
    hidden_authorized = HIDDEN_AUTH_ROLE_ID in {r.id for r in ctx.author.roles}
    if (silent or as_system) and not hidden_authorized:
        return await ctx.reply("Тихая выдача и действия от имени системы доступны только уполномоченной роли.")

    # Звание можно указать номером из /list_ranks или полным названием.
    first_token, _, remainder = rank_and_reason.strip().partition(" ")
    matched = None
    if first_token.isdigit():
        rank_number = int(first_token)
        matched = next((item for item in RANK_ROLES if item[0] == rank_number), None)
        reason = remainder.strip() or "Причина не указана"
        if not matched:
            return await ctx.reply(f"Звания с номером **{rank_number}** нет в списке. Используй `/список_званий`.")
    else:
        matched = next((item for item in sorted(RANK_ROLES, key=lambda x: len(x[1]), reverse=True)
                        if rank_and_reason.casefold().startswith(item[1].casefold())), None)
        if not matched:
            normalized = (rank_and_reason.casefold()
                          .replace("генерал 1 ранга", "генерал i ранга")
                          .replace("генерал 2 ранга", "генерал ii ранга")
                          .replace("генерал 3 ранга", "генерал iii ранга"))
            matched = next((item for item in RANK_ROLES if normalized.startswith(item[1].casefold())), None)
        if not matched:
            return await ctx.reply("Укажи номер звания из `/список_званий` или его точное название.")
        reason = rank_and_reason[len(matched[1]):].strip() or "Причина не указана"

    level,name,role_id=matched
    old=db.execute("SELECT rank_name,rank_level,role_id FROM member_ranks WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)).fetchone()
    live_old_rank = max((RANK_BY_ID[r.id] + (r.id,) for r in member.roles if r.id in RANK_BY_ID),
                        key=lambda item: item[0], default=None)
    current_level = old["rank_level"] if old else (live_old_rank[0] if live_old_rank else 0)
    old_rank_name = old["rank_name"] if old else (live_old_rank[1] if live_old_rank else "Звание отсутствовало")
    actor_roles={r.id for r in ctx.author.roles}
    if level==38 and not (actor_roles & {IMPERIAL_ROLE_ID,HIDDEN_AUTH_ROLE_ID}):
        return await ctx.reply("Назначить Императора может только действующий Император или обладатель скрытой уполномоченной роли.")
    role=ctx.guild.get_role(role_id)
    if role is None: return await ctx.reply(f"Роль звания **{name}** с ID `{role_id}` не найдена на сервере.")
    if current_level == level and any(r.id == role_id for r in member.roles):
        return await ctx.reply("У участника уже установлено это звание.")
    old_rank_roles = [r for r in member.roles if r.id in RANK_BY_ID and r.id != role_id]
    rank_command_suppression_until[(ctx.guild.id, member.id)] = (
        datetime.now(timezone.utc) + timedelta(seconds=30)
    )
    try:
        # Add the destination rank first. If Discord rejects it, the old rank remains intact.
        await member.add_roles(role, reason=f"Имперское звание: {name}. {reason}")
        if old_rank_roles:
            await member.remove_roles(*old_rank_roles, reason="Замена предыдущего имперского звания")
    except (discord.Forbidden, discord.HTTPException) as exc:
        # If the new role was added but removing the old one failed, roll back the
        # new role so the member is not left with two mutually exclusive rank roles.
        try:
            await member.remove_roles(role, reason="Откат неудачной смены звания")
        except (discord.Forbidden, discord.HTTPException) as rollback_exc:
            print(f"[RANK] Не удалось откатить новую роль у {member.id}: {rollback_exc!r}")
        rank_command_suppression_until.pop((ctx.guild.id, member.id), None)
        print(f"[RANK] Не удалось изменить роли участника {member.id}: {type(exc).__name__}: {exc}")
        return await ctx.reply("Не удалось полностью изменить роли звания. Проверьте права бота и иерархию ролей; выполнена попытка отката новой роли.")
    if level==38:
        previous=ctx.guild.get_role(IMPERIAL_ROLE_ID)
        for m in ctx.guild.members:
            if m.id!=member.id and previous and previous in m.roles:
                await m.remove_roles(previous,reason="Назначен новый Император")
                db.execute("DELETE FROM member_ranks WHERE guild_id=? AND user_id=?",(ctx.guild.id,m.id))
        # Also remove imperial role from any other cached member.
    old_base_nick = None
    if old:
        prior = db.execute("SELECT base_nick FROM member_ranks WHERE guild_id=? AND user_id=?", (ctx.guild.id, member.id)).fetchone()
        old_base_nick = prior["base_nick"] if prior else None
    base_nick = old_base_nick or member.nick or member.name
    previous_rank_label = old["rank_name"] if old else (live_old_rank[1] if live_old_rank else None)
    if previous_rank_label:
        old_suffix = f" • {previous_rank_label}"
        if base_nick.endswith(old_suffix):
            base_nick = base_nick[:-len(old_suffix)]
    try: await member.edit(nick=f"{base_nick} • {name}"[:32], reason="Обновление никнейма по воинскому званию")
    except (discord.Forbidden, discord.HTTPException): pass
    db.execute("INSERT INTO member_ranks(guild_id,user_id,rank_name,rank_level,role_id,updated_at,base_nick) VALUES(?,?,?,?,?,?,?) ON CONFLICT(guild_id,user_id) DO UPDATE SET rank_name=excluded.rank_name,rank_level=excluded.rank_level,role_id=excluded.role_id,updated_at=excluded.updated_at,base_nick=COALESCE(member_ranks.base_nick,excluded.base_nick)",(ctx.guild.id,member.id,name,level,role_id,now_iso(),base_nick))
    actor_title=public_authority_title(ctx.author)
    rank_action = "changed" if current_level > 0 else "assigned"
    db.execute("INSERT INTO rank_history(guild_id,user_id,rank_name,rank_level,actor_id,actor_title,reason,action,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
               (ctx.guild.id,member.id,name,level,ctx.author.id,actor_title,reason,rank_action,now_iso())); db.commit()
    previous_name = old_rank_name
    is_promotion = level > current_level
    is_demotion = current_level > 0 and level < current_level
    if level == 38:
        report_title = "👑 ИМПЕРАТОРСКИЙ МАНИФЕСТ • ВОСШЕСТВИЕ НА ПРЕСТОЛ"
        report_reason = reason
        report_color = discord.Color.from_rgb(202, 169, 92)
    elif is_promotion:
        report_title = "⚜️ ИМПЕРСКАЯ ХРОНИКА • ПОВЫШЕНИЕ"
        report_reason = reason if reason != "Причина не указана" else "За верную службу, проявленные заслуги и вклад в развитие Империума."
        report_color = discord.Color.from_rgb(202, 169, 92)
    elif is_demotion:
        report_title = "⚖️ ИМПЕРСКАЯ ХРОНИКА • ПОНИЖЕНИЕ"
        report_reason = reason if reason != "Причина не указана" else "За нарушение дисциплины или проступки перед Империумом."
        report_color = discord.Color.from_rgb(190, 90, 75)
    else:
        report_title = "⚜️ ИМПЕРСКАЯ ХРОНИКА • ИЗМЕНЕНИЕ ЗВАНИЯ"
        report_reason = reason
        report_color = IMPERIUM_GOLD
    actor_display = "Система Империума" if as_system else ctx.author.display_name
    badge_line = "🟢 **ПОВЫШЕНИЕ**" if is_promotion else ("🔻 **ПОНИЖЕНИЕ**" if is_demotion else "⚜️ **ИЗМЕНЕНИЕ ЗВАНИЯ**")
    report_embed = imperium_embed(
        title="👑 ИМПЕРСКИЙ МАНИФЕСТ" if level == 38 else "⚜️ ИМПЕРСКАЯ ХРОНИКА",
        description=("**ВОСШЕСТВИЕ НА ПРЕСТОЛ**" if level == 38 else f"{badge_line}\n\n**{'Новый этап службы' if is_promotion else 'Изменение военного положения'}**"),
        color=report_color, timestamp=datetime.now(timezone.utc)
    )
    report_embed.add_field(name="👤 Участник", value=f"{member.mention} (`{member.display_name}`)", inline=False)
    report_embed.add_field(name="🏅 Звание", value=f"{previous_name} → **{name}**", inline=False)
    report_embed.add_field(name="📜 Основание", value=report_reason[:1000], inline=False)
    actor_rank = public_authority_title(ctx.author)
    decision_value = ("**Система Империума**" if as_system else
                      f"{ctx.author.mention} (`{actor_display}`)\n**Звание:** {actor_rank}")
    report_embed.add_field(name="👑 Решение вынес", value=decision_value, inline=False)
    report_embed.set_footer(text="Единство • Верность • Честь")
    # The hidden authorization role may issue silently or on behalf of the system.
    if not silent:
        await send_log(ctx.guild, LOG_STAFF_ACTIONS_ID, f"Изменение звания: {member.mention} ({member.display_name}), {previous_name} → {name}. Решение вынес: {actor_display}. Основание: {report_reason}")
        chronicle_sent = await send_rank_chronicle_embed(
            ctx.guild, report_embed, channel_id=CHRONICLE_CHANNEL_ID, everyone=(level == 38)
        )
        if not chronicle_sent:
            await ctx.reply("⚠️ Звание назначено и сохранено, но запись в летопись не отправлена. Проверьте канал и права бота.")
            return
    reply_text = f"{member.mention} получает звание **{name}** (№{level}).\nПричина: {reason}"
    await ctx.reply(embed=imperium_embed(title="⚜️ Имперское звание назначено",description=reply_text,color=IMPERIUM_GOLD))

@bot.hybrid_command(name="снять_звание")
@discord.app_commands.rename(member="участник", reason="причина", silent="тихо", as_system="от_имени_системы")
async def remove_rank(ctx, member: discord.Member, *, reason="Причина не указана", silent: bool = False, as_system: bool = False):
    if not can_manage_ranks(ctx.author): return await ctx.reply("Недостаточно полномочий.")
    hidden_authorized = HIDDEN_AUTH_ROLE_ID in {r.id for r in ctx.author.roles}
    if (silent or as_system) and not hidden_authorized:
        return await ctx.reply("Тихое снятие и действия от имени системы доступны только уполномоченной роли.")
    old=db.execute("SELECT rank_name,rank_level,role_id FROM member_ranks WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)).fetchone()
    live_rank = max((RANK_BY_ID[r.id] + (r.id,) for r in member.roles if r.id in RANK_BY_ID),
                    key=lambda item: item[0], default=None)
    if not old and not live_rank: return await ctx.reply("У участника нет воинского звания.")
    old_name = old["rank_name"] if old else live_rank[1]
    old_level = old["rank_level"] if old else live_rank[0]
    old_role_id = old["role_id"] if old else live_rank[2]
    role=ctx.guild.get_role(old_role_id)
    rank_row = db.execute("SELECT base_nick FROM member_ranks WHERE guild_id=? AND user_id=?", (ctx.guild.id, member.id)).fetchone()
    rank_command_suppression_until[(ctx.guild.id, member.id)] = (
        datetime.now(timezone.utc) + timedelta(seconds=30)
    )
    try:
        rank_roles_to_remove = [r for r in member.roles if r.id in RANK_BY_ID]
        if rank_roles_to_remove:
            await member.remove_roles(*rank_roles_to_remove, reason=reason)
    except (discord.Forbidden, discord.HTTPException) as exc:
        rank_command_suppression_until.pop((ctx.guild.id, member.id), None)
        print(f"[RANK] Не удалось снять звание участника {member.id}: {type(exc).__name__}: {exc}")
        return await ctx.reply("Не удалось снять звание. Проверьте права бота и иерархию ролей.")
    base_nick = rank_row["base_nick"] if rank_row and rank_row["base_nick"] else (member.nick or member.name)
    old_suffix = f" • {old_name}"
    if base_nick.endswith(old_suffix):
        base_nick = base_nick[:-len(old_suffix)]
    try: await member.edit(nick=base_nick, reason="Снятие воинского звания")
    except (discord.Forbidden, discord.HTTPException): pass
    db.execute("DELETE FROM member_ranks WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id))
    db.execute("INSERT INTO rank_history(guild_id,user_id,rank_name,rank_level,actor_id,actor_title,reason,action,created_at) VALUES(?,?,?,?,?,?,?,'removed',?)",(ctx.guild.id,member.id,old_name,old_level,ctx.author.id,public_authority_title(ctx.author),reason,now_iso())); db.commit()
    actor_display = "Система Империума" if as_system else ctx.author.display_name
    report_embed = imperium_embed(
        title="⚜️ ИМПЕРСКАЯ ХРОНИКА",
        description="🔻 **ПОНИЖЕНИЕ**\n\n**Изменение военного положения**",
        color=discord.Color.from_rgb(190, 90, 75), timestamp=datetime.now(timezone.utc)
    )
    report_embed.add_field(name="👤 Участник", value=f"{member.mention} (`{member.display_name}`)", inline=False)
    report_embed.add_field(name="🏅 Звание", value=f"{old_name} → **Звание снято**", inline=False)
    report_embed.add_field(name="📜 Основание", value=(reason if reason != "Причина не указана" else "За нарушение дисциплины и проступки перед Империумом.")[:1000], inline=False)
    decision_value = "**Система Империума**" if as_system else f"{ctx.author.mention} (`{actor_display}`)"
    report_embed.add_field(name="👑 Решение вынес", value=decision_value, inline=False)
    report_embed.set_footer(text="Единство • Верность • Честь")
    if not silent:
        await send_log(ctx.guild,LOG_STAFF_ACTIONS_ID,f"Снятие звания: {member.mention} ({member.display_name}), {old_name} → снято. Решение вынес: {actor_display}. Основание: {reason}")
        chronicle_sent = await send_rank_chronicle_embed(
            ctx.guild, report_embed, channel_id=CHRONICLE_CHANNEL_ID
        )
        if not chronicle_sent:
            await ctx.reply(
                "⚠️ Звание снято и история сохранена, но запись в летопись не отправлена. "
                "Проверьте канал и права бота."
            )
            return
    await ctx.reply(f"Звание **{old_name}** снято с {member.mention}. История сохранена.")

@bot.hybrid_command(name="список_званий")
async def list_ranks(ctx):
    await ctx.reply(embed=imperium_embed(title="⚜️ Иерархия Империума",description="\n".join(f"**{n}.** {name}" for n,name,_ in RANK_ROLES),color=IMPERIUM_GOLD))

@bot.hybrid_command(name="история_званий")
@discord.app_commands.rename(member="участник")
async def rank_history(ctx, member: discord.Member):
    rows=db.execute("SELECT rank_name,actor_title,reason,action,created_at FROM rank_history WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT 20",(ctx.guild.id,member.id)).fetchall()
    lines=[f"**{len(rows)-i}.** {r['created_at'][:10]} — {'назначено' if r['action']=='assigned' else ('изменено' if r['action']=='changed' else 'снято')}: **{r['rank_name']}** · выдал: {r['actor_title']} · {r['reason'] or '—'}" for i,r in enumerate(rows)]
    await ctx.reply(embed=imperium_embed(title=f"📜 История званий • {member.display_name}",description="\n".join(lines) if lines else "История пуста.",color=IMPERIUM_GOLD))

@bot.hybrid_command(name="очистить_историю_званий")
@discord.app_commands.rename(member="участник")
async def reset_rank_history(ctx, member: discord.Member):
    if not can_manage_ranks(ctx.author): return await ctx.reply("Недостаточно полномочий.")
    db.execute("DELETE FROM rank_history WHERE guild_id=? AND user_id=?",(ctx.guild.id,member.id)); db.commit()
    await send_log(ctx.guild,LOG_STAFF_ACTIONS_ID,f"История званий участника {member.mention} очищена пользователем {ctx.author.mention}. Текущее звание не изменено.")
    await ctx.reply(f"История званий {member.mention} очищена. Текущее звание сохранено; новая история начнётся с №1.")

class BulkRankHistoryResetView(discord.ui.View):
    def __init__(self, requester_id):
        super().__init__(timeout=60)
        self.requester_id=requester_id
    async def interaction_check(self, interaction):
        if interaction.user.id != self.requester_id:
            await interaction.response.send_message("Подтвердить может только инициатор команды.",ephemeral=True)
            return False
        if IMPERIAL_ROLE_ID not in [r.id for r in interaction.user.roles]:
            await interaction.response.send_message("Массовый сброс доступен только Императору.",ephemeral=True)
            return False
        return True
    @discord.ui.button(label="Подтвердить сброс истории",style=discord.ButtonStyle.danger,emoji="⚠️")
    async def confirm(self, interaction, button):
        db.execute("DELETE FROM rank_history WHERE guild_id=?",(interaction.guild.id,)); db.commit()
        await send_log(interaction.guild,LOG_STAFF_ACTIONS_ID,f"Император {interaction.user.mention} выполнил массовый сброс истории званий. Текущие звания участников не изменены.")
        for child in self.children: child.disabled=True
        await interaction.response.edit_message(content="История званий всего сервера очищена. Текущие звания сохранены.",view=self)
    @discord.ui.button(label="Отмена",style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction, button):
        for child in self.children: child.disabled=True
        await interaction.response.edit_message(content="Массовый сброс отменён.",view=self)

@bot.hybrid_command(name="массовая_очистка_истории")
async def bulk_reset_rank_history(ctx):
    if IMPERIAL_ROLE_ID not in [r.id for r in ctx.author.roles]:
        return await ctx.reply("Массовый сброс истории доступен только Императору.")
    await ctx.reply("⚠️ Будет очищена история званий всех участников. Текущие звания и роли останутся без изменений. Подтверди действие.",view=BulkRankHistoryResetView(ctx.author.id))

@bot.hybrid_command(name="объявить_императора")
@discord.app_commands.rename(member="участник")
async def announce_emperor(ctx, member: discord.Member):
    roles={r.id for r in ctx.author.roles}
    if not (roles & {HIDDEN_AUTH_ROLE_ID,IMPERIAL_ROLE_ID}): return await ctx.reply("Недостаточно полномочий.")
    await send_log(ctx.guild,CHRONICLE_CHANNEL_ID,f"👑 **Императорский указ**\nИмператором объявляется {member.mention}.\nЕДИНСТВО • ВЕРНОСТЬ • СИЛА")
    await ctx.reply("Публичное объявление отправлено в летопись.")

@bot.hybrid_command(name="панель_наград", aliases=["награды"])
async def award_panel(ctx):
    pages=[]
    for i in range(0,len(AWARDS),10):
        pages.append("\n".join(f"**{n}.** {emoji} {name} — до {maximum} степени" for n,name,emoji,maximum in AWARDS[i:i+10]))
    for page_index, page_text in enumerate(pages, start=1):
        embed=imperium_embed(title=f"🏅 Реестр наград Империума • {page_index}/5",description=page_text,color=IMPERIUM_GOLD)
        if page_index == 1:
            embed.add_field(name="Управление",value="Выдать: `/выдать_награду @участник НОМЕР СТЕПЕНЬ причина`\nНесколько: `/выдать_несколько_наград @участник 1:2,4:1 причина`\nСнять: `/снять_награду @участник НОМЕР причина`\nИстория: `/история_наград @участник`",inline=False)
        await ctx.send(embed=embed)

@bot.hybrid_command(name="выдать_награду", aliases=["выдн"])
@discord.app_commands.rename(member="участник", award_id="номер_награды", degree="степень", reason="причина")
async def issue_award(ctx, member: discord.Member, award_id: int, degree: int, *, reason="Причина не указана"):
    if not can_manage_awards(ctx.author): return await ctx.reply("Недостаточно полномочий для выдачи наград.")
    award=AWARD_BY_ID.get(award_id)
    if not award: return await ctx.reply("Номер награды должен быть от 1 до 50.")
    _,name,emoji_spec,maximum=award
    if degree<1 or degree>maximum: return await ctx.reply(f"Для этой награды допустимы степени от 1 до {maximum}.")
    display_name = SPECIAL_AWARD_NAMES[award_id][degree-1] if award_id in SPECIAL_AWARD_NAMES else name
    if award_id==35 and IMPERIAL_ROLE_ID not in [r.id for r in ctx.author.roles]:
        return await ctx.reply("Орден Алой Звезды может выдавать только Император.")
    emoji= SPECIAL_AWARD_EMOJI[award_id][degree-1] if award_id in SPECIAL_AWARD_EMOJI else emoji_spec*degree
    old=db.execute("SELECT degree FROM member_awards WHERE guild_id=? AND user_id=? AND award_id=?",(ctx.guild.id,member.id,award_id)).fetchone()
    if old and old["degree"]==degree: return await ctx.reply("У участника уже есть эта степень награды.")
    action="promoted" if old else "issued"
    # Some older imperium.db files have actor_id NOT NULL directly on
    # member_awards. Build the insert from the actual schema and always fill it.
    award_columns = {row["name"] for row in db.execute("PRAGMA table_info(member_awards)").fetchall()}
    award_values = {
        "guild_id": ctx.guild.id, "user_id": member.id, "award_id": award_id,
        "award_name": display_name, "emoji": emoji, "degree": degree,
        "updated_at": now_iso(), "awarded_at": now_iso(),
        "actor_id": ctx.author.id,
    }
    insert_columns = [name for name in award_values if name in award_columns]
    placeholders = ",".join("?" for _ in insert_columns)
    update_columns = [name for name in ("award_name", "emoji", "degree", "updated_at", "actor_id")
                      if name in insert_columns and name not in ("guild_id", "user_id", "award_id")]
    update_sql = ",".join(f"{name}=excluded.{name}" for name in update_columns)
    sql = (f"INSERT INTO member_awards({','.join(insert_columns)}) VALUES({placeholders}) "
           f"ON CONFLICT(guild_id,user_id,award_id) DO UPDATE SET {update_sql}")
    db.execute(sql, [award_values[name] for name in insert_columns])
    actor_title=public_authority_title(ctx.author)
    db.execute("INSERT INTO award_history(guild_id,user_id,award_id,award_name,emoji,degree,actor_id,actor_title,reason,action,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",(ctx.guild.id,member.id,award_id,display_name,emoji,degree,ctx.author.id,actor_title,reason,action,now_iso())); db.commit()
    await send_log(ctx.guild,AWARD_CHRONICLE_CHANNEL_ID,f"🏅 **Награда {'повышена' if old else 'выдана'}**\n{member.mention}\n{emoji} **{display_name}** — {degree} степень\nВыдал: **{actor_title}**\nПричина: {reason}")
    await ctx.reply(f"Награда **{display_name}** ({degree} степень) {'повышена' if old else 'выдана'} участнику {member.mention}.")

@bot.hybrid_command(name="выдать_несколько_наград", aliases=["выднпакет", "массоваянаграда"])
@discord.app_commands.rename(member="участник", awards_spec="список_наград", reason="причина")
async def issue_multiple_awards(ctx, member: discord.Member, awards_spec: str, *, reason="Причина не указана"):
    """Выдать несколько наград участнику одной командой: номер:степень,номер:степень."""
    if not can_manage_awards(ctx.author):
        return await ctx.reply("Недостаточно полномочий для выдачи наград.")
    parsed = []
    try:
        for item in awards_spec.split(","):
            award_text, degree_text = item.strip().split(":", 1)
            award_id, degree = int(award_text), int(degree_text)
            award = AWARD_BY_ID.get(award_id)
            if not award:
                raise ValueError(f"Награда №{award_id} не найдена (допустимо 1–50).")
            _, name, emoji_spec, maximum = award
            if not 1 <= degree <= maximum:
                raise ValueError(f"Для награды №{award_id} допустимы степени от 1 до {maximum}.")
            if award_id == 35 and IMPERIAL_ROLE_ID not in [r.id for r in ctx.author.roles]:
                raise ValueError("Орден Алой Звезды может выдавать только Император.")
            if any(existing_id == award_id for existing_id, *_ in parsed):
                raise ValueError(f"Номер награды №{award_id} указан дважды.")
            display_name = SPECIAL_AWARD_NAMES[award_id][degree-1] if award_id in SPECIAL_AWARD_NAMES else name
            emoji = SPECIAL_AWARD_EMOJI[award_id][degree-1] if award_id in SPECIAL_AWARD_EMOJI else emoji_spec * degree
            parsed.append((award_id, degree, display_name, emoji))
    except (ValueError, TypeError) as exc:
        return await ctx.reply(f"Список наград не принят: {exc}\nФормат: `/выдать_несколько_наград @участник 1:2,4:1,7:3 причина`")
    if not parsed:
        return await ctx.reply("Укажи хотя бы одну награду в формате `номер:степень`.")

    actor_title = public_authority_title(ctx.author)
    award_columns = {row["name"] for row in db.execute("PRAGMA table_info(member_awards)").fetchall()}
    now = now_iso()
    issued_lines = []
    try:
        db.execute("SAVEPOINT issue_multiple_awards")
        for award_id, degree, display_name, emoji in parsed:
            old = db.execute("SELECT degree FROM member_awards WHERE guild_id=? AND user_id=? AND award_id=?",
                             (ctx.guild.id, member.id, award_id)).fetchone()
            if old and old["degree"] == degree:
                raise ValueError(f"У участника уже есть награда «{display_name}» этой степени.")
            action = "promoted" if old else "issued"
            values = {"guild_id": ctx.guild.id, "user_id": member.id, "award_id": award_id,
                      "award_name": display_name, "emoji": emoji, "degree": degree,
                      "updated_at": now, "awarded_at": now, "actor_id": ctx.author.id}
            columns = [key for key in values if key in award_columns]
            marks = ",".join("?" for _ in columns)
            updates = [key for key in ("award_name", "emoji", "degree", "updated_at", "actor_id") if key in columns]
            update_sql = ",".join(f"{key}=excluded.{key}" for key in updates)
            db.execute(f"INSERT INTO member_awards({','.join(columns)}) VALUES({marks}) ON CONFLICT(guild_id,user_id,award_id) DO UPDATE SET {update_sql}",
                       [values[key] for key in columns])
            db.execute("INSERT INTO award_history(guild_id,user_id,award_id,award_name,emoji,degree,actor_id,actor_title,reason,action,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                       (ctx.guild.id, member.id, award_id, display_name, emoji, degree, ctx.author.id, actor_title, reason, action, now))
            issued_lines.append(f"{emoji} **{display_name}** — {degree} степень")
        db.execute("RELEASE issue_multiple_awards")
        db.commit()
    except (sqlite3.Error, ValueError) as exc:
        try:
            db.execute("ROLLBACK TO issue_multiple_awards")
            db.execute("RELEASE issue_multiple_awards")
        except sqlite3.Error:
            pass
        return await ctx.reply(f"Выдача отменена, изменения не сохранены: {exc}")

    await send_log(ctx.guild, AWARD_CHRONICLE_CHANNEL_ID,
                   f"🏅 **Пакет наград выдан участнику {member.mention}**\n" + "\n".join(issued_lines)
                   + f"\nВыдал: **{actor_title}**\nПричина: {reason}")
    await ctx.reply(f"Участнику {member.mention} выдано наград: **{len(parsed)}**.\n" + "\n".join(issued_lines))


@bot.hybrid_command(name="снять_награду", aliases=["снн"])
@discord.app_commands.rename(member="участник", award_id="номер_награды", reason="причина")
async def revoke_award(ctx, member: discord.Member, award_id: int, *, reason="Причина не указана"):
    if not can_manage_awards(ctx.author): return await ctx.reply("Недостаточно полномочий.")
    row=db.execute("SELECT award_name,emoji,degree FROM member_awards WHERE guild_id=? AND user_id=? AND award_id=?",(ctx.guild.id,member.id,award_id)).fetchone()
    if not row: return await ctx.reply("У участника нет этой активной награды.")
    actor_title=public_authority_title(ctx.author)
    db.execute("DELETE FROM member_awards WHERE guild_id=? AND user_id=? AND award_id=?",(ctx.guild.id,member.id,award_id))
    db.execute("INSERT INTO award_history(guild_id,user_id,award_id,award_name,emoji,degree,actor_id,actor_title,reason,action,created_at) VALUES(?,?,?,?,?,?,?,?,?,'removed',?)",(ctx.guild.id,member.id,award_id,row['award_name'],row['emoji'],row['degree'],ctx.author.id,actor_title,reason,now_iso())); db.commit()
    await send_log(ctx.guild,AWARD_CHRONICLE_CHANNEL_ID,f"Награда снята с {member.mention}: {row['emoji']} **{row['award_name']}** ({row['degree']} степень). Выдал: **{actor_title}**. Причина: {reason}")
    await ctx.reply(f"Награда **{row['award_name']}** снята. История сохранена.")

@bot.hybrid_command(name="история_наград", aliases=["истн"])
@discord.app_commands.rename(member="участник")
async def award_history(ctx, member: discord.Member):
    rows=db.execute("SELECT award_name,emoji,degree,actor_title,reason,action,created_at FROM award_history WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT 20",(ctx.guild.id,member.id)).fetchall()
    lines=[f"**{i+1}.** {r['created_at'][:10]} — {r['emoji']} {r['award_name']} · {r['degree']} ст. · {'снята' if r['action']=='removed' else 'выдана/повышена'} · {r['actor_title']} · {r['reason'] or '—'}" for i,r in enumerate(rows)]
    await ctx.reply(embed=imperium_embed(title=f"📜 История наград • {member.display_name}",description="\n".join(lines) if lines else "История пуста.",color=IMPERIUM_GOLD))

# ----------------------------- BOT DIAGNOSTICS -------------------------

DIAGNOSTIC_CHANNELS = (
    (WELCOME_CHANNEL_ID, "Приветствия", "text"),
    (FAREWELL_CHANNEL_ID, "Прощания", "text"),
    (APPLICATION_CHANNEL_ID, "Заявки", "text"),
    (COMPLAINTS_CHANNEL_ID, "Жалобы", "text"),
    (TICKETS_CATEGORY_ID, "Категория тикетов", "category"),
    (INTERVIEW_HISTORY_CHANNEL_ID, "История собеседований", "text"),
    (ACCEPTED_APPLICATIONS_CHANNEL_ID, "Принятые заявки", "text"),
    (REJECTED_APPLICATIONS_CHANNEL_ID, "Отклонённые заявки", "text"),
    (NEWCOMER_CATEGORY_ID, "Категория новичков", "category"),
    (LOG_ROLE_CHANGES_ID, "Журнал ролей", "text"),
    (LOG_DELETED_MESSAGES_ID, "Журнал удалений", "text"),
    (LOG_EDITED_MESSAGES_ID, "Журнал изменений", "text"),
    (LOG_MOD_ACTIONS_ID, "Журнал модерации", "text"),
    (LOG_WARNINGS_ID, "Журнал предупреждений", "text"),
    (LOG_VOICE_ID, "Журнал голосовых событий", "text"),
    (LOG_SERVER_CHANGES_ID, "Журнал сервера", "text"),
    (LOG_STAFF_ACTIONS_ID, "Журнал персонала", "text"),
    (NEWCOMER_TOP_CHANNEL_ID, "Топ новичков", "text"),
    (SCHEDULE_CHANNEL_ID, "Расписание", "text"),
    (TOURNAMENTS_CHANNEL_ID, "Турниры", "text"),
    (SUGGESTIONS_CHANNEL_ID, "Предложения", "text"),
    (POLLS_CHANNEL_ID, "Опросы", "text"),
    (CHRONICLE_CHANNEL_ID, "Летопись выдачи званий", "text"),
    (MANUAL_RANK_CHRONICLE_CHANNEL_ID, "Летопись ручных повышений и понижений", "text"),
    (AWARD_CHRONICLE_CHANNEL_ID, "Летопись выдачи и снятия наград", "text"),
    (RULES_CHANNEL_ID, "Правила", "text"),
    (MEDIA_INFO_CHANNEL_ID, "Медиа и официальные площадки", "text"),
    (PROJECTS_CHANNEL_ID, "Проекты", "text"),
    (INFO_PUBLICATION_CHANNEL_IDS[0], "Дополнительный канал публикаций 1", "text"),
    (INFO_PUBLICATION_CHANNEL_IDS[1], "Дополнительный канал публикаций 2", "text"),
    (ALLIANCE_BULLETIN_CHANNEL_ID, "Союзный вестник", "text"),
    (GALLERY_CHANNEL_IDS[0], "Галерея 1", "text"),
    (GALLERY_CHANNEL_IDS[1], "Галерея 2", "text"),
    (TEMP_VOICE_TRIGGER_ID, "Триггер временных комнат соклановцев", "voice"),
    (NEWCOMER_TEMP_VOICE_TRIGGER_ID, "Триггер временных комнат новичков", "voice"),
)

DIAGNOSTIC_ROLES = (
    (NEWCOMER_ROLE_ID, "Новичок", True),
    (MEMBER_ROLE_ID, "Участник", True),
    (INTERVIEW_CREATE_ROLE_ID, "Создание собеседований", False),
    (INTERVIEW_ADMIN_ROLE_ID, "Администратор собеседований", False),
    (INTERVIEW_REVIEWER_ROLE_ID, "Проверяющий", False),
)
DIAGNOSTIC_ROLES += tuple((role_id, f"Звание: {name}", False) for _, name, role_id in RANK_ROLES)

DIAGNOSTIC_REQUIRED_COMMANDS = (
    "помощь", "панель_заявок", "изображение_заявок", "панель_жалоб",
    "выдать_предупреждение", "список_предупреждений", "снять_предупреждение",
    "добавить_летопись", "летопись", "записать_задачу", "статистика_персонала",
    "резервная_копия", "выдать_звание", "снять_звание", "список_званий", "история_званий",
    "опубликовать_рекламу", "панель_союзников", "создать_союзную_рекламу", "изменить_союзную_рекламу",
    "снять_союзную_рекламу", "контакты_сотрудничества", "опубликовать_информацию", "снять_информацию", "панель_медиа",
    "очистить_историю_званий", "массовая_очистка_истории", "панель_наград", "выдать_награду",
    "выдать_несколько_наград", "снять_награду", "история_наград", "переименовать_комнату",
    "лимит_комнаты", "проверитьбота",
)

DIAGNOSTIC_REQUIRED_COLUMNS = {
    "bot_settings": {"key", "value"},
    "applications": {"id", "guild_id", "user_id", "channel_id", "status", "answers"},
    "complaints": {"id", "guild_id", "user_id", "channel_id", "status"},
    "warnings": {"id", "guild_id", "user_id", "moderator_id", "reason", "active"},
    "moderation_events": {"id", "guild_id", "user_id", "moderator_id", "action", "event_type", "reason"},
    "xp": {"guild_id", "user_id", "points", "level"},
    "events": {"id", "guild_id", "title", "event_time", "status"},
    "event_participants": {"event_id", "guild_id", "user_id", "status"},
    "tournaments": {"id", "guild_id", "title", "status"},
    "suggestions": {"id", "guild_id", "user_id", "text", "status"},
    "polls": {"id", "guild_id", "question", "options", "status"},
    "chronicle": {"id", "guild_id", "author_id", "title", "body"},
    "gallery": {"id", "guild_id", "author_id", "description", "image_url"},
    "staff_tasks": {"id", "guild_id", "staff_id", "description"},
    "staff_interviews": {"id", "guild_id", "staff_id", "application_id"},
    "temp_rooms": {"guild_id", "owner_id", "channel_id", "control_message_id", "room_type"},
    "member_stats": {"guild_id", "user_id", "joined_at", "message_count"},
    "rank_history": {"id", "guild_id", "user_id", "rank_name", "rank_level", "actor_title", "action"},
    "member_ranks": {"guild_id", "user_id", "rank_name", "rank_level", "role_id"},
    "award_history": {"id", "guild_id", "user_id", "award_id", "award_name", "degree", "actor_title", "action"},
    "member_awards": {"guild_id", "user_id", "award_id", "award_name", "emoji", "degree"},
    "server_counters": {"guild_id", "member_channel_id", "room_channel_id"},
    "newcomer_entries": {"guild_id", "user_id", "joined_at"},
    "info_publications": {"guild_id", "section", "channel_id", "message_id", "status"},
    "alliance_ads": {"id", "guild_id", "title", "message_id", "expires_at", "next_bump_at", "status"},
    "advertising_publications": {"guild_id", "channel_id", "message_id", "title", "description", "invite_url", "updated_at"},
}


@bot.hybrid_command(name="проверитьбота", aliases=["проверить_бота", "диагностикабота", "проверить", "провбот"])
@discord.app_commands.rename(section="раздел")
@is_admin()
async def bot_diagnostics(ctx, section: str = "всё"):
    """Read-only health report. It never executes moderation or destructive commands."""
    # Slash interactions must be acknowledged within 3 seconds. The full report
    # performs many channel/role checks and can take longer than that.
    interaction = getattr(ctx, "interaction", None)
    if interaction is not None and not interaction.response.is_done():
        await ctx.defer(ephemeral=True)

    if ctx.guild is None:
        return await ctx.reply("Диагностика доступна только на сервере.")

    section = section.casefold().strip()
    aliases = {"все": "всё", "бота": "всё", "db": "база", "channels": "каналы", "views": "панели", "tasks": "задачи", "commands": "команды"}
    section = aliases.get(section, section)
    allowed_sections = {"всё", "команды", "база", "каналы", "панели", "задачи"}
    if section not in allowed_sections:
        return await ctx.reply(
            "Разделы диагностики: `всё`, `команды`, `база`, `каналы`, `панели`, `задачи`.\n"
            "Пример: `/проверитьбота каналы`"
        )

    results = []
    def add(status, category, message):
        results.append((status, category, str(message)[:1000]))

    # 1. Registered commands: verify registration and callback shape without running actions.
    if section in ("всё", "команды"):
        registered = list(bot.walk_commands())
        command_names = {command.name for command in registered}
        missing = [name for name in DIAGNOSTIC_REQUIRED_COMMANDS if name not in command_names]
        invalid_callbacks = [command.name for command in registered if not inspect.iscoroutinefunction(command.callback)]
        add("ok", "Команды", f"Зарегистрировано hybrid-команд: **{len(registered)}**. Команды и обработчики обнаружены.")
        app_commands = list(bot.tree.get_commands())
        app_names = {command.name for command in app_commands}
        missing_app = sorted(command.name for command in registered if command.name not in app_names)
        add("ok" if not missing_app else "fail", "Slash-команды",
            f"В дереве Discord зарегистрировано: **{len(app_commands)}**." +
            ("" if not missing_app else " Отсутствуют: " + ", ".join(f"`/{name}`" for name in missing_app)))
        if COMMAND_SYNC_GUILD_ID:
            add("info", "Сервер синхронизации", f"Настроен тестовый сервер ID `{COMMAND_SYNC_GUILD_ID}`.")
        else:
            add("warn", "Сервер синхронизации", "DISCORD_TEST_GUILD_ID не задан: используется глобальная синхронизация; публикация может занять до часа.")

        # Static wiring check: rank assignment must explicitly publish to the chronicle.
        rank_command = bot.get_command("выдать_звание")
        try:
            rank_source = inspect.getsource(rank_command.callback) if rank_command else ""
            rank_publishes_to_chronicle = (
                "send_log" in rank_source
                and "CHRONICLE_CHANNEL_ID" in rank_source
                and "chronicle_sent" in rank_source
            )
            if rank_publishes_to_chronicle:
                add("ok", "Выдача званий → летопись", "Обработчик `/assign_rank` содержит отправку записи через `send_log` в `CHRONICLE_CHANNEL_ID` и проверяет результат отправки.")
            else:
                add("fail", "Выдача званий → летопись", "В обработчике `/assign_rank` не найдена полная связка публикации в летопись с проверкой результата отправки.")
        except (OSError, TypeError) as exc:
            add("warn", "Выдача званий → летопись", f"Не удалось проверить исходный код обработчика: `{type(exc).__name__}`.")

        if missing:
            add("fail", "Команды", "Не найдены обязательные команды: " + ", ".join(f"`/{name}`" for name in missing))
        else:
            add("ok", "Команды", "Все ключевые команды из контрольного списка зарегистрированы.")
        if invalid_callbacks:
            add("warn", "Команды", "Обработчики, которые не выглядят асинхронными: " + ", ".join(f"`/{name}`" for name in invalid_callbacks))
        required_aliases = {
            "профиль": ("проф",), "панель_наград": ("награды",),
            "выдать_награду": ("выдн",), "выдать_несколько_наград": ("выднпакет", "массоваянаграда"),
            "снять_награду": ("снн",), "история_наград": ("истн",),
            "проверитьбота": ("проверить_бота", "диагностикабота", "проверить", "провбот"),
        }
        missing_aliases = []
        for command_name, expected in required_aliases.items():
            command = bot.get_command(command_name)
            if command is None:
                missing_aliases.append(f"!{command_name}")
            else:
                missing_aliases.extend(f"!{alias} (для !{command_name})" for alias in expected if bot.get_command(alias) is not command)
        add("fail" if missing_aliases else "ok", "Короткие команды",
            "Не зарегистрированы: " + ", ".join(missing_aliases) if missing_aliases else "Все контрольные алиасы зарегистрированы и ведут к нужным командам.")
        names_text = " · ".join(f"/{command.name}" for command in sorted(registered, key=lambda item: item.name))
        add("info", "Список команд", names_text or "Команды не зарегистрированы.")

    # 2. Database: read-only integrity and schema checks.
    if section in ("всё", "база"):
        try:
            db.execute("SELECT 1").fetchone()
            quick_check = db.execute("PRAGMA quick_check").fetchone()
            integrity = quick_check[0] if quick_check else "нет результата"
            if integrity == "ok":
                add("ok", "База данных", f"SQLite доступна; `PRAGMA quick_check`: **{integrity}**.")
            else:
                add("fail", "База данных", f"Проверка целостности SQLite вернула: `{integrity}`.")
            existing_tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            missing_tables = sorted(set(DIAGNOSTIC_REQUIRED_COLUMNS) - existing_tables)
            if missing_tables:
                add("fail", "Схема БД", "Отсутствуют таблицы: " + ", ".join(f"`{name}`" for name in missing_tables))
            else:
                add("ok", "Схема БД", f"Все {len(DIAGNOSTIC_REQUIRED_COLUMNS)} основных таблиц существуют.")
            schema_issues = []
            for table, required in DIAGNOSTIC_REQUIRED_COLUMNS.items():
                if table not in existing_tables:
                    continue
                columns = {row[1] for row in db.execute(f'PRAGMA table_info("{table}")').fetchall()}
                missing_columns = sorted(required - columns)
                if missing_columns:
                    schema_issues.append(f"{table}: {', '.join(missing_columns)}")
            if schema_issues:
                add("fail", "Схема БД", "Не хватает столбцов: " + "; ".join(schema_issues))
            else:
                add("ok", "Схема БД", "Обязательные столбцы основных таблиц на месте.")

            # Check compatibility with legacy NOT NULL columns that are not
            # part of the current canonical schema (notably member_awards.actor_id).
            try:
                award_info = db.execute("PRAGMA table_info(member_awards)").fetchall()
                required_without_default = [r["name"] for r in award_info
                    if r["notnull"] and r["dflt_value"] is None and r["name"] not in
                    {"guild_id", "user_id", "award_id", "award_name", "emoji", "degree", "updated_at", "actor_id"}]
                if required_without_default:
                    add("fail", "Совместимость наград", "Есть обязательные неизвестные столбцы без DEFAULT: " + ", ".join(required_without_default))
                else:
                    add("ok", "Совместимость наград", "Схема member_awards совместима с выдачей наград, включая legacy actor_id.")
                db.execute("SELECT rank_name,rank_level,role_id FROM member_ranks WHERE guild_id=? AND user_id=? LIMIT 1", (ctx.guild.id, ctx.author.id)).fetchone()
                db.execute("SELECT emoji,award_name,degree FROM member_awards WHERE guild_id=? AND user_id=? ORDER BY award_id LIMIT 1", (ctx.guild.id, ctx.author.id)).fetchone()
                db.execute("SELECT id FROM warnings WHERE guild_id=? AND user_id=? AND active=1 ORDER BY id DESC LIMIT 1", (ctx.guild.id, ctx.author.id)).fetchone()
                add("ok", "Запросы профиля и наказаний", "SQL-запросы звания, наград и последнего активного предупреждения выполняются.")
            except sqlite3.Error as exc:
                add("fail", "Запросы профиля и наказаний", f"Ошибка SQL: `{type(exc).__name__}: {exc}`")
            try:
                db.execute("SAVEPOINT diagnostic_award_insert")
                award_info = db.execute("PRAGMA table_info(member_awards)").fetchall()
                test_values = {"guild_id": -1, "user_id": -1, "award_id": -1, "award_name": "Диагностическая запись",
                               "emoji": "🏅", "degree": 1, "updated_at": now_iso(), "awarded_at": now_iso(), "actor_id": -1}
                cols = [r["name"] for r in award_info if r["name"] in test_values]
                required = [r["name"] for r in award_info if r["notnull"] and r["dflt_value"] is None and r["name"] not in cols and r["pk"] == 0]
                if required:
                    raise sqlite3.OperationalError("не заполнены обязательные поля: " + ", ".join(required))
                marks = ",".join("?" for _ in cols)
                db.execute(f"INSERT OR REPLACE INTO member_awards({','.join(cols)}) VALUES({marks})", [test_values[c] for c in cols])
                db.execute("ROLLBACK TO diagnostic_award_insert")
                db.execute("RELEASE diagnostic_award_insert")
                add("ok", "Тест выдачи награды", "Пробная запись прошла и была полностью отменена; реальные данные не изменены.")
            except sqlite3.Error as exc:
                try:
                    db.execute("ROLLBACK TO diagnostic_award_insert")
                    db.execute("RELEASE diagnostic_award_insert")
                except sqlite3.Error:
                    pass
                add("fail", "Тест выдачи награды", f"Схема отклоняет запись награды: `{type(exc).__name__}: {exc}`")
            db_file = Path(DB_PATH).resolve()
            if db_file.exists():
                add("ok", "Файл БД", f"Файл найден: `{db_file.name}` · размер **{db_file.stat().st_size:,} байт**.")
            else:
                add("warn", "Файл БД", f"Файл `{db_file.name}` по текущему рабочему пути не найден. Проверьте, откуда запускается бот.")
        except sqlite3.Error as exc:
            add("fail", "База данных", f"Ошибка SQLite: `{type(exc).__name__}: {exc}`")

    if section in ("всё", "база", "команды"):
        add("ok" if len(RANK_ROLES) == 38 else "fail", "Каталог званий", f"Ролевых званий настроено: {len(RANK_ROLES)}/38.")
        add("ok" if len(AWARDS) == 50 else "fail", "Каталог наград", f"Наград настроено: {len(AWARDS)}/50.")
        add("ok", "Журнал действий персонала", f"Используется новый ID `{LOG_STAFF_ACTIONS_ID}`.")

    # 3. Channels, categories, roles and the bot's effective permissions.
    if section in ("всё", "каналы"):
        guild = ctx.guild
        me = guild.me or guild.get_member(bot.user.id)
        if me is None:
            add("fail", "Права", "Не удалось получить объект участника бота на этом сервере.")
        else:
            missing_permissions = []
            if not me.guild_permissions.manage_channels:
                missing_permissions.append("Управление каналами (создание/удаление тикетов и временных комнат)")
            if not me.guild_permissions.manage_roles:
                missing_permissions.append("Управление ролями (выдача/снятие ролей новичка и участника)")
            if missing_permissions:
                add("warn", "Права бота", "На уровне сервера не хватает: " + "; ".join(missing_permissions))
            else:
                add("ok", "Права бота", "Есть базовые серверные права на управление каналами и ролями.")

        welcome_banner_path = Path(__file__).resolve().parent / WELCOME_BANNER_FILENAME
        if welcome_banner_path.is_file():
            add("ok", "Баннер приветствия", f"Локальное изображение найдено: `{WELCOME_BANNER_FILENAME}`.")
        else:
            add("fail", "Баннер приветствия", f"Не найден `{WELCOME_BANNER_FILENAME}` рядом с файлом бота.")

        # Explicitly call out the destination used by rank and award announcements.
        chronicle_channel = guild.get_channel(CHRONICLE_CHANNEL_ID)
        if chronicle_channel is None:
            try:
                chronicle_channel = await guild.fetch_channel(CHRONICLE_CHANNEL_ID)
            except discord.NotFound:
                add("fail", "Канал публикации званий и наград", f"Летопись не найдена (`{CHRONICLE_CHANNEL_ID}`).")
            except discord.Forbidden:
                add("warn", "Канал публикации званий и наград", f"Нет доступа проверить летопись (`{CHRONICLE_CHANNEL_ID}`).")
            except discord.HTTPException as exc:
                add("warn", "Канал публикации званий и наград", f"Не удалось проверить летопись: `{type(exc).__name__}`.")
        if chronicle_channel is not None:
            if not isinstance(chronicle_channel, (discord.TextChannel, discord.Thread)):
                add("fail", "Канал публикации званий и наград", "Указанный ID летописи ведёт не в текстовый канал.")
            elif me is not None:
                chronicle_perms = chronicle_channel.permissions_for(me)
                chronicle_missing = [name for name in ("view_channel", "send_messages", "embed_links") if not getattr(chronicle_perms, name, False)]
                if chronicle_missing:
                    add("fail", "Канал публикации званий и наград", "В летописи не хватает прав: " + ", ".join(f"`{name}`" for name in chronicle_missing) + ".")
                else:
                    add("ok", "Канал публикации званий и наград", f"Летопись доступна для публикации званий и наград (`{CHRONICLE_CHANNEL_ID}`).")

        for channel_id, label, expected_type in DIAGNOSTIC_CHANNELS:
            channel = guild.get_channel(channel_id)
            if channel is None:
                try:
                    channel = await guild.fetch_channel(channel_id)
                except discord.NotFound:
                    add("fail", "Каналы", f"{label}: канал/категория не найдены (`{channel_id}`).")
                    continue
                except discord.Forbidden:
                    add("warn", "Каналы", f"{label}: Discord запретил проверить ID `{channel_id}`.")
                    continue
                except discord.HTTPException as exc:
                    add("warn", "Каналы", f"{label}: не удалось проверить ID `{channel_id}` ({type(exc).__name__}).")
                    continue
            type_ok = (
                (expected_type == "text" and isinstance(channel, (discord.TextChannel, discord.ForumChannel))) or
                (expected_type == "voice" and isinstance(channel, discord.VoiceChannel)) or
                (expected_type == "category" and isinstance(channel, discord.CategoryChannel))
            )
            if not type_ok:
                add("fail", "Каналы", f"{label}: найден объект неправильного типа (`{type(channel).__name__}`), ID `{channel_id}`.")
                continue
            if me is not None and expected_type in ("text", "category"):
                perms = channel.permissions_for(me)
                needed = [name for name in ("view_channel", "send_messages", "embed_links") if not getattr(perms, name, False)] if expected_type == "text" else []
                if needed:
                    add("fail", "Права каналов", f"{label}: не хватает прав **{', '.join(needed)}**.")
                elif expected_type == "text":
                    add("ok", "Каналы", f"{label}: найден, доступен для отправки сообщений и Embed.")
                else:
                    add("ok", "Каналы", f"{label}: категория найдена.")
            elif expected_type == "voice":
                perms = channel.permissions_for(me) if me is not None else None
                if perms is not None and (not perms.view_channel or not perms.connect):
                    add("fail", "Права каналов", f"{label}: не хватает `view_channel` и/или `connect`.")
                else:
                    add("ok", "Каналы", f"{label}: голосовой триггер найден.")

        for role_id, label, assignable in DIAGNOSTIC_ROLES:
            role = guild.get_role(role_id)
            if role is None:
                add("fail", "Роли", f"{label}: роль не найдена (`{role_id}`).")
            elif assignable and me is not None and me.top_role <= role:
                add("warn", "Роли", f"{label}: роль найдена, но находится выше или на одном уровне с высшей ролью бота; бот не сможет ею управлять.")
            else:
                add("ok", "Роли", f"{label}: роль найдена.")

    # 4. Persistent views and panels. Panel messages themselves are not stored by this code.
    if section in ("всё", "панели"):
        guild = ctx.guild
        me = guild.me or guild.get_member(bot.user.id)
        persistent_views = list(getattr(bot, "persistent_views", ()))
        view_names = {type(view).__name__ for view in persistent_views}
        for view_name in ("ApplyView", "TicketInterviewView", "ComplaintSubmitView"):
            if view_name in view_names:
                add("ok", "Интерактивные панели", f"Постоянная View `{view_name}` зарегистрирована.")
            elif bot.is_ready():
                add("fail", "Интерактивные панели", f"Постоянная View `{view_name}` не найдена среди зарегистрированных.")
            else:
                add("warn", "Интерактивные панели", f"`{view_name}` пока нельзя подтвердить: бот ещё не готов.")
        room_view_registered = any(type(view).__name__ == "TempRoomControlView" for view in getattr(bot, "persistent_views", ()))
        if room_view_registered:
            add("ok", "Меню временных комнат", "Постоянная View `TempRoomControlView` зарегистрирована: кнопки сохраняют работоспособность после перезапуска.")
        elif bot.is_ready():
            add("fail", "Меню временных комнат", "`TempRoomControlView` не зарегистрирована; кнопки меню не будут восстанавливаться после перезапуска.")
        else:
            add("warn", "Меню временных комнат", "Бот ещё не готов; регистрацию постоянной панели пока нельзя подтвердить.")
        room_view = globals().get("TempRoomControlView")
        if room_view is not None:
            custom_ids = {item.custom_id for item in room_view().children if getattr(item, "custom_id", None)}
            expected_ids = {"imperium:temp_room:raise", "imperium:temp_room:limit", "imperium:temp_room:rename", "imperium:temp_room:kick"}
            if expected_ids.issubset(custom_ids):
                add("ok", "Кнопки временных комнат", "Все 4 кнопки управления объявлены с постоянными custom_id.")
            else:
                add("fail", "Кнопки временных комнат", "Не найдены кнопки: " + ", ".join(sorted(expected_ids - custom_ids)))
        for trigger_id, trigger_label in (
            (TEMP_VOICE_TRIGGER_ID, "соклановцев"),
            (NEWCOMER_TEMP_VOICE_TRIGGER_ID, "новичков"),
        ):
            trigger = guild.get_channel(trigger_id)
            if trigger is None:
                try:
                    trigger = await guild.fetch_channel(trigger_id)
                except discord.NotFound:
                    add("fail", "Триггеры временных комнат", f"Триггер зоны {trigger_label} не найден (`{trigger_id}`).")
                    continue
                except discord.Forbidden:
                    add("warn", "Триггеры временных комнат", f"Нет доступа проверить триггер зоны {trigger_label} (`{trigger_id}`).")
                    continue
                except discord.HTTPException as exc:
                    add("warn", "Триггеры временных комнат", f"Не удалось проверить триггер зоны {trigger_label} (`{trigger_id}`): {type(exc).__name__}.")
                    continue
            if not isinstance(trigger, discord.VoiceChannel):
                add("fail", "Триггеры временных комнат", f"Объект зоны {trigger_label} (`{trigger_id}`) не является голосовым каналом.")
                continue
            if me is None:
                add("fail", "Триггеры временных комнат", f"Не удалось получить права бота для зоны {trigger_label}.")
                continue
            perms = trigger.permissions_for(me)
            trigger_missing = [name for name in ("view_channel", "connect") if not getattr(perms, name, False)]
            if trigger_missing:
                add("fail", "Права временных комнат", f"На триггере зоны {trigger_label} не хватает: " + ", ".join(f"`{name}`" for name in trigger_missing) + ".")
            category = trigger.category
            if category is None:
                add("fail", "Категории временных комнат", f"У триггера зоны {trigger_label} не задана категория, в которой создавать комнату.")
            else:
                category_perms = category.permissions_for(me)
                category_missing = [name for name in ("view_channel", "manage_channels") if not getattr(category_perms, name, False)]
                if category_missing:
                    add("fail", "Права временных комнат", f"В категории зоны {trigger_label} не хватает: " + ", ".join(f"`{name}`" for name in category_missing) + ".")
                else:
                    add("ok", "Категории временных комнат", f"Категория зоны {trigger_label} найдена; бот может создавать в ней каналы.")
            if not me.guild_permissions.move_members:
                add("fail", "Права временных комнат", f"У бота нет серверного права `move_members`, необходимого для переноса пользователя из триггера зоны {trigger_label}.")
            if not me.guild_permissions.manage_channels:
                add("fail", "Права временных комнат", "У бота нет серверного права `manage_channels`.")
            if not me.guild_permissions.move_members and not me.guild_permissions.manage_channels:
                pass
            if not trigger_missing and category is not None and not category_missing:
                add("ok", "Триггеры временных комнат", f"Триггер зоны {trigger_label} настроен для создания временных комнат.")
        if me is not None and not me.guild_permissions.move_members:
            add("fail", "Отключение участников", "Боту не выдано серверное право `move_members`; кнопка «Выгнать участника» не сможет отключать людей.")
        elif me is not None:
            add("ok", "Отключение участников", "У бота есть серверное право `move_members`; дополнительно проверяется иерархия ролей.")
        active_room_rows = db.execute(
            "SELECT channel_id,control_message_id FROM temp_rooms WHERE guild_id=?", (guild.id,)
        ).fetchall()
        checked_panels = 0
        missing_panels = []
        for room_row in active_room_rows:
            room = guild.get_channel(room_row["channel_id"])
            if not isinstance(room, discord.VoiceChannel):
                continue
            if not room_row["control_message_id"]:
                missing_panels.append(str(room.id))
                continue
            try:
                await room.fetch_message(room_row["control_message_id"])
                checked_panels += 1
            except discord.NotFound:
                missing_panels.append(str(room.id))
            except (discord.Forbidden, discord.HTTPException):
                add("warn", "Панели активных комнат", f"Не удалось проверить панель комнаты `{room.id}` из-за ограничений Discord.")
        if missing_panels:
            add("fail", "Панели активных комнат", "Не найдена сохранённая панель в комнатах: " + ", ".join(f"`{room_id}`" for room_id in missing_panels) + ". Перезапуск или повторное создание панели устранит это, если у бота есть нужные права.")
        else:
            add("ok", "Панели активных комнат", f"Проверено панелей активных временных комнат: **{checked_panels}**.")
        try:
            pending_apps = db.execute("SELECT COUNT(*) FROM applications WHERE guild_id=? AND status='pending'", (ctx.guild.id,)).fetchone()[0]
            active_complaints = db.execute("SELECT COUNT(*) FROM complaints WHERE guild_id=? AND status IN ('pending','in_progress')", (ctx.guild.id,)).fetchone()[0]
            open_events = db.execute("SELECT COUNT(*) FROM events WHERE guild_id=? AND status='open'", (ctx.guild.id,)).fetchone()[0]
            add("info", "Восстановление кнопок", f"Открытых заявок: **{pending_apps}** · активных жалоб: **{active_complaints}** · открытых событий: **{open_events}**. Для этих записей бот восстанавливает динамические View при запуске.")
        except sqlite3.Error as exc:
            add("fail", "Восстановление кнопок", f"Не удалось проверить записи для восстановления: `{exc}`")
        add("warn", "Публикация панелей", "Факт наличия уже отправленных сообщений-панелей нельзя надёжно подтвердить: их message_id не сохраняются в настройках. Проверьте в Discord, что панели заявок и жалоб действительно опубликованы.")

    # 5. Background loops and the XP worker.
    if section in ("всё", "задачи"):
        loop_checks = (
            ("refresh_xp_leaderboards", "Обновление рейтингов XP"),
            ("refresh_server_counters", "Счётчики участников и временных комнат"),
            ("alliance_ad_maintenance", "Сроки и ежедневное поднятие союзной рекламы"),
            ("automatic_backup", "Автоматические резервные копии"),
            ("monthly_log_cleanup", "Очистка старых журналов"),
            ("anniversary_check", "Годовщины участников"),
            ("event_reminder_check", "Напоминания о событиях"),
            ("prune_anti_spam_state", "Очистка состояния антиспама"),
        )
        for attr, label in loop_checks:
            loop = globals().get(attr)
            if loop is None:
                add("fail", "Фоновые задачи", f"{label}: объект задачи не найден.")
            elif loop.is_running():
                add("ok", "Фоновые задачи", f"{label}: запущена.")
            else:
                add("fail", "Фоновые задачи", f"{label}: НЕ запущена.")
        worker = xp_worker_task
        if worker is not None and not worker.done():
            add("ok", "Фоновые задачи", "Обработчик очереди XP запущен.")
        else:
            add("fail", "Фоновые задачи", "Обработчик очереди XP не запущен или завершился.")

    failures = sum(1 for status, _, _ in results if status == "fail")
    warnings = sum(1 for status, _, _ in results if status == "warn")
    passed = sum(1 for status, _, _ in results if status == "ok")
    status_color = discord.Color.red() if failures else (discord.Color.orange() if warnings else discord.Color.green())
    status_label = "Обнаружены ошибки" if failures else ("Есть предупреждения" if warnings else "Критических проблем не найдено")
    summary = imperium_embed(
        title="⚙️ Диагностика Империум Майнкрафтус",
        description=(
            f"**Раздел:** `{section}`\n**Итог:** {status_label}\n\n"
            f"🟢 Успешно: **{passed}**\n🔴 Ошибки: **{failures}**\n🟠 Предупреждения: **{warnings}**\n\n"
            "Проверка безопасная: команды наказаний, удаления и изменения данных не запускаются."
        ),
        color=status_color,
    )
    summary.set_footer(text=f"Запросил: {ctx.author.display_name} • Диагностика не заменяет ручной тест кнопок")
    await ctx.reply(embed=summary)

    # Keep embeds below Discord's field and character limits.
    for start in range(0, len(results), 20):
        chunk = results[start:start + 20]
        page = imperium_embed(title=f"📋 Подробности проверки • {start // 20 + 1}", color=IMPERIUM_GOLD)
        for status, category, message in chunk:
            icon = {"ok": "🟢", "fail": "🔴", "warn": "🟠", "info": "ℹ️"}.get(status, "•")
            value = message[:1024] if message else "—"
            page.add_field(name=f"{icon} {category}"[:256], value=value, inline=False)
        await ctx.send(embed=page)


class DiagnosticsInteractionContext:
    """Small adapter so the native /bot_diagnostics endpoint reuses the same report."""
    def __init__(self, interaction: discord.Interaction):
        self.interaction = interaction
        self.guild = interaction.guild
        self.author = interaction.user

    async def defer(self, *, ephemeral=True, thinking=True):
        if not self.interaction.response.is_done():
            await self.interaction.response.defer(ephemeral=ephemeral, thinking=thinking)

    async def reply(self, content, **kwargs):
        kwargs.setdefault("ephemeral", True)
        if self.interaction.response.is_done():
            return await self.interaction.followup.send(content, **kwargs)
        return await self.interaction.response.send_message(content, **kwargs)

    async def send(self, **kwargs):
        kwargs.setdefault("ephemeral", True)
        if self.interaction.response.is_done():
            return await self.interaction.followup.send(**kwargs)
        return await self.interaction.response.send_message(**kwargs)


async def app_is_admin(interaction: discord.Interaction) -> bool:
    member = interaction.user
    return interaction.guild is not None and (
        member.guild_permissions.manage_guild
        or member.guild_permissions.administrator
        or any(role.id == INTERVIEW_ADMIN_ROLE_ID for role in getattr(member, "roles", ()))
    )


@bot.tree.command(
    name="bot_diagnostics",
    description="Run a read-only health check of the test bot."
)
@discord.app_commands.rename(section="раздел")
@discord.app_commands.check(app_is_admin)
async def bot_diagnostics_english(
    interaction: discord.Interaction,
    section: str = "всё"
):
    """Compatibility endpoint for the old English command name."""
    adapter = DiagnosticsInteractionContext(interaction)
    await bot_diagnostics.callback(adapter, section)


# ----------------------------- HELP / ERRORS --------------------------

HELP_CATEGORIES = {
    "participants": ("👤 Участникам", ""),
    "moderation": ("🛡️ Команда и модерация", ""),
    "events": ("📅 События и турниры", ""),
    "voice": ("🔊 Временные комнаты", ""),
    "profile": ("🪪 Профили, звания и награды", ""),
    "staff": ("🛡️ Работа персонала", ""),
    "all": ("📚 Все команды", ""),
}

HELP_DESCRIPTIONS = {
    "выдать_предупреждение": "Выдаёт участнику предупреждение с причиной и сохраняет запись в истории.",
    "список_предупреждений": "Показывает историю предупреждений выбранного участника.",
    "снять_предупреждение": "Снимает активное предупреждение по номеру, не удаляя историю.",
    "опубликовать_рекламу": "Впервые публикует основной рекламный пост, а при повторном вызове редактирует существующий.",
    "уровень": "Показывает уровень и количество опыта выбранного участника. Если участник не указан, показывает ваши данные.",
    "топ_новичков": "Показывает таблицу участников с наибольшим количеством опыта.",
    "ежедневные_задания": "Показывает доступные ежедневные задания и условия получения дополнительного опыта.",
    "настроить_опыт": "Показывает справку по системе опыта и её настройкам.",
    "помощь": "Открывает справочник команд Империума.",
    "предложение": "Отправляет предложение администрации сервера на рассмотрение.",
    "добавить_работу": "Публикует вашу работу в галерее.",
    "галерея": "Показывает опубликованные работы выбранного участника или вашу галерею.",
    "летопись": "Показывает список опубликованных записей истории Империума.",
    "панель_заявок": "Размещает панель набора с кнопкой открытия анкеты.",
    "изображение_заявок": "Меняет изображение панели набора.",
    "панель_жалоб": "Размещает панель подачи обращений и жалоб.",
    "очистка_сообщений": "Удаляет указанное количество последних сообщений в текущем канале.",
    "очистить_старые_журналы": "Удаляет старые записи бота из настроенных каналов журналов.",
    "помощь_модерации": "Показывает инструкцию по инструментам модерации.",
    "проверитьбота": "Проверяет состояние бота, базы данных, каналов, панелей и фоновых задач.",
    "решение_по_предложению": "Принимает решение по предложению участника.",
    "создать_событие": "Создаёт событие и публикует его для участников.",
    "закрыть_событие": "Закрывает ранее созданное событие.",
    "создать_турнир": "Создаёт турнир.",
    "закрыть_турнир": "Закрывает турнир.",
    "победитель_турнира": "Записывает победителя выбранного турнира.",
    "опубликовать_расписание": "Публикует расписание на выбранную дату.",
    "создать_опрос": "Создаёт опрос для участников сервера.",
    "добавить_летопись": "Добавляет запись в историю развития Империума.",
    "переименовать_комнату": "Меняет название вашей временной голосовой комнаты.",
    "лимит_комнаты": "Меняет лимит участников вашей временной голосовой комнаты.",
    "профиль": "Показывает профиль участника.",
    "достижения": "Показывает достижения участника.",
    "панель_наград": "Показывает панель наград.",
    "выдать_награду": "Выдаёт участнику выбранную награду.",
    "выдать_несколько_наград": "Выдаёт участнику несколько наград за один раз.",
    "снять_награду": "Снимает ранее выданную награду.",
    "история_наград": "Показывает историю выдачи и снятия наград.",
    "список_званий": "Показывает список званий Империума.",
    "выдать_звание": "Назначает участнику звание и записывает изменение в историю.",
    "снять_звание": "Снимает звание участника; уполномоченная скрытая роль может выполнить действие тихо или от имени системы.",
    "история_званий": "Показывает историю изменений званий выбранного участника.",
    "очистить_историю_званий": "Очищает историю званий выбранного участника, не меняя текущее звание.",
    "массовая_очистка_истории": "Открывает подтверждение очистки истории званий всех участников.",
    "панель_администратора": "Открывает административную панель сервера.",
    "записать_задачу": "Добавляет задачу сотруднику.",
    "статистика_персонала": "Показывает статистику активности персонала.",
    "список_участников": "Показывает список участников, записавшихся на событие.",
    "отметить_посещение": "Отмечает присутствие участника на событии.",
    "резервная_копия": "Создаёт резервную копию базы данных, не заменяя рабочую.",
    "объявить_императора": "Публикует объявление о назначении или статусе Императора.",
    "очистить_галерею": "Удаляет записи галереи выбранного участника.",
    "перенумеровать_галерею": "Изменяет номер записи в галерее.",
}

HELP_DESCRIPTIONS.update({
    "создать_счётчики": "Создаёт и сохраняет два голосовых счётчика: всех участников и активных временных комнат.",
    "установить_баннер": "Сохраняет локальное изображение для приветствия, панели заявок или меню временных комнат.",
    "установить_картинку_комнаты": "Устанавливает PNG-изображение меню временных голосовых комнат.",
    "опубликовать_информацию": "Создаёт или редактирует официальную публикацию; длинный текст можно приложить TXT-файлом UTF-8, бот разобьёт его на последовательные сообщения.",
    "снять_информацию": "Вручную снимает официальную публикацию и не восстанавливает её автоматически.",
    "панель_союзников": "Открывает приватный список рекламных публикаций союзного вестника и способы управления ими.",
    "создать_союзную_рекламу": "Создаёт рекламную публикацию союзного Discord-сервера на 24 часа или 7 дней.",
    "изменить_союзную_рекламу": "Изменяет текст, ссылку, изображение и срок активной союзной публикации.",
    "снять_союзную_рекламу": "Вручную удаляет союзную публикацию и помечает её как снятую.",
    "контакты_сотрудничества": "Публикует или редактирует публичный пост с контактами представителей Империума.",
    "панель_медиа": "Открывает приватную панель управления официальными публикациями медиа и площадок.",
    "установить_титул": "Устанавливает титул профиля. Открытие: уровень 1 — Новичок; 3 — Осваивающийся; 5 — Проверенный участник; 8 — Ветеран общения; 10 — Гордость Империума.",
    "цвет_профиля": "Меняет цвет оформления профиля; функция открывается с 3-го уровня.",
    "передать_комнату": "Передаёт владение текущей временной комнатой другому участнику.",
    "добавить_модератора_комнаты": "Назначает участника модератором текущей временной комнаты.",
    "дать_доступ_в_комнату": "Выдаёт участнику индивидуальный доступ к текущей временной комнате.",
    "забрать_доступ_из_комнаты": "Отзывает индивидуальный доступ участника к текущей временной комнате.",
    "заблокировать_в_комнате": "Блокирует участнику вход в текущую временную комнату.",
    "разблокировать_в_комнате": "Снимает блокировку доступа к текущей временной комнате.",
})

HELP_GROUPS = {
    "participants": {"уровень", "топ_новичков", "ежедневные_задания", "настроить_опыт", "предложение", "добавить_работу", "галерея", "летопись", "помощь"},
    "moderation": {"выдать_предупреждение", "список_предупреждений", "снять_предупреждение", "панель_заявок", "изображение_заявок", "панель_жалоб", "очистка_сообщений", "очистить_старые_журналы", "помощь_модерации", "проверитьбота", "решение_по_предложению", "очистить_галерею", "перенумеровать_галерею"},
    "events": {"создать_событие", "закрыть_событие", "создать_турнир", "закрыть_турнир", "победитель_турнира", "опубликовать_расписание", "создать_опрос", "добавить_летопись"},
    "voice": {"переименовать_комнату", "лимит_комнаты", "передать_комнату", "добавить_модератора_комнаты", "дать_доступ_в_комнату", "забрать_доступ_из_комнаты", "заблокировать_в_комнате", "разблокировать_в_комнате", "установить_картинку_комнаты"},
    "profile": {"профиль", "достижения", "установить_титул", "цвет_профиля", "панель_наград", "выдать_награду", "выдать_несколько_наград", "снять_награду", "история_наград", "список_званий", "выдать_звание", "снять_звание", "история_званий", "очистить_историю_званий", "массовая_очистка_истории"},
    "staff": {"создать_счётчики", "установить_баннер", "опубликовать_информацию", "снять_информацию", "опубликовать_рекламу", "панель_союзников", "создать_союзную_рекламу", "изменить_союзную_рекламу", "снять_союзную_рекламу", "контакты_сотрудничества", "панель_медиа", "панель_администратора", "записать_задачу", "статистика_персонала", "список_участников", "отметить_посещение", "резервная_копия", "объявить_императора"},
}

def rebuild_help_categories():
    """Build help pages from registered hybrid commands, including after a restart."""
    titles = {
        key: value[0] for key, value in HELP_CATEGORIES.items()
        if key in {"participants", "moderation", "events", "voice", "profile", "staff"}
    }
    grouped = {key: [] for key in titles}
    all_lines = []
    registered = [
        command for command in bot.walk_commands()
        if isinstance(command, commands.HybridCommand)
    ]
    seen_names = set()
    for command in sorted(registered, key=lambda item: item.name):
        seen_names.add(command.name)
        description = HELP_DESCRIPTIONS.get(
            command.name, "Описание этой команды ещё нужно дополнить."
        )
        line = f"**/{command.name}** — {description}"
        all_lines.append(line)
        for category, names in HELP_GROUPS.items():
            if command.name in names:
                grouped[category].append(line)
                break
    # Also list native app commands that are not HybridCommands.
    for app_command in sorted(bot.tree.get_commands(), key=lambda item: item.name):
        if app_command.name in seen_names:
            continue
        description = app_command.description or "Встроенная команда приложения."
        line = f"**/{app_command.name}** — {description}"
        all_lines.append(line)
        grouped.setdefault("staff", []).append(line)

    rebuilt = {key: (title, "\n\n".join(grouped[key]) or "В этой категории пока нет команд.")
               for key, title in titles.items()}

    # Discord embed descriptions are limited to 4096 characters.
    pages = []
    current = []
    current_length = 0
    for line in all_lines:
        extra = len(line) + (2 if current else 0)
        if current and current_length + extra > 3500:
            pages.append("\n\n".join(current))
            current = []
            current_length = 0
        current.append(line)
        current_length += len(line) + (2 if len(current) > 1 else 0)
    if current:
        pages.append("\n\n".join(current))
    if not pages:
        pages = ["Команды пока не зарегистрированы."]

    rebuilt["all"] = (f"📚 Все команды · часть 1/{len(pages)}", pages[0])
    for index, page in enumerate(pages[1:], start=2):
        rebuilt[f"all_{index}"] = (f"📚 Все команды · часть {index}/{len(pages)}", page)

    HELP_CATEGORIES.clear()
    HELP_CATEGORIES.update(rebuilt)

class HelpCategorySelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label=title, value=key, description="Показать команды этой категории")
            for key, (title, _) in HELP_CATEGORIES.items()
        ]
        super().__init__(placeholder="Выберите категорию команд…", options=options, custom_id="imperium:help_category")

    async def callback(self, interaction: discord.Interaction):
        title, commands_text = HELP_CATEGORIES.get(
            self.values[0], ("Справочник команд", "Категория не найдена. Повторно вызовите /помощь.")
        )
        embed = imperium_embed(
            title=f"⚔️ Империум Майнкрафтус • {title}",
            description=commands_text[:4000],
            color=IMPERIUM_GOLD
        )
        embed.set_footer(text="Все команды доступны через / • Выберите другую категорию в меню ниже")
        await interaction.response.edit_message(embed=embed, view=self.view)

class HelpCategoryView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(HelpCategorySelect())


async def ensure_command_help_panel(guild: discord.Guild):
    """Keep one persistent command-category menu in the configured bot-commands channel."""
    channel = guild.get_channel(BOT_COMMANDS_CHANNEL_ID)
    if channel is None:
        try:
            channel = await guild.fetch_channel(BOT_COMMANDS_CHANNEL_ID)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException) as exc:
            print(f"[HELP PANEL] Не удалось получить канал {BOT_COMMANDS_CHANNEL_ID}: {type(exc).__name__}")
            return
    if not isinstance(channel, discord.TextChannel):
        print(f"[HELP PANEL] Канал {BOT_COMMANDS_CHANNEL_ID} не является текстовым каналом.")
        return

    rebuild_help_categories()
    embed = imperium_embed(
        title="📚 Команды Империума Майнкрафтус",
        description=(
            "Добро пожаловать в справочник команд!\n\n"
            "Выберите нужную категорию в меню ниже, чтобы увидеть доступные команды "
            "и краткое описание каждой из них.\n\n"
            "📖 **Все команды** — полный список команд бота.\n"
            "Команды вызываются через символ `/`. Доступность отдельных команд "
            "зависит от ваших прав на сервере."
        ),
        color=IMPERIUM_GOLD,
    )
    embed.set_footer(text="Империум Майнкрафтус • Справочник команд")
    setting_key = f"bot_commands_help_panel:{guild.id}"
    saved_message_id = get_setting(setting_key)
    message = None
    if saved_message_id:
        try:
            message = await channel.fetch_message(int(saved_message_id))
        except (ValueError, discord.NotFound):
            message = None
        except (discord.Forbidden, discord.HTTPException) as exc:
            print(f"[HELP PANEL] Не удалось проверить прежнюю панель: {type(exc).__name__}")
            return

    try:
        if message is not None:
            await message.edit(content=None, embed=embed, view=HelpCategoryView())
        else:
            message = await channel.send(embed=embed, view=HelpCategoryView())
            set_setting(setting_key, str(message.id))
        print(f"[HELP PANEL] Панель команд доступна в канале {channel.id}.")
    except (discord.Forbidden, discord.HTTPException) as exc:
        print(f"[HELP PANEL] Не удалось опубликовать панель команд: {type(exc).__name__}: {exc}")


@bot.hybrid_command(name="помощь", aliases=["команды"])
async def help_command(ctx):
    rebuild_help_categories()
    title, commands_text = HELP_CATEGORIES["participants"]
    embed = imperium_embed(
        title=f"⚔️ Империум Майнкрафтус • {title}",
        description=commands_text[:4000],
        color=IMPERIUM_GOLD
    )
    embed.set_footer(text="Выберите категорию в меню ниже • Все команды доступны через /")
    await ctx.reply(embed=embed, view=HelpCategoryView())

@tasks.loop(minutes=10)
async def prune_anti_spam_state():
    """Keep per-user anti-spam dictionaries from growing forever."""
    now = datetime.now(timezone.utc)
    for key, (_content, stamp) in list(recent_messages.items()):
        if (now - stamp).total_seconds() > 120:
            recent_messages.pop(key, None)
    for key, expires_at in list(rank_command_suppression_until.items()):
        if expires_at <= now:
            rank_command_suppression_until.pop(key, None)
    for key, stamps in list(message_bursts.items()):
        while stamps and (now - stamps[0]).total_seconds() > 10:
            stamps.popleft()
        if not stamps:
            message_bursts.pop(key, None)
            if key not in spam_strike_history:
                spam_strikes.pop(key, None)
    for key, history in list(newcomer_repeat_history.items()):
        while history and (now - history[0][0]).total_seconds() > NEWCOMER_REPEAT_WINDOW_SECONDS:
            history.popleft()
        if not history:
            newcomer_repeat_history.pop(key, None)
    for key, strikes in list(spam_strike_history.items()):
        while strikes and (now - strikes[0]).total_seconds() > 30 * 60:
            strikes.popleft()
        if not strikes:
            spam_strike_history.pop(key, None)
            spam_strikes.pop(key, None)


async def sync_application_commands():
    """Publish commands globally, or only to the explicitly configured guild."""
    global commands_synced
    if commands_synced:
        return

    target_guild = None
    if COMMAND_SYNC_GUILD_ID:
        if bot.get_guild(COMMAND_SYNC_GUILD_ID) is None:
            raise RuntimeError(
                f"Сервер синхронизации {COMMAND_SYNC_GUILD_ID} не найден среди серверов бота. "
                "Проверьте DISCORD_TEST_GUILD_ID и приглашение именно этого приложения."
            )
        target_guild = discord.Object(id=COMMAND_SYNC_GUILD_ID)

    for attempt in range(1, 4):
        try:
            if target_guild is not None:
                # Fast guild-only sync: global registrations are deliberately not modified.
                bot.tree.copy_global_to(guild=target_guild)
                synced = await bot.tree.sync(guild=target_guild)
                scope = f"только сервер {COMMAND_SYNC_GUILD_ID}"
            else:
                synced = await bot.tree.sync()
                scope = "глобально"

            commands_synced = True
            print(
                f"Slash-команды синхронизированы {scope}: {len(synced)}; "
                f"Application ID: {bot.application_id}; Bot ID: {bot.user.id}"
            )
            for command in sorted(synced, key=lambda item: item.name):
                print(f"  /{command.name}")
            return
        except Exception as exc:
            if attempt >= 3:
                raise
            delay = attempt * 5
            print(
                f"Попытка синхронизации {attempt}/3 не удалась: "
                f"{type(exc).__name__}: {exc!r}. Повтор через {delay} сек."
            )
            await asyncio.sleep(delay)


@bot.event
async def on_ready():
    global startup_reconciled, xp_worker_task
    # init_db() already ran in main() before bot.run(); do not repeat schema
    # checks/migrations on every Discord reconnect.

    if xp_worker_task is None or xp_worker_task.done():
        xp_worker_task = asyncio.create_task(xp_queue_worker(), name="imperium-xp-worker")

    if not refresh_xp_leaderboards.is_running():
        refresh_xp_leaderboards.start()
    if not prune_anti_spam_state.is_running():
        prune_anti_spam_state.start()
    if not automatic_backup.is_running():
        automatic_backup.start()
    if not monthly_log_cleanup.is_running():
        monthly_log_cleanup.start()
    if not anniversary_check.is_running():
        anniversary_check.start()
    if not event_reminder_check.is_running():
        event_reminder_check.start()
    if not refresh_server_counters.is_running():
        refresh_server_counters.start()
    if not alliance_ad_maintenance.is_running():
        alliance_ad_maintenance.start()

    # Keep trying on reconnect if Discord rejected the previous sync.
    if not commands_synced:
        try:
            await sync_application_commands()
        except Exception as exc:
            print(
                "ОШИБКА СИНХРОНИЗАЦИИ SLASH-КОМАНД: "
                f"{type(exc).__name__}: {exc!r}"
            )
            traceback.print_exc()

    if startup_reconciled:
        print(f"Бот переподключён: {bot.user} (ID: {bot.user.id})")
        return

    bot.add_view(ApplyView())
    bot.add_view(TicketInterviewView())
    bot.add_view(ComplaintSubmitView())
    bot.add_view(TempRoomControlView())
    bot.add_view(ProfilePanelView())
    # Rebuild help content before restoring persistent selectors on old messages.
    rebuild_help_categories()
    bot.add_view(HelpCategoryView())
    # Restore or publish exactly one control panel for every currently active temporary room.
    for room_row in db.execute("SELECT guild_id,channel_id,control_message_id FROM temp_rooms").fetchall():
        guild = bot.get_guild(room_row["guild_id"])
        room = guild.get_channel(room_row["channel_id"]) if guild else None
        if not isinstance(room, discord.VoiceChannel):
            continue
        panel_exists = False
        if room_row["control_message_id"]:
            try:
                await room.fetch_message(room_row["control_message_id"])
                panel_exists = True
            except discord.NotFound:
                panel_exists = False
            except (discord.Forbidden, discord.HTTPException):
                print(f"Не удалось проверить панель временной комнаты {room.id}; повторная публикация пропущена.")
                panel_exists = True
        if not panel_exists:
            try:
                await post_temp_room_panel(room)
            except (discord.Forbidden, discord.HTTPException) as exc:
                print(f"Не удалось опубликовать панель временной комнаты {room.id}: {exc!r}")
    # Restore persistent buttons only once per process startup.
    for event in db.execute("SELECT id FROM events WHERE status='open'").fetchall():
        bot.add_view(EventSignupView(event["id"]))
    for row in db.execute("SELECT id FROM applications WHERE status='pending'").fetchall():
        bot.add_view(ApplicationReviewView(row["id"]))
    for row in db.execute("SELECT id FROM complaints WHERE status IN ('pending','in_progress')").fetchall():
        bot.add_view(ComplaintReviewView(row["id"]))

    for guild in bot.guilds:
        try:
            await ensure_command_help_panel(guild)
        except Exception as exc:
            print(f"[HELP PANEL] Ошибка панели команд для сервера {guild.id}: {type(exc).__name__}: {exc}")
        # One bulk insert replaces repeated per-member INSERT/commit calls.
        member_rows = [
            (guild.id, member.id, (member.joined_at or datetime.now(timezone.utc)).isoformat())
            for member in guild.members if not member.bot
        ]
        if member_rows:
            db.executemany(
                "INSERT OR IGNORE INTO member_stats(guild_id,user_id,joined_at,message_count) VALUES(?,?,?,0)",
                member_rows
            )
            db.commit()

        # Backfill only members who still carry the newcomer role; once that role is removed,
        # their newcomer ranking entry is intentionally not recreated.
        newcomer_role = guild.get_role(NEWCOMER_ROLE_ID)
        if newcomer_role:
            for member in guild.members:
                if not member.bot and newcomer_role in member.roles:
                    db.execute("INSERT OR IGNORE INTO newcomer_entries(guild_id,user_id,joined_at) VALUES(?,?,?)",
                               (guild.id, member.id, (member.joined_at or datetime.now(timezone.utc)).isoformat()))
            db.commit()
        await publish_xp_top(guild)
        try:
            await ensure_server_counters(guild)
        except (discord.Forbidden, discord.HTTPException) as exc:
            print(f"Не удалось создать/восстановить счётчики сервера {guild.id}: {exc!r}")
        try:
            await ensure_profile_panel(guild)
        except (discord.Forbidden, discord.HTTPException) as exc:
            print(f"Не удалось проверить панель профиля на сервере {guild.id}: {type(exc).__name__}")

        for room in db.execute("SELECT channel_id FROM temp_rooms WHERE guild_id=? AND room_type='trigger'", (guild.id,)).fetchall():
            channel = guild.get_channel(room["channel_id"])
            if channel is None or (isinstance(channel, discord.VoiceChannel) and not channel.members):
                db.execute("DELETE FROM temp_rooms WHERE guild_id=? AND channel_id=?", (guild.id, room["channel_id"]))
                if channel is not None:
                    try:
                        await channel.delete(reason="Очистка пустой временной комнаты после перезапуска")
                    except discord.HTTPException:
                        pass
        db.commit()

    startup_reconciled = True
    print(f"Бот запущен: {bot.user} (ID: {bot.user.id})")
    print("База данных imperium.db подключена; существующие данные сохранены.")


@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: discord.app_commands.AppCommandError):
    original = getattr(error, "original", error)
    detail = "".join(traceback.format_exception(type(original), original, original.__traceback__))[-3500:]
    print(f"Slash-команда завершилась ошибкой: {detail}")
    if isinstance(error, discord.app_commands.CheckFailure):
        message = "У вас недостаточно прав для этой команды."
    else:
        message = "Не удалось выполнить Slash-команду. Подробности записаны в консоль."
    try:
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)
    except discord.HTTPException as reply_error:
        print(f"Не удалось отправить сообщение об ошибке Slash-команды: {reply_error!r}")


def main():
    init_db()
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        token = getpass.getpass("Введите токен Discord-бота (ввод скрыт): ").strip()
    if not token:
        raise SystemExit("Токен не указан.")
    bot.run(token)


if __name__ == "__main__":
    main()
