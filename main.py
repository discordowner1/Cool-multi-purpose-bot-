import asyncio
import os
from bot import SyntraBot

async def main():
    """Main entry point for the Discord bot."""
    # Get bot token from environment variable
    token = os.getenv('DISCORD_TOKEN', 'MTQwMjIyMjUzOTQyNTcxMDE1MA.GSlwSQ.l7lIn6YbL3th4z2wdQ8N2smg-YVsam0jaQopcw')
    
    if not token:
        print("Error: DISCORD_TOKEN environment variable not set")
        return
    
    # Create and run the bot
    bot = SyntraBot()
    
    try:
        await bot.start(token)
    except KeyboardInterrupt:
        await bot.close()
    except Exception as e:
        print(f"Error running bot: {e}")
        await bot.close()

if __name__ == "__main__":
    asyncio.run(main())