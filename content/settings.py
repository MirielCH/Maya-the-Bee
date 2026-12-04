# settings.py
"""Contains settings commands"""

import asyncio
import re
from typing import List, Optional

import discord
from discord import utils

from database import guilds, reminders, tracking, users
from resources import emojis, exceptions, functions, settings, strings, views


# --- Commands ---
async def command_on(bot: discord.Bot, ctx: discord.ApplicationContext) -> None:
    """On command"""
    first_time_user = False
    try:
        user_settings: users.User = await users.get_user(ctx.author.id)
        if user_settings.bot_enabled:
            await ctx.respond(f'**{ctx.author.global_name}**, I\'m already turned on.', ephemeral=True)
            return
    except exceptions.FirstTimeUserError:
        user_settings = await users.insert_user(ctx.author.id)
        first_time_user = True
    if not user_settings.bot_enabled: await user_settings.update(bot_enabled=True)
    if not user_settings.bot_enabled:
        await ctx.respond(strings.MSG_ERROR, ephemeral=True)
        return
    if not first_time_user:
        answer = f'Bzzt! Welcome back **{ctx.author.global_name}**!'
        if user_settings.helper_prune_enabled:
            answer = (
                f'{answer}\n'
                f'Please use {strings.SLASH_COMMANDS["profile"]} or {strings.SLASH_COMMANDS["stats"]} to start XP tracking.'
            )
        await ctx.respond(answer)
    else:
        field_settings = (
            f'Use {strings.SLASH_COMMANDS["patreon"]} to set your **donor tier** if you are a donor.\n'
            f'To view and change my other settings, click the button below or use '
            f'{await functions.get_maya_slash_command(bot, "settings user")}.\n'
            f'Please also use {strings.SLASH_COMMANDS["profile"]} or {strings.SLASH_COMMANDS["stats"]} once so I can read it.'
        )
        field_tracking = (
            f'I track the amount of some Elder Arborium commands you use and count your nugget drops. Check '
            f'{await functions.get_maya_slash_command(bot, "stats")} to see what is tracked.\n'
            f'**__No personal data is processed or stored in any way!__**\n'
            f'You can opt-out of tracking in {await functions.get_maya_slash_command(bot, "stats")} '
            f'or in your user settings.\n\n'
        )
        field_privacy = (
            f'To read more about what data is processed and why, feel free to check the privacy policy found in '
            f'{await functions.get_maya_slash_command(bot, "help")}.'
        )
        file_name = 'logo.png'
        img_logo = discord.File(settings.IMG_LOGO, filename=file_name)
        image_url = f'attachment://{file_name}'
        embed = discord.Embed(
            title = f'Bzzt {ctx.author.global_name}!',
            description = (
                f'I am here to remind you of Elder Arborium commands!\n'
                f'Have a look at {await functions.get_maya_slash_command(bot, "help")} for a list of my own commands.'
            ),
            color =  settings.EMBED_COLOR,
        )
        embed.add_field(name='Settings', value=field_settings, inline=False)
        embed.add_field(name='Command tracking', value=field_tracking, inline=False)
        embed.add_field(name='Privacy policy', value=field_privacy, inline=False)
        embed.set_thumbnail(url=image_url)
        view = views.OneButtonView(ctx, discord.ButtonStyle.blurple, 'pressed', '➜ Settings')
        interaction = await ctx.respond(embed=embed, file=img_logo, view=view)
        view.interaction_message = interaction
        await view.wait()
        if view.value == 'pressed':
            await functions.edit_interaction(interaction, view=None)
            await command_settings_user(bot, ctx)


