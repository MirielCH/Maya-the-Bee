# xmas.py

import re
from typing import Dict, Optional

import discord

from cache import messages
from database import reminders, users
from resources import exceptions, functions, regex
from resources.enums import ReadyPopupMode


async def process_message(message: discord.Message, embed_data: Dict, text_displays: list, user: Optional[discord.User],
                          user_settings: Optional[users.User]) -> bool:
    """Processes the message for all xmas related actions.

    Returns
    -------
    - True if a logo reaction should be added to the message
    - False otherwise
    """
    return_values = []
    return_values.append(await use_santa_boots(message, embed_data, text_displays, user, user_settings))
    return_values.append(await use_santa_watch(message, embed_data, text_displays, user, user_settings))
    return_values.append(await track_xmas_quests(message, embed_data, text_displays, user, user_settings))
    return_values.append(await update_reindeers(message, embed_data, text_displays, user, user_settings))
    return_values.append(await update_xmas_friends(message, embed_data, text_displays, user, user_settings))
    return_values.append(await update_xmas_quests(message, embed_data, text_displays, user, user_settings))
    return_values.append(await update_xmas_sled(message, embed_data, text_displays, user, user_settings))
    return any(return_values)


async def use_santa_boots(message: discord.Message, embed_data: Dict, text_displays: list[str], user: Optional[discord.User],
                          user_settings: Optional[users.User]) -> bool:
    """Tracks santa's boots usage and skips the active travel

    Returns
    -------
    - True if a logo reaction should be added to the message
    - False otherwise
    """
    add_reaction = False
    search_strings = [
        'stride across the waves', #English
    ]
    if any(search_string in embed_data['description'].lower() for search_string in search_strings):
        if user is None:
            if embed_data['embed_user'] is not None:
                user = embed_data['embed_user']
                user_settings = embed_data['embed_user_settings']
            else:
                user_command_message = (
                    await messages.find_message(message.channel.id, regex.COMMAND_XMAS_BOOTS,
                                                user_name=embed_data['author']['name'])
                )
                user = user_command_message.author
        if user_settings is None:
            try:
                user_settings: users.User = await users.get_user(user.id)
            except exceptions.FirstTimeUserError:
                return add_reaction
        if not user_settings.bot_enabled: return False
        island_name_match = re.search(r'> \*\*(.+?)\*\*!', embed_data['description'].lower())
        if not island_name_match:
            return add_reaction
        island_name = island_name_match.group(1)
        if user_settings.current_location != island_name:
            await user_settings.update(current_location=island_name)
        try:
            reminder = await reminders.get_reminder(user.id, 'island-travel')
            await reminder.delete()
        except exceptions.NoDataFoundError:
            pass
        add_reaction = True
    return add_reaction


async def use_santa_watch(message: discord.Message, embed_data: Dict, text_displays: list[str], user: Optional[discord.User],
                          user_settings: Optional[users.User]) -> bool:
    """Tracks santa's watch usage and deletes reminders

    Returns
    -------
    - True if a logo reaction should be added to the message
    - False otherwise
    """
    add_reaction = False
    search_strings = [
        'hands of **santa\'s watch** back', #English
    ]
    if any(search_string in embed_data['description'].lower() for search_string in search_strings):
        if user is None:
            if embed_data['embed_user'] is not None:
                user = embed_data['embed_user']
                user_settings = embed_data['embed_user_settings']
            else:
                user_command_message = (
                    await messages.find_message(message.channel.id, regex.COMMAND_XMAS,
                                                user_name=embed_data['author']['name'])
                )
                user = user_command_message.author
        if user_settings is None:
            try:
                user_settings: users.User = await users.get_user(user.id)
            except exceptions.FirstTimeUserError:
                return add_reaction
        if not user_settings.bot_enabled: return False
        for activity in ['prune','clean','fusion','daily']:
            try:
                reminder = await reminders.get_reminder(user.id, activity)
                await reminder.delete()
                add_reaction = True
            except exceptions.NoDataFoundError:
                continue
        if user_settings.ready_popup_mode == ReadyPopupMode.SHOW_AFTER_EVERY_COMMAND:
            ready_embed = await functions.design_embed_ready_list(user, user_settings)
            if ready_embed:
                await message.reply(embed=ready_embed)
    
    return add_reaction


async def track_xmas_quests(message: discord.Message, embed_data: Dict, text_displays: list[str], user: Optional[discord.User],
                            user_settings: Optional[users.User]) -> bool:
    """Tracks completed xmas quests

    Returns
    -------
    - True if a logo reaction should be added to the message
    - False otherwise
    """
    add_reaction = False
    search_strings = [
        'sled quest done', #English
    ]
    if (
        any(search_string in embed_data['description'].lower() for search_string in search_strings)
        or any(search_string in embed_data['field0']['value'].lower() for search_string in search_strings)
        or any(search_string in message.content.lower() for search_string in search_strings)
        or any(search_string in text_display.lower() for search_string in search_strings for text_display in text_displays)
       ):
        if user is None:
            if embed_data['embed_user'] is not None:
                user = embed_data['embed_user']
                user_settings = embed_data['embed_user_settings']
            else:
                user_command_message = (
                    await messages.find_message(message.channel.id, regex=regex.COMMAND_RANDOM)
                )
                user = user_command_message.author
        if user_settings is None:
            try:
                user_settings: users.User = await users.get_user(user.id)
            except exceptions.FirstTimeUserError:
                return add_reaction
        if not user_settings.bot_enabled: return False
        await user_settings.update(xmas_quests_uncompleted=user_settings.xmas_quests_uncompleted - 1)
    
    return add_reaction


