# guilds.py
"""Provides access to the table "guilds" in the database"""


from dataclasses import dataclass
import sqlite3

from typing import NamedTuple

from database import errors
from resources import exceptions, functions, settings, strings


# Containers
class EventPing(NamedTuple):
    name: str
    enabled: bool
    message: str


@dataclass()
class Guild():
    """Object that represents a record from table "guilds"."""
    event_xmas_elf: EventPing
    guild_id: int

    async def refresh(self) -> None:
        """Refreshes guild data from the database."""
        new_settings = await get_guild(self.guild_id)
        self.event_xmas_elf = new_settings.event_xmas_elf

    async def update(self, **kwargs) -> None:
        """Updates the guild record in the database. Also calls refresh().

        Arguments
        ---------
        kwargs (column=value):
            event_xmas_elf_enabled: bool
            event_xmas_elf_message: str
        """
        await _update_guild(self.guild_id, **kwargs)
        await self.refresh()


# Miscellaneous functions
async def _dict_to_guild(record: dict, guild_id: int) -> Guild:
    """Creates a Guild object from a database record

    Arguments
    ---------
    record: Database record from table "guilds" as a dict.

    Returns
    -------
    Guild object.

    Raises
    ------
    LookupError if something goes wrong reading the dict. Also logs this error to the database.
    """
    function_name = '_dict_to_guild'
    try:
        guild = Guild(
            event_xmas_elf = EventPing(
                name = 'Christmas elf',
                enabled = bool(record['event_xmas_elf_enabled']),
                message = record['event_xmas_elf_message'],
            ),
            guild_id = guild_id,
        )
    except Exception as error:
        await errors.log_error(
            strings.INTERNAL_ERROR_DICT_TO_OBJECT.format(function=function_name, record=record)
        )
        raise LookupError(error)

    return guild


async def get_guild(guild_id: int) -> Guild:
    """Gets all guild settings. If no record is found, one is inserted.

    Returns
    -------
    Guild object

    Raises
    ------
    sqlite3.Error if something happened within the database.
    exceptions.NoDataFoundError if no guild was found.
    LookupError if something goes wrong reading the dict.
    Also logs all errors to the database.
    """
    table = 'guilds'
    function_name = 'get_guild'
    sql_select = f'SELECT * FROM {table} WHERE guild_id_hash=?'
    try:
        cur = settings.DATABASE.cursor()
        cur.execute(sql_select, (functions.create_hash(guild_id),))
        record = cur.fetchone()
    except sqlite3.Error as error:
        await errors.log_error(
            strings.INTERNAL_ERROR_SQLITE3.format(error=error, table=table, function=function_name, sql=sql_select)
        )
        raise
    if not record:
        guild = await insert_guild(guild_id)
    else:
        guild = await _dict_to_guild(dict(record), guild_id)
    return guild


# Write Data
async def _update_guild(guild_id: int, **kwargs) -> None:
    """Updates guild record. Use Guild.update() to trigger this function.

    Arguments
    ---------
    kwargs (column=value):
        event_xmas_elf_enabled: bool
        event_xmas_elf_message: str

    Raises
    ------
    sqlite3.Error if something happened within the database.
    NoArgumentsError if no kwargs are passed (need to pass at least one)
    Also logs all errors to the database.
    """
    table = 'guilds'
    function_name = '_update_guild'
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
        kwargs['guild_id_hash'] = functions.create_hash(guild_id)
        sql = f'{sql} WHERE guild_id_hash = :guild_id_hash'
        cur.execute(sql, kwargs)
    except sqlite3.Error as error:
        await errors.log_error(
            strings.INTERNAL_ERROR_SQLITE3.format(error=error, table=table, function=function_name, sql=sql)
        )
        raise


async def insert_guild(guild_id: int) -> Guild:
    """Inserts a record in the table "guilds".

    Returns
    -------
    Guild object with the newly created guild.

    Raises
    ------
    sqlite3.Error if something happened within the database.
    Also logs all errors to the database.
    """
    function_name = 'insert_guild'
    table = 'guilds'
    columns = ''
    values = [functions.create_hash(guild_id),]
    for event, default_message in strings.DEFAULT_MESSAGES_EVENTS.items():
        columns = f'{columns},event_{event.replace('-','_')}_message'
        values.append(default_message)
    sql = f'INSERT INTO {table} (guild_id_hash{columns}) VALUES ('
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
    guild = await get_guild(guild_id)
    return guild