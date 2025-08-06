import aiosqlite
import os
from typing import Optional, List, Dict, Any

class Database:
    def __init__(self):
        self.db_path = os.getenv('DATABASE_PATH', 'syntra_bot.db')
        self.connection = None
    
    async def initialize(self):
        """Initialize the database and create tables."""
        self.connection = await aiosqlite.connect(self.db_path)
        await self.create_tables()
    
    async def create_tables(self):
        """Create all necessary tables."""
        tables = [
            # Users table for economy and general data
            '''CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                guild_id INTEGER,
                bucks INTEGER DEFAULT 0,
                last_work TIMESTAMP,
                trivia_answered INTEGER DEFAULT 0,
                trivia_correct INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )''',
            
            # Tickets table
            '''CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id INTEGER UNIQUE,
                user_id INTEGER,
                guild_id INTEGER,
                ticket_type TEXT,
                status TEXT DEFAULT 'open',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                closed_at TIMESTAMP
            )''',
            
            # Ticket configurations per guild
            '''CREATE TABLE IF NOT EXISTS ticket_configs (
                guild_id INTEGER PRIMARY KEY,
                category_id INTEGER,
                log_channel_id INTEGER,
                support_role_id INTEGER
            )''',
            
            # Trivia configurations per guild
            '''CREATE TABLE IF NOT EXISTS trivia_configs (
                guild_id INTEGER PRIMARY KEY,
                channel_id INTEGER,
                message_count INTEGER DEFAULT 0,
                messages_required INTEGER DEFAULT 15,
                reward_amount INTEGER DEFAULT 10,
                time_limit INTEGER DEFAULT 7,
                enabled BOOLEAN DEFAULT FALSE
            )''',
            
            # Active trivia questions
            '''CREATE TABLE IF NOT EXISTS active_trivia (
                guild_id INTEGER,
                channel_id INTEGER,
                message_id INTEGER,
                question TEXT,
                correct_answer TEXT,
                options TEXT,
                participants TEXT DEFAULT '[]',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (guild_id, channel_id)
            )''',
            
            # Guild configurations
            '''CREATE TABLE IF NOT EXISTS guild_configs (
                guild_id INTEGER PRIMARY KEY,
                anti_rickroll BOOLEAN DEFAULT FALSE,
                skullboard_channel_id INTEGER,
                skullboard_threshold INTEGER DEFAULT 3,
                ai_chat_enabled BOOLEAN DEFAULT TRUE,
                ai_web_search BOOLEAN DEFAULT FALSE,
                ai_image_generation BOOLEAN DEFAULT FALSE
            )''',
            
            # Social notifications
            '''CREATE TABLE IF NOT EXISTS social_notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER,
                channel_id INTEGER,
                platform TEXT,
                username TEXT,
                custom_message TEXT,
                last_post_id TEXT,
                enabled BOOLEAN DEFAULT TRUE
            )''',
            
            # User cooldowns
            '''CREATE TABLE IF NOT EXISTS cooldowns (
                user_id INTEGER,
                command TEXT,
                expires_at TIMESTAMP,
                PRIMARY KEY (user_id, command)
            )''',
            
            # Additional tables for expanded features
            '''CREATE TABLE IF NOT EXISTS inventory (
                user_id INTEGER NOT NULL,
                guild_id INTEGER NOT NULL,
                item TEXT NOT NULL,
                quantity INTEGER DEFAULT 1,
                PRIMARY KEY (user_id, guild_id, item)
            )''',
            
            '''CREATE TABLE IF NOT EXISTS levels (
                user_id INTEGER NOT NULL,
                guild_id INTEGER NOT NULL,
                level INTEGER DEFAULT 0,
                xp INTEGER DEFAULT 0,
                PRIMARY KEY (user_id, guild_id)
            )''',
            
            '''CREATE TABLE IF NOT EXISTS afk_users (
                user_id INTEGER NOT NULL,
                guild_id INTEGER NOT NULL,
                reason TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                PRIMARY KEY (user_id, guild_id)
            )''',
            
            '''CREATE TABLE IF NOT EXISTS automod_settings (
                guild_id INTEGER PRIMARY KEY,
                anti_spam BOOLEAN DEFAULT FALSE,
                anti_caps BOOLEAN DEFAULT FALSE,
                anti_links BOOLEAN DEFAULT FALSE,
                bad_words TEXT DEFAULT ''
            )''',
            
            '''CREATE TABLE IF NOT EXISTS automod_violations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                violations TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )''',
            
            '''CREATE TABLE IF NOT EXISTS warnings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                moderator_id INTEGER NOT NULL,
                reason TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )''',
            
            '''CREATE TABLE IF NOT EXISTS riddle_answers (
                user_id INTEGER PRIMARY KEY,
                answer TEXT NOT NULL
            )''',
            
            # Shop roles table for role-based purchasing
            '''CREATE TABLE IF NOT EXISTS shop_roles (
                guild_id INTEGER NOT NULL,
                role_id INTEGER NOT NULL,
                price INTEGER NOT NULL,
                description TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (guild_id, role_id)
            )''',
            
            # Shop purchases log
            '''CREATE TABLE IF NOT EXISTS shop_purchases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                guild_id INTEGER NOT NULL,
                role_id INTEGER NOT NULL,
                price_paid INTEGER NOT NULL,
                purchased_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )''',
            
            # Moderation configurations per guild
            '''CREATE TABLE IF NOT EXISTS moderation_configs (
                guild_id INTEGER PRIMARY KEY,
                auto_mod_enabled BOOLEAN DEFAULT FALSE,
                profanity_filter_enabled BOOLEAN DEFAULT TRUE,
                profanity_strikes_limit INTEGER DEFAULT 3,
                ban_appeal_channel_id INTEGER,
                mod_log_channel_id INTEGER
            )''',
            
            # User strikes for moderation
            '''CREATE TABLE IF NOT EXISTS user_strikes (
                user_id INTEGER,
                guild_id INTEGER,
                strike_count INTEGER DEFAULT 0,
                last_strike_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, guild_id)
            )''',
            
            # Moderation logs
            '''CREATE TABLE IF NOT EXISTS moderation_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                moderator_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                reason TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )'''
        ]
        
        for table in tables:
            await self.connection.execute(table)
        
        await self.connection.commit()
    
    async def get_user(self, user_id: int, guild_id: int) -> Optional[Dict[str, Any]]:
        """Get user data or create if doesn't exist."""
        cursor = await self.connection.execute(
            "SELECT * FROM users WHERE user_id = ? AND guild_id = ?",
            (user_id, guild_id)
        )
        user = await cursor.fetchone()
        
        if not user:
            await self.connection.execute(
                "INSERT INTO users (user_id, guild_id) VALUES (?, ?)",
                (user_id, guild_id)
            )
            await self.connection.commit()
            return await self.get_user(user_id, guild_id)
        
        columns = [description[0] for description in cursor.description]
        return dict(zip(columns, user))
    
    async def update_user_bucks(self, user_id: int, guild_id: int, amount: int):
        """Update user's buck amount and return new balance."""
        # Ensure user exists first
        await self.get_user(user_id, guild_id)
        
        await self.connection.execute(
            "UPDATE users SET bucks = bucks + ? WHERE user_id = ? AND guild_id = ?",
            (amount, user_id, guild_id)
        )
        await self.connection.commit()
        
        # Return new balance
        cursor = await self.connection.execute(
            "SELECT bucks FROM users WHERE user_id = ? AND guild_id = ?",
            (user_id, guild_id)
        )
        result = await cursor.fetchone()
        return result[0] if result else 0
    
    async def set_user_work_time(self, user_id: int, guild_id: int, timestamp: str):
        """Set user's last work time."""
        await self.connection.execute(
            "UPDATE users SET last_work = ? WHERE user_id = ? AND guild_id = ?",
            (timestamp, user_id, guild_id)
        )
        await self.connection.commit()
    
    async def get_guild_config(self, guild_id: int) -> Optional[Dict[str, Any]]:
        """Get guild configuration."""
        cursor = await self.connection.execute(
            "SELECT * FROM guild_configs WHERE guild_id = ?",
            (guild_id,)
        )
        config = await cursor.fetchone()
        
        if not config:
            await self.connection.execute(
                "INSERT INTO guild_configs (guild_id) VALUES (?)",
                (guild_id,)
            )
            await self.connection.commit()
            return await self.get_guild_config(guild_id)
        
        columns = [description[0] for description in cursor.description]
        return dict(zip(columns, config))
    
    async def update_guild_config(self, guild_id: int, **kwargs):
        """Update guild configuration."""
        if not kwargs:
            return
        
        set_clause = ", ".join([f"{key} = ?" for key in kwargs.keys()])
        values = list(kwargs.values()) + [guild_id]
        
        await self.connection.execute(
            f"UPDATE guild_configs SET {set_clause} WHERE guild_id = ?",
            values
        )
        await self.connection.commit()
    
    async def get_moderation_config(self, guild_id: int) -> Dict[str, Any]:
        """Get moderation configuration for a guild."""
        cursor = await self.connection.execute(
            "SELECT * FROM moderation_configs WHERE guild_id = ?",
            (guild_id,)
        )
        config = await cursor.fetchone()
        
        if not config:
            # Create default config
            await self.connection.execute(
                "INSERT INTO moderation_configs (guild_id) VALUES (?)",
                (guild_id,)
            )
            await self.connection.commit()
            return await self.get_moderation_config(guild_id)
        
        columns = [description[0] for description in cursor.description]
        return dict(zip(columns, config))
    
    async def add_user_strike(self, user_id: int, guild_id: int) -> int:
        """Add a strike to a user and return total strike count."""
        cursor = await self.connection.execute(
            "SELECT strike_count FROM user_strikes WHERE user_id = ? AND guild_id = ?",
            (user_id, guild_id)
        )
        result = await cursor.fetchone()
        
        if result:
            # Update existing strikes
            new_count = result[0] + 1
            await self.connection.execute(
                "UPDATE user_strikes SET strike_count = ?, last_strike_time = CURRENT_TIMESTAMP WHERE user_id = ? AND guild_id = ?",
                (new_count, user_id, guild_id)
            )
        else:
            # Create new strike record
            new_count = 1
            await self.connection.execute(
                "INSERT INTO user_strikes (user_id, guild_id, strike_count) VALUES (?, ?, ?)",
                (user_id, guild_id, new_count)
            )
        
        await self.connection.commit()
        return new_count
    
    async def log_moderation_action(self, guild_id: int, user_id: int, moderator_id: int, action: str, reason: str = None):
        """Log a moderation action."""
        await self.connection.execute(
            "INSERT INTO moderation_logs (guild_id, user_id, moderator_id, action, reason) VALUES (?, ?, ?, ?, ?)",
            (guild_id, user_id, moderator_id, action, reason)
        )
        await self.connection.commit()

    async def close(self):
        """Close database connection."""
        if self.connection:
            await self.connection.close()