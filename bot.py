import discord
from discord.ext import commands
import os
import asyncio
import datetime
from database import Database

class SyntraBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.all()
        super().__init__(
            command_prefix="!",  # Prefix for regular commands (though we'll mainly use slash)
            intents=intents,
            help_command=None
        )
        
        self.db = None
        self.start_time = datetime.datetime.now()
        
    async def setup_hook(self):
        """Called when the bot is starting up."""
        # Initialize database
        self.db = Database()
        await self.db.initialize()
        
        # Load all cogs
        cogs = [
            'cogs.tickets',
            'cogs.trivia', 
            'cogs.economy',
            'cogs.music',
            'cogs.ai_chat',
            'cogs.moderation',
            'cogs.fun',
            'cogs.social',
            'cogs.heist',
            'cogs.help',
            'cogs.utility',
            'cogs.games',
            'cogs.leveling',
            'cogs.automod',
            'cogs.reactions',
            'cogs.entertainment'
        ]
        
        for cog in cogs:
            try:
                await self.load_extension(cog)
                print(f"Loaded {cog}")
            except Exception as e:
                print(f"Failed to load {cog}: {e}")
        
        # Sync slash commands
        try:
            synced = await self.tree.sync()
            print(f"Synced {len(synced)} command(s)")
        except Exception as e:
            print(f"Failed to sync commands: {e}")
    
    async def on_ready(self):
        """Called when the bot is ready."""
        print(f'{self.user} has connected to Discord!')
        print(f'Bot is in {len(self.guilds)} guilds')
        
        # Set bot activity
        activity = discord.Activity(
            type=discord.ActivityType.watching,
            name="for /help | Multi-purpose bot"
        )
        await self.change_presence(activity=activity)
    
    async def on_message(self, message):
        """Handle messages for various features."""
        if message.author.bot:
            return
        
        # Handle AI chat when bot is mentioned
        if self.user in message.mentions:
            ai_cog = self.get_cog('AIChatCog')
            if ai_cog:
                await ai_cog.handle_mention(message)
        
        # Handle trivia message counting
        trivia_cog = self.get_cog('TriviaCog')
        if trivia_cog:
            await trivia_cog.count_message(message)
        
        # Handle "pls meme" command
        if message.content.lower().startswith('pls meme'):
            fun_cog = self.get_cog('FunCog')
            if fun_cog:
                await fun_cog.send_meme(message)
        
        # Handle auto-moderation (profanity detection)
        moderation_cog = self.get_cog('ModerationCog')
        if moderation_cog:
            await moderation_cog.check_message_content(message)
        
        # Process other commands
        await self.process_commands(message)
    
    async def on_command_error(self, ctx, error):
        """Handle command errors."""
        if isinstance(error, commands.CommandNotFound):
            return
        
        print(f"Command error: {error}")
        
        embed = discord.Embed(
            title="❌ Error",
            description=f"An error occurred: {str(error)}",
            color=discord.Color.red()
        )
        
        try:
            await ctx.send(embed=embed, ephemeral=True)
        except:
            pass
    
    async def close(self):
        """Clean shutdown."""
        if self.db:
            await self.db.close()
        await super().close()