async def update_reindeers(message: discord.Message, embed_data: Dict, text_displays: list[str], user: Optional[discord.User],
                           user_settings: Optional[users.User]) -> bool:
    """Tracks unfed reindeers

    Returns
    -------
    - True if a logo reaction should be added to the message
    - False otherwise
    """
    add_reaction = False
    search_strings = [
        'one feeding per reindeer a day', #English
    ]
    if any(search_string in text_display.lower() for search_string in search_strings for text_display in text_displays):
        if user is None:
            user_command_message = (
                await messages.find_message(message.channel.id, regex.COMMAND_XMAS)
            )
            user = user_command_message.author
        if user_settings is None:
            try:
                user_settings: users.User = await users.get_user(user.id)
            except exceptions.FirstTimeUserError:
                return add_reaction
        if not user_settings.bot_enabled: return False
        reindeers_hungry: int = 0

        for text_display in text_displays:
            reindeers_hungry += text_display.count('hungry')
        await user_settings.update(xmas_reindeers_hungry=reindeers_hungry)
        add_reaction = True
    
    return add_reaction


async def update_xmas_friends(message: discord.Message, embed_data: Dict, text_displays: list[str], user: Optional[discord.User],
                              user_settings: Optional[users.User]) -> bool:
    """Tracks quest completion

    Returns
    -------
    - True if a logo reaction should be added to the message
    - False otherwise
    """
    add_reaction = False
    search_strings = [
        'send a spare part', #English
    ]
    if any(search_string in text_display.lower() for search_string in search_strings for text_display in text_displays):
        if user is None:
            user_command_message = (
                await messages.find_message(message.channel.id, regex.COMMAND_XMAS)
            )
            user = user_command_message.author
        if user_settings is None:
            try:
                user_settings: users.User = await users.get_user(user.id)
            except exceptions.FirstTimeUserError:
                return add_reaction
        if not user_settings.bot_enabled: return False

        presents_undelivered = reindeers_hungry = spare_parts_unsent = 0
        for text_display in text_displays:
            for line in text_display.split('\n'):
                amount_match = re.search(r'\b(\d)\/\d\stoday', line.lower())
                if amount_match:
                    amount = int(amount_match.group(1))
                    if 'spare part' in line.lower():
                        spare_parts_unsent = 3 - amount
                    elif 'reindeer' in line.lower():
                        reindeers_hungry = 1 - amount
                    elif 'present' in line.lower():
                        presents_undelivered = 3 - amount
        
        await user_settings.update(xmas_friends_presents_undelivered=presents_undelivered,
                                   xmas_friends_reindeers_hungry=reindeers_hungry,
                                   xmas_friends_spare_parts_unsent=spare_parts_unsent)
        add_reaction = True
    
    return add_reaction


async def update_xmas_quests(message: discord.Message, embed_data: Dict, text_displays: list[str], user: Optional[discord.User],
                                         user_settings: Optional[users.User]) -> bool:
    """Tracks quest completion

    Returns
    -------
    - True if a logo reaction should be added to the message
    - False otherwise
    """
    add_reaction = False
    search_strings = [
        'today\'s sled quests', #English
    ]
    if any(search_string in text_display.lower() for search_string in search_strings for text_display in text_displays):
        if user is None:
            user_command_message = (
                await messages.find_message(message.channel.id, regex.COMMAND_XMAS)
            )
            user = user_command_message.author
        if user_settings is None:
            try:
                user_settings: users.User = await users.get_user(user.id)
            except exceptions.FirstTimeUserError:
                return add_reaction
        if not user_settings.bot_enabled: return False
        quests_uncompleted: int = 0

        for text_display in text_displays:            
            quests_uncompleted += text_display.lower().count('unchecked')
        await user_settings.update(xmas_quests_uncompleted=quests_uncompleted)
        add_reaction = True
    
    return add_reaction


async def update_xmas_sled(message: discord.Message, embed_data: Dict, text_displays: list[str], user: Optional[discord.User],
                                         user_settings: Optional[users.User]) -> bool:
    """Tracks sled completion

    Returns
    -------
    - True if a logo reaction should be added to the message
    - False otherwise
    """
    add_reaction = False
    search_strings = [
        'santa\'s sled is ready', #English
    ]
    if any(search_string in text_display.lower() for search_string in search_strings for text_display in text_displays):
        if user is None:
            user_command_message = (
                await messages.find_message(message.channel.id, regex.COMMAND_XMAS)
            )
            user = user_command_message.author
        if user_settings is None:
            try:
                user_settings: users.User = await users.get_user(user.id)
            except exceptions.FirstTimeUserError:
                return add_reaction
        if not user_settings.bot_enabled: return False
        if not user_settings.xmas_sled_completed:
            await user_settings.update(xmas_sled_completed=True)
        add_reaction = True
    
    return add_reaction