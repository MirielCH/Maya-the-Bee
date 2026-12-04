# users.py
"""Provides access to the table "users" in the database"""

from dataclasses import dataclass
from datetime import datetime
import sqlite3
from typing import NamedTuple

from database import errors
from resources import exceptions, functions, settings, strings
from resources.enums import LabPowerReminderMode, ReadyPopupMode


# Containers
class UserReminder(NamedTuple):
    """Object that summarizes all user settings for a specific alert"""
    enabled: bool
    message: str

@dataclass()
class User():
    """Object that represents a record from table "user"."""
    alert_captcha_dm: bool
    alert_captcha_enabled: bool
    alert_nugget_dm: bool
    alert_nugget_enabled: bool
    alert_nugget_threshold: str
    alert_rebirth_dm: bool
    alert_rebirth_enabled: bool
    bot_enabled: bool
    chests_in_queue: int
    chests_slots_empty: int
    chests_slots_ready: int
    current_location: str
    dnd_mode_enabled: bool
    donor_tier: int
    helper_bunny_enabled: bool
    helper_context_enabled: bool
    helper_prune_enabled: bool
    helper_prune_progress_bar_color: str
    helper_rebirth_enabled: bool
    incubator_slots_empty: int
    incubator_slots_hungry: int
    incubator_slots_ready: int
    incubator_slots_total: int
    last_bunny_update: datetime | None
    last_rebirth: datetime
    level: int
    pruner_level: int
    pruner_tier: int
    pruner_type: str
    reactions_enabled: bool
    ready_popup_mode: ReadyPopupMode
    ready_show_calendar: bool
    ready_show_chests: bool
    ready_show_clean: bool
    ready_show_daily: bool
    ready_show_energy_drink: bool
    ready_show_fusion: bool
    ready_show_hal_afterlife: bool
    ready_show_hive_energy: bool
    ready_show_incubator: bool
    ready_show_lab_power: bool
    ready_show_location: bool
    ready_show_produce: bool
    ready_show_prune: bool
    ready_show_pruner: bool
    ready_show_quests: bool
    ready_show_rebirth: bool
    ready_show_vote: bool
    ready_show_xmas: bool
    ready_show_xmas_friends: bool
    ready_show_when_empty: bool
    rebirth: int
    reminder_boosts: UserReminder
    reminder_calendar: UserReminder
    reminder_chests: UserReminder
    reminder_clean: UserReminder
    reminder_daily: UserReminder
    reminder_energy_drink: UserReminder
    reminder_fusion: UserReminder
    reminder_hal_afterlife: UserReminder
    reminder_hive_energy: UserReminder
    reminder_incubator_upgrade: UserReminder
    reminder_island_travel: UserReminder
    reminder_lab_power: UserReminder
    reminder_lab_power_mode: LabPowerReminderMode
    reminder_larva: UserReminder
    reminder_produce: UserReminder
    reminder_prune: UserReminder
    reminder_quests: UserReminder
    reminder_research: UserReminder
    reminder_upgrade: UserReminder
    reminder_vote: UserReminder
    reminders_slash_enabled: bool
    research_time: int
    streak_vote: int
    tracking_enabled: bool
    user_id: int
    xmas_friends_spare_parts_unsent: int
    xmas_friends_reindeers_hungry: int
    xmas_friends_presents_undelivered: int
    xmas_quests_uncompleted: int
    xmas_reindeers_hungry: int
    xmas_sled_completed: bool
    xp: int
    xp_gain_average: float
    xp_prune_count: int
    xp_target: int

    def __str__(self) -> str:
        """Returns all attributes of the User object separated by newlines."""
        response: str = ''
        attribute_name: str
        for attribute_name in dir(self):
            if attribute_name.startswith('__'): continue
            attribute_value = getattr(self, attribute_name)
            if 'method' in str(attribute_value): continue
            response = f'{response}\n{attribute_name}: {attribute_value}'
        return response.strip()

    async def refresh(self) -> None:
        """Refreshes user data from the database."""
        new_settings: User = await get_user(self.user_id)
        self.alert_captcha_dm = new_settings.alert_captcha_dm
        self.alert_captcha_enabled = new_settings.alert_captcha_enabled
        self.alert_nugget_dm = new_settings.alert_nugget_dm
        self.alert_nugget_enabled = new_settings.alert_nugget_enabled
        self.alert_nugget_threshold = new_settings.alert_nugget_threshold
        self.alert_rebirth_dm = new_settings.alert_rebirth_dm
        self.alert_rebirth_enabled = new_settings.alert_rebirth_enabled
        self.bot_enabled = new_settings.bot_enabled
        self.chests_in_queue = new_settings.chests_in_queue
        self.chests_slots_empty = new_settings.chests_slots_empty
        self.chests_slots_ready = new_settings.chests_slots_ready
        self.current_location = new_settings.current_location
        self.dnd_mode_enabled = new_settings.dnd_mode_enabled
        self.donor_tier = new_settings.donor_tier
        self.helper_bunny_enabled = new_settings.helper_bunny_enabled
        self.helper_context_enabled = new_settings.helper_context_enabled
        self.helper_prune_enabled = new_settings.helper_prune_enabled
        self.helper_prune_progress_bar_color = new_settings.helper_prune_progress_bar_color
        self.helper_rebirth_enabled = new_settings.helper_rebirth_enabled
        self.incubator_slots_empty = new_settings.incubator_slots_empty
        self.incubator_slots_hungry = new_settings.incubator_slots_hungry
        self.incubator_slots_ready = new_settings.incubator_slots_ready
        self.incubator_slots_total = new_settings.incubator_slots_total
        self.last_bunny_update = new_settings.last_bunny_update
        self.last_rebirth = new_settings.last_rebirth
        self.level = new_settings.level
        self.pruner_level = new_settings.pruner_level
        self.pruner_tier = new_settings.pruner_tier
        self.pruner_type = new_settings.pruner_type
        self.reactions_enabled = new_settings.reactions_enabled
        self.ready_popup_mode = new_settings.ready_popup_mode
        self.ready_show_calendar = new_settings.ready_show_calendar
        self.ready_show_chests = new_settings.ready_show_chests
        self.ready_show_clean = new_settings.ready_show_clean
        self.ready_show_daily = new_settings.ready_show_daily
        self.ready_show_energy_drink = new_settings.ready_show_energy_drink
        self.ready_show_fusion = new_settings.ready_show_fusion
        self.ready_show_hal_afterlife = new_settings.ready_show_hal_afterlife
        self.ready_show_hive_energy = new_settings.ready_show_hive_energy
        self.ready_show_incubator = new_settings.ready_show_incubator
        self.ready_show_lab_power = new_settings.ready_show_lab_power
        self.ready_show_location = new_settings.ready_show_location
        self.ready_show_produce = new_settings.ready_show_produce
        self.ready_show_prune = new_settings.ready_show_prune
        self.ready_show_pruner = new_settings.ready_show_pruner
        self.ready_show_quests = new_settings.ready_show_quests
        self.ready_show_rebirth = new_settings.ready_show_rebirth
        self.ready_show_vote = new_settings.ready_show_vote
        self.ready_show_xmas = new_settings.ready_show_xmas
        self.ready_show_xmas_friends = new_settings.ready_show_xmas_friends
        self.ready_show_when_empty = new_settings.ready_show_when_empty
        self.rebirth = new_settings.rebirth
        self.reminder_boosts = new_settings.reminder_boosts
        self.reminder_calendar = new_settings.reminder_calendar
        self.reminder_chests = new_settings.reminder_chests
        self.reminder_clean = new_settings.reminder_clean
        self.reminder_daily = new_settings.reminder_daily
        self.reminder_energy_drink = new_settings.reminder_energy_drink
        self.reminder_fusion = new_settings.reminder_fusion
        self.reminder_hal_afterlife = new_settings.reminder_hal_afterlife
        self.reminder_hive_energy = new_settings.reminder_hive_energy
        self.reminder_incubator_upgrade = new_settings.reminder_incubator_upgrade
        self.reminder_island_travel = new_settings.reminder_island_travel
        self.reminder_lab_power = new_settings.reminder_lab_power
        self.reminder_lab_power_mode = new_settings.reminder_lab_power_mode
        self.reminder_larva = new_settings.reminder_larva
        self.reminder_produce = new_settings.reminder_produce
        self.reminder_prune = new_settings.reminder_prune
        self.reminder_quests = new_settings.reminder_quests
        self.reminder_research = new_settings.reminder_research
        self.reminder_upgrade = new_settings.reminder_upgrade
        self.reminder_vote = new_settings.reminder_vote
        self.reminders_slash_enabled = new_settings.reminders_slash_enabled
        self.research_time = new_settings.research_time
        self.streak_vote = new_settings.streak_vote
        self.tracking_enabled = new_settings.tracking_enabled
        self.xmas_friends_presents_undelivered = new_settings.xmas_friends_presents_undelivered
        self.xmas_friends_reindeers_hungry = new_settings.xmas_friends_reindeers_hungry
        self.xmas_friends_spare_parts_unsent = new_settings.xmas_friends_spare_parts_unsent
        self.xmas_quests_uncompleted = new_settings.xmas_quests_uncompleted
        self.xmas_reindeers_hungry = new_settings.xmas_reindeers_hungry
        self.xmas_sled_completed = new_settings.xmas_sled_completed
        self.xp = new_settings.xp
        self.xp_gain_average = new_settings.xp_gain_average
        self.xp_prune_count = new_settings.xp_prune_count
        self.xp_target = new_settings.xp_target

    async def update(self, **kwargs) -> None:
        """Updates the user record in the database. Also calls refresh().
        If user_donor_tier is updated and a partner is set, the partner's partner_donor_tier is updated as well.

        Arguments
        ---------
        kwargs (column=value):
            alert_captcha_dm: bool
            alert_captcha_enabled: bool
            alert_nugget_dm: bool
            alert_nugget_enabled: bool
            alert_nugget_threshold: str
            alert_rebirth_dm: bool
            alert_rebirth_enabled: bool
            bot_enabled: bool
            chests_in_queue: int
            chests_slots_empty: int
            chests_slots_ready: int
            current_location: str
            dnd_mode_enabled: bool
            donor_tier: int
            helper_bunny_enabled: bool
            helper_context_enabled: bool
            helper_prune_enabled: bool
            helper_prune_progress_bar_color: str
            helper_rebirth_enabled: bool
            incubator_slots_empty: int
            incubator_slots_hungry: int
            incubator_slots_ready: int
            incubator_slots_total: int
            last_bunny_update: datetime | None
            last_rebirth: datetime UTC aware
            level: int
            pruner_level: int
            pruner_tier: int
            pruner_type: str
            reactions_enabled: bool
            ready_popup_mode: ReadyPopupMode
            ready_show_calendar: bool
            ready_show_chests: bool
            ready_show_clean: bool
            ready_show_daily: bool
            ready_show_energy_drink: bool
            ready_show_fusion: bool
            ready_show_hal_afterlife: bool
            ready_show_hive_energy: bool
            ready_show_incubator: bool
            ready_show_lab_power: bool
            ready_show_location: bool
            ready_show_produce: bool
            ready_show_prune: bool
            ready_show_pruner: bool
            ready_show_quests: bool
            ready_show_rebirth: bool
            ready_show_vote: bool
            ready_show_xmas: bool
            ready_show_xmas_friends: bool
            ready_show_when_empty: bool
            rebirth: int
            reminder_boosts_enabled: bool
            reminder_boosts_message: str
            reminder_calendar_enabled: bool
            reminder_calendar_message: str
            reminder_chests_enabled: bool
            reminder_chests_message: str
            reminder_clean_enabled: bool
            reminder_clean_message: str
            reminder_daily_enabled: bool
            reminder_daily_message: str
            reminder_energy_drink_enabled: bool
            reminder_energy_drink_message: str
            reminder_fusion_enabled: bool
            reminder_fusion_message: str
            reminder_hal_afterlife: bool
            reminder_hal_afterlife_message: str
            reminder_hive_energy_enabled: bool
            reminder_hive_energy_message: str
            reminder_incubator_upgrade_enabled: bool
            reminder_incubator_upgrade_message: str
            reminder_island_travel_enabled: bool
            reminder_island_travel_message: str
            reminder_lab_power_enabled: bool
            reminder_lab_power_message: str
            reminder_lab_power_mode: LabPowerReminderMode
            reminder_larva_enabled: bool
            reminder_larva_message: str
            reminder_produce_enabled: bool
            reminder_produce_message: str
            reminder_prune_enabled: bool
            reminder_prune_message: str
            reminder_quests_enabled: bool
            reminder_quests_message: str
            reminder_research_enabled: bool
            reminder_research_message: str
            reminder_upgrade_enabled: bool
            reminder_upgrade_message: str
            reminder_vote_enabled: bool
            reminder_vote_message: str
            reminders_slash_enabled: bool
            research_time: int
            streak_vote: int
            tracking_enabled: bool
            xmas_: int
            xmas_friends_presents_undelivered: int
            xmas_friends_reindeers_hungry: int
            xmas_friends_spare_parts_unsent: int
            xmas_quests_uncompleted: int
            xmas_reindeers_hungry: int
            xmas_sled_completed: bool
            xp: int
            xp_gain_average: float
            xp_prune_count: int
            xp_target: int
        """
        await _update_user(self, **kwargs)
        await self.refresh()