async def command_off(bot: discord.Bot, ctx: discord.ApplicationContext) -> None:
    """Off command"""
    user: users.User = await users.get_user(ctx.author.id)
    if not user.bot_enabled:
        await ctx.respond(f'**{ctx.author.global_name}**, I\'m already turned off.', ephemeral=True)
        return
    answer = (
        f'**{ctx.author.global_name}**, turning me off will disable me completely. It will also delete all of your active '
        f'reminders.\n'
        f'Are you sure?'
    )
    view = views.ConfirmCancelView(ctx, styles=[discord.ButtonStyle.red, discord.ButtonStyle.grey])
    interaction = await ctx.respond(answer, view=view)
    view.interaction_message = interaction
    await view.wait()
    if view.value is None:
        await functions.edit_interaction(
            interaction, content=f'**{ctx.author.global_name}**, you left me flying.', view=None)
    elif view.value == 'confirm':
        await user.update(bot_enabled=False)
        try:
            active_reminders = await reminders.get_active_reminders(ctx.author.id)
            for reminder in active_reminders:
                await reminder.delete()
        except exceptions.NoDataFoundError:
            pass
        if not user.bot_enabled:
            answer = (
                f'**{ctx.author.global_name}**, I\'m now turned off.\n'
                f'All active reminders were deleted.\n'
                f'Bzzt! {emojis.LOGO}'
            )
            await functions.edit_interaction(interaction, content=answer, view=None)
        else:
            await ctx.followup.send(strings.MSG_ERROR)
            return
    else:
        await functions.edit_interaction(interaction, content='Aborted.', view=None)


async def command_purge_data(bot: discord.Bot, ctx: discord.ApplicationContext) -> None:
    """Purge data command"""
    user_settings: users.User = await users.get_user(ctx.author.id)
    answer_aborted = f'**{ctx.author.global_name}**, phew, was worried there for a second.'
    answer_timeout = f'**{ctx.author.global_name}**, you didn\'t answer in time.'
    answer = (
        f'{emojis.WARNING} **{ctx.author.global_name}**, this will purge your user data from Maya **completely** {emojis.WARNING}\n\n'
        f'This includes the following:\n'
        f'{emojis.BP} All reminders\n'
        f'{emojis.BP} Your complete command tracking history\n'
        f'{emojis.BP} And finally, your user settings\n\n'
        f'**There is no coming back from this**.\n'
        f'You will of course be able to start using Maya again, but all of your data will start '
        f'from scratch.\n'
        f'Are you **SURE**?'
    )
    view = views.ConfirmCancelView(ctx, styles=[discord.ButtonStyle.red, discord.ButtonStyle.green])
    interaction = await ctx.respond(answer, view=view)
    view.interaction_message = interaction
    await view.wait()
    if view.value is None:
        await functions.edit_interaction(
            interaction, content=answer_timeout, view=None
        )
    elif view.value == 'confirm':
        await functions.edit_interaction(interaction, view=None)
        answer = (
            f'{emojis.WARNING} **{ctx.author.global_name}**, just a friendly final warning {emojis.WARNING}\n'
            f'**ARE YOU SURE?**'
        )
        view = views.ConfirmCancelView(ctx, styles=[discord.ButtonStyle.red, discord.ButtonStyle.green])
        interaction = await ctx.respond(answer, view=view)
        view.interaction_message = interaction
        await view.wait()
        if view.value is None:
            await functions.edit_interaction(
                interaction, content=answer_timeout, view=None
            )
        elif view.value == 'confirm':
            cur = settings.DATABASE.cursor()
            await functions.edit_interaction(
                interaction, content='Purging user settings...',
                view=None
            )
            cur.execute('DELETE FROM users WHERE user_id_hash=?', (functions.create_hash(ctx.author.id),))
            await asyncio.sleep(1)
            await functions.edit_interaction(
                interaction, content='Purging reminders...',
                view=None
            )
            cur.execute('DELETE FROM reminders WHERE user_id_hash=?', (functions.create_hash(ctx.author.id),))
            await asyncio.sleep(1)
            await functions.edit_interaction(
                interaction, content='Purging tracking data... (this can take a while)',
                view=None
            )
            try:
                log_entries =  await tracking.get_all_log_entries(ctx.author.id)
            except exceptions.NoDataFoundError:
                log_entries = []
            for log_entry in log_entries:
                await log_entry.delete()
                await asyncio.sleep(0.01)
            await asyncio.sleep(1)
            await functions.edit_interaction(
                interaction,
                content=(
                    f'{emojis.ENABLED} **{ctx.author.global_name}**, you are now gone and forgotton. '
                    f'Thanks for using me! Bzzt! {emojis.LOGO}'
                ),
                view=None
            )   
        else:
            await functions.edit_interaction(
                interaction, content=answer_aborted, view=None
            )
    else:
        await functions.edit_interaction(
            interaction, content=answer_aborted, view=None
        )


