# main.py
"""Contains error handling and the help and about commands"""

from datetime import datetime, timedelta
from humanfriendly import format_timespan
import os
import psutil
import sys
from typing import List, Union

import discord
from discord import utils
from discord.ext import commands

from database import cooldowns, users
from database import settings as settings_db
from resources import emojis, functions, settings, strings


class LinksView(discord.ui.DesignerView):
    """View with link buttons."""
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(
            discord.ui.ActionRow(
                discord.ui.Button(label="Invite", style=discord.ButtonStyle.link,
                                  url=strings.LINK_INVITE, emoji=emojis.INVITE),
                discord.ui.Button(label="Support", style=discord.ButtonStyle.link,
                                  url=strings.LINK_SUPPORT_SERVER, emoji=emojis.SUPPORT),
                discord.ui.Button(label="Github", style=discord.ButtonStyle.link,
                                  url=strings.LINK_GITHUB, emoji=emojis.GITHUB),
            )
        )
        self.add_item(
        discord.ui.ActionRow(
                discord.ui.Button(label="Privacy Policy", style=discord.ButtonStyle.link,
                                  url=strings.LINK_PRIVACY_POLICY, emoji=emojis.PRIVACY_POLICY),
                discord.ui.Button(label="Terms of Service", style=discord.ButtonStyle.link,
                                  url=strings.LINK_TERMS, emoji=emojis.TERMS)
            )   
        )


# --- Commands ---
async def command_event_reduction(bot: discord.Bot, ctx: discord.ApplicationContext) -> None:
    """Help command"""
    all_cooldowns = list(await cooldowns.get_all_cooldowns())
    embed = await embed_event_reductions(bot, all_cooldowns)
    await ctx.respond(embed=embed)


async def command_help(bot: discord.Bot, ctx: Union[discord.ApplicationContext, commands.Context, discord.Message]) -> None:
    """Help command"""
    view = LinksView()
    img_logo, embed = await embed_help(bot, ctx)
    if isinstance(ctx, discord.ApplicationContext):
        await ctx.respond(embed=embed, view=view, file=img_logo)
    else:
        await ctx.reply(embed=embed, view=view, file=img_logo)


async def command_about(bot: discord.Bot, ctx: discord.ApplicationContext) -> None:
    """About command"""
    start_time = utils.utcnow()
    interaction = await ctx.respond('Testing API latency...')
    end_time = utils.utcnow()
    api_latency = end_time - start_time
    img_logo, embed = await embed_about(bot, api_latency)
    view = LinksView()
    await functions.edit_interaction(interaction, content=None, embed=embed, view=view, file=img_logo)


# --- Embeds ---
async def embed_event_reductions(bot: discord.Bot, all_cooldowns: List[cooldowns.Cooldown]) -> discord.Embed:
    """Event reductions embed"""
    reductions_slash = reductions_text = ''
    for cooldown in all_cooldowns:
        if cooldown.event_reduction_slash > 0:
            reductions_slash = f'{reductions_slash}\n{emojis.BP} {cooldown.activity}: `{cooldown.event_reduction_slash}`%'
        if cooldown.event_reduction_mention > 0:
            reductions_text = f'{reductions_text}\n{emojis.BP} {cooldown.activity}: `{cooldown.event_reduction_mention}`%'
    if reductions_slash == '':
        reductions_slash = f'{emojis.BP} No event reductions active'
    if reductions_text == '':
        reductions_text = f'{emojis.BP} No event reductions active'
    embed = discord.Embed(
        color = settings.EMBED_COLOR,
        title = 'Active event reductions',
        description = (
            f'_Event reductions reduce the cooldown of commands by the listed amount._\n'
            f'_Commands not listed do not have a reduction active._\n'
        )
    )
    embed.add_field(name='Slash commands', value=reductions_slash, inline=False)
    embed.add_field(name='Text & mention commands', value=reductions_text, inline=False)
    return embed


async def embed_help(bot: discord.Bot, ctx: discord.ApplicationContext) -> discord.Embed:
    """Main menu embed"""
    commands_reminders = (
        f'{emojis.BP} {await functions.get_maya_slash_command(bot, "reminders list")} : Check active reminders\n'
        f'{emojis.BP} {await functions.get_maya_slash_command(bot, "ready list")} : Check what\'s ready\n'
        f'{emojis.BP} {await functions.get_maya_slash_command(bot, "reminders add")} : Add a custom reminder\n'

    )
    commands_tracking = (
        f'{emojis.BP} {await functions.get_maya_slash_command(bot, "stats")} : Check your command stats\n'
    )
    commands_settings = (
        f'{emojis.BP} {await functions.get_maya_slash_command(bot, "on")} : Turn on Maya\n'
        f'{emojis.BP} {await functions.get_maya_slash_command(bot, "off")} : Turn off Maya\n'
        f'{emojis.BP} {await functions.get_maya_slash_command(bot, "settings alerts")} : Manage alerts\n'
        f'{emojis.BP} {await functions.get_maya_slash_command(bot, "settings helpers")} : Manage helpers\n'
        f'{emojis.BP} {await functions.get_maya_slash_command(bot, "settings messages")} : Manage reminder messages\n'
        f'{emojis.BP} {await functions.get_maya_slash_command(bot, "settings ready-list")} : Manage the ready list\n'
        f'{emojis.BP} {await functions.get_maya_slash_command(bot, "settings reminders")} : Enable/disable reminders\n'
        f'{emojis.BP} {await functions.get_maya_slash_command(bot, "settings server")} : Manage server settings\n'
        f'{emojis.BP} {await functions.get_maya_slash_command(bot, "settings user")} : Manage user settings\n'
    )
    commands_misc = (
        f'{emojis.BP} {await functions.get_maya_slash_command(bot, "rebirth guide")} : What to do before rebirth\n'
        f'{emojis.BP} {await functions.get_maya_slash_command(bot, "skins")} : A list of all Elder Arborium skins\n'
        f'{emojis.BP} {await functions.get_maya_slash_command(bot, "calculator")} : A basic calculator\n'
        f'{emojis.BP} {await functions.get_maya_slash_command(bot, "event-reductions")} : Check active event reductions\n'
    )
    img_logo = discord.File(settings.IMG_LOGO, filename='logo.png')
    image_url = 'attachment://logo.png'
    embed = discord.Embed(
        color = settings.EMBED_COLOR,
        title = 'Hi! I\'m Maya the Bee!',
        description = '_I can help you with that important Elder Arborium business!_',
    )
    embed.add_field(name='Reminder management', value=commands_reminders, inline=False)
    embed.add_field(name='Settings', value=commands_settings, inline=False)
    embed.add_field(name='Tracking', value=commands_tracking, inline=False)
    embed.add_field(name='Miscellaenous', value=commands_misc, inline=False)
    embed.set_thumbnail(url=image_url)
    return (img_logo, embed)


async def embed_about(bot: discord.Bot, api_latency: timedelta) -> tuple[discord.File, discord.Embed]:
    """Bot info embed"""
    user_count = await users.get_user_count()
    all_settings = await settings_db.get_settings()
    uptime = utils.utcnow().replace(microsecond=0) - datetime.fromisoformat(all_settings['startup_time'])
    general = (
        f'{emojis.BP} {len(bot.guilds):,} servers\n'
        f'{emojis.BP} {user_count:,} users\n'
        f'{emojis.BP} {round(bot.latency * 1000):,} ms bot latency\n'
        f'{emojis.BP} {round(api_latency.total_seconds() * 1000):,} ms API latency\n'
        f'{emojis.BP} Online for {format_timespan(uptime)}'
    )
    creator = f'{emojis.BP} miriel.ch'
    avatar = f'{emojis.BP} [RalfDesign](https://pixabay.com/users/ralfdesign-2031934/)'
    app_process: psutil.Process = psutil.Process(os.getpid())
    navi_memory: float = app_process.memory_info().vms / (1024 ** 2)
    system_memory = psutil.virtual_memory()
    system_memory_total = round(system_memory[0] / (1024 ** 2))
    system_memory_available: int = round(system_memory[1] / (1024 ** 2))
    system_memory_used: int = system_memory_total - system_memory_available
    creator: str = f'{emojis.BP} <@619879176316649482>'
    dev_stuff: str = (
        f'{emojis.BP} Version: `{settings.VERSION}`\n'
        f'{emojis.BP} Language: Python `{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}`\n'
        f'{emojis.BP} Library: Pycord `{discord.__version__}`\n'
        f'{emojis.BP} Maya RAM usage: `{navi_memory:,.2f}` MB\n'
        f'{emojis.BP} System CPU usage: `{psutil.cpu_percent():g}`%\n'
        f'{emojis.BP} System RAM usage: `{system_memory[2]}`% (`{system_memory_used:,}` / `{system_memory_total:,}` MB)\n'
    )
    thanks_to = (
        f'{emojis.BP} [Karel Gott](https://www.youtube.com/watch?v=96tOPyuhuJs)'
    )
    img_logo = discord.File(settings.IMG_LOGO, filename='logo.png')
    image_url = 'attachment://logo.png'
    embed = discord.Embed(
        color = settings.EMBED_COLOR,
        title = 'Hi! I\'m Maya the Bee!',
        description = '_I\'m kind of a big dill._'
    )
    embed.add_field(name='Bot stats', value=general, inline=False)
    embed.add_field(name='Creator', value=creator, inline=False)
    embed.add_field(name='Avatar by', value=avatar, inline=False)
    embed.add_field(name='Dev stuff', value=dev_stuff, inline=False)
    embed.add_field(name='Special thanks to', value=thanks_to, inline=False)
    embed.set_thumbnail(url=image_url)
    return (img_logo, embed)