# bot.py
import os, json, asyncio
from datetime import time as dtime, timezone, timedelta
from zoneinfo import ZoneInfo
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ChatAction
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes
)
from telegram.request import HTTPXRequest

# ======================= BOT CONFIG =======================
BOT_TOKEN = os.getenv("BOT_TOKEN", "8385788065:AAEIIp8jawm9szI-ZjbX4w4g_UPv7MVjbBw")
AUTO_DAILY_TIME = os.getenv("AUTO_DAILY", "09:00")  # "" to disable auto-enable

# ---- local media paths (edit to your machine) ----
WHOAMI_VIDEO_LOCAL_PATH         = r"E:\telegram_bot\assets\whoMe.mp4"
FREEDOM_VIDEO_LOCAL_PATH        = r"E:\telegram_bot\assets\financial_freedom.mp4"
STABLE_PROJECT_VIDEO_LOCAL_PATH = r"E:\telegram_bot\assets\choose_project.mp4"
INDUSTRY_POWER_VIDEO_LOCAL_PATH = r"E:\telegram_bot\assets\Direct Selling.mp4"
FREE_MEMBERSHIP_VIDEO_LOCAL_PATH= r"E:\telegram_bot\assets\free-membership.mp4"
PRODUCTS_VIDEO_LOCAL_PATH       = r"E:\telegram_bot\assets\DXN Products.mp4"
PRODUCTS_PDF_LOCAL_PATH         = r"E:\telegram_bot\assets\DXN_Products_Catalog.pdf"
SMART_PLAN_VIDEO_LOCAL_PATH     = r"E:\telegram_bot\assets\financial plan.mp4"

INSPIRE_V1_LOCAL_PATH = r"E:\telegram_bot\assets\inspire_1.mp4"
INSPIRE_V2_LOCAL_PATH = r"E:\telegram_bot\assets\inspire_2.mp4"
INSPIRE_V3_LOCAL_PATH = r"E:\telegram_bot\assets\inspire_3.mp4"
INSPIRE_V4_LOCAL_PATH = r"E:\telegram_bot\assets\inspire_4.mp4"
INSPIRE_V5_LOCAL_PATH = r"E:\telegram_bot\assets\inspire_5.mp4"



WHATSAPP_URL = "https://wa.me/21698714398"

# ======================= STORAGE FILES =====================
CACHE_FILE = "video_cache.json"     # file_id cache for videos & docs
DAILY_FILE = "daily_progress.json"  # per-chat daily time & index

# ======================= HELPERS: FILE CACHE ===============
def _load_cache() -> dict:
    if not os.path.isfile(CACHE_FILE):
        return {}
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def _save_cache(data: dict) -> None:
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_file_id(key: str) -> str | None:
    return _load_cache().get(key)

def save_file_id(key: str, fid: str) -> None:
    data = _load_cache()
    data[key] = fid
    _save_cache(data)

def _looks_like_timeout(exc: Exception) -> bool:
    s = str(exc).lower()
    return "timed out" in s or "timeout" in s or "read timeout" in s or "write timeout" in s

# ======================= HELPERS: DAILY STORE ==============
def _load_daily() -> dict:
    if not os.path.isfile(DAILY_FILE):
        return {}
    try:
        with open(DAILY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def _save_daily(d: dict) -> None:
    with open(DAILY_FILE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

def _get_time(chat_id: int) -> str | None:
    return _load_daily().get(str(chat_id), {}).get("time")

def _set_time(chat_id: int, hhmm: str) -> None:
    d = _load_daily()
    info = d.get(str(chat_id), {})
    info["time"] = hhmm
    d[str(chat_id)] = info
    _save_daily(d)

def _get_progress(chat_id: int) -> int:
    d = _load_daily()
    idx = d.get(str(chat_id), {}).get("idx", 0)
    if not isinstance(idx, int) or idx < 0 or idx >= 30:
        idx = 0
    return idx

def _set_progress(chat_id: int, idx: int) -> None:
    d = _load_daily()
    info = d.get(str(chat_id), {})
    info["idx"] = idx
    d[str(chat_id)] = info
    _save_daily(d)

def _parse_hhmm(s: str):
    try:
        hh, mm = s.strip().split(":")
        hh, mm = int(hh), int(mm)
        if 0 <= hh < 24 and 0 <= mm < 60:
            return hh, mm
    except Exception:
        pass
    return None

# ======================= TIMEZONE ==========================
def _get_tunis_tz():
    try:
        return ZoneInfo("Africa/Tunis")
    except Exception:
        # Windows fallback if IANA zone is missing
        return timezone(timedelta(hours=1))

TUNIS_TZ = _get_tunis_tz()

# ======================= DAILY CONTENT =====================
MOTIVATIONS = [
    'اليوم 1: 🌟\n"القادة لا ينتظرون الفرص… هم يصنعونها. اليوم، خُطوة واحدة ذكية تقربك من القمة."',
    'اليوم 2: 💡\n"ابدأ حيث أنت، بما لديك، ومع من تعرف. خطوة اليوم أصغر من القمة، لكنها البداية."',
    'اليوم 3: 🔥\n"نجاحك يبدأ بفهم سببك الحقيقي… اجعل هدفك الحرية، وسيأتي كل شيء بعده."',
    'اليوم 4: 💎\n"كل تحدٍ هو فرصة مخفية… من يجرؤ يحقق النجاح، ومن يتردد يفقده."',
    'اليوم 5: 🚀\n"الاستمرارية أهم من السرعة… قم اليوم بما يمكنك فعله، وستجمع النتائج غداً."',
    'اليوم 6: ❤\n"القائد هو من يحفز نفسه قبل أن يحفز الآخرين… ابدأ بنفسك اليوم."',
    'اليوم 7: 🌍\n"أسرار النجاح في البيع المباشر ليست في الصدفة… بل في التخطيط والتنفيذ المستمر."',
    'اليوم 8: ✨\n"الفكرة العظيمة بلا تنفيذ تظل حلمًا… التطبيق يصنع الفارق."',
    'اليوم 9: 🌱\n"كل يوم هو فرصة جديدة لإعادة كتابة قصتك… لا تضيع لحظة."',
    'اليوم 10: ⚡\n"التحفيز يجيء من الإنجاز الصغير… ابدأ بخطوة واحدة اليوم."',
    'اليوم 11: 🔑\n"القادة يبحثون عن الحلول، لا الأعذار… تعلم اليوم كيف تحل أي مشكلة."',
    'اليوم 12: 💼\n"النجاح ليس هدفًا… بل رحلة تبدأ بخطوة، ثم أخرى، ثم أخرى."',
    'اليوم 13: 🌟\n"كل ما تفعله اليوم هو استثمار لمستقبلك… اختار بحكمة."',
    'اليوم 14: 🤝\n"عندما تؤمن بفريقك، يصبح كل تحدٍ فرصة مشتركة للنجاح."',
    'اليوم 15: 🎯\n"البيع المباشر ليس منتجًا… إنه فن بناء العلاقات والثقة."',
    'اليوم 16: 📚\n"التعلم المستمر هو ما يميز القادة عن المتبعين… اقرأ، استمع، طبق."',
    'اليوم 17: 🚀\n"ابدأ بخطوة صغيرة اليوم، وستفاجأ بالمسافة التي تقطعها غداً."',
    'اليوم 18: 🌍\n"النجاح يُورَّث فقط عندما تنسخ الأسلوب الصحيح… اتبع القادة المميزين."',
    'اليوم 19: 🔥\n"كل تجربة صعبة هي معلمك الأكبر… استغلها لبناء نفسك."',
    'اليوم 20: 💡\n"القيادة الحقيقية تبدأ بفهم قوة أفكارك وتوجيهها نحو العمل."',
    'اليوم 21: 💎\n"النجاح يطلب الجرأة… كن مستعدًا لأخذ قراراتك بثقة."',
    'اليوم 22: 🌱\n"ابدأ اليوم بما يمكنك، ولا تنتظر الظروف المثالية… الظروف تصنعها أنت."',
    'اليوم 23: ❤\n"القائد هو من يلهم، لا من ينتظر أن يُلهم."',
    'اليوم 24: ⚡\n"العمل الذكي أهم من العمل الشاق… ركّز على الفعالية."',
    'اليوم 25: 🔑\n"كل تحدٍ يتجاوز حدودك اليوم، يجعلك أقوى غداً."',
    'اليوم 26: 🌍\n"النجاح المستدام يتطلب خطة، صبر، وفريق داعم."',
    'اليوم 27: 🌟\n"ثق بقدرتك على التغيير… العالم يتغير لمن يجرؤ."',
    'اليوم 28: 🎯\n"القائد يرى الفرصة في كل مشكلة… تعلم كيف تكون القائد اليوم."',
    'اليوم 29: 🔥\n"ابدأ الآن، ولا تؤجل… التقدم اليوم أفضل من الكمال غداً."',
    'اليوم 30: 💎\n"اليوم هو أول يوم في رحلتك نحو الحرية المالية… كل خطوة ذكية تقربك من القمة."',
]

def _strip_day(text: str) -> str:
    parts = text.split("\n", 1)
    return parts[1].strip() if len(parts) == 2 else text.strip()

async def _daily_push_job(ctx):
    chat_id = ctx.job.data["chat_id"]
    idx = _get_progress(chat_id)
    if not (0 <= idx < len(MOTIVATIONS)):
        idx = 0
    msg = _strip_day(MOTIVATIONS[idx])
    try:
        await ctx.application.bot.send_message(chat_id, msg)
    finally:
        _set_progress(chat_id, (idx + 1) % len(MOTIVATIONS))

def _ensure_daily_job(app, chat_id: int, hhmm: str) -> tuple[bool, str | None]:
    jq = app.job_queue
    if jq is None:
        return False, 'JobQueue غير مُفعّل. ثبّت الحزمة:\npip install "python-telegram-bot[job-queue]"'
    parsed = _parse_hhmm(hhmm)
    if not parsed:
        return False, "صيغة الوقت غير صحيحة (HH:MM)."
    hh, mm = parsed

    # remove existing job for this chat
    name = f"daily_{chat_id}"
    for j in jq.jobs():
        if j.name == name:
            j.schedule_removal()

    jq.run_daily(
        callback=_daily_push_job,
        time=dtime(hour=hh, minute=mm, tzinfo=TUNIS_TZ),
        data={"chat_id": chat_id},
        name=name,
    )
    _set_time(chat_id, f"{hh:02d}:{mm:02d}")
    return True, None

# ======================= SENDER HELPERS ====================
async def _send_video_with_cache(chat_id: int, context: ContextTypes.DEFAULT_TYPE,
                                 cache_key: str, local_path: str | None, caption: str):
    try:
        fid = load_file_id(cache_key)
        if fid:
            await context.bot.send_video(chat_id, fid, caption=caption, supports_streaming=True,
                                         reply_markup=back_kb())
            return
        if not local_path or not os.path.isfile(local_path):
            await context.bot.send_message(chat_id, "⚠️ ملف الفيديو غير موجود.", reply_markup=back_kb())
            return
        await context.bot.send_chat_action(chat_id, ChatAction.UPLOAD_VIDEO)
        with open(local_path, "rb") as f:
            msg = await context.bot.send_video(chat_id, f, caption=caption,
                                               supports_streaming=True, reply_markup=back_kb())
        if msg and msg.video and msg.video.file_id:
            save_file_id(cache_key, msg.video.file_id)
    except Exception as e:
        if _looks_like_timeout(e):
            await context.bot.send_message(chat_id, "⏳ يتم رفع الفيديو لأول مرة… بعد ذلك سيكون فورياً.",
                                           reply_markup=back_kb())
        else:
            await context.bot.send_message(chat_id, f"❌ تعذّر إرسال الفيديو:\n`{e}`",
                                           parse_mode="Markdown", reply_markup=back_kb())

async def _send_document_with_cache(chat_id: int, context: ContextTypes.DEFAULT_TYPE,
                                    cache_key: str, local_path: str | None, caption: str,
                                    filename: str | None = None):
    try:
        fid = load_file_id(cache_key)
        if fid:
            await context.bot.send_document(chat_id, fid, caption=caption, reply_markup=back_kb())
            return
        if not local_path or not os.path.isfile(local_path):
            await context.bot.send_message(chat_id, "⚠️ ملف المستند غير موجود.", reply_markup=back_kb())
            return
        await context.bot.send_chat_action(chat_id, ChatAction.UPLOAD_DOCUMENT)
        with open(local_path, "rb") as f:
            msg = await context.bot.send_document(chat_id, f,
                                                  filename=filename or os.path.basename(local_path),
                                                  caption=caption, reply_markup=back_kb())
        if msg and msg.document and msg.document.file_id:
            save_file_id(cache_key, msg.document.file_id)
    except Exception as e:
        if _looks_like_timeout(e):
            await context.bot.send_message(chat_id, "⏳ يتم رفع الملف لأول مرة… بعد ذلك سيكون فورياً.",
                                           reply_markup=back_kb())
        else:
            await context.bot.send_message(chat_id, f"❌ تعذّر إرسال الملف:\n`{e}`",
                                           parse_mode="Markdown", reply_markup=back_kb())

# ======================= KEYBOARDS =========================
def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("من انا ؟", callback_data="whoami")],
        [InlineKeyboardButton("ما هي الحرية المالية؟", callback_data="financial_freedom")],
        [InlineKeyboardButton("كيف تختار مشروعاً قائماً على أرض ثابتة؟", callback_data="stable_project")],
        [InlineKeyboardButton("قوة صناعة البيع المباشر", callback_data="industry_power")],
        [InlineKeyboardButton("مميزات عضويتك المجانية", callback_data="free_membership_benefits")],
        [InlineKeyboardButton("منتجاتنا وفوائدها", callback_data="products_benefits")],
        [InlineKeyboardButton("الخطة المالية الذكية", callback_data="smart_financial_plan")],
        [InlineKeyboardButton("⭐ قصص النجاح التي أُلهمت العالم", callback_data="success_stories")],
        [InlineKeyboardButton("🎬 فيديوهات تلهمك وتدفعك للانطلاق", callback_data="inspire_videos")],
        [InlineKeyboardButton("🧭 استشارتك الشخصية", callback_data="consult")],
        [InlineKeyboardButton("❓ الأسئلة الشائعة", callback_data="faq")],
    ])

def back_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ رجوع", callback_data="main_menu")]])

def success_stories_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔗 شاهد الآن",
         url=("https://sites.google.com/view/firas-aljanaby/"
              "%D9%82%D8%B5%D8%B5-%D9%86%D8%AC%D8%A7%D8%AD-%D9%85%D8%A7%D9%84%D9%8A-"
              "%D9%85%D8%B9-%D9%85%D8%B4%D8%B1%D9%88%D8%B9%D9%86%D8%A7-%D8%A7%D9%84%D8%B1%D8%A7%D8%A6%D8%B9?authuser=0"))],
        [InlineKeyboardButton("⬅️ رجوع", callback_data="main_menu")]
    ])

def inspire_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎥 فيديو 1", callback_data="inspire_v1")],
        [InlineKeyboardButton("🎥 فيديو 2", callback_data="inspire_v2")],
        [InlineKeyboardButton("🎥 فيديو 3", callback_data="inspire_v3")],
        [InlineKeyboardButton("🎥 فيديو 4", callback_data="inspire_v4")],
        [InlineKeyboardButton("🎥 فيديو 5", callback_data="inspire_v5")],

        [InlineKeyboardButton("⬅️ رجوع", callback_data="main_menu")]
    ])

def consult_goal_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💰 دخل إضافي", callback_data="consult_goal_income")],
        [InlineKeyboardButton("🕊 حرية مالية", callback_data="consult_goal_freedom")],
        [InlineKeyboardButton("⬅️ رجوع", callback_data="main_menu")],
    ])

def consult_hours_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⏳ ساعة واحدة", callback_data="consult_hours_1")],
        [InlineKeyboardButton("⏳ 2–3 ساعات", callback_data="consult_hours_2_3")],
        [InlineKeyboardButton("⏳ أكثر من 4 ساعات", callback_data="consult_hours_4")],
        [InlineKeyboardButton("⬅️ رجوع", callback_data="main_menu")],
    ])

def consult_mode_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🌍 أونلاين", callback_data="consult_mode_online")],
        [InlineKeyboardButton("🤝 مباشر", callback_data="consult_mode_offline")],
        [InlineKeyboardButton("⬅️ رجوع", callback_data="main_menu")],
    ])

def consult_advice_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📝 ابدأ الآن", callback_data="consult_advice_start")],
        [InlineKeyboardButton("💬 تواصل مع المدربة", url=WHATSAPP_URL)],
        [InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main_menu")],
    ])

def faq_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⿡ ما هو مشروع DXN؟ 🌍", callback_data="faq_q1")],
        [InlineKeyboardButton("⿢ هل يمكنني الانضمام بدون خبرة؟ 💡", callback_data="faq_q2")],
        [InlineKeyboardButton("⿣ كم يمكنني أن أربح في البداية؟ 💰", callback_data="faq_q3")],
        [InlineKeyboardButton("⿤ هل أحتاج لرأس مال كبير؟ 💎", callback_data="faq_q4")],
        [InlineKeyboardButton("⿥ هل العمل أونلاين أم مباشر؟ 🌐🤝", callback_data="faq_q5")],
        [InlineKeyboardButton("⿦ ما الدعم المتوفر للأعضاء الجدد؟ 🚀", callback_data="faq_q6")],
        [InlineKeyboardButton("⬅️ رجوع", callback_data="main_menu")],
    ])

def faq_back_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📝 سؤال آخر", callback_data="faq")],
        [InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main_menu")],
    ])

# ======================= SECTION CONTENT ===================
WHOAMI_TEXT = (
    "🎯 *من هي كوثر محمد؟*\n\n"
    "كوثر محمد — أستاذة متحصلة على الإجازة في علوم القرآن، رائدة أعمال وملهمة في عالم التطوير الذاتي وصناعة البيع المباشر.\n"
    "بدأت رحلتها بإيمان عميق بأن النجاح لا يُولد من الظروف، بل من القرار.\n"
    "قرار أن تبني ذاتها، وتساعد غيرها على تحقيق الحرية المالية والنجاح الشخصي.\n\n"
    "بأسلوبها الإنساني والقيادي، أثّرت في المئات، وكونت فرقًا ناجحة تؤمن بالتعلم والعمل الجماعي والتطور المستمر.\n\n"
    "🌟 *رسالتها:* \"أنا لا أبيع منتجات فقط، بل أفتح أبوابًا لقصص نجاح جديدة.\""
)

FREEDOM_TEXT = (
    "✍ *الحرية المالية*\n"
    "هي أن تعيش وفق اختياراتك بدخلٍ مستمر ومستقل، تتحكم في وقتك وحياتك.\n\n"
    "في البيع المباشر:\n"
    "✅ بناء عملك يمنح دخلاً متدرجاً ومستقراً\n"
    "✅ استثمار الوقت بذكاء يقود لأرباح متنامية\n"
    "✅ الاستقلالية في قرارات حياتك\n"
    "✅ بخطة واضحة ودعم مستمر، تصل لهدفك خطوة بخطوة"
)

STABLE_PROJECT_TEXT = (
    "🌱 اختيار مشروع ناجح يعتمد على قواعد ذهبية:\n\n"
    "⿡ منتج ذو قيمة وطلب دائم (مثل DXN)\n"
    "⿢ نظام مالي شفاف يكافئ الجهود\n"
    "⿣ فريق دعم محترف للتعلم والتطور\n"
    "⿤ قابلية التوسع والنمو\n"
    "⿥ تدريب مستمر للمهارات\n"
    "⿦ حلول حقيقية تضيف قيمة للناس"
)

INDUSTRY_POWER_TEXT = (
    "🚀 صناعة البيع المباشر تجمع *الاستقلال المالي + التطوير الشخصي + الشبكات القوية*.\n\n"
    "✅ دخل متدرج ومستمر\n"
    "✅ فرص قيادة وتأثير واسع\n"
    "✅ تدريب ودعم متواصل\n"
    "✅ حرية الوقت والمكان\n"
    "✅ منتجات مطلوبة دائماً"
)

FREE_MEMBERSHIP_TEXT = (
    "✨ العضوية المجانية هي بوابتك لاكتشاف فرص جديدة.\n\n"
    "✅ تدريبات تطوير الذات والقيادة\n"
    "✅ التعرف على منتجات عالية الجودة\n"
    "✅ فهم الخطة المالية كمصدر دخل إضافي\n"
    "✅ مجتمع داعم وإشراف مباشر"
)

PRODUCTS_TEXT = (
    "هنا لا نتحدث عن منتجات عادية، بل عن فلسفة حياة متكاملة.\n"
    "ابدأ بتجربة منتج واحد وستفهم لماذا اختار الملايين DXN أسلوباً للحياة."
)

SUCCESS_STORIES_TEXT = (
    "⭐ *قصص النجاح التي أُلهمت العالم*\n\n"
    "> نافذة على تجارب حقيقية بدأت من الصفر وبلغت النجاح بالإيمان + الجهد + التخطيط الذكي.\n"
    "اختر قصة تُلامس روحك وشاهد الآن 👇"
)

INSPIRE_TEXT = (
    "🎬 *فيديوهات تلهمك وتدفعك للانطلاق*\n\n"
    "> مقاطع قصيرة قوية تشحن طاقتك وتثبت أن كل قصة نجاح تبدأ بخطوة.\n"
    "اختر الفيديو المناسب لك:"
)

CONSULT_INTRO = "🧭 *استشارتك الشخصية*\n\nما هدفك الأساسي؟"
CONSULT_GOAL_INCOME = (
    "💰 *دخل إضافي*\n> خطوة ذكية لبناء أساس مالي قوي دون التضحية بوقتك الأساسي."
)
CONSULT_GOAL_FREEDOM = (
    "🕊 *حرية مالية*\n> تفكير القادة الحقيقيين… التخطيط والعمل الذكي مع دعم فريق قوي."
)
CONSULT_HOURS_1 = "⏳ *ساعة واحدة*\n> السر ليس في كثرة الوقت بل في الانضباط."
CONSULT_HOURS_2_3 = "⏳ *2–3 ساعات*\n> وقت كافٍ لبناء قاعدة قوية إن استثمرته جيداً."
CONSULT_HOURS_4 = "⏳ *أكثر من 4 ساعات*\n> هذا وقت القادة لبناء فرق وأحلام."
CONSULT_MODE_ONLINE = "🌍 *أونلاين*\n> حرية الزمان والمكان وبناء شبكة عالمية."
CONSULT_MODE_OFFLINE = "🤝 *مباشر*\n> حضور وتأثير أكبر في اللقاءات الواقعية."

FAQ_INTRO = "❓ *الأسئلة الشائعة*\n\nاختر سؤالك:"
FAQ_Q1 = " *ما هو مشروع DXN؟* 🌍\n> نظام عالمي للمنتجات الصحية وفرص الأعمال."
FAQ_Q2 = " *هل يمكنني الانضمام بدون خبرة؟* 💡\n> نعم، التدريب والدعم خطوة بخطوة."
FAQ_Q3 = " *كم يمكنني أن أربح؟* 💰\n> حسب التزامك وفريقك."
FAQ_Q4 = " *هل أحتاج لرأس مال كبير؟* 💎\n> لا، تبدأ ببسيط ثم تتوسع."
FAQ_Q5 = " *أونلاين أم مباشر؟* 🌐🤝\n> اختر ما يناسبك أو اجمع بينهما."
FAQ_Q6 = " *ما الدعم المتوفر؟* 🚀\n> تدريب مستمر وفيديوهات وفرق داعمة."

SMART_PLAN_TEXT = (
    "💎 *مميزات الخطة المالية في DXN*\n\n"
    "✅ دخل تراكمي ومتكرر\n"
    "✅ نظام PV/SV عادل\n"
    "✅ مكافآت قيادية وحوافز\n"
    "✅ قابلية التوسع عالميًا\n"
    "✅ دعم وتدريب مستمر\n\n"
    "📌 الخلاصة: تبني مرة… وتجني باستمرار مع نمو فريقك."
)

# ======================= SECTION SENDERS ===================
async def send_whoami_text(cid, c):            await c.bot.send_message(cid, WHOAMI_TEXT, parse_mode="Markdown")
async def send_whoami_video(cid, c):           await _send_video_with_cache(cid, c, "whoami_video_file_id", WHOAMI_VIDEO_LOCAL_PATH, "من هي كوثر محمد؟ 🎬")

async def send_freedom_text(cid, c):           await c.bot.send_message(cid, FREEDOM_TEXT, parse_mode="Markdown")
async def send_freedom_video(cid, c):          await _send_video_with_cache(cid, c, "freedom_video_file_id", FREEDOM_VIDEO_LOCAL_PATH, "شرح الحرية المالية 🎬")

async def send_stable_project_text(cid, c):    await c.bot.send_message(cid, STABLE_PROJECT_TEXT, parse_mode="Markdown")
async def send_stable_project_video(cid, c):   await _send_video_with_cache(cid, c, "stable_project_video_file_id", STABLE_PROJECT_VIDEO_LOCAL_PATH, "مشروع على أرض ثابتة 🎬")

async def send_industry_power_text(cid, c):    await c.bot.send_message(cid, INDUSTRY_POWER_TEXT, parse_mode="Markdown")
async def send_industry_power_video(cid, c):   await _send_video_with_cache(cid, c, "industry_power_video_file_id", INDUSTRY_POWER_VIDEO_LOCAL_PATH, "قوة الصناعة 🎬")

async def send_free_membership_text(cid, c):   await c.bot.send_message(cid, FREE_MEMBERSHIP_TEXT, parse_mode="Markdown")
async def send_free_membership_video(cid, c):  await _send_video_with_cache(cid, c, "free_membership_video_file_id", FREE_MEMBERSHIP_VIDEO_LOCAL_PATH, "مميزات العضوية 🎬")

async def send_products_text(cid, c):          await c.bot.send_message(cid, PRODUCTS_TEXT, parse_mode="Markdown")
async def send_products_video(cid, c):         await _send_video_with_cache(cid, c, "products_video_file_id", PRODUCTS_VIDEO_LOCAL_PATH, "المنتجات 🎬")
async def send_products_pdf(cid, c):           await _send_document_with_cache(cid, c, "products_pdf_file_id", PRODUCTS_PDF_LOCAL_PATH, "📄 كتالوج منتجات DXN", "DXN_Products.pdf")

async def send_success_stories_text(cid, c):   await c.bot.send_message(cid, SUCCESS_STORIES_TEXT, parse_mode="Markdown", reply_markup=success_stories_kb())

async def send_inspire_text(cid, c):           await c.bot.send_message(cid, INSPIRE_TEXT, parse_mode="Markdown", reply_markup=inspire_menu_kb())
async def send_inspire_v1(cid, c):             await _send_video_with_cache(cid, c, "inspire_v1_file_id", INSPIRE_V1_LOCAL_PATH, "🎥 فيديو ملهم 1")
async def send_inspire_v2(cid, c):             await _send_video_with_cache(cid, c, "inspire_v2_file_id", INSPIRE_V2_LOCAL_PATH, "🎥 فيديو ملهم 2")
async def send_inspire_v3(cid, c):             await _send_video_with_cache(cid, c, "inspire_v3_file_id", INSPIRE_V3_LOCAL_PATH, "🎥 فيديو ملهم 3")
async def send_inspire_v4(cid, c):             await _send_video_with_cache(cid, c, "inspire_v4_file_id", INSPIRE_V4_LOCAL_PATH, "🎥 فيديو ملهم 4")
async def send_inspire_v5(cid, c):             await _send_video_with_cache(cid, c, "inspire_v5_file_id", INSPIRE_V5_LOCAL_PATH, "🎥 فيديو ملهم 5")

async def consult_start(cid, c):               await c.bot.send_message(cid, CONSULT_INTRO, parse_mode="Markdown", reply_markup=consult_goal_kb())
async def consult_goal_income(cid, c):         await c.bot.send_message(cid, CONSULT_GOAL_INCOME, parse_mode="Markdown"); await c.bot.send_message(cid, "⏳ *كم ساعة يومياً؟*", parse_mode="Markdown", reply_markup=consult_hours_kb())
async def consult_goal_freedom(cid, c):        await c.bot.send_message(cid, CONSULT_GOAL_FREEDOM, parse_mode="Markdown"); await c.bot.send_message(cid, "⏳ *كم ساعة يومياً؟*", parse_mode="Markdown", reply_markup=consult_hours_kb())
async def consult_hours_1(cid, c):             await c.bot.send_message(cid, CONSULT_HOURS_1, parse_mode="Markdown"); await c.bot.send_message(cid, "💻 *تفضيل التدريب؟*", parse_mode="Markdown", reply_markup=consult_mode_kb())
async def consult_hours_2_3(cid, c):           await c.bot.send_message(cid, CONSULT_HOURS_2_3, parse_mode="Markdown"); await c.bot.send_message(cid, "💻 *تفضيل التدريب؟*", parse_mode="Markdown", reply_markup=consult_mode_kb())
async def consult_hours_4(cid, c):             await c.bot.send_message(cid, CONSULT_HOURS_4, parse_mode="Markdown"); await c.bot.send_message(cid, "💻 *تفضيل التدريب؟*", parse_mode="Markdown", reply_markup=consult_mode_kb())
async def consult_mode_online(cid, c):         await c.bot.send_message(cid, CONSULT_MODE_ONLINE, parse_mode="Markdown"); await c.bot.send_message(cid, "✨ *نصيحة مخصصة حسب اختيارك*", parse_mode="Markdown", reply_markup=consult_advice_kb())
async def consult_mode_offline(cid, c):        await c.bot.send_message(cid, CONSULT_MODE_OFFLINE, parse_mode="Markdown"); await c.bot.send_message(cid, "✨ *نصيحة مخصصة حسب اختيارك*", parse_mode="Markdown", reply_markup=consult_advice_kb())
async def consult_advice_start(cid, c):        await c.bot.send_message(cid, "📝 *ابدأ الآن*\n1) حدّد هدفك للأسبوع.\n2) تواصل مع القائدة لخطة 7 أيام.\n3) نفّذ مهام 14 يوماً.", parse_mode="Markdown", reply_markup=consult_advice_kb())

async def faq_start(cid, c):                   await c.bot.send_message(cid, FAQ_INTRO, parse_mode="Markdown", reply_markup=faq_menu_kb())
async def faq_send(cid, c, text):              await c.bot.send_message(cid, text, parse_mode="Markdown", reply_markup=faq_back_kb())

async def send_smart_plan_text(cid, c):        await c.bot.send_message(cid, SMART_PLAN_TEXT, parse_mode="Markdown")
async def send_smart_plan_video(cid, c):       await _send_video_with_cache(cid, c, "smart_plan_video_file_id", SMART_PLAN_VIDEO_LOCAL_PATH, "الخطة المالية الذكية 🎬")

# ======================= DAILY COMMANDS ====================
async def start_daily(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    hhmm = context.args[0] if context.args and _parse_hhmm(context.args[0]) else "09:00"
    ok, err = _ensure_daily_job(context.application, chat_id, hhmm)
    await context.bot.send_message(chat_id, "✅ تم ضبط الرسالة اليومية." if ok else f"❌ {err}")

async def stop_daily(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    jq = context.application.job_queue
    name = f"daily_{chat_id}"
    removed = False
    if jq:
        for j in jq.jobs():
            if j.name == name:
                j.schedule_removal()
                removed = True
    if removed:
        _set_time(chat_id, "")  # optional: clear record
    await context.bot.send_message(chat_id, "🛑 تم إيقاف الرسالة اليومية." if removed else "ℹ️ لا توجد رسالة يومية مفعلة.")

async def send_today(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    idx = _get_progress(chat_id)
    await context.bot.send_message(chat_id, _strip_day(MOTIVATIONS[idx]))

async def daily_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    t = _get_time(chat_id) or "غير محدد"
    await context.bot.send_message(chat_id, f"🗓 التقدّم: {_get_progress(chat_id)+1}/30\n⏰ الوقت اليومي: {t} (Africa/Tunis)")

# ======================= HANDLERS ==========================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 مرحباً بك في عالم مختلف...\n"
        "هنا لا نتحدث عن أحلام... بل نصنعها.\n\n"
        "👇 اختار وجهتك الآن، فكل زر هنا بداية جديدة:",
        reply_markup=main_menu_kb()
    )
    # Silent auto-enable (first time per chat)
    chat_id = update.effective_chat.id
    if AUTO_DAILY_TIME and not _get_time(chat_id):
        _ensure_daily_job(context.application, chat_id, AUTO_DAILY_TIME)

async def button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    data, chat_id = q.data, q.message.chat_id

    if data == "main_menu":
        await context.bot.send_message(chat_id, "🏠 *القائمة الرئيسية:* اختار من الأزرار 👇",
                                       parse_mode="Markdown", reply_markup=main_menu_kb())

    elif data == "whoami":
        await send_whoami_text(chat_id, context); asyncio.create_task(send_whoami_video(chat_id, context))
    elif data == "financial_freedom":
        await send_freedom_text(chat_id, context); asyncio.create_task(send_freedom_video(chat_id, context))
    elif data == "stable_project":
        await send_stable_project_text(chat_id, context); asyncio.create_task(send_stable_project_video(chat_id, context))
    elif data == "industry_power":
        await send_industry_power_text(chat_id, context); asyncio.create_task(send_industry_power_video(chat_id, context))
    elif data == "free_membership_benefits":
        await send_free_membership_text(chat_id, context); asyncio.create_task(send_free_membership_video(chat_id, context))
    elif data == "products_benefits":
        await send_products_text(chat_id, context)
        asyncio.create_task(send_products_video(chat_id, context))
        asyncio.create_task(send_products_pdf(chat_id, context))
    elif data == "smart_financial_plan":
        await send_smart_plan_text(chat_id, context); asyncio.create_task(send_smart_plan_video(chat_id, context))
    elif data == "success_stories":
        await send_success_stories_text(chat_id, context)
    elif data == "inspire_videos":
        await send_inspire_text(chat_id, context)
    elif data == "inspire_v1":
        await send_inspire_v1(chat_id, context)
    elif data == "inspire_v2":
        await send_inspire_v2(chat_id, context)
    elif data == "inspire_v3":
        await send_inspire_v3(chat_id, context)
    elif data == "inspire_v4":
        await send_inspire_v4(chat_id, context)
    elif data == "inspire_v5":
        await send_inspire_v5(chat_id, context)
    elif data == "consult":
        await consult_start(chat_id, context)
    elif data == "consult_goal_income":
        await consult_goal_income(chat_id, context)
    elif data == "consult_goal_freedom":
        await consult_goal_freedom(chat_id, context)
    elif data == "consult_hours_1":
        await consult_hours_1(chat_id, context)
    elif data == "consult_hours_2_3":
        await consult_hours_2_3(chat_id, context)
    elif data == "consult_hours_4":
        await consult_hours_4(chat_id, context)
    elif data == "consult_mode_online":
        await consult_mode_online(chat_id, context)
    elif data == "consult_mode_offline":
        await consult_mode_offline(chat_id, context)
    elif data == "consult_advice_start":
        await consult_advice_start(chat_id, context)
    elif data == "faq":
        await faq_start(chat_id, context)
    elif data == "faq_q1":
        await faq_send(chat_id, context, FAQ_Q1)
    elif data == "faq_q2":
        await faq_send(chat_id, context, FAQ_Q2)
    elif data == "faq_q3":
        await faq_send(chat_id, context, FAQ_Q3)
    elif data == "faq_q4":
        await faq_send(chat_id, context, FAQ_Q4)
    elif data == "faq_q5":
        await faq_send(chat_id, context, FAQ_Q5)
    elif data == "faq_q6":
        await faq_send(chat_id, context, FAQ_Q6)
    else:
        await context.bot.send_message(chat_id, "🔹 هذا القسم تحت التطوير.", reply_markup=back_kb())

# ======================= MAIN =============================
def main():
    request = HTTPXRequest(connect_timeout=30, read_timeout=900, write_timeout=900, pool_timeout=60)
    app = ApplicationBuilder().token(BOT_TOKEN).request(request).build()

    # Commands
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("start_daily", start_daily))
    app.add_handler(CommandHandler("stop_daily", stop_daily))
    app.add_handler(CommandHandler("daily_status", daily_status))
    app.add_handler(CommandHandler("send_today", send_today))
    # Buttons
    app.add_handler(CallbackQueryHandler(button_click))

    # --- choose mode by env: USE_WEBHOOK=1 on Render; else polling locally ---
    if os.getenv("USE_WEBHOOK", "0") == "1":
        public_url = os.environ["PUBLIC_URL"].rstrip("/")
        port = int(os.getenv("PORT", "8080"))      # Render sets PORT
        print(f"🌐 Starting webhook on 0.0.0.0:{port} -> {public_url}")
        app.run_webhook(
            listen="0.0.0.0",
            port=port,
            url_path=BOT_TOKEN,                         # secret path
            webhook_url=f"{public_url}/{BOT_TOKEN}",    # full HTTPS URL
        )
    else:
        print("✅ Bot running (polling).")
        app.run_polling()

if __name__ == "__main__":
    main()