async def command_settings_alerts(bot: discord.Bot, ctx: discord.ApplicationContext,
                                   switch_view: Optional[discord.ui.DesignerView] = None) -> None:
    """Alert settings command"""
    commands_settings = {
        'Alerts': command_settings_alerts,
        'Helpers': command_settings_helpers,
        'Ready list': command_settings_ready_list,
        'Reminders': command_settings_reminders,
        'Reminder messages': command_settings_messages,
        'User': command_settings_user,
    }
    user_settings = interaction = None
    if switch_view is not None:
        user_settings = getattr(switch_view, 'user_settings', None)
        interaction = getattr(switch_view, 'interaction', None)
        switch_view.stop()
    if user_settings is None:
        user_settings: users.User = await users.get_user(ctx.author.id)
    view = views.SettingsAlertsView(ctx, bot, user_settings, embed_settings_alerts, commands_settings)
    embed = await embed_settings_alerts(bot, ctx, user_settings)
    if interaction is None:
        interaction = await ctx.respond(embed=embed, view=view)
    else:
        await functions.edit_interaction(interaction, embed=embed, view=view)
    view.interaction = interaction
    await view.wait()

    
async def command_settings_helpers(bot: discord.Bot, ctx: discord.ApplicationContext,
                                   switch_view: Optional[discord.ui.DesignerView] = None) -> None:
    """Helper settings command"""
    commands_settings = {
        'Alerts': command_settings_alerts,
        'Helpers': command_settings_helpers,
        'Ready list': command_settings_ready_list,
        'Reminders': command_settings_reminders,
        'Reminder messages': command_settings_messages,
        'User': command_settings_user,
    }
    user_settings = interaction = None
    if switch_view is not None:
        user_settings = getattr(switch_view, 'user_settings', None)
        interaction = getattr(switch_view, 'interaction', None)
        switch_view.stop()
    if user_settings is None:
        user_settings: users.User = await users.get_user(ctx.author.id)
    view = views.SettingsHelpersView(ctx, bot, user_settings, embed_settings_helpers, commands_settings)
    embed = await embed_settings_helpers(bot, ctx, user_settings)
    if interaction is None:
        interaction = await ctx.respond(embed=embed, view=view)
    else:
        await functions.edit_interaction(interaction, embed=embed, view=view)
    view.interaction = interaction
    await view.wait()

    
async def command_settings_messages(bot: discord.Bot, ctx: discord.ApplicationContext,
                                    switch_view: Optional[discord.ui.DesignerView] = None) -> None:
    """Reminder message settings command"""
    commands_settings = {
        'Alerts': command_settings_alerts,
        'Helpers': command_settings_helpers,
        'Ready list': command_settings_ready_list,
        'Reminders': command_settings_reminders,
        'Reminder messages': command_settings_messages,
        'User': command_settings_user,
    }
    user_settings = interaction = None
    if switch_view is not None:
        user_settings = getattr(switch_view, 'user_settings', None)
        interaction = getattr(switch_view, 'interaction', None)
        switch_view.stop()
    if user_settings is None:
        user_settings: users.User = await users.get_user(ctx.author.id)
    view = views.SettingsMessagesView(ctx, bot, user_settings, embed_settings_messages, commands_settings, 'all')
    embeds = await embed_settings_messages(bot, ctx, user_settings, 'all')
    if interaction is None:
        interaction = await ctx.respond(embeds=embeds, view=view)
    else:
        await functions.edit_interaction(interaction, embeds=embeds, view=view)
    view.interaction = interaction
    await view.wait()


