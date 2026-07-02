import asyncio
import logging
from aiogram import Bot, Dispatcher, html, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart, CommandObject, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

# ⚠️ EN SON VERDİĞİNİZ TOKEN BAŞARIYLA EKLENDİ
TOKEN = "8698756980:AAHK5U3TIDw2BJHxlvI4p9tG51uCWsT5gYQ"

# ⚠️ BURAYA KENDİ TELEGRAM ID'Nİ YAZ (Promo kod üretebilmek için şart)
ADMIN_ID = 8336357840  

bot = Bot(token=TOKEN)
dp = Dispatcher()

# Ödül Ayarı
REFERRAL_REWARD = 1

# 🛒 Mağazadaki eşyalar temizlendi (Şimdilik boş)
MOCK_PRODUCTS = {}

USER_BALANCES = {}   # {user_id: bakiye}
REFERRAL_STATS = {}  # {user_id: davet_edilen_kullanici_sayisi (Puan)}
USER_NAMES = {}      # {user_id: tam_isim} -> Sıralamada isim göstermek için

# Promosyon Kodları Veri Tabanı
PROMO_CODES = {}

# Kullanıcının promo kod girmesini beklerken FSM (Durum Yönetimi)
class PromoState(StatesGroup):
    waiting_for_code = State()

# --- KLAVYELER (KEYBOARDS) ---

def main_menu_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛍️ Ürünler", callback_data="view_products")],
        [InlineKeyboardButton(text="👤 Profilim / Bakiye", callback_data="view_profile")],
        [InlineKeyboardButton(text="👥 Referans Sistemi", callback_data="view_referral")],
        [InlineKeyboardButton(text="🏆 Liderlik Sıralaması", callback_data="view_leaderboard")],
        [InlineKeyboardButton(text="🎁 Promo Kod Kullan", callback_data="use_promo")], 
        [InlineKeyboardButton(text="ℹ️ Destek", callback_data="view_support")]
    ])

def products_keyboard():
    buttons = []
    for prod_id, info in MOCK_PRODUCTS.items():
        buttons.append([InlineKeyboardButton(text=f"{info['name']} - {info['price']} TL", callback_data=f"prod_{prod_id}")])
    buttons.append([InlineKeyboardButton(text="⬅️ Ana Menü", callback_data="back_to_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def buy_keyboard(product_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Satın Al", callback_data=f"buy_{product_id}")],
        [InlineKeyboardButton(text="⬅️ Geri Dön", callback_data="view_products")]
    ])

def back_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Ana Menü", callback_data="back_to_main")]
    ])

# --- YÖNETİCİ KOMUTLARI ---

@dp.message(Command("promoyap"))
async def create_promo_handler(message: Message, command: CommandObject):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Bu komutu yalnızca bot sahibi kullanabilir.")
        return
        
    args = command.args
    if not args:
        await message.answer("⚠️ <b>Yanlış Kullanım!</b>\nFormat: <code>/promoyap KOD_ADI MİKTAR LİMİT</code>\nÖrnek: <code>/promoyap REXX50 50 10</code>", parse_mode="HTML")
        return
        
    try:
        parts = args.split()
        code_name = parts[0].upper()
        reward = int(parts[1])
        limit = int(parts[2])
        
        PROMO_CODES[code_name] = {
            "reward": reward,
            "limit": limit,
            "used_by": []
        }
        
        await message.answer(
            f"✅ <b>Promosyon Kodu Başarıyla Oluşturuldu!</b>\n\n"
            f"🎫 <b>Kod:</b> <code>{code_name}</code>\n"
            f"💰 <b>Bakiye Ödülü:</b> {reward} TL\n"
            f"👥 <b>Maksimum Kullanım Sınırı:</b> {limit} Kişi",
            parse_mode="HTML"
        )
    except Exception:
        await message.answer("❌ Bir hata oluştu. Lütfen miktar ve limit kısımlarının sayı olduğundan emin olun.")

# --- EVENT HANDLERS ---

@dp.message(CommandStart())
async def command_start_handler(message: Message, command: CommandObject):
    user_id = message.from_user.id
    is_new_user = user_id not in USER_BALANCES
    
    USER_NAMES[user_id] = message.from_user.full_name
    
    if is_new_user:
        USER_BALANCES[user_id] = 0  
        REFERRAL_STATS[user_id] = 0
        
        args = command.args
        if args and args.isdigit():
            referrer_id = int(args)
            if referrer_id != user_id and referrer_id in USER_BALANCES:
                USER_BALANCES[referrer_id] += REFERRAL_REWARD
                REFERRAL_STATS[referrer_id] += 1
                try:
                    await bot.send_message(
                        chat_id=referrer_id,
                        text=f"🎉 <b>Yeni Referans!</b>\n\n{html.escape(message.from_user.full_name)} davet linkinizle bota katıldı.\nHesabınıza <b>{REFERRAL_REWARD} TL</b> bakiye eklendi!",
                        parse_mode="HTML"
                    )
                except Exception as e:
                    logging.error(f"Referans sahibine mesaj gönderilemedi: {e}")

    await message.answer(
        text=f"👋 Merhaba {html.bold(message.from_user.full_name)}!\n\n🛒 <b>REXX Mağazasına</b> hoş geldin. Aşağıdaki menüyü kullanarak ürünlerimize göz atabilir ve alışveriş yapabilirsin.",
        reply_markup=main_menu_keyboard(),
        parse_mode="HTML"
    )

@dp.callback_query(F.data == "back_to_main")
async def back_to_main(callback: CallbackQuery, state: FSMContext):
    await state.clear() 
    await callback.message.edit_text(
        text="🛒 Ana menüdesiniz. Yapmak istediğiniz işlemi seçin:",
        reply_markup=main_menu_keyboard()
    )
    await callback.answer()

# Ürünleri Listeleme (Boş Kontrollü)
@dp.callback_query(F.data == "view_products")
async def view_products(callback: CallbackQuery):
    if not MOCK_PRODUCTS:
        await callback.message.edit_text(
            text="📦 <b>Mağaza</b>\n\n⚠️ Şu anda mağazada satılık ürün bulunmamaktadır. Lütfen daha sonra tekrar kontrol edin!",
            reply_markup=back_keyboard(),
            parse_mode="HTML"
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        text="📦 <b>Güncel Ürün Listemiz:</b>\n\nSatın almak istediğiniz ürünü seçin:",
        reply_markup=products_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("prod_"))
async def product_detail(callback: CallbackQuery):
    product_id = callback.data.split("_")[1]
    product = MOCK_PRODUCTS.get(product_id)
    
    if product:
        await callback.message.edit_text(
            text=f"🛒 <b>Ürün Detayı</b>\n\n<b>Adı:</b> {product['name']}\n<b>Fiyatı:</b> {product['price']} TL\n\nBu ürünü satın almak istiyor musunuz?",
            reply_markup=buy_keyboard(product_id),
            parse_mode="HTML"
        )
    await callback.answer()

@dp.callback_query(F.data.startswith("buy_"))
async def buy_product(callback: CallbackQuery):
    product_id = callback.data.split("_")[1]
    product = MOCK_PRODUCTS.get(product_id)
    user_id = callback.from_user.id
    user_balance = USER_BALANCES.get(user_id, 0)
    
    if not product:
        await callback.answer("Ürün bulunamadı!", show_alert=True)
        return

    if user_balance >= product["price"]:
        USER_BALANCES[user_id] -= product["price"]
        await callback.message.edit_text(
            text=f"🎉 <b>Satın Alım Başarılı!</b>\n\n📦 <b>Alınan Ürün:</b> {product['name']}\n💰 <b>Kalan Bakiyeniz:</b> {USER_BALANCES[user_id]} TL\n\n<i>Ürün teslimat bilgileri (kod vs.) buraya eklenebilir.</i>",
            reply_markup=back_keyboard(),
            parse_mode="HTML"
        )
    else:
        await callback.answer(f"❌ Yetersiz bakiye! Gereken: {product['price']} TL, Sizde Olan: {user_balance} TL", show_alert=True)
    
    await callback.answer()

@dp.callback_query(F.data == "view_profile")
async def view_profile(callback: CallbackQuery):
    user_id = callback.from_user.id
    balance = USER_BALANCES.get(user_id, 0)
    
    await callback.message.edit_text(
        text=f"👤 <b>Hesap Bilgileriniz</b>\n\n"
             f"🆔 <b>ID:</b> <code>{user_id}</code>\n"
             f"👤 <b>Kullanıcı:</b> {callback.from_user.mention_html()}\n"
             f"💰 <b>Bakiye:</b> {balance} TL\n\n"
             f"⚡ Bakiye yüklemek için destek ile iletişime geçebilirsiniz.",
        reply_markup=back_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@dp.callback_query(F.data == "view_referral")
async def view_referral(callback: CallbackQuery):
    user_id = callback.from_user.id
    bot_info = await bot.get_me()
    
    ref_link = f"https://t.me/{bot_info.username}?start={user_id}"
    ref_count = REFERRAL_STATS.get(user_id, 0)
    
    await callback.message.edit_text(
        text=f"👥 <b>Referans Sistemi</b>\n\n"
             f"Arkadaşlarınızı bota davet ederek bakiye kazanabilirsiniz!\n\n"
             f"💰 <b>Başarı Başına Ödül:</b> {REFERRAL_REWARD} TL\n"
             f"📊 <b>Toplam Davetiniz:</b> {ref_count} Kişi\n\n"
             f"🔗 <b>Davet Linkiniz:</b>\n<code>{ref_link}</code>\n\n"
             f"<i>(Yukarıdaki linke tıklayarak kopyalayabilirsiniz.)</i>",
        reply_markup=back_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@dp.callback_query(F.data == "view_leaderboard")
async def view_leaderboard(callback: CallbackQuery):
    user_id = callback.from_user.id
    sorted_leaders = sorted(REFERRAL_STATS.items(), key=lambda item: item[1], reverse=True)
    
    leaderboard_text = "🏆 <b>En Çok Referans Getirenler (Top 5)</b>\n\n"
    medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣"]
    
    for index, (uid, ref_count) in enumerate(sorted_leaders[:5]):
        name = USER_NAMES.get(uid, f"Kullanıcı ({uid})")
        safe_name = html.escape(name)
        leaderboard_text += f"{medals[index]} <b>{safe_name}</b> — <b>{ref_count}</b> Puan\n"
        
    if not sorted_leaders:
        leaderboard_text += "<i>Henüz puanı olan kimse yok. İlk referansı sen getir!</i>\n"
        
    user_rank = "Sıralamada Yok"
    for index, (uid, _) in enumerate(sorted_leaders):
        if uid == user_id:
            user_rank = f"#{index + 1}"
            break
            
    my_points = REFERRAL_STATS.get(user_id, 0)
    leaderboard_text += f"\n----------------------------------\n"
    leaderboard_text += f"📊 <b>Senin Durumun:</b>\n"
    leaderboard_text += f"🏅 <b>Sıran:</b> {user_rank}\n"
    leaderboard_text += f"✨ <b>Puanın:</b> {my_points} Başarı"
    
    await callback.message.edit_text(
        text=leaderboard_text,
        reply_markup=back_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

# --- PROMO KOD KULLANMA SÜRECİ ---

@dp.callback_query(F.data == "use_promo")
async def use_promo_callback(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        text="🎁 <b>Promosyon Kodunu Girin:</b>\n\nLütfen kullanmak istediğiniz kodu mesaja yazıp gönderin.",
        reply_markup=back_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(PromoState.waiting_for_code)
    await callback.answer()

@dp.message(PromoState.waiting_for_code)
async def check_promo_code(message: Message, state: FSMContext):
    user_id = message.from_user.id
    input_code = message.text.strip().upper()
    
    if input_code not in PROMO_CODES:
        await message.answer("❌ Geçersiz veya süresi dolmuş bir promosyon kodu girdiniz.", reply_markup=back_keyboard())
        await state.clear()
        return
        
    promo = PROMO_CODES[input_code]
    
    if user_id in promo["used_by"]:
        await message.answer("❌ Bu promosyon kodunu daha önce zaten kullandınız!", reply_markup=back_keyboard())
        await state.clear()
        return
        
    if len(promo["used_by"]) >= promo["limit"]:
        await message.answer("❌ Maalesef bu kodun maksimum kullanım sınırı dolmuş.", reply_markup=back_keyboard())
        await state.clear()
        return
        
    promo["used_by"].append(user_id)
    USER_BALANCES[user_id] = USER_BALANCES.get(user_id, 0) + promo["reward"]
    
    await message.answer(
        f"🎉 <b>Tebrikler! Promo Kod Başarıyla Kullanıldı.</b>\n\n"
        f"💰 Hesabınıza <b>{promo['reward']} TL</b> eklendi!\n"
        f"💰 Yeni Bakiyeniz: <b>{USER_BALANCES[user_id]} TL</b>",
        reply_markup=back_keyboard(),
        parse_mode="HTML"
    )
    await state.clear()

# Destek Bilgisi
@dp.callback_query(F.data == "view_support")
async def view_support(callback: CallbackQuery):
    await callback.message.edit_text(
        text="ℹ️ " + html.bold("Destek ve İletişim") + "\n\nBir sorun mu yaşıyorsunuz veya bakiye mi yüklemek istiyorsunuz?\n\n👨‍💻 <b>Yönetici:</b> @kusursuzXD\n📣 <b>Kanalımız:</b> @kusursuzXD",
        reply_markup=back_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

# --- BOTU BAŞLATMA ---
async def main():
    logging.basicConfig(level=logging.INFO)
    print("🤖 Gelişmiş Market botu aktif (Kanal zorunluluğu tamamen kaldırıldı)...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
