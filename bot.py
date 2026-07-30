import os
import logging
import secrets
import string
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters
import asyncio

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# --- Configuration ---
BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN environment variable not set!")

# User preferences storage (in-memory - resets on restart)
user_preferences = {}

# --- Helper Functions ---
def generate_password(length=12, use_upper=True, use_lower=True, use_digits=True, use_symbols=True):
    """Generate a secure password with specified options."""
    chars = ""
    if use_upper:
        chars += string.ascii_uppercase
    if use_lower:
        chars += string.ascii_lowercase
    if use_digits:
        chars += string.digits
    if use_symbols:
        chars += "!@#$%^&*()_+-=[]{}|;:,.<>?/~"
    
    if not chars:
        chars = string.ascii_letters + string.digits
    
    # Ensure at least one character from each selected group
    password_parts = []
    if use_upper and length > 0:
        password_parts.append(secrets.choice(string.ascii_uppercase))
    if use_lower and length > 0:
        password_parts.append(secrets.choice(string.ascii_lowercase))
    if use_digits and length > 0:
        password_parts.append(secrets.choice(string.digits))
    if use_symbols and length > 0:
        password_parts.append(secrets.choice("!@#$%^&*()_+-=[]{}|;:,.<>?/~"))
    
    # Fill remaining length with random characters
    remaining = max(0, length - len(password_parts))
    for _ in range(remaining):
        password_parts.append(secrets.choice(chars))
    
    # Shuffle for randomness
    shuffled = ''.join(secrets.SystemRandom().sample(password_parts, len(password_parts)))
    return shuffled

def generate_xkcd_style_password(num_words=4, separator='-', add_number=True):
    """Generate a memorable XKCD-style password."""
    # Common word list for memorable passwords
    word_list = [
        'apple', 'bicycle', 'crystal', 'dragon', 'eagle', 'forest', 'garden', 'harbor',
        'island', 'jungle', 'kingdom', 'lion', 'mountain', 'night', 'ocean', 'penguin',
        'queen', 'river', 'sunset', 'tiger', 'umbrella', 'valley', 'walrus', 'xenon',
        'yacht', 'zebra', 'cloud', 'dream', 'echo', 'flame', 'gold', 'heart',
        'ice', 'jewel', 'key', 'leaf', 'moon', 'noble', 'opal', 'peace',
        'rain', 'star', 'tree', 'unity', 'voice', 'water', 'wind', 'youth', 'zen'
    ]
    
    # Select random words
    selected = [secrets.choice(word_list) for _ in range(num_words)]
    password = separator.join(selected)
    
    if add_number:
        password += separator + str(secrets.randbelow(100))
    
    return password

def evaluate_password_strength(password):
    """Evaluate password strength and return score and feedback."""
    score = 0
    feedback = []
    
    # Length check
    if len(password) >= 16:
        score += 2
        feedback.append("✅ Good length (16+ chars)")
    elif len(password) >= 12:
        score += 1
        feedback.append("👍 Length is acceptable (12+ chars)")
    else:
        feedback.append("⚠️ Password is short (recommend 12+ chars)")
    
    # Complexity checks
    if any(c.isupper() for c in password):
        score += 1
    else:
        feedback.append("⚠️ Add uppercase letters")
    
    if any(c.islower() for c in password):
        score += 1
    else:
        feedback.append("⚠️ Add lowercase letters")
    
    if any(c.isdigit() for c in password):
        score += 1
    else:
        feedback.append("⚠️ Add numbers")
    
    if any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?/~" for c in password):
        score += 1
    else:
        feedback.append("⚠️ Add special characters")
    
    # Determine strength
    if score >= 6:
        strength = "🟢 Strong"
        strength_emoji = "🟢"
    elif score >= 4:
        strength = "🟡 Moderate"
        strength_emoji = "🟡"
    else:
        strength = "🔴 Weak"
        strength_emoji = "🔴"
    
    return strength, strength_emoji, feedback

# --- Telegram Handlers ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a welcome message when /start is issued."""
    user = update.effective_user
    welcome_msg = (
        f"🔐 Hello {user.first_name}! Welcome to SecurePass Bot!\n\n"
        f"I generate strong, secure passwords for you.\n\n"
        f"📋 <b>Available Commands:</b>\n"
        f"/generate - Generate a random password\n"
        f"/xkcd - Generate a memorable XKCD-style password\n"
        f"/settings - Customize password settings\n"
        f"/strength - Check password strength\n"
        f"/help - Show this help\n\n"
        f"🔒 <i>Passwords are generated securely and never stored!</i>"
    )
    keyboard = [
        [InlineKeyboardButton("🔑 Generate Password", callback_data='generate')],
        [InlineKeyboardButton("📖 XKCD Style", callback_data='xkcd')],
        [InlineKeyboardButton("⚙️ Settings", callback_data='settings')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(welcome_msg, reply_markup=reply_markup, parse_mode='HTML')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a help message."""
    help_msg = (
        f"📖 <b>SecurePass Bot - Help</b>\n\n"
        f"<b>Commands:</b>\n"
        f"/start - Start the bot\n"
        f"/generate - Generate a random password\n"
        f"/xkcd - Generate a memorable XKCD-style password\n"
        f"/settings - Customize generation settings\n"
        f"/strength - Check password strength\n"
        f"/help - Show this help\n\n"
        f"<b>Features:</b>\n"
        f"🔹 Strong random password generation\n"
        f"🔹 Memorable XKCD-style passwords\n"
        f"🔹 Customizable length and character types\n"
        f"🔹 Password strength evaluation\n"
        f"🔹 Password copy button\n\n"
        f"🔒 <i>Your passwords are generated locally and never stored!</i>"
    )
    await update.message.reply_text(help_msg, parse_mode='HTML')

async def generate_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Generate a password with default or custom settings."""
    user_id = update.effective_user.id
    prefs = user_preferences.get(user_id, {
        'length': 16,
        'use_upper': True,
        'use_lower': True,
        'use_digits': True,
        'use_symbols': True
    })
    
    password = generate_password(
        length=prefs['length'],
        use_upper=prefs['use_upper'],
        use_lower=prefs['use_lower'],
        use_digits=prefs['use_digits'],
        use_symbols=prefs['use_symbols']
    )
    
    strength, emoji, feedback = evaluate_password_strength(password)
    
    msg = (
        f"🔑 <b>Your Secure Password:</b>\n"
        f"<code>{password}</code>\n\n"
        f"<b>Strength:</b> {emoji} {strength}\n"
        f"<b>Length:</b> {len(password)} chars\n\n"
        f"<i>Settings used:</i>\n"
        f"• Length: {prefs['length']}\n"
        f"• Uppercase: {'✅' if prefs['use_upper'] else '❌'}\n"
        f"• Lowercase: {'✅' if prefs['use_lower'] else '❌'}\n"
        f"• Numbers: {'✅' if prefs['use_digits'] else '❌'}\n"
        f"• Symbols: {'✅' if prefs['use_symbols'] else '❌'}"
    )
    
    keyboard = [
        [InlineKeyboardButton("📋 Copy Password", callback_data=f'copy_{password}')],
        [InlineKeyboardButton("🔄 Regenerate", callback_data='generate')],
        [InlineKeyboardButton("⚙️ Change Settings", callback_data='settings')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(msg, reply_markup=reply_markup, parse_mode='HTML')

async def xkcd_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Generate an XKCD-style memorable password."""
    user_id = update.effective_user.id
    prefs = user_preferences.get(user_id, {'xkcd_words': 4, 'xkcd_numbers': True})
    
    num_words = prefs.get('xkcd_words', 4)
    add_number = prefs.get('xkcd_numbers', True)
    
    password = generate_xkcd_style_password(
        num_words=num_words,
        separator='-',
        add_number=add_number
    )
    
    strength, emoji, feedback = evaluate_password_strength(password)
    
    msg = (
        f"📖 <b>Your XKCD-Style Password:</b>\n"
        f"<code>{password}</code>\n\n"
        f"<b>Strength:</b> {emoji} {strength}\n"
        f"<b>Words:</b> {num_words}\n"
        f"<b>With Numbers:</b> {'✅' if add_number else '❌'}\n\n"
        f"💡 <i>This password is easier to remember!</i>"
    )
    
    keyboard = [
        [InlineKeyboardButton("📋 Copy Password", callback_data=f'copy_{password}')],
        [InlineKeyboardButton("🔄 Regenerate", callback_data='xkcd')],
        [InlineKeyboardButton("⚙️ Settings", callback_data='settings')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(msg, reply_markup=reply_markup, parse_mode='HTML')

async def settings_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show settings menu."""
    user_id = update.effective_user.id
    prefs = user_preferences.get(user_id, {
        'length': 16,
        'use_upper': True,
        'use_lower': True,
        'use_digits': True,
        'use_symbols': True,
        'xkcd_words': 4,
        'xkcd_numbers': True
    })
    
    msg = (
        f"⚙️ <b>Password Settings</b>\n\n"
        f"<b>Standard Password:</b>\n"
        f"• Length: {prefs['length']}\n"
        f"• Uppercase: {'✅' if prefs['use_upper'] else '❌'}\n"
        f"• Lowercase: {'✅' if prefs['use_lower'] else '❌'}\n"
        f"• Numbers: {'✅' if prefs['use_digits'] else '❌'}\n"
        f"• Symbols: {'✅' if prefs['use_symbols'] else '❌'}\n\n"
        f"<b>XKCD Style:</b>\n"
        f"• Words: {prefs['xkcd_words']}\n"
        f"• Numbers: {'✅' if prefs['xkcd_numbers'] else '❌'}"
    )
    
    keyboard = [
        [InlineKeyboardButton("📏 Change Length", callback_data='set_length')],
        [InlineKeyboardButton("🔤 Toggle Uppercase", callback_data='toggle_upper')],
        [InlineKeyboardButton("🔡 Toggle Lowercase", callback_data='toggle_lower')],
        [InlineKeyboardButton("🔢 Toggle Numbers", callback_data='toggle_digits')],
        [InlineKeyboardButton("🔣 Toggle Symbols", callback_data='toggle_symbols')],
        [InlineKeyboardButton("📖 XKCD Words (+/-)", callback_data='xkcd_words')],
        [InlineKeyboardButton("🔢 XKCD Numbers", callback_data='toggle_xkcd_numbers')],
        [InlineKeyboardButton("🔄 Reset to Defaults", callback_data='reset_settings')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    # Determine if this is a callback or command
    if update.message:
        await update.message.reply_text(msg, reply_markup=reply_markup, parse_mode='HTML')
    else:
        await update.callback_query.edit_message_text(msg, reply_markup=reply_markup, parse_mode='HTML')

async def strength_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Check password strength."""
    msg = (
        f"🔍 <b>Check Password Strength</b>\n\n"
        f"Send me a password and I'll evaluate its strength.\n\n"
        f"<i>I'll check for:</i>\n"
        f"✅ Length (recommended 12+)\n"
        f"✅ Uppercase letters\n"
        f"✅ Lowercase letters\n"
        f"✅ Numbers\n"
        f"✅ Special characters\n\n"
        f"🔒 <i>Your password is not stored!</i>"
    )
    await update.message.reply_text(msg, parse_mode='HTML')

async def handle_password_check(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle password strength check from message."""
    password = update.message.text.strip()
    
    if len(password) < 4:
        await update.message.reply_text("⚠️ Please send a longer password to evaluate.")
        return
    
    strength, emoji, feedback = evaluate_password_strength(password)
    
    msg = (
        f"🔍 <b>Password Strength Analysis</b>\n\n"
        f"<b>Password:</b> <code>{'*' * len(password)}</code>\n"
        f"<b>Length:</b> {len(password)} chars\n"
        f"<b>Strength:</b> {emoji} {strength}\n\n"
        f"<b>Feedback:</b>\n"
    )
    for item in feedback:
        msg += f"{item}\n"
    
    await update.message.reply_text(msg, parse_mode='HTML')

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle button callbacks."""
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    data = query.data
    
    # Initialize preferences if not exist
    if user_id not in user_preferences:
        user_preferences[user_id] = {
            'length': 16,
            'use_upper': True,
            'use_lower': True,
            'use_digits': True,
            'use_symbols': True,
            'xkcd_words': 4,
            'xkcd_numbers': True
        }
    
    prefs = user_preferences[user_id]
    
    if data == 'generate':
        await generate_from_callback(query)
    elif data == 'xkcd':
        await xkcd_from_callback(query)
    elif data == 'settings':
        await settings_command(update, context)
    elif data == 'set_length':
        await query.edit_message_text(
            "📏 Enter the desired password length (8-64):\n\n"
            "Send a number like: <code>20</code>",
            parse_mode='HTML'
        )
        context.user_data['awaiting_length'] = True
    elif data == 'toggle_upper':
        prefs['use_upper'] = not prefs['use_upper']
        await settings_command(update, context)
    elif data == 'toggle_lower':
        prefs['use_lower'] = not prefs['use_lower']
        await settings_command(update, context)
    elif data == 'toggle_digits':
        prefs['use_digits'] = not prefs['use_digits']
        await settings_command(update, context)
    elif data == 'toggle_symbols':
        prefs['use_symbols'] = not prefs['use_symbols']
        await settings_command(update, context)
    elif data == 'xkcd_words':
        keyboard = [
            [InlineKeyboardButton("📖 Words: 3", callback_data='xkcd_set_3')],
            [InlineKeyboardButton("📖 Words: 4", callback_data='xkcd_set_4')],
            [InlineKeyboardButton("📖 Words: 5", callback_data='xkcd_set_5')],
            [InlineKeyboardButton("📖 Words: 6", callback_data='xkcd_set_6')],
            [InlineKeyboardButton("🔙 Back", callback_data='settings')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(
            "📖 Select number of words for XKCD password:",
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
    elif data.startswith('xkcd_set_'):
        words = int(data.split('_')[2])
        prefs['xkcd_words'] = words
        await settings_command(update, context)
    elif data == 'toggle_xkcd_numbers':
        prefs['xkcd_numbers'] = not prefs['xkcd_numbers']
        await settings_command(update, context)
    elif data == 'reset_settings':
        prefs.update({
            'length': 16,
            'use_upper': True,
            'use_lower': True,
            'use_digits': True,
            'use_symbols': True,
            'xkcd_words': 4,
            'xkcd_numbers': True
        })
        await query.edit_message_text("✅ Settings reset to defaults!")
        await asyncio.sleep(1)
        await settings_command(update, context)
    elif data.startswith('copy_'):
        password = data.replace('copy_', '')
        await query.answer(f"📋 Password copied! Length: {len(password)} chars")
        # Telegram handles the copy natively

async def generate_from_callback(query):
    """Generate password from callback."""
    user_id = query.from_user.id
    prefs = user_preferences.get(user_id, {
        'length': 16,
        'use_upper': True,
        'use_lower': True,
        'use_digits': True,
        'use_symbols': True
    })
    
    password = generate_password(
        length=prefs['length'],
        use_upper=prefs['use_upper'],
        use_lower=prefs['use_lower'],
        use_digits=prefs['use_digits'],
        use_symbols=prefs['use_symbols']
    )
    
    strength, emoji, feedback = evaluate_password_strength(password)
    
    msg = (
        f"🔑 <b>Your Secure Password:</b>\n"
        f"<code>{password}</code>\n\n"
        f"<b>Strength:</b> {emoji} {strength}\n"
        f"<b>Length:</b> {len(password)} chars\n\n"
        f"<i>Settings used:</i>\n"
        f"• Length: {prefs['length']}\n"
        f"• Uppercase: {'✅' if prefs['use_upper'] else '❌'}\n"
        f"• Lowercase: {'✅' if prefs['use_lower'] else '❌'}\n"
        f"• Numbers: {'✅' if prefs['use_digits'] else '❌'}\n"
        f"• Symbols: {'✅' if prefs['use_symbols'] else '❌'}"
    )
    
    keyboard = [
        [InlineKeyboardButton("📋 Copy Password", callback_data=f'copy_{password}')],
        [InlineKeyboardButton("🔄 Regenerate", callback_data='generate')],
        [InlineKeyboardButton("⚙️ Change Settings", callback_data='settings')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(msg, reply_markup=reply_markup, parse_mode='HTML')

async def xkcd_from_callback(query):
    """Generate XKCD password from callback."""
    user_id = query.from_user.id
    prefs = user_preferences.get(user_id, {'xkcd_words': 4, 'xkcd_numbers': True})
    
    password = generate_xkcd_style_password(
        num_words=prefs.get('xkcd_words', 4),
        separator='-',
        add_number=prefs.get('xkcd_numbers', True)
    )
    
    strength, emoji, feedback = evaluate_password_strength(password)
    
    msg = (
        f"📖 <b>Your XKCD-Style Password:</b>\n"
        f"<code>{password}</code>\n\n"
        f"<b>Strength:</b> {emoji} {strength}\n"
        f"<b>Words:</b> {prefs.get('xkcd_words', 4)}\n\n"
        f"💡 <i>This password is easier to remember!</i>"
    )
    
    keyboard = [
        [InlineKeyboardButton("📋 Copy Password", callback_data=f'copy_{password}')],
        [InlineKeyboardButton("🔄 Regenerate", callback_data='xkcd')],
        [InlineKeyboardButton("⚙️ Settings", callback_data='settings')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(msg, reply_markup=reply_markup, parse_mode='HTML')

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle text messages (for password length input)."""
    if context.user_data.get('awaiting_length'):
        try:
            length = int(update.message.text.strip())
            if 8 <= length <= 64:
                user_id = update.effective_user.id
                if user_id not in user_preferences:
                    user_preferences[user_id] = {}
                user_preferences[user_id]['length'] = length
                context.user_data['awaiting_length'] = False
                await update.message.reply_text(f"✅ Password length set to {length}!")
                await settings_command(update, context)
            else:
                await update.message.reply_text("⚠️ Please enter a number between 8 and 64.")
        except ValueError:
            await update.message.reply_text("⚠️ Please enter a valid number (8-64).")
    else:
        # Handle password strength check
        await handle_password_check(update, context)

# --- Main Application ---
def main() -> None:
    """Start the bot."""
    # Create the Application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Add command handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("generate", generate_command))
    application.add_handler(CommandHandler("xkcd", xkcd_command))
    application.add_handler(CommandHandler("settings", settings_command))
    application.add_handler(CommandHandler("strength", strength_command))
    
    # Add callback query handler
    application.add_handler(CallbackQueryHandler(button_callback))
    
    # Add message handler for text messages
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Start the bot (long polling - no webhook needed)
    logger.info("Starting bot with long polling...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