async def command_settings_ready_list(bot: discord.Bot, ctx: discord.ApplicationContext,
                                      switch_view: Optional[discord.ui.DesignerView] = None) -> None:
    """Ready list settings command"""
    commands_settings = {
        'Alerts': command_settings_alerts,
        'Helpers': command_settings_helpers,
        'Ready list': command_settings_ready_list,
        'Reminders': command_settings_reminders,
        'Reminder messages': command_settings_messages,
        'User': command_settings_user,
    }
    user_settings = interaction = None
    if switch_view is not None:
        user_settings = getattr(switch_view, 'user_settings', None)
        interaction = getattr(switch_view, 'interaction', None)
        switch_view.stop()
    if user_settings is None:
        user_settings: users.User = await users.get_user(ctx.author.id)
    view = views.SettingsReadyListView(ctx, bot, user_settings, embed_settings_ready_list, commands_settings)
    embed = await embed_settings_ready_list(bot, ctx, user_settings)
    if interaction is None:
        interaction = await ctx.respond(embed=embed, view=view)
    else:
        await functions.edit_interaction(interaction, embed=embed, view=view)
    view.interaction = interaction
    await view.wait()

    
async def command_settings_reminders(bot: discord.Bot, ctx: discord.ApplicationContext,
                                     switch_view: Optional[discord.ui.DesignerView] = None) -> None:
    """Reminder settings command"""
    commands_settings = {
        'Alerts': command_settings_alerts,
        'Helpers': command_settings_helpers,
        'Ready list': command_settings_ready_list,
        'Reminders': command_settings_reminders,
        'Reminder messages': command_settings_messages,
        'User': command_settings_user,
    }
    user_settings = interaction = None
    if switch_view is not None:
        user_settings = getattr(switch_view, 'user_settings', None)
        interaction = getattr(switch_view, 'interaction', None)
        switch_view.stop()
    if user_settings is None:
        user_settings: users.User = await users.get_user(ctx.author.id)
    view = views.SettingsRemindersView(ctx, bot, user_settings, embed_settings_reminders, commands_settings)
    embed = await embed_settings_reminders(bot, ctx, user_settings)
    if interaction is None:
        interaction = await ctx.respond(embed=embed, view=view)
    else:
        await functions.edit_interaction(interaction, embed=embed, view=view)
    view.interaction = interaction
    await view.wait()


async def command_settings_user(bot: discord.Bot, ctx: discord.ApplicationContext,
                                switch_view: Optional[discord.ui.DesignerView] = None) -> None:
    """User settings command"""
    commands_settings = {
        'Alerts': command_settings_alerts,
        'Helpers': command_settings_helpers,
        'Ready list': command_settings_ready_list,
        'Reminders': command_settings_reminders,
        'Reminder messages': command_settings_messages,
        'User': command_settings_user,
    }
    user_settings = interaction = None
    if switch_view is not None:
        user_settings = getattr(switch_view, 'user_settings', None)
        interaction = getattr(switch_view, 'interaction', None)
        switch_view.stop()
    if user_settings is None:
        user_settings: users.User = await users.get_user(ctx.author.id)
    view = views.SettingsUserView(ctx, bot, user_settings, embed_settings_user, commands_settings)
    embed = await embed_settings_user(bot, ctx, user_settings)
    if interaction is None:
        interaction = await ctx.respond(embed=embed, view=view)
    else:
        await functions.edit_interaction(interaction, embed=embed, view=view)
    view.interaction = interaction
    await view.wait()


async def command_settings_server(bot: discord.Bot, ctx: discord.ApplicationContext) -> None:
    """Server settings command"""
    guild_settings: guilds.Guild = await guilds.get_guild(ctx.guild.id)
    view = views.SettingsServerView(ctx, bot, guild_settings, embed_settings_server)
    embed = await embed_settings_server(bot, ctx, guild_settings)
    interaction = await ctx.respond(embed=embed, view=view)
    view.interaction = interaction
    await view.wait()


