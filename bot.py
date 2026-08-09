import asyncio
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import discord
from discord.ext import commands


# ============================================================
# 設定
# ============================================================

# 投稿先チャンネル
CHANNEL_IDS = [
    1522975228588982312,
    1522975261929242684,
]

# 自動投稿する曜日
# 月=0 火=1 水=2 木=3 金=4 土=5 日=6
POST_WEEKDAY = 6

# 自動投稿時刻
POST_HOUR = 17
POST_MINUTE = 0

# 日本時間
TIMEZONE = ZoneInfo("Asia/Tokyo")

# DiscordサーバーID
GUILD_ID = 1514641020334243871

# データ保存ファイル
DATA_FILE = "survey_data.json"


# ============================================================
# Bot Token
# ============================================================

# GitHub Secretsの「DISCORD_TOKEN」から読み込みます
TOKEN = os.getenv("DISCORD_TOKEN")


# ============================================================
# 曜日
# ============================================================

WEEKDAYS = [
    "月曜日",
    "火曜日",
    "水曜日",
    "木曜日",
    "金曜日",
    "土曜日",
    "日曜日",
]


# ============================================================
# Bot設定
# ============================================================

intents = discord.Intents.default()

bot = commands.Bot(
    command_prefix="!",
    intents=intents
)


# ============================================================
# データ読み込み
# ============================================================