# Miscellaneous functions
async def _dict_to_user(record: dict, user_id: int | None = None) -> User:
    """Creates a User object from a database record

    Arguments
    ---------
    record: Database record from table "user" as a dict.

    Returns
    -------
    User object.

    Raises
    ------
    LookupError if something goes wrong reading the dict. Also logs this error to the database.
    """
    function_name = '_dict_to_user'
    try:
        user_id_db = int(functions.decrypt(record['user_id_token']))
        if user_id:
            if user_id != user_id_db:
                sql = 'UPDATE users SET user_id_token = ? WHERE user_id_hash = ?'
                cur = settings.DATABASE.cursor()
                cur.execute(sql, (functions.encrypt(user_id), record['user_id_hash']))
        else:
            user_id = user_id_db
            
        user = User(
            alert_captcha_dm = bool(record['alert_captcha_dm']),
            alert_captcha_enabled = bool(record['alert_captcha_enabled']),
            alert_nugget_dm = bool(record['alert_nugget_dm']),
            alert_nugget_enabled = bool(record['alert_nugget_enabled']),
            alert_nugget_threshold = record['alert_nugget_threshold'],
            alert_rebirth_dm = bool(record['alert_rebirth_dm']),
            alert_rebirth_enabled = bool(record['alert_rebirth_enabled']),
            bot_enabled = bool(record['bot_enabled']),
            chests_in_queue = record['chests_in_queue'],
            chests_slots_empty = record['chests_slots_empty'],
            chests_slots_ready = record['chests_slots_ready'],
            current_location = record['current_location'],
            dnd_mode_enabled = bool(record['dnd_mode_enabled']),
            donor_tier = record['donor_tier'],
            last_bunny_update = datetime.fromisoformat(record['last_bunny_update']) if record['last_bunny_update'] is not None else None,
            last_rebirth = datetime.fromisoformat(record['last_rebirth']),
            helper_bunny_enabled = bool(record['helper_bunny_enabled']),
            helper_context_enabled = bool(record['helper_context_enabled']),
            helper_prune_enabled = bool(record['helper_prune_enabled']),
            helper_prune_progress_bar_color = record['helper_prune_progress_bar_color'],
            helper_rebirth_enabled = bool(record['helper_rebirth_enabled']),
            incubator_slots_empty = record['incubator_slots_empty'],
            incubator_slots_hungry = record['incubator_slots_hungry'],
            incubator_slots_ready = record['incubator_slots_ready'],
            incubator_slots_total = record['incubator_slots_total'],
            level = record['level'],
            pruner_level = record['pruner_level'],
            pruner_tier= record['pruner_tier'],
            pruner_type = '' if record['pruner_type'] is None else record['pruner_type'],
            reactions_enabled = bool(record['reactions_enabled']),
            ready_popup_mode = ReadyPopupMode(record['ready_popup_mode']),
            ready_show_calendar = bool(record['ready_show_calendar']),
            ready_show_chests = bool(record['ready_show_chests']),
            ready_show_clean = bool(record['ready_show_clean']),
            ready_show_daily = bool(record['ready_show_daily']),
            ready_show_energy_drink = bool(record['ready_show_energy_drink']),
            ready_show_fusion = bool(record['ready_show_fusion']),
            ready_show_hal_afterlife = bool(record['ready_show_hal_afterlife']),
            ready_show_hive_energy = bool(record['ready_show_hive_energy']),
            ready_show_incubator = bool(record['ready_show_incubator']),
            ready_show_lab_power =bool(record['ready_show_lab_power']),
            ready_show_location =bool(record['ready_show_location']),
            ready_show_produce = bool(record['ready_show_produce']),
            ready_show_prune = bool(record['ready_show_prune']),
            ready_show_pruner = bool(record['ready_show_pruner']),
            ready_show_quests = bool(record['ready_show_quests']),
            ready_show_rebirth = bool(record['ready_show_rebirth']),
            ready_show_vote = bool(record['ready_show_vote']),
            ready_show_xmas = bool(record['ready_show_xmas']),
            ready_show_xmas_friends = bool(record['ready_show_xmas_friends']),
            ready_show_when_empty = bool(record['ready_show_when_empty']),
            rebirth = record['rebirth'],
            reminder_boosts = UserReminder(enabled=bool(record['reminder_boosts_enabled']),
                                           message=record['reminder_boosts_message']),
            reminder_calendar = UserReminder(enabled=bool(record['reminder_calendar_enabled']),
                                              message=record['reminder_calendar_message']),
            reminder_chests = UserReminder(enabled=bool(record['reminder_chests_enabled']),
                                           message=record['reminder_chests_message']),
            reminder_clean = UserReminder(enabled=bool(record['reminder_clean_enabled']),
                                          message=record['reminder_clean_message']),
            reminder_daily = UserReminder(enabled=bool(record['reminder_daily_enabled']),
                                          message=record['reminder_daily_message']),
            reminder_energy_drink = UserReminder(enabled=bool(record['reminder_energy_drink_enabled']),
                                                message=record['reminder_energy_drink_message']),
            reminder_fusion = UserReminder(enabled=bool(record['reminder_fusion_enabled']),
                                           message=record['reminder_fusion_message']),
            reminder_hal_afterlife = UserReminder(enabled=bool(record['reminder_hal_afterlife_enabled']),
                                                message=record['reminder_hal_afterlife_message']),
            reminder_hive_energy = UserReminder(enabled=bool(record['reminder_hive_energy_enabled']),
                                                message=record['reminder_hive_energy_message']),
            reminder_incubator_upgrade = UserReminder(enabled=bool(record['reminder_incubator_upgrade_enabled']),
                                                      message=record['reminder_incubator_upgrade_message']),
            reminder_island_travel = UserReminder(enabled=bool(record['reminder_island_travel_enabled']),
                                                      message=record['reminder_island_travel_message']),
            reminder_lab_power = UserReminder(enabled=bool(record['reminder_lab_power_enabled']),
                                          message=record['reminder_lab_power_message']),
            reminder_lab_power_mode = LabPowerReminderMode(record['reminder_lab_power_mode']),
            reminder_larva = UserReminder(enabled=bool(record['reminder_larva_enabled']),
                                          message=record['reminder_larva_message']),
            reminder_produce = UserReminder(enabled=bool(record['reminder_produce_enabled']),
                                            message=record['reminder_produce_message']),
            reminder_prune = UserReminder(enabled=bool(record['reminder_prune_enabled']),
                                          message=record['reminder_prune_message']),
            reminder_quests = UserReminder(enabled=bool(record['reminder_quests_enabled']),
                                           message=record['reminder_quests_message']),
            reminder_research = UserReminder(enabled=bool(record['reminder_research_enabled']),
                                             message=record['reminder_research_message']),
            reminder_upgrade = UserReminder(enabled=bool(record['reminder_upgrade_enabled']),
                                            message=record['reminder_upgrade_message']),
            reminder_vote = UserReminder(enabled=bool(record['reminder_vote_enabled']),
                                         message=record['reminder_vote_message']),
            reminders_slash_enabled = bool(record['reminders_slash_enabled']),
            research_time = record['research_time'],
            streak_vote = record['streak_vote'],
            tracking_enabled = bool(record['tracking_enabled']),
            xmas_friends_presents_undelivered = record['xmas_friends_presents_undelivered'],
            xmas_friends_reindeers_hungry = record['xmas_friends_reindeers_hungry'],
            xmas_friends_spare_parts_unsent = record['xmas_friends_spare_parts_unsent'],
            xmas_quests_uncompleted = record['xmas_quests_uncompleted'],
            xmas_reindeers_hungry = record['xmas_reindeers_hungry'],
            xmas_sled_completed = record['xmas_sled_completed'],
            xp = record['xp'],
            xp_gain_average = float(record['xp_gain_average']),
            xp_prune_count = record['xp_prune_count'],
            xp_target = record['xp_target'],
            user_id = user_id,
        )
    except Exception as error:
        await errors.log_error(
            strings.INTERNAL_ERROR_DICT_TO_OBJECT.format(function=function_name, record=record)
        )
        raise LookupError(error)

    return user