# --- Embeds ---
async def embed_settings_alerts(bot: discord.Bot, ctx: discord.ApplicationContext, user_settings: users.User) -> discord.Embed:
    """Alert settings embed"""
    helpers = (
        f'{emojis.BP} **Captcha alert**: {await functions.bool_to_text(user_settings.alert_captcha_enabled)}\n'
        f'{emojis.DETAIL} _Notifies you when a captcha appears._\n'
        f'{emojis.BP} **Nugget alert**: {await functions.bool_to_text(user_settings.alert_nugget_enabled)}\n'
        f'{emojis.DETAIL} _Notifies you when you drop nuggets at or above a certain quality._\n'
        f'{emojis.BP} **Rebirth alert**: {await functions.bool_to_text(user_settings.alert_rebirth_enabled)}\n'
        f'{emojis.DETAIL} _Notifies you when you reach your rebirth level._\n'
    )
    alert_captcha_mode = 'Direct Message' if user_settings.alert_captcha_dm else 'Ping'
    alert_nugget_mode = 'Direct Message' if user_settings.alert_nugget_dm else 'Ping'
    alert_rebirth_mode = 'Direct Message' if user_settings.alert_rebirth_dm else 'Ping'
    helper_settings = (
        f'{emojis.BP} **Captcha alert mode**: `{alert_captcha_mode}`\n'
        f'{emojis.BP} **Nugget alert mode**: `{alert_nugget_mode}`\n'
        f'{emojis.BP} **Rebirth alert mode**: `{alert_rebirth_mode}`\n'
        f'{emojis.BP} **Nugget alert threshold**: {strings.NUGGETS[user_settings.alert_nugget_threshold]} '
        f'`{user_settings.alert_nugget_threshold}`\n'
    )
    embed = discord.Embed(
        color = settings.EMBED_COLOR,
        title = f'{ctx.author.global_name}\'s alert settings',
        description = '_Settings for some helpful alerts._'
    )
    embed.add_field(name='Alerts', value=helpers, inline=False)
    embed.add_field(name='Alert settings', value=helper_settings, inline=False)
    return embed


async def embed_settings_helpers(bot: discord.Bot, ctx: discord.ApplicationContext, user_settings: users.User) -> discord.Embed:
    """Helper settings embed"""
    helpers = (
        f'{emojis.BP} **Context commands**: {await functions.bool_to_text(user_settings.helper_context_enabled)}\n'
        f'{emojis.DETAIL} _Shows helpful slash commands depending on context._\n'
        f'{emojis.BP} **Easter bunnies**: {await functions.bool_to_text(user_settings.helper_bunny_enabled)}\n'
        f'{emojis.DETAIL} _Shows possible updates when encountering easter bunnies._\n'
        f'{emojis.BP} **Level XP popup**: {await functions.bool_to_text(user_settings.helper_prune_enabled)}\n'
        f'{emojis.DETAIL} _Shows XP progress to next level after using {strings.SLASH_COMMANDS["prune"]}._\n'
        f'{emojis.BP} **Rebirth summary**: {await functions.bool_to_text(user_settings.helper_rebirth_enabled)}\n'
        f'{emojis.DETAIL} _Shows a summary of your last rebirth after rebirth._\n'
    )
    if user_settings.helper_prune_progress_bar_color == 'random':
        progress_bar_prune_color = '`Make it random!`'
    else:
        progress_bar_prune_color_emoji = getattr(emojis, f'PROGRESS_100_{user_settings.helper_prune_progress_bar_color.upper()}', '')
        progress_bar_prune_color = f'{progress_bar_prune_color_emoji} `{user_settings.helper_prune_progress_bar_color.capitalize()}`'
    helper_settings = (
        f'{emojis.BP} **Level XP progress bar color**: {progress_bar_prune_color}\n'
    )
    embed = discord.Embed(
        color = settings.EMBED_COLOR,
        title = f'{ctx.author.global_name}\'s helper settings',
        description = '_Settings for some helpful little features._'
    )
    embed.add_field(name='Helpers', value=helpers, inline=False)
    embed.add_field(name='Helper settings', value=helper_settings, inline=False)
    return embed


