# components.py
"""Contains global interaction components"""

import asyncio
import re
from typing import Dict, List, Literal, Optional

import discord

from database import cooldowns, guilds, reminders, users
from resources import emojis, modals, strings, views
from resources.enums import LabPowerReminderMode, ReadyPopupMode


# --- Miscellaneous ---
class AbortButton(discord.ui.Button):
    """Abort button"""
    def __init__(self, custom_id: str, label: str, disabled: bool = False, emoji: Optional[discord.PartialEmoji] = None):
        super().__init__(style=discord.ButtonStyle.grey, custom_id=custom_id, label=label, emoji=emoji,
                         disabled=disabled)

    async def callback(self, interaction: discord.Interaction) -> None:
        self.value = self.custom_id
        self.view.stop()
        

class CustomButton(discord.ui.Button):
    """Simple Button. Writes its custom id to the view value, stops the view and does an invisible response."""
    def __init__(self, style: discord.ButtonStyle, custom_id: str, label: Optional[str],
                 emoji: Optional[discord.PartialEmoji] = None):
        super().__init__(style=style, custom_id=custom_id, label=label, emoji=emoji)

    async def callback(self, interaction: discord.Interaction):
        self.view.value = self.custom_id
        self.view.stop()
        try:
            await interaction.response.send_message()
        except Exception:
            pass


# --- Reminder list ---
class DeleteCustomRemindersButton(discord.ui.Button):
    """Button to activate the select to delete custom reminders"""
    def __init__(self):
        super().__init__(style=discord.ButtonStyle.grey, custom_id='active_select', label='Delete custom reminders',
                         emoji=None)

    async def callback(self, interaction: discord.Interaction) -> None:
        for action_row in self.view.children.copy():
            for child in action_row.children.copy():
                if isinstance(child, DeleteCustomRemindersButton):
                    self.view = self.view.remove_item(action_row)
                    self.view = self.view.add_item(discord.ui.ActionRow(DeleteCustomReminderSelect(self.view, self.view.custom_reminders)))
        
        embed = await self.view.embed_function(self.view.bot, self.view.user, self.view.user_settings,
                                               self.view.user_reminders, self.view.show_timestamps)
        await interaction.response.edit_message(embed=embed, view=self.view)


class DeleteCustomReminderSelect(discord.ui.Select):
    """Select to delete custom reminders"""
    def __init__(self, view: discord.ui.DesignerView, custom_reminders: List[reminders.Reminder]):
        self.custom_reminders = custom_reminders

        options = []
        for reminder in custom_reminders:
            label = f'{reminder.custom_id} - {reminder.message[:92]}'
            options.append(discord.SelectOption(label=label, value=str(reminder.custom_id), emoji=None))
        super().__init__(placeholder='Delete custom reminders', min_values=1, max_values=1, options=options,
                         custom_id=f'delete_reminders')

    async def callback(self, interaction: discord.Interaction):
        select_value = self.values[0]
        for reminder in self.custom_reminders.copy():
            if reminder.custom_id == int(select_value):
                await reminder.delete()
                self.custom_reminders.remove(reminder)
                for user_reminder in self.view.user_reminders:
                    if user_reminder.custom_id == reminder.custom_id:
                        self.view.user_reminders.remove(user_reminder)
                        break
        for action_row in self.view.children.copy():
            for child in action_row.children.copy():
                if isinstance(child, DeleteCustomReminderSelect):
                    options = []
                    for reminder in self.custom_reminders:
                        label = f'{reminder.custom_id} - {reminder.message[:92]}'
                        options.append(discord.SelectOption(label=label, value=str(reminder.custom_id), emoji=None))
                    if not options:
                        self.view = self.view.remove_item(action_row)
                    else:
                        child.options = options
                        
        embed = await self.view.embed_function(self.view.bot, self.view.user, self.view.user_settings,
                                               self.view.user_reminders, self.view.show_timestamps)
        
        await interaction.response.edit_message(embed=embed, view=self.view)


class ToggleTimestampsButton(discord.ui.Button):
    """Button to toggle reminder list between timestamps and timestrings"""
    def __init__(self, label: str):
        super().__init__(style=discord.ButtonStyle.grey, custom_id='toggle_timestamps', label=label,
                         emoji=None)

    async def callback(self, interaction: discord.Interaction) -> None:
        self.view.show_timestamps = not self.view.show_timestamps
        if self.view.show_timestamps:
            self.label = 'Show time left'
        else:
            self.label = 'Show end time'
        embed = await self.view.embed_function(self.view.bot, self.view.user, self.view.user_settings,
                                               self.view.user_reminders, self.view.show_timestamps)
        await interaction.response.edit_message(embed=embed, view=self.view)