def load_data():

    if not os.path.exists(DATA_FILE):
        return {
            "surveys": {}
        }

    try:

        with open(
            DATA_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    except Exception as error:

        print("データ読み込みエラー:")
        print(error)

        return {
            "surveys": {}
        }


# ============================================================
# データ保存
# ============================================================

def save_data(data):

    with open(
        DATA_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2
        )


# ============================================================
# アンケートID
# ============================================================

def get_survey_id():

    now = datetime.now(TIMEZONE)

    return now.strftime("%Y-%m-%d")


# ============================================================
# アンケート本文
# ============================================================

def create_survey_text():

    return (
        "📢 **来週の戦隊練習 参加確認**\n\n"
        "来週の戦隊練習に参加できる曜日を選択してください。\n\n"
        "① 参加できる曜日を選択\n"
        "② 「回答を確定」を押す\n\n"
        "※曜日を選択しただけでは集計されません。\n"
        "※回答を確定すると全員に結果が表示されます。\n"
        "※回答を取り消すこともできます。"
    )


# ============================================================
# 集計結果
# ============================================================

def create_result_text(survey):

    confirmed = survey.get(
        "confirmed",
        {}
    )

    answers = survey.get(
        "answers",
        {}
    )

    user_names = survey.get(
        "user_names",
        {}
    )

    # 曜日ごとの参加者
    participants = [
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    ]

    # 確定済みの人だけ集計
    for user_id in confirmed:

        user_days = answers.get(
            user_id,
            []
        )

        name = user_names.get(
            user_id,
            "名前不明"
        )

        for day in user_days:

            try:

                day_number = int(day)

                if 0 <= day_number <= 6:

                    participants[
                        day_number
                    ].append(name)

            except Exception:
                pass

    # 集計結果
    text = (
        "\n\n"
        "📊 **現在の参加予定集計**\n\n"
    )

    for i in range(7):

        names = participants[i]

        text += (
            f"・**{WEEKDAYS[i]}："
            f"{len(names)}人**\n"
        )

        if names:

            text += (
                "　→ "
                + "、".join(names)
                + "\n"
            )

        else:

            text += (
                "　→ なし\n"
            )

        text += "\n"

    total = len(confirmed)

    text += (
        f"回答確定済み：**{total}人**"
    )

    return text


# ============================================================
# 曜日選択メニュー
# ============================================================

class WeekdaySelect(discord.ui.Select):

    def __init__(self):

        options = []

        for i, weekday in enumerate(WEEKDAYS):

            options.append(
                discord.SelectOption(
                    label=weekday,
                    value=str(i)
                )
            )

        super().__init__(
            placeholder="参加できる曜日を選択してください",
            min_values=0,
            max_values=7,
            options=options,
            custom_id="sentai_weekday_select"
        )

    async def callback(
        self,
        interaction: discord.Interaction
    ):

        data = load_data()

        survey_id = get_survey_id()

        survey = data["surveys"].get(
            survey_id
        )

        if survey is None:

            await interaction.response.send_message(
                "このアンケートは終了しています。",
                ephemeral=True
            )

            return

        user_id = str(
            interaction.user.id
        )

        selected_days = self.values

        if "answers" not in survey:
            survey["answers"] = {}

        if "confirmed" not in survey:
            survey["confirmed"] = {}

        if "user_names" not in survey:
            survey["user_names"] = {}

        # 選択内容を保存
        survey["answers"][user_id] = selected_days

        # 名前を保存
        survey["user_names"][user_id] = (
            interaction.user.display_name
        )

        save_data(data)

        if selected_days:

            selected_names = [
                WEEKDAYS[int(day)]
                for day in selected_days
            ]

            text = (
                "✅ **曜日を選択しました。**\n\n"
                "あなたの選択：\n"
                + "\n".join(
                    f"・{name}"
                    for name in selected_names
                )
                + "\n\n"
                "問題なければ「回答を確定」を押してください。"
            )

        else:

            text = (
                "⚠️ 曜日が選択されていません。\n\n"
                "参加できる曜日を選択してください。"
            )

        # 本人だけに表示
        await interaction.response.send_message(
            text,
            ephemeral=True
        )


# ============================================================
# 回答確定ボタン
# ============================================================

class ConfirmButton(discord.ui.Button):

    def __init__(self):

        super().__init__(
            label="回答を確定",
            style=discord.ButtonStyle.success,
            emoji="✅",
            custom_id="sentai_confirm"
        )

    async def callback(
        self,
        interaction: discord.Interaction
    ):

        data = load_data()

        survey_id = get_survey_id()

        survey = data["surveys"].get(
            survey_id
        )

        if survey is None:

            await interaction.response.send_message(
                "このアンケートは終了しています。",
                ephemeral=True
            )

            return

        user_id = str(
            interaction.user.id
        )

        answers = survey.get(
            "answers",
            {}
        )

        if user_id not in answers:

            await interaction.response.send_message(
                "⚠️ 先に参加できる曜日を選択してください。",
                ephemeral=True
            )

            return

        selected_days = answers[user_id]

        if not selected_days:

            await interaction.response.send_message(
                "⚠️ 参加できる曜日が選択されていません。",
                ephemeral=True
            )

            return

        if "confirmed" not in survey:
            survey["confirmed"] = {}

        if "user_names" not in survey:
            survey["user_names"] = {}

        # 集計対象に追加
        survey["confirmed"][user_id] = True

        # 名前を保存
        survey["user_names"][user_id] = (
            interaction.user.display_name
        )

        save_data(data)

        # 本人への通知
        await interaction.response.send_message(
            "✅ **回答を確定しました！**\n"
            "全員に見える集計へ反映しました。",
            ephemeral=True
        )

        # 公開メッセージを更新
        await update_survey_message(
            interaction,
            survey
        )


# ============================================================
# 回答取り消しボタン
# ============================================================

class CancelButton(discord.ui.Button):

    def __init__(self):

        super().__init__(
            label="回答を取り消す",
            style=discord.ButtonStyle.danger,
            emoji="❌",
            custom_id="sentai_cancel"
        )

    async def callback(
        self,
        interaction: discord.Interaction
    ):

        data = load_data()

        survey_id = get_survey_id()

        survey = data["surveys"].get(
            survey_id
        )

        if survey is None:

            await interaction.response.send_message(
                "このアンケートは終了しています。",
                ephemeral=True
            )

            return

        user_id = str(
            interaction.user.id
        )

        confirmed = survey.get(
            "confirmed",
            {}
        )

        if user_id not in confirmed:

            await interaction.response.send_message(
                "現在、確定した回答はありません。",
                ephemeral=True
            )

            return

        # 集計から削除
        del confirmed[user_id]

        save_data(data)

        # 本人への通知
        await interaction.response.send_message(
            "❌ **回答を取り消しました。**\n"
            "集計から除外しました。",
            ephemeral=True
        )

        # 公開メッセージを更新
        await update_survey_message(
            interaction,
            survey
        )


# ============================================================
# アンケートメッセージ更新
# ============================================================

async def update_survey_message(
    interaction,
    survey
):

    try:

        await interaction.message.edit(
            content=(
                create_survey_text()
                + create_result_text(survey)
            ),
            view=SurveyView()
        )

    except Exception as error:

        print(
            "集計結果の更新エラー:"
        )

        print(error)


# ============================================================
# アンケートView
# ============================================================

class SurveyView(discord.ui.View):

    def __init__(self):

        super().__init__(
            timeout=None
        )

        self.add_item(
            WeekdaySelect()
        )

        self.add_item(
            ConfirmButton()
        )

        self.add_item(
            CancelButton()
        )


# ============================================================
# アンケート投稿
# ============================================================

async def send_weekly_survey():

    print(
        "アンケート投稿を開始します。"
    )

    survey_id = get_survey_id()

    data = load_data()

    # 新しいアンケート
    data["surveys"][survey_id] = {
        "answers": {},
        "confirmed": {},
        "user_names": {},
        "messages": {}
    }

    save_data(data)

    for channel_id in CHANNEL_IDS:

        try:

            channel = bot.get_channel(
                channel_id
            )

            if channel is None:

                channel = await bot.fetch_channel(
                    channel_id
                )

            if not isinstance(
                channel,
                discord.TextChannel
            ):

                print(
                    f"テキストチャンネルではありません: "
                    f"{channel_id}"
                )

                continue

            print(
                f"投稿中: #{channel.name}"
            )

            message = await channel.send(
                content=(
                    create_survey_text()
                    + create_result_text(
                        data["surveys"][survey_id]
                    )
                ),
                view=SurveyView()
            )

            data = load_data()

            data["surveys"][survey_id][
                "messages"
            ][str(channel_id)] = message.id

            save_data(data)

            print(
                f"投稿完了: #{channel.name}"
            )

        except Exception as error:

            print(
                f"チャンネル {channel_id} "
                f"への投稿でエラー:"
            )

            print(error)

    print(
        "アンケート投稿が完了しました。"
    )


# ============================================================
# 自動投稿スケジューラー
# ============================================================

async def scheduler():

    await bot.wait_until_ready()

    print(
        "自動投稿スケジューラーを開始しました。"
    )

    last_post_date = None

    while not bot.is_closed():

        now = datetime.now(TIMEZONE)

        current_date = now.date()

        is_post_time = (
            now.weekday() == POST_WEEKDAY
            and now.hour == POST_HOUR
            and now.minute == POST_MINUTE
        )

        if (
            is_post_time
            and last_post_date != current_date
        ):

            await send_weekly_survey()

            last_post_date = current_date

        await asyncio.sleep(20)


# ============================================================
# /test コマンド
# ============================================================

@bot.tree.command(
    name="test",
    description="戦隊練習アンケートをテスト投稿します"
)
async def test_command(
    interaction: discord.Interaction
):

    await interaction.response.send_message(
        "📢 アンケートを投稿します。",
        ephemeral=True
    )

    await send_weekly_survey()


# ============================================================
# Bot起動時
# ============================================================

@bot.event
async def on_ready():

    print("")
    print("==============================")
    print("Botが起動しました！")
    print("==============================")

    print(
        f"Bot: {bot.user}"
    )

    print(
        f"投稿先チャンネル数: "
        f"{len(CHANNEL_IDS)}"
    )

    print(
        f"自動投稿曜日: "
        f"{WEEKDAYS[POST_WEEKDAY]}"
    )

    print(
        f"自動投稿時刻: "
        f"{POST_HOUR:02d}:{POST_MINUTE:02d}"
    )

    # スラッシュコマンド登録
    try:

        guild = discord.Object(
            id=GUILD_ID
        )

        bot.tree.copy_global_to(
            guild=guild
        )

        synced = await bot.tree.sync(
            guild=guild
        )

        print(
            f"スラッシュコマンド登録完了: "
            f"{len(synced)}個"
        )

    except Exception as error:

        print(
            "スラッシュコマンド登録エラー:"
        )

        print(error)

    # 再起動後もボタンを使用可能にする
    bot.add_view(
        SurveyView()
    )

    # スケジューラー起動
    if not hasattr(
        bot,
        "scheduler_started"
    ):

        bot.scheduler_started = True

        asyncio.create_task(
            scheduler()
        )


# ============================================================
# Bot起動
# ============================================================

if not TOKEN:

    print(
        "エラー：DISCORD_TOKEN が設定されていません。"
    )

else:

    bot.run(TOKEN)