async def embed_settings_messages(bot: discord.Bot, ctx: discord.ApplicationContext,
                                  user_settings: users.User, activity: str) -> List[discord.Embed]:
    """Reminder message specific activity embed"""
    embed_no = 1
    embed_descriptions = {embed_no: ''}
    embeds = []
    if activity == 'all':
        description = ''
        for activity in strings.ACTIVITIES:
            title = f'{ctx.author.global_name}\'s reminder messages'
            activity_column = strings.ACTIVITIES_COLUMNS[activity]
            alert = getattr(user_settings, activity_column)
            activity = activity.replace('-',' ').title()
            alert_message = (
                f'{emojis.BP} **{activity}**\n'
                f'{emojis.DETAIL} {alert.message}'
            )
            if len(embed_descriptions[embed_no]) + len(alert_message) > 4096:
                embed_no += 1
                embed_descriptions[embed_no] = ''
            embed_descriptions[embed_no] = f'{embed_descriptions[embed_no]}\n{alert_message}'
        for embed_no, description in embed_descriptions.items():
            embed = discord.Embed(
                color = settings.EMBED_COLOR,
                title = title if embed_no < 2 else None,
                description = description
            )
            embeds.append(embed)
    else:
        activity_column = strings.ACTIVITIES_COLUMNS[activity]
        alert = getattr(user_settings, activity_column)
        title = f'{activity.replace('-',' ').title()} reminder message'
        embed = discord.Embed(
            color = settings.EMBED_COLOR,
            title = title if embed_no < 2 else None
        )
        allowed_placeholders = ''
        for placeholder_match in re.finditer(r'\{(.+?)\}', strings.DEFAULT_MESSAGES[activity]):
            placeholder = placeholder_match.group(1)
            placeholder_description = strings.PLACEHOLDER_DESCRIPTIONS.get(placeholder, '')
            allowed_placeholders = (
                f'{allowed_placeholders}\n'
                f'{emojis.BP} **{{{placeholder}}}**'
            )
            if placeholder_description != '':
                allowed_placeholders = f'{allowed_placeholders}\n{emojis.DETAIL}_{placeholder_description}_'
        if allowed_placeholders == '':
            allowed_placeholders = '_There are no placeholders available for this message._'
        embed.add_field(name='Current message', value=f'{emojis.BP} {alert.message}', inline=False)
        embed.add_field(name='Supported placeholders', value=allowed_placeholders.strip(), inline=False)
        embeds = [embed,]

    return embeds


async def embed_settings_ready_list(bot: discord.Bot, ctx: discord.ApplicationContext,
                                    user_settings: users.User) -> discord.Embed:
    """Ready list settings embed"""
    main = (
        f'{emojis.BP} **Ready pop-up mode**: `{user_settings.ready_popup_mode.label}`\n'
        f'{emojis.BP} **Show list when empty**: {await functions.bool_to_text(user_settings.ready_show_when_empty)}\n'
    )
    cooldowns_1 = (
        f'{emojis.BP} **Calendar**: {await functions.bool_to_text(user_settings.ready_show_calendar)}\n'
        f'{emojis.BP} **Chests**: {await functions.bool_to_text(user_settings.ready_show_chests)}\n'
        f'{emojis.BP} **Clean**: {await functions.bool_to_text(user_settings.ready_show_clean)}\n'
        f'{emojis.BP} **Daily**: {await functions.bool_to_text(user_settings.ready_show_daily)}\n'
        f'{emojis.BP} **Energy Drink**: {await functions.bool_to_text(user_settings.ready_show_energy_drink)}\n'
        f'{emojis.BP} **Fusion**: {await functions.bool_to_text(user_settings.ready_show_fusion)}\n'
    )
    cooldowns_2 = (
        f'{emojis.BP} **Halloween: Afterlife**: {await functions.bool_to_text(user_settings.ready_show_hal_afterlife)}\n'
        f'{emojis.BP} **Hive Energy**: {await functions.bool_to_text(user_settings.ready_show_hive_energy)}\n'
        f'{emojis.BP} **Incubator**: {await functions.bool_to_text(user_settings.ready_show_incubator)}\n'
        f'{emojis.BP} **Prune**: {await functions.bool_to_text(user_settings.ready_show_prune)}\n'
        f'{emojis.BP} **Pruner**: {await functions.bool_to_text(user_settings.ready_show_pruner)}\n'
        f'{emojis.BP} **Quests**: {await functions.bool_to_text(user_settings.ready_show_quests)}\n'
        f'{emojis.BP} **Vote**: {await functions.bool_to_text(user_settings.ready_show_vote)}\n'
    )
    activities = (
        f'{emojis.BP} **Christmas: Daily tasks**: {await functions.bool_to_text(user_settings.ready_show_xmas)}\n'
        f'{emojis.BP} **Christmas: Daily friend tasks**: {await functions.bool_to_text(user_settings.ready_show_xmas_friends)}\n'
        f'{emojis.BP} **Laboratory: No item brewing**: {await functions.bool_to_text(user_settings.ready_show_produce)}\n'
        f'{emojis.BP} **Laboratory: Power**: {await functions.bool_to_text(user_settings.ready_show_lab_power)}\n'
        f'{emojis.BP} **Ready to rebirth**: {await functions.bool_to_text(user_settings.ready_show_rebirth)}\n'
        f'{emojis.BP} **Ship location**: {await functions.bool_to_text(user_settings.ready_show_location)}\n'
    )
    embed = discord.Embed(
        color = settings.EMBED_COLOR,
        title = f'{ctx.author.global_name}\'s ready list settings',
    )
    embed.add_field(name='Settings', value=main, inline=False)
    embed.add_field(name='Cooldowns (I)', value=cooldowns_1, inline=False)
    embed.add_field(name='Cooldowns (II)', value=cooldowns_2, inline=False)
    embed.add_field(name='Activities', value=activities, inline=False)
    return embed