# --- Settings: General ---
class SwitchSettingsSelect(discord.ui.Select):
    """Select to switch between settings embeds"""
    def __init__(self, view: discord.ui.DesignerView, commands_settings: Dict[str, callable]):
        self.commands_settings = commands_settings
        options = []
        for label in commands_settings.keys():
            options.append(discord.SelectOption(label=label, value=label, emoji=None))
        super().__init__(placeholder='➜ Switch to other settings', min_values=1, max_values=1, options=options,
                         custom_id='switch_settings')

    async def callback(self, interaction: discord.Interaction):
        select_value = self.values[0]
        await interaction.response.edit_message()
        await self.commands_settings[select_value](self.view.bot, self.view.ctx, switch_view = self.view)


# --- Settings: Reminder messages ---
class ReminderMessageSelect(discord.ui.Select):
    """Select to select reminder messages by activity"""
    def __init__(self, view: discord.ui.DesignerView, activities: List[str], placeholder: str, custom_id: str):
        options = []
        options.append(discord.SelectOption(label='All', value='all', emoji=None))
        for activity in activities:
            options.append(discord.SelectOption(label=activity.replace('-',' ').title(), value=activity, emoji=None))
        super().__init__(placeholder=placeholder, min_values=1, max_values=1, options=options,
                         custom_id=custom_id)

    async def callback(self, interaction: discord.Interaction):
        select_value = self.values[0]
        self.view.activity = select_value
        all_custom_ids = []
        for action_row in self.view.children.copy():
            for child in action_row.children.copy():
                all_custom_ids.append(child.custom_id)
        if select_value == 'all':
            if 'set_message' in all_custom_ids or 'reset_message' in all_custom_ids:
                for action_row in self.view.children.copy():
                    for child in action_row.children.copy():
                        if child.custom_id in ('set_message', 'reset_message'):
                            self.view.remove_item(action_row)
            if 'reset_all' not in all_custom_ids:
                self.view.add_item(discord.ui.ActionRow(SetReminderMessageButton(style=discord.ButtonStyle.red, custom_id='reset_all',
                                                            label='Reset all messages')))
        else:
            if 'reset_all' in all_custom_ids:
                for action_row in self.view.children.copy():
                    for child in action_row.children.copy():
                        if child.custom_id == 'reset_all':
                            self.view.remove_item(action_row)
            if 'set_message' not in all_custom_ids:
                self.view.add_item(discord.ui.ActionRow(
                    SetReminderMessageButton(style=discord.ButtonStyle.blurple, custom_id='set_message', label='Change'),
                    )
                )
            if 'reset_message' not in all_custom_ids:
                self.view.add_item(discord.ui.ActionRow(
                    SetReminderMessageButton(style=discord.ButtonStyle.red, custom_id='reset_message', label='Reset')
                    )
                )
        embeds = await self.view.embed_function(self.view.bot, self.view.ctx, self.view.user_settings, select_value)
        await interaction.response.edit_message(embeds=embeds, view=self.view)


class SetReminderMessageButton(discord.ui.Button):
    """Button to edit reminder messages"""
    def __init__(self, style: discord.ButtonStyle, custom_id: str, label: str, disabled: Optional[bool] = False,
                 emoji: Optional[discord.PartialEmoji] = None):
        super().__init__(style=style, custom_id=custom_id, label=label, emoji=emoji,
                         disabled=disabled)

    async def callback(self, interaction: discord.Interaction) -> None:
        def check(m: discord.Message) -> bool:
            return m.author == interaction.user and m.channel == interaction.channel

        if self.custom_id == 'reset_all':
            confirm_view = views.ConfirmCancelView(self.view.ctx, styles=[discord.ButtonStyle.red, discord.ButtonStyle.grey])
            confirm_interaction = await interaction.response.send_message(
                f'**{interaction.user.global_name}**, this will reset **all** messages to the default one. '
                f'Are you sure?',
                view=confirm_view,
                ephemeral=True
            )
            confirm_view.interaction_message = confirm_interaction
            await confirm_view.wait()
            if confirm_view.value == 'confirm':
                kwargs = {}
                for activity in strings.ACTIVITIES:
                    activity_column = strings.ACTIVITIES_COLUMNS[activity]
                    kwargs[f'{activity_column}_message'] = strings.DEFAULT_MESSAGES[activity]
                await self.view.user_settings.update(**kwargs)
                await interaction.edit_original_response(
                    content=(
                        f'Changed all messages back to their default message.\n\n'
                        f'Note that running reminders do not update automatically.'
                    ),
                    view=None
                )
                embeds = await self.view.embed_function(self.view.bot, self.view.ctx, self.view.user_settings,
                                                        self.view.activity)
                await interaction.message.edit(embeds=embeds, view=self.view)
                return
            else:
                await confirm_interaction.edit_original_response(content='Aborted', view=None)
                return
        elif self.custom_id == 'set_message':
            await interaction.response.send_message(
                f'**{interaction.user.global_name}**, please send the new reminder message to this channel (or `abort` to abort):',
            )
            try:
                answer = await self.view.bot.wait_for('message', check=check, timeout=60)
            except asyncio.TimeoutError:
                await interaction.edit_original_response(content=f'**{interaction.user.global_name}**, you didn\'t answer in time.')
                return
            if answer.mentions:
                for user in answer.mentions:
                    if user != answer.author:
                        await interaction.delete_original_response(delay=5)
                        followup_message = await interaction.followup.send(
                            content='Aborted. Please don\'t ping other people in your reminders.',
                        )
                        await followup_message.delete(delay=5)
                        return
            new_message = answer.content
            if new_message.lower() in ('abort','cancel','stop'):
                await interaction.delete_original_response(delay=3)
                followup_message = await interaction.followup.send('Aborted.')
                await followup_message.delete(delay=3)
                return
            if len(new_message) > 1024:
                await interaction.delete_original_response(delay=5)
                followup_message = await interaction.followup.send(
                    'This is a command to set a new message, not to write a novel :thinking:',
                )
                await followup_message.delete(delay=5)
                return
            for placeholder in re.finditer(r'\{(.+?)\}', new_message):
                placeholder_str = placeholder.group(1)
                if placeholder_str not in strings.DEFAULT_MESSAGES[self.view.activity]:
                    allowed_placeholders = ''
                    for placeholder in re.finditer(r'\{(.+?)\}', strings.DEFAULT_MESSAGES[self.view.activity]):
                        allowed_placeholders = (
                            f'{allowed_placeholders}\n'
                            f'{emojis.BP} {{{placeholder.group(1)}}}'
                        )
                    if allowed_placeholders == '':
                        allowed_placeholders = f'There are no placeholders available for this message.'
                    else:
                        allowed_placeholders = (
                            f'Available placeholders for this message:\n'
                            f'{allowed_placeholders.strip()}'
                        )
                    await interaction.delete_original_response(delay=3)
                    followup_message = await interaction.followup.send(
                        f'Invalid placeholder found.\n\n'
                        f'{allowed_placeholders}',
                        ephemeral=True
                    )
                    await followup_message.delete(delay=3)
                    return
            await interaction.delete_original_response(delay=3)
            followup_message = await interaction.followup.send(
                f'Message updated!\n\n'
                f'Note that running reminders do not update automatically.'
            )
            await followup_message.delete(delay=3)
        elif self.custom_id == 'reset_message':
            new_message = strings.DEFAULT_MESSAGES[self.view.activity]
        kwargs = {}
        activity_column = strings.ACTIVITIES_COLUMNS[self.view.activity]
        kwargs[f'{activity_column}_message'] = new_message
        await self.view.user_settings.update(**kwargs)
        embeds = await self.view.embed_function(self.view.bot, self.view.ctx, self.view.user_settings, self.view.activity)
        if interaction.response.is_done():
            await interaction.message.edit(embeds=embeds, view=self.view)
        else:
            await interaction.response.edit_message(embeds=embeds, view=self.view)


