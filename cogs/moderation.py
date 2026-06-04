"""Модуль модерації: кік, бан, очищення повідомлень."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

if TYPE_CHECKING:
    from main import IlumusBot

logger = logging.getLogger(__name__)

# Кольори для Embed-повідомлень
COLOR_PUNISHMENT = discord.Color.red()
COLOR_SUCCESS = discord.Color.green()
COLOR_INFO = discord.Color.blurple()


def _punishment_embed(
    title: str,
    target: discord.Member | discord.User,
    moderator: discord.Member,
    reason: str,
    *,
    color: discord.Color = COLOR_PUNISHMENT,
) -> discord.Embed:
    """Формує стандартний Embed для дій модерації."""
    embed = discord.Embed(
        title=title,
        color=color,
        timestamp=discord.utils.utcnow(),
    )
    embed.add_field(
        name="Учасник",
        value=f"{target.mention} (`{target.id}`)",
        inline=False,
    )
    embed.add_field(
        name="Модератор",
        value=moderator.mention,
        inline=True,
    )
    embed.add_field(
        name="Причина",
        value=reason or "Не вказано",
        inline=False,
    )
    embed.set_footer(text="Ilumus Moderation")
    return embed


def _can_moderate(moderator: discord.Member, target: discord.Member) -> bool:
    """Перевіряє, чи може модератор застосувати дію до цілі."""
    if target.id == moderator.id:
        return False
    if target.guild.owner_id == target.id:
        return False
    if target.top_role >= moderator.top_role and moderator.id != moderator.guild.owner_id:
        return False
    return True


class Moderation(commands.Cog):
    """Команди модерації сервера."""

    def __init__(self, bot: IlumusBot) -> None:
        self.bot = bot

    async def _reply(
        self,
        ctx: commands.Context,
        *,
        content: str | None = None,
        embed: discord.Embed | None = None,
        ephemeral: bool = False,
    ) -> None:
        """Універсальна відповідь для slash та текстових команд."""
        if ctx.interaction:
            if ctx.interaction.response.is_done():
                await ctx.interaction.followup.send(
                    content=content, embed=embed, ephemeral=ephemeral
                )
            else:
                await ctx.interaction.response.send_message(
                    content=content, embed=embed, ephemeral=ephemeral
                )
        else:
            await ctx.send(content=content, embed=embed)

    @commands.hybrid_command(
        name="kick",
        description="Вигнати учасника з сервера",
    )
    @commands.has_permissions(kick_members=True)
    @commands.bot_has_permissions(kick_members=True)
    @app_commands.describe(
        member="Учасник, якого потрібно вигнати",
        reason="Причина вигнання",
    )
    async def kick(
        self,
        ctx: commands.Context,
        member: discord.Member,
        *,
        reason: str = "Причина не вказана",
    ) -> None:
        """Виганяє учасника з сервера."""
        assert ctx.guild is not None
        assert isinstance(ctx.author, discord.Member)

        if member.id == self.bot.user.id:
            await self._reply(
                ctx,
                content="❌ Я не можу вигнати сам себе.",
                ephemeral=True,
            )
            return

        if not _can_moderate(ctx.author, member):
            await self._reply(
                ctx,
                content="❌ Ви не можете вигнати цього учасника.",
                ephemeral=True,
            )
            return

        try:
            await member.kick(reason=f"{ctx.author}: {reason}")
            embed = _punishment_embed(
                "👢 Учасника вигнано",
                member,
                ctx.author,
                reason,
            )
            await self._reply(ctx, embed=embed)
            logger.info(
                "KICK | guild=%s | target=%s | moderator=%s | reason=%s",
                ctx.guild.id,
                member.id,
                ctx.author.id,
                reason,
            )
        except discord.Forbidden:
            await self._reply(
                ctx,
                content="❌ Недостатньо прав для вигнання цього учасника.",
                ephemeral=True,
            )
        except discord.HTTPException:
            logger.exception("Помилка під час кіку учасника %s", member.id)
            await self._reply(
                ctx,
                content="❌ Не вдалося вигнати учасника. Спробуйте пізніше.",
                ephemeral=True,
            )

    @commands.hybrid_command(
        name="ban",
        description="Забанити учасника на сервері",
    )
    @commands.has_permissions(ban_members=True)
    @commands.bot_has_permissions(ban_members=True)
    @app_commands.describe(
        member="Учасник, якого потрібно забанити",
        reason="Причина бану",
    )
    async def ban(
        self,
        ctx: commands.Context,
        member: discord.Member,
        *,
        reason: str = "Причина не вказана",
    ) -> None:
        """Банить учасника на сервері."""
        assert ctx.guild is not None
        assert isinstance(ctx.author, discord.Member)

        if member.id == self.bot.user.id:
            await self._reply(
                ctx,
                content="❌ Я не можу забанити сам себе.",
                ephemeral=True,
            )
            return

        if not _can_moderate(ctx.author, member):
            await self._reply(
                ctx,
                content="❌ Ви не можете забанити цього учасника.",
                ephemeral=True,
            )
            return

        try:
            await member.ban(reason=f"{ctx.author}: {reason}")
            embed = _punishment_embed(
                "🔨 Учасника забанено",
                member,
                ctx.author,
                reason,
            )
            await self._reply(ctx, embed=embed)
            logger.info(
                "BAN | guild=%s | target=%s | moderator=%s | reason=%s",
                ctx.guild.id,
                member.id,
                ctx.author.id,
                reason,
            )
        except discord.Forbidden:
            await self._reply(
                ctx,
                content="❌ Недостатньо прав для бану цього учасника.",
                ephemeral=True,
            )
        except discord.HTTPException:
            logger.exception("Помилка під час бану учасника %s", member.id)
            await self._reply(
                ctx,
                content="❌ Не вдалося забанити учасника. Спробуйте пізніше.",
                ephemeral=True,
            )

    @commands.hybrid_command(
        name="clear",
        description="Видалити вказану кількість повідомлень у каналі",
    )
    @commands.has_permissions(manage_messages=True)
    @commands.bot_has_permissions(manage_messages=True)
    @app_commands.describe(
        amount="Кількість повідомлень для видалення (від 1 до 100)",
    )
    async def clear(
        self,
        ctx: commands.Context,
        amount: app_commands.Range[int, 1, 100],
    ) -> None:
        """Видаляє останні повідомлення в поточному каналі."""
        assert ctx.guild is not None
        assert isinstance(ctx.channel, discord.TextChannel)
        assert isinstance(ctx.author, discord.Member)

        # Для slash-команд спочатку відповідаємо, щоб мати час на purge
        if ctx.interaction and not ctx.interaction.response.is_done():
            await ctx.defer(ephemeral=True)

        try:
            deleted = await ctx.channel.purge(limit=amount)
            deleted_count = len(deleted)

            embed = discord.Embed(
                title="🧹 Канал очищено",
                color=COLOR_INFO,
                timestamp=discord.utils.utcnow(),
            )
            embed.add_field(
                name="Канал",
                value=ctx.channel.mention,
                inline=True,
            )
            embed.add_field(
                name="Модератор",
                value=ctx.author.mention,
                inline=True,
            )
            embed.add_field(
                name="Видалено повідомлень",
                value=str(deleted_count),
                inline=False,
            )
            embed.set_footer(text="Ilumus Moderation")

            await self._reply(ctx, embed=embed, ephemeral=True)
            logger.info(
                "CLEAR | guild=%s | channel=%s | moderator=%s | count=%d",
                ctx.guild.id,
                ctx.channel.id,
                ctx.author.id,
                deleted_count,
            )
        except discord.Forbidden:
            await self._reply(
                ctx,
                content="❌ Недостатньо прав для видалення повідомлень.",
                ephemeral=True,
            )
        except discord.HTTPException:
            logger.exception(
                "Помилка під час очищення каналу %s",
                ctx.channel.id,
            )
            await self._reply(
                ctx,
                content="❌ Не вдалося видалити повідомлення. "
                "Можливо, вони старші за 14 днів.",
                ephemeral=True,
            )

    @kick.error
    @ban.error
    @clear.error
    async def moderation_command_error(
        self,
        ctx: commands.Context,
        error: commands.CommandError,
    ) -> None:
        """Обробляє типові помилки прав доступу."""
        if isinstance(error, commands.MissingPermissions):
            await self._reply(
                ctx,
                content="❌ У вас недостатньо прав для цієї команди.",
                ephemeral=True,
            )
            return

        if isinstance(error, commands.BotMissingPermissions):
            await self._reply(
                ctx,
                content="❌ У бота недостатньо прав для виконання цієї дії.",
                ephemeral=True,
            )
            return

        logger.exception("Невідома помилка в команді модерації")
        await self._reply(
            ctx,
            content="❌ Сталася непередбачена помилка під час виконання команди.",
            ephemeral=True,
        )


async def setup(bot: IlumusBot) -> None:
    """Реєструє ког модерації."""
    await bot.add_cog(Moderation(bot))