async def embed_settings_reminders(bot: discord.Bot, ctx: discord.ApplicationContext,
                                   user_settings: users.User) -> discord.Embed:
    """Reminder settings embed"""
    field_reminders_1 = (
        f'{emojis.BP} **Boosts**: {await functions.bool_to_text(user_settings.reminder_boosts.enabled)}\n'
        f'{emojis.BP} **Calendar**: {await functions.bool_to_text(user_settings.reminder_calendar.enabled)}\n'
        f'{emojis.BP} **Chests**: {await functions.bool_to_text(user_settings.reminder_chests.enabled)}\n'
        f'{emojis.BP} **Clean**: {await functions.bool_to_text(user_settings.reminder_clean.enabled)}\n'
        f'{emojis.BP} **Daily**: {await functions.bool_to_text(user_settings.reminder_daily.enabled)}\n'
        f'{emojis.BP} **Energy Drink**: {await functions.bool_to_text(user_settings.reminder_energy_drink.enabled)}\n'
        f'{emojis.BP} **Fusion**: {await functions.bool_to_text(user_settings.reminder_fusion.enabled)}\n'
        f'{emojis.BP} **Hive Energy**: {await functions.bool_to_text(user_settings.reminder_hive_energy.enabled)}\n'
        f'{emojis.BP} **Incubator Upgrade**: {await functions.bool_to_text(user_settings.reminder_incubator_upgrade.enabled)}\n'
        f'{emojis.BP} **Island Travel**: {await functions.bool_to_text(user_settings.reminder_island_travel.enabled)}\n'
    )
    field_reminders_2 = (
        f'{emojis.BP} **Laboratory Power**: {await functions.bool_to_text(user_settings.reminder_lab_power.enabled)}\n'
        f'{emojis.BP} **Larva Growing**: {await functions.bool_to_text(user_settings.reminder_larva.enabled)}\n'
        f'{emojis.BP} **Produce**: {await functions.bool_to_text(user_settings.reminder_produce.enabled)}\n'
        f'{emojis.BP} **Prune**: {await functions.bool_to_text(user_settings.reminder_prune.enabled)}\n'
        f'{emojis.BP} **Pruner Research**: {await functions.bool_to_text(user_settings.reminder_research.enabled)}\n'
        f'{emojis.BP} **Pruner Upgrade**: {await functions.bool_to_text(user_settings.reminder_upgrade.enabled)}\n'
        f'{emojis.BP} **Quests**: {await functions.bool_to_text(user_settings.reminder_quests.enabled)}\n'
        f'{emojis.BP} **Vote**: {await functions.bool_to_text(user_settings.reminder_vote.enabled)}\n'
    )
    field_event_reminders = (
        f'{emojis.BP} **Halloween: Afterlife**: {await functions.bool_to_text(user_settings.reminder_hal_afterlife.enabled)}\n'
    )
    field_settings = (
        f'{emojis.BP} **Laboratory power reminder mode**: `{user_settings.reminder_lab_power_mode.label}`\n'
    )
    embed = discord.Embed(
        color = settings.EMBED_COLOR,
        title = f'{ctx.author.global_name}\'s reminder settings',
    )
    embed.add_field(name='Reminders (I)', value=field_reminders_1, inline=False)
    embed.add_field(name='Reminders (II)', value=field_reminders_2, inline=False)
    embed.add_field(name='Event Reminders', value=field_event_reminders, inline=False)
    embed.add_field(name='Settings', value=field_settings, inline=False)
    return embed


async def embed_settings_user(bot: discord.Bot, ctx: discord.ApplicationContext,
                              user_settings: users.User) -> discord.Embed:
    """User settings embed"""
    donor_tier = list(strings.DONOR_TIERS_EMOJIS.keys())[user_settings.donor_tier]
    donor_tier_emoji = strings.DONOR_TIERS_EMOJIS[donor_tier]
    donor_tier = f'{donor_tier_emoji} `{donor_tier}`'

    bot_settings = (
        f'{emojis.BP} **Bot**: {await functions.bool_to_text(user_settings.bot_enabled)}\n'
        f'{emojis.DETAIL} _You can toggle this with {await functions.get_maya_slash_command(bot, "on")} '
        f'and {await functions.get_maya_slash_command(bot, "off")}._\n'
        f'{emojis.BP} **Donor tier**: {donor_tier}\n'
        f'{emojis.BP} **Reactions**: {await functions.bool_to_text(user_settings.reactions_enabled)}\n'
    )
    behaviour = (
        f'{emojis.BP} **DND mode**: {await functions.bool_to_text(user_settings.dnd_mode_enabled)}\n'
        f'{emojis.DETAIL} _If DND mode is enabled, Maya won\'t ping you._\n'
        f'{emojis.BP} **Slash commands in reminders**: {await functions.bool_to_text(user_settings.reminders_slash_enabled)}\n'
        f'{emojis.DETAIL} _If you can\'t see slash mentions properly, update your Discord app._\n'
    )
    tracking = (
        f'{emojis.BP} **Command tracking**: {await functions.bool_to_text(user_settings.tracking_enabled)}\n'
        f'{emojis.BP} **Last rebirth**: {utils.format_dt(user_settings.last_rebirth)}\n'
        f'{emojis.DETAIL} _This is used to calculate your command count since your last rebirth._\n'
    )
    embed = discord.Embed(
        color = settings.EMBED_COLOR,
        title = f'{ctx.author.global_name}\'s user settings',
    )
    embed.add_field(name='Main', value=bot_settings, inline=False)
    embed.add_field(name='Reminder behaviour', value=behaviour, inline=False)
    embed.add_field(name='Tracking', value=tracking, inline=False)
    return embed


async def embed_settings_server(bot: discord.Bot, ctx: discord.ApplicationContext,
                                guild_settings: guilds.Guild) -> discord.Embed:
    """Server settings embed"""
    embed = discord.Embed(
        color = settings.EMBED_COLOR,
        title = f'{ctx.guild.name} server settings',
    )
    for event in strings.EVENTS:
        event_settings = getattr(guild_settings, f'event_{event.replace('-','_')}', None)
        if event_settings is None: continue
        event_enabled = f'{emojis.ENABLED}`Enabled`' if event_settings.enabled else f'{emojis.DISABLED}`Disabled`'
        event_field = (
            f'{emojis.BP} **Event ping**: {event_enabled}\n'
            f'{emojis.BP} **Message**: {event_settings.message}'
        )
        embed.add_field(name=f'{event_settings.name} event', value=event_field, inline=False)
    return embed