# Get data
async def get_user(user_id: int) -> User:
    """Gets the user settings of a specific user.

    Returns
    -------
    User object

    Raises
    ------
    sqlite3.Error if something happened within the database.
    exceptions.FirstTimeUserError if no user was found.
    LookupError if something goes wrong reading the dict.
    Also logs all errors to the database.
    """
    table = 'users'
    function_name = 'get_user'
    sql = f'SELECT * FROM {table} WHERE user_id_hash=?'
    try:
        cur = settings.DATABASE.cursor()
        cur.execute(sql, (functions.create_hash(user_id),))
        record = cur.fetchone()
    except sqlite3.Error as error:
        await errors.log_error(
            strings.INTERNAL_ERROR_SQLITE3.format(error=error, table=table, function=function_name, sql=sql)
        )
        raise
    if not record:
        raise exceptions.FirstTimeUserError(f'No user data found in database for user "{user_id}".')
    user = await _dict_to_user(dict(record), user_id)

    return user


async def get_all_users() -> list[User]:
    """Gets the user settings of all users.

    Returns
    -------
    list[User]

    Raises
    ------
    sqlite3.Error if something happened within the database.
    exceptions.FirstTimeUserError if no user was found.
    LookupError if something goes wrong reading the dict.
    Also logs all errors to the database.
    """
    table = 'users'
    function_name = 'get_all_users'
    sql = f'SELECT * FROM {table}'
    try:
        cur = settings.DATABASE.cursor()
        cur.execute(sql)
        records = cur.fetchall()
    except sqlite3.Error as error:
        await errors.log_error(
            strings.INTERNAL_ERROR_SQLITE3.format(error=error, table=table, function=function_name, sql=sql)
        )
        raise
    all_users = []
    for record in records:
        user = await _dict_to_user(dict(record))
        all_users.append(user)

    return all_users


