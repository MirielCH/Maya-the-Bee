# events.py

from typing import Dict

import discord

from database import guilds


async def process_message(bot: discord.Bot, message: discord.Message, embed_data: Dict, text_displays: list,
                          guild_settings: guilds.Guild) -> bool:
    """Processes the message for all event related actions.

    Returns
    -------
    - True if a logo reaction should be added to the message
    - False otherwise
    """
    return_values = []
    return_values.append(await send_event_ping(message, embed_data, text_displays, guild_settings))
    return any(return_values)


async def send_event_ping(message: discord.Message, embed_data: Dict, text_displays: list, guild_settings: guilds.Guild) -> bool:
    """Sends an event ping

    Returns
    -------
    - True if a logo reaction should be added to the message
    - False otherwise
    """
    add_reaction = False
    search_strings_events = {
        'a little elf got stuck': 'xmas-elf', #English
    }
    if any(search_string in message.content.lower() for search_string in search_strings_events.keys()):
        event = ''
        for string, event_name in search_strings_events.items():
            if string in message.content.lower():
                event = event_name
                break
        event_settings = getattr(guild_settings, f'event_{event.replace('-','_')}', None)
        if event_settings is None: return add_reaction
        if not event_settings.enabled: return add_reaction
        allowed_mentions = discord.AllowedMentions(everyone=True, roles=True)
        await message.reply(event_settings.message, allowed_mentions=allowed_mentions)
    return add_reaction