# --- Settings: User ---
class ManageUserSettingsSelect(discord.ui.Select):
    """Select to change user settings"""
    def __init__(self, view: discord.ui.DesignerView):
        options = []
        reactions_emoji = emojis.ENABLED if view.user_settings.reactions_enabled else emojis.DISABLED
        dnd_emoji = emojis.ENABLED if view.user_settings.dnd_mode_enabled else emojis.DISABLED
        slash_emoji = emojis.ENABLED if view.user_settings.reminders_slash_enabled else emojis.DISABLED
        tracking_emoji = emojis.ENABLED if view.user_settings.tracking_enabled else emojis.DISABLED
        options.append(discord.SelectOption(label=f'Reactions', emoji=reactions_emoji,
                                            value='toggle_reactions'))
        options.append(discord.SelectOption(label=f'DND mode', emoji=dnd_emoji,
                                            value='toggle_dnd'))
        options.append(discord.SelectOption(label=f'Slash commands in reminders', emoji=slash_emoji,
                                            value='toggle_slash'))
        options.append(discord.SelectOption(label=f'Command tracking', emoji=tracking_emoji,
                                            value='toggle_tracking'))
        options.append(discord.SelectOption(label=f'Change last rebirth time',
                                            value='set_last_rebirth', emoji=None))
        super().__init__(placeholder='Change settings', min_values=1, max_values=1, options=options,
                         custom_id='manage_user_settings')

    async def callback(self, interaction: discord.Interaction):
        select_value = self.values[0]
        if select_value == 'toggle_reactions':
            await self.view.user_settings.update(reactions_enabled=not self.view.user_settings.reactions_enabled)
        elif select_value == 'toggle_dnd':
            await self.view.user_settings.update(dnd_mode_enabled=not self.view.user_settings.dnd_mode_enabled)
        elif select_value == 'toggle_slash':
            await self.view.user_settings.update(reminders_slash_enabled=not self.view.user_settings.reminders_slash_enabled)
        elif select_value == 'toggle_tracking':
            await self.view.user_settings.update(tracking_enabled=not self.view.user_settings.tracking_enabled)
        elif select_value == 'set_last_rebirth':
            modal = modals.SetLastRebirthModal(self.view)
            await interaction.response.send_modal(modal)
            return
        for action_row in self.view.children.copy():
            for child in action_row.children.copy():
                if isinstance(child, ManageUserSettingsSelect):
                    options = []
                    reactions_emoji = emojis.ENABLED if self.view.user_settings.reactions_enabled else emojis.DISABLED
                    dnd_emoji = emojis.ENABLED if self.view.user_settings.dnd_mode_enabled else emojis.DISABLED
                    slash_emoji = emojis.ENABLED if self.view.user_settings.reminders_slash_enabled else emojis.DISABLED
                    tracking_emoji = emojis.ENABLED if self.view.user_settings.tracking_enabled else emojis.DISABLED
                    options.append(discord.SelectOption(label=f'Reactions', emoji=reactions_emoji,
                                                        value='toggle_reactions'))
                    options.append(discord.SelectOption(label=f'DND mode', emoji=dnd_emoji,
                                                        value='toggle_dnd'))
                    options.append(discord.SelectOption(label=f'Slash commands in reminders', emoji=slash_emoji,
                                                        value='toggle_slash'))
                    options.append(discord.SelectOption(label=f'Command tracking', emoji=tracking_emoji,
                                                        value='toggle_tracking'))
                    options.append(discord.SelectOption(label=f'Change last rebirth time',
                                                        value='set_last_rebirth', emoji=None))
                    child.options = options
                    break
        embed = await self.view.embed_function(self.view.bot, self.view.ctx, self.view.user_settings)
        if interaction.response.is_done():
            await interaction.message.edit(embed=embed, view=self.view)
        else:
            await interaction.response.edit_message(embed=embed, view=self.view)


class SetDonorTierSelect(discord.ui.Select):
    """Select to set a donor tier"""
    def __init__(self, view: discord.ui.DesignerView, placeholder: str, donor_type: Optional[str] = 'user',
                 disabled: Optional[bool] = False):
        self.donor_type = donor_type
        options = []
        for index, donor_tier in enumerate(list(strings.DONOR_TIERS_EMOJIS.keys())):
            options.append(discord.SelectOption(label=donor_tier, value=str(index),
                                                emoji=strings.DONOR_TIERS_EMOJIS[donor_tier]))
        super().__init__(placeholder=placeholder, min_values=1, max_values=1, options=options, disabled=disabled,
                         custom_id=f'set_{donor_type}_donor_tier')

    async def callback(self, interaction: discord.Interaction):
        select_value = self.values[0]
        await self.view.user_settings.update(donor_tier=int(select_value))
        embed = await self.view.embed_function(self.view.bot, self.view.ctx, self.view.user_settings)
        await interaction.response.edit_message(embed=embed, view=self.view)


class ToggleUserSettingsSelect(discord.ui.Select):
    """Toggle select that shows and toggles the status of user settings (except alerts). Column name must end in '_enabled'"""
    def __init__(self, view: discord.ui.DesignerView, toggled_settings: Dict[str, str], placeholder: str,
                 custom_id: Optional[str] = 'toggle_user_settings'):
        self.toggled_settings = toggled_settings
        options = []
        if len(toggled_settings) > 1:
            options.append(discord.SelectOption(label='Enable all', value='enable_all', emoji=None))
            options.append(discord.SelectOption(label='Disable all', value='disable_all', emoji=None))
        for label, setting in toggled_settings.items():
            setting_enabled = getattr(view.user_settings, setting, getattr(view.user_settings, setting.replace('_enabled', ''), False))
            if isinstance(setting_enabled, users.UserReminder):
                setting_enabled = getattr(setting_enabled, 'enabled')
            emoji = emojis.ENABLED if setting_enabled else emojis.DISABLED
            options.append(discord.SelectOption(label=label, value=setting, emoji=emoji))
        super().__init__(placeholder=placeholder, min_values=1, max_values=1, options=options,
                         custom_id=custom_id)

    async def callback(self, interaction: discord.Interaction):
        select_value = self.values[0]
        kwargs = {}
        if select_value in ('enable_all','disable_all'):
            enabled = True if select_value == 'enable_all' else False
            for setting in self.toggled_settings.values():
                kwargs[setting] = enabled
        else:
            setting_value = getattr(self.view.user_settings, select_value, getattr(self.view.user_settings, select_value.replace('_enabled', ''), False))
            if isinstance(setting_value, users.UserReminder):
                setting_value = getattr(setting_value, 'enabled')
            kwargs[select_value] = not setting_value
        await self.view.user_settings.update(**kwargs)
        for action_row in self.view.children.copy():
            for child in action_row.children.copy():
                if isinstance(child, ToggleUserSettingsSelect):
                    if child.custom_id != self.custom_id: continue
                    options = []
                    if len(self.toggled_settings) > 1:
                        options.append(discord.SelectOption(label='Enable all', value='enable_all', emoji=None))
                        options.append(discord.SelectOption(label='Disable all', value='disable_all', emoji=None))
                    for label, setting in self.toggled_settings.items():
                        setting_enabled = getattr(self.view.user_settings, setting, getattr(self.view.user_settings, setting.replace('_enabled', ''), False))
                        if isinstance(setting_enabled, users.UserReminder):
                            setting_enabled = getattr(setting_enabled, 'enabled')
                        emoji = emojis.ENABLED if setting_enabled else emojis.DISABLED
                        options.append(discord.SelectOption(label=label, value=setting, emoji=emoji))
                    child.options = options
        embed = await self.view.embed_function(self.view.bot, self.view.ctx, self.view.user_settings)
        await interaction.response.edit_message(embed=embed, view=self.view)

# --- Tracking ---
class ToggleTrackingButton(discord.ui.Button):
    """Button to toggle the auto-ready feature"""
    def __init__(self, style: Optional[discord.ButtonStyle], custom_id: str, label: str,
                 disabled: bool = False, emoji: Optional[discord.PartialEmoji] = None):
        super().__init__(style=style, custom_id=custom_id, label=label, emoji=emoji,
                         disabled=disabled)

    async def callback(self, interaction: discord.Interaction) -> None:
        enabled = True if self.custom_id == 'track' else False
        await self.view.user_settings.update(tracking_enabled=enabled)
        self.view.value = self.custom_id
        await self.view.user_settings.refresh()
        if self.view.user_settings.tracking_enabled:
            self.style = discord.ButtonStyle.grey
            self.label = 'Stop tracking me!'
            self.custom_id = 'untrack'
        else:
            self.style = discord.ButtonStyle.green
            self.label = 'Track me!'
            self.custom_id = 'track'
        if not interaction.response.is_done():
            await interaction.response.edit_message(view=self.view)
        else:
            await self.view.message.edit(view=self.view)


# --- Dev ---
class CopyEventReductionsButton(discord.ui.Button):
    """Button to toggle the auto-ready feature"""
    def __init__(self, style: Optional[discord.ButtonStyle], custom_id: str, label: str,
                 disabled: bool = False, emoji: Optional[discord.PartialEmoji] = None):
        super().__init__(style=style, custom_id=custom_id, label=label, emoji=emoji,
                         disabled=disabled)

    async def callback(self, interaction: discord.Interaction) -> None:
        for cooldown in self.view.all_cooldowns:
            if self.custom_id == 'copy_slash_text':
                await cooldown.update(event_reduction_mention=cooldown.event_reduction_slash)
            else:
                await cooldown.update(event_reduction_slash=cooldown.event_reduction_mention)
        embed = await self.view.embed_function(self.view.all_cooldowns)
        if not interaction.response.is_done():
            await interaction.response.edit_message(embed=embed, view=self.view)
        else:
            await self.view.message.edit(embed=embed, view=self.view)


class ManageEventReductionsSelect(discord.ui.Select):
    """Select to manage cooldowns"""
    def __init__(self, view: discord.ui.DesignerView, all_cooldowns: List[cooldowns.Cooldown],
                 cd_type: Literal['slash', 'text']):
        self.all_cooldowns = all_cooldowns
        self.cd_type = cd_type
        options = []
        options.append(discord.SelectOption(label=f'All',
                                            value='all'))
        for cooldown in all_cooldowns:
            options.append(discord.SelectOption(label=cooldown.activity.capitalize(),
                                                value=cooldown.activity))
            cooldown.update()
        placeholders = {
            'slash': 'Change slash event reductions',
            'text': 'Change text event reductions',
        }
        super().__init__(placeholder=placeholders[cd_type], min_values=1, max_values=1, options=options,
                         custom_id=f'manage_{cd_type}')

    async def callback(self, interaction: discord.Interaction):
        select_value = self.values[0]
        modal = modals.SetEventReductionModal(self.view, select_value, self.cd_type)
        await interaction.response.send_modal(modal)


class ManageReadyPopupModeSelect(discord.ui.Select):
    """Select to manage the ready popup mode"""
    def __init__(self, view: discord.ui.DesignerView):
        options = []
        options.append(discord.SelectOption(label=ReadyPopupMode.MANUAL.label, value=str(ReadyPopupMode.MANUAL.value)))
        options.append(discord.SelectOption(label=ReadyPopupMode.SHOW_AFTER_PRUNE.label,
                                            value=str(ReadyPopupMode.SHOW_AFTER_PRUNE.value)))
        options.append(discord.SelectOption(label=ReadyPopupMode.SHOW_AFTER_EVERY_COMMAND.label,
                                            value=str(ReadyPopupMode.SHOW_AFTER_EVERY_COMMAND.value),
                                            description='➜ calendar, clean, daily, hive ce, prune'))

        super().__init__(placeholder='Change ready pop-up mode', min_values=1, max_values=1, options=options,
                         custom_id='manage_ready_popup_mode')

    async def callback(self, interaction: discord.Interaction):
        select_value = self.values[0]
        await self.view.user_settings.update(ready_popup_mode=select_value)
        embed = await self.view.embed_function(self.view.bot, self.view.ctx, self.view.user_settings)
        if interaction.response.is_done():
            await interaction.message.edit(embed=embed, view=self.view)
        else:
            await interaction.response.edit_message(embed=embed, view=self.view)

            
class ManageLabPowerReminderModeSelect(discord.ui.Select):
    """Select to manage the laboratory power reminder mode"""
    def __init__(self, view: discord.ui.DesignerView):
        options = []
        options.append(discord.SelectOption(label=LabPowerReminderMode.EVERY_TICK.label, value=str(LabPowerReminderMode.EVERY_TICK.value)))
        options.append(discord.SelectOption(label=LabPowerReminderMode.ONLY_AT_FULL.label,
                                            value=str(LabPowerReminderMode.ONLY_AT_FULL.value)))

        super().__init__(placeholder='Change laboratory power reminder mode', min_values=1, max_values=1, options=options,
                         custom_id='manage_lab_power_mode')

    async def callback(self, interaction: discord.Interaction):
        select_value = self.values[0]
        await self.view.user_settings.update(reminder_lab_power_mode=select_value)
        embed = await self.view.embed_function(self.view.bot, self.view.ctx, self.view.user_settings)
        if interaction.response.is_done():
            await interaction.message.edit(embed=embed, view=self.view)
        else:
            await interaction.response.edit_message(embed=embed, view=self.view)


class SetProgressBarColorSelect(discord.ui.Select):
    """Select to change the prune XP progress bar color"""
    def __init__(self, view: discord.ui.DesignerView, setting: str, placeholder: str):
        options = []
        self.setting = setting
        for color in strings.PROGRESS_BAR_COLORS:
            options.append(discord.SelectOption(label=color, value=color.lower(),
                                                emoji=getattr(emojis, f'PROGRESS_100_{color.upper()}', None)))
        options.append(discord.SelectOption(label='Make it random!', value='random'))
        super().__init__(placeholder=placeholder, min_values=1, max_values=1, options=options,
                         custom_id=placeholder)

    async def callback(self, interaction: discord.Interaction):
        select_value = self.values[0]
        await self.view.user_settings.update(**{self.setting: select_value})
        embed = await self.view.embed_function(self.view.bot, self.view.ctx, self.view.user_settings)
        if interaction.response.is_done():
            await interaction.message.edit(embed=embed, view=self.view)
        else:
            await interaction.response.edit_message(embed=embed, view=self.view)


class SetAlertSettingsSelect(discord.ui.Select):
    """Select to change the alert settings"""
    def __init__(self, view: discord.ui.DesignerView):
        options = []
        alert_captcha_mode = 'ping' if view.user_settings.alert_captcha_dm else 'DM'
        alert_nugget_mode = 'ping' if view.user_settings.alert_nugget_dm else 'DM'
        alert_rebirth_mode = 'ping' if view.user_settings.alert_rebirth_dm else 'DM'
        options.append(discord.SelectOption(label=f'Send captcha alerts as {alert_captcha_mode}', value='alert_captcha_dm'))
        options.append(discord.SelectOption(label=f'Send nugget alerts as {alert_nugget_mode}', value='alert_nugget_dm'))
        options.append(discord.SelectOption(label=f'Send rebirth alerts as {alert_rebirth_mode}', value='alert_rebirth_dm'))
        
        super().__init__(placeholder='Change alert settings', min_values=1, max_values=1, options=options,
                         custom_id='set_nugget_settings')

    async def callback(self, interaction: discord.Interaction):
        kwargs = {}
        select_value = self.values[0]
        current_setting = getattr(self.view.user_settings, select_value)
        kwargs[select_value] = not current_setting
        await self.view.user_settings.update(**kwargs)
        for action_row in self.view.children.copy():
            for child in action_row.children.copy():
                if isinstance(child, SetAlertSettingsSelect):
                    options = []
                    alert_captcha_mode = 'ping' if self.view.user_settings.alert_captcha_dm else 'DM'
                    alert_nugget_mode = 'ping' if self.view.user_settings.alert_nugget_dm else 'DM'
                    alert_rebirth_mode = 'ping' if self.view.user_settings.alert_rebirth_dm else 'DM'
                    options.append(discord.SelectOption(label=f'Send captcha alerts as {alert_captcha_mode}', value='alert_captcha_dm'))
                    options.append(discord.SelectOption(label=f'Send nugget alerts as {alert_nugget_mode}', value='alert_nugget_dm'))
                    options.append(discord.SelectOption(label=f'Send rebirth alerts as {alert_rebirth_mode}', value='alert_rebirth_dm'))
                    embed = await self.view.embed_function(self.view.bot, self.view.ctx, self.view.user_settings)
                    child.options = options
        if interaction.response.is_done():
            await interaction.message.edit(embed=embed, view=self.view)
        else:
            await interaction.response.edit_message(embed=embed, view=self.view)
            

class SetAlertNuggetThresholdSelect(discord.ui.Select):
    """Select to change the nugget alert threshold"""
    def __init__(self, view: discord.ui.DesignerView):
        options = []
        for name, emoji in strings.NUGGETS.items():
            options.append(discord.SelectOption(label=name, value=name, emoji=emoji))
        super().__init__(placeholder='Change nugget alert threshold', min_values=1, max_values=1, options=options,
                         custom_id='set_nugget_alert_threshold')

    async def callback(self, interaction: discord.Interaction):
        select_value = self.values[0]
        await self.view.user_settings.update(alert_nugget_threshold=select_value)
        embed = await self.view.embed_function(self.view.bot, self.view.ctx, self.view.user_settings)
        if interaction.response.is_done():
            await interaction.message.edit(embed=embed, view=self.view)
        else:
            await interaction.response.edit_message(embed=embed, view=self.view)


# --- Settings: Server ---
class ManageEventPingMessagesSelect(discord.ui.Select):
    """Select to change event ping messages"""
    def __init__(self, view: discord.ui.View, row: Optional[int] = None):
        options = []
        for event in strings.EVENTS:
            event_settings = getattr(view.guild_settings, f'event_{event.replace('-','_')}', None)
            if event_settings is None: continue
            options.append(discord.SelectOption(label=f'Change {event_settings.name} message',
                                                value=f'set_{event.replace('-','_')}_message'))
        options.append(discord.SelectOption(label='Reset all messages',
                                            value='reset_messages'))
        super().__init__(placeholder='Change messages', min_values=1, max_values=1, options=options, row=row,
                         custom_id='manage_event_messages')

    async def callback(self, interaction: discord.Interaction):
        def check(m: discord.Message) -> bool:
            return m.author == interaction.user and m.channel == interaction.channel

        select_value = self.values[0]
        if select_value == 'reset_messages':
            confirm_view = views.ConfirmCancelView(self.view.ctx, styles=[discord.ButtonStyle.red, discord.ButtonStyle.grey])
            confirm_interaction = await interaction.response.send_message(
                f'**{interaction.user.display_name}**, this will reset **all** event ping messages to the default one. '
                f'Are you sure?',
                view=confirm_view,
                ephemeral=True
            )
            confirm_view.interaction_message = confirm_interaction
            await confirm_view.wait()
            if confirm_view.value == 'confirm':
                kwargs = {}
                for event in strings.EVENTS:
                    activity_column = f'event_{event.replace('-','_')}_message'
                    kwargs[activity_column] = strings.DEFAULT_MESSAGES_EVENTS[event]
                await self.view.guild_settings.update(**kwargs)
                await interaction.edit_original_response(
                    content=(
                        f'Changed all event messages back to their default message.'
                    ),
                    view=None,
                )
                embed = await self.view.embed_function(self.view.bot, self.view.ctx, self.view.guild_settings)
                await interaction.message.edit(embed=embed, view=self.view)
                return
            else:
                await confirm_interaction.edit_original_response(content='Aborted', view=None)
                return
        else:
            event = re.search(r'set_(\w+)_message', select_value).group(1)
            event_settings = getattr(self.view.guild_settings, f'event_{event.replace('-','_')}', None)
            if event_settings is None:
                await interaction.response.send_message(strings.MSG_ERROR)
                embed = await self.view.embed_function(self.view.bot, self.view.ctx, self.view.guild_settings)
                await interaction.message.edit(embed=embed, view=self.view)
                return
            await interaction.response.send_message(
                f'**{interaction.user.display_name}**, please send the new message for the {event_settings.name} event to this '
                f'channel (or `abort` to abort):',
            )
            try:
                answer = await self.view.bot.wait_for('message', check=check, timeout=60)
            except asyncio.TimeoutError:
                await interaction.edit_original_response(content=f'**{interaction.user.display_name}**, you didn\'t answer in time.')
                return
            new_message = answer.content
            if new_message.lower() in ('abort','cancel','stop'):
                await interaction.delete_original_response(delay=3)
                followup_message = await interaction.followup.send('Aborted.')
                await followup_message.delete(delay=3)
                embed = await self.view.embed_function(self.view.bot, self.view.ctx, self.view.guild_settings)
                await interaction.message.edit(embed=embed, view=self.view)
                return
            if len(new_message) > 800:
                await interaction.delete_original_response(delay=5)
                followup_message = await interaction.followup.send(
                    'This is a command to set a new message, not to write a novel :thinking:',
                )
                await followup_message.delete(delay=5)
                embed = await self.view.embed_function(self.view.bot, self.view.ctx, self.view.guild_settings)
                await interaction.message.edit(embed=embed, view=self.view)
                return
            await interaction.delete_original_response(delay=3)
            kwargs = {f'event_{event.replace('-','_')}_message': new_message}
            await self.view.guild_settings.update(**kwargs)
            followup_message = await interaction.followup.send('Message updated!')
            await followup_message.delete(delay=3)
        embed = await self.view.embed_function(self.view.bot, self.view.ctx, self.view.guild_settings)
        if interaction.response.is_done():
            await interaction.message.edit(embed=embed, view=self.view)
        else:
            await interaction.response.edit_message(embed=embed, view=self.view)


class ToggleServerSettingsSelect(discord.ui.Select):
    """Toggle select that shows and toggles the status of server settings."""
    def __init__(self, view: discord.ui.View, toggled_settings: Dict[str, str], placeholder: str,
                 custom_id: Optional[str] = 'toggle_server_settings', row: Optional[int] = None):
        self.toggled_settings = toggled_settings
        options = []
        if len(toggled_settings) > 1:
            options.append(discord.SelectOption(label='Enable all', value='enable_all', emoji=None))
            options.append(discord.SelectOption(label='Disable all', value='disable_all', emoji=None))
        for label, setting in toggled_settings.items():
            setting_enabled = getattr(view.guild_settings, setting)
            if isinstance(setting_enabled, guilds.EventPing):
                setting_enabled = getattr(setting_enabled, 'enabled')
            emoji = emojis.ENABLED if setting_enabled else emojis.DISABLED
            options.append(discord.SelectOption(label=label, value=setting, emoji=emoji))
        super().__init__(placeholder=placeholder, min_values=1, max_values=1, options=options, row=row,
                         custom_id=custom_id)

    async def callback(self, interaction: discord.Interaction):
        select_value = self.values[0]
        kwargs = {}
        if select_value in ('enable_all','disable_all'):
            enabled = True if select_value == 'enable_all' else False
            if enabled:
                channel_permissions = self.view.ctx.channel.permissions_for(self.view.ctx.guild.me)
                if not channel_permissions.mention_everyone:
                    await interaction.response.send_message(
                        f'Enabling event pings requires Maya to have the `Mention everyone, here and all roles` '
                        f'permission first.',
                        ephemeral=True
                    )
                    return
            for setting in self.toggled_settings.values():
                if not setting.endswith('_enabled'):
                    setting = f'{setting}_enabled'
                kwargs[setting] = enabled
        else:
            setting_value = getattr(self.view.guild_settings, select_value)
            if isinstance(setting_value, guilds.EventPing):
                setting_value = getattr(setting_value, 'enabled')
            if not select_value.endswith('_enabled'):
                select_value = f'{select_value}_enabled'
            kwargs[select_value] = not setting_value
            if not setting_value == True:
                channel_permissions = self.view.ctx.channel.permissions_for(self.view.ctx.guild.me)
                if not channel_permissions.mention_everyone:
                    await interaction.response.send_message(
                        f'Enabling event pings requires Maya to have the `Mention everyone, here and all roles` '
                        f'permission first.',
                        ephemeral=True
                    )
                    return
        await self.view.guild_settings.update(**kwargs)
        embed = await self.view.embed_function(self.view.bot, self.view.ctx, self.view.guild_settings)
        await interaction.response.edit_message(embed=embed, view=self.view)


# --- Miscellaneous ---
class TopicSelect(discord.ui.Select):
    """Topic Select"""
    def __init__(self, topics: dict, active_topic: str, placeholder: str):
        self.topics = topics
        options = []
        for topic in topics.keys():
            label = topic
            emoji = '🔹' if topic == active_topic else None
            options.append(discord.SelectOption(label=label, value=label, emoji=emoji))
        super().__init__(placeholder=placeholder, min_values=1, max_values=1, options=options,
                         custom_id='select_topic')

    async def callback(self, interaction: discord.Interaction):
        select_value = self.values[0]
        self.view.active_topic = select_value
        for child in self.view.children:
            if child.custom_id == 'select_topic':
                options = []
                for topic in self.topics.keys():
                    label = topic
                    emoji = '🔹' if topic == self.view.active_topic else None
                    options.append(discord.SelectOption(label=label, value=label, emoji=emoji))
                child.options = options
                break
        embed = await self.view.topics[select_value]()
        await interaction.response.edit_message(embed=embed, view=self.view)