async def get_user_count() -> int:
    """Gets the amount of users in the table "users".

    Returns
    -------
    Amound of users: int

    Raises
    ------
    sqlite3.Error if something happened within the database. Also logs this error to the log file.
    """
    table = 'users'
    function_name = 'get_user_count'
    sql = f'SELECT COUNT(user_id_hash) FROM {table}'
    try:
        cur = settings.DATABASE.cursor()
        cur.execute(sql)
        record = cur.fetchone()
    except sqlite3.Error as error:
        await errors.log_error(
            strings.INTERNAL_ERROR_SQLITE3.format(error=error, table=table, function=function_name, sql=sql)
        )
        raise
    (user_count,) = record

    return user_count


# Write Data
async def _update_user(user: User, **kwargs) -> None:
    """Updates user record. Use User.update() to trigger this function.
    If user_donor_tier is updated and a partner is set, the partner's partner_donor_tier is updated as well.

    Arguments
    ---------
    user_id: int
    kwargs (column=value):
        alert_captcha_dm: bool
        alert_captcha_enabled: bool
        alert_nugget_dm: bool
        alert_nugget_enabled: bool
        alert_nugget_threshold: bool
        alert_rebirth_dm: bool
        alert_rebirth_enabled: bool
        bot_enabled: bool
        chests_in_queue: int
        chests_slots_empty: int
        chests_slots_ready: int
        current_location: str
        dnd_mode_enabled: bool
        donor_tier: int
        helper_bunny_enabled: bool
        helper_context_enabled: bool
        helper_prune_enabled: bool
        helper_prune_progress_bar_color: str
        helper_rebirth_enabled: bool
        incubator_slots_empty: int
        incubator_slots_hungry: int
        incubator_slots_ready: int
        incubator_slots_total: int
        last_bunny_update: datetime | None
        last_rebirth: datetime UTC aware
        level: int
        nuggets_copper: int
        nuggets_diamond: int
        nuggets_golden: int
        nuggets_silver: int
        nuggets_wooden: int
        pruner_level: int
        pruner_research_cost: int
        pruner_tier: int
        pruner_type: str
        reactions_enabled: bool
        ready_popup_mode: ReadyPopupMode
        ready_show_calendar: bool
        ready_show_chests: bool
        ready_show_clean: bool
        ready_show_daily: bool
        ready_show_energy_drink: bool
        ready_show_fusion: bool
        ready_show_hal_afterlife: bool
        ready_show_hive_energy: bool
        ready_show_incubator: bool
        ready_show_lab_power: bool
        ready_show_location: bool
        ready_show_produce: bool
        ready_show_prune: bool
        ready_show_pruner: bool
        ready_show_quests: bool
        ready_show_rebirth: bool
        ready_show_vote: bool
        ready_show_xmas: bool
        ready_show_xmas_friends: bool
        ready_show_when_empty: bool
        rebirth: int
        reminder_boosts_enabled: bool
        reminder_boosts_message: str
        reminder_calendar_enabled: bool
        reminder_calendar_message: str
        reminder_chests_enabled: bool
        reminder_chests_message: str
        reminder_clean_enabled: bool
        reminder_clean_message: str
        reminder_daily_enabled: bool
        reminder_daily_message: str
        reminder_energy_drink_enabled: bool
        reminder_energy_drink_message: str
        reminder_fusion_enabled: bool
        reminder_fusion_message: str
        reminder_hal_afterlife_enabled: bool
        reminder_hal_afterlife_message: str
        reminder_hive_energy_enabled: bool
        reminder_hive_energy_message: str
        reminder_incubator_upgrade_enabled: bool
        reminder_incubator_upgrade_message: str
        reminder_island_travel_enabled: bool
        reminder_island_travel_message: str
        reminder_lab_power_enabled: bool
        reminder_lab_power_message: str
        reminder_lab_power_mode: LabPowerReminderMode
        reminder_larva_enabled: bool
        reminder_larva_message: str
        reminder_produce_enabled: bool
        reminder_produce_message: str
        reminder_prune_enabled: bool
        reminder_prune_message: str
        reminder_quests_enabled: bool
        reminder_quests_message: str
        reminder_research_enabled: bool
        reminder_research_message: str
        reminder_upgrade_enabled: bool
        reminder_upgrade_message: str
        reminder_vote_enabled: bool
        reminder_vote_message: str
        reminders_slash_enabled: bool
        research_time: int
        streak_vote: int
        tracking_enabled: bool
        xmas_friends_presents_undelivered: int
        xmas_friends_reindeers_hungry: int
        xmas_friends_spare_parts_unsent: int
        xmas_quests_uncompleted: int
        xmas_reindeers_hungry: int
        xmas_sled_completed: bool
        xp: int
        xp_gain_average: float
        xp_prune_count: int
        xp_target: int

    Raises
    ------
    sqlite3.Error if something happened within the database.
    NoArgumentsError if no kwargs are passed (need to pass at least one)
    Also logs all errors to the database.
    """
    table = 'users'
    function_name = '_update_user'
    if not kwargs:
        await errors.log_error(
            strings.INTERNAL_ERROR_NO_ARGUMENTS.format(table=table, function=function_name)
        )
        raise exceptions.NoArgumentsError('You need to specify at least one keyword argument.')
    try:
        cur = settings.DATABASE.cursor()
        sql = f'UPDATE {table} SET'
        for kwarg in kwargs:
            sql = f'{sql} {kwarg} = :{kwarg},'
        sql = sql.strip(",")
        kwargs['user_id_hash'] = functions.create_hash(user.user_id)
        sql = f'{sql} WHERE user_id_hash = :user_id_hash'
        cur.execute(sql, kwargs)
    except sqlite3.Error as error:
        await errors.log_error(
            strings.INTERNAL_ERROR_SQLITE3.format(error=error, table=table, function=function_name, sql=sql)
        )
        raise


async def insert_user(user_id: int) -> User:
    """Inserts a record in the table "users".

    Returns
    -------
    User object with the newly created user.

    Raises
    ------
    sqlite3.Error if something happened within the database.
    Also logs all errors to the database.
    """
    function_name = 'insert_user'
    table = 'users'
    columns = ''
    values = [functions.create_hash(user_id), functions.encrypt(user_id)]
    for activity, default_message in strings.DEFAULT_MESSAGES.items():
        columns = f'{columns},{strings.ACTIVITIES_COLUMNS[activity]}_message'
        values.append(default_message)
    sql = f'INSERT INTO {table} (user_id_hash, user_id_token{columns}) VALUES ('
    for value in values:
        sql = f'{sql}?,'
    sql = f'{sql.strip(",")})'
    try:
        cur = settings.DATABASE.cursor()
        cur.execute(sql, values)
    except sqlite3.Error as error:
        await errors.log_error(
            strings.INTERNAL_ERROR_SQLITE3.format(error=error, table=table, function=function_name, sql=sql)
        )
        raise
    user = await get_user(user_id)

    return user