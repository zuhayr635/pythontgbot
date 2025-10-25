#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Türkçe Telegram Rank Botu
Bu bot kullanıcıların mesaj göndererek seviye atlamasını sağlar
"""

import logging
import json
import os
import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Loglama ayarları
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Veritabanı dosyası
DB_FILE = "user_data.json"
PERIOD_FILE = "period_data.json"

# Seviye sistemi ayarları
XP_PER_MESSAGE = 1

# Seviye başına rütbeler
RANKS = {
    1: "Tahta",
    10: "Demir",
    20: "Bakır",
    30: "Gümmüş",
    40: "Altın",
    50: "Platin",
    60: "Elmas",
    70: "Ustalık",
    80: "Efsane",
    90: "Tanrısal"
}

# Bot tokenı (sabit)
TOKEN = "8461104683:AAFegEcYpm3hhuXe-Iz3LizQ4PA-cyQFCOY"

# Admin kullanıcı ID'leri (Bu ID'leri gerçek Telegram kullanıcı ID'leriyle değiştirin)
ADMIN_IDS = [1416011526]  # Örnek olarak bir ID ekledik, kendi ID'nizi buraya yazın

def load_user_data():
    """Kullanıcı verilerini yükle"""
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Veri yükleme hatası: {e}")
            return {}
    return {}

def save_user_data(data):
    """Kullanıcı verilerini kaydet"""
    try:
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"Veri kaydetme hatası: {e}")

def load_period_data():
    """Dönem verilerini yükle"""
    if os.path.exists(PERIOD_FILE):
        try:
            with open(PERIOD_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Dönem verisi yükleme hatası: {e}")
            return {
                "current_day": datetime.datetime.now().strftime("%Y-%m-%d"),
                "current_week": datetime.datetime.now().strftime("%Y-%W"),
                "current_month": datetime.datetime.now().strftime("%Y-%m"),
                "daily_leaders": {},
                "weekly_leaders": {},
                "monthly_leaders": {}
            }
    else:
        return {
            "current_day": datetime.datetime.now().strftime("%Y-%m-%d"),
            "current_week": datetime.datetime.now().strftime("%Y-%W"),
            "current_month": datetime.datetime.now().strftime("%Y-%m"),
            "daily_leaders": {},
            "weekly_leaders": {},
            "monthly_leaders": {}
        }

def save_period_data(data):
    """Dönem verilerini kaydet"""
    try:
        with open(PERIOD_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"Dönem verisi kaydetme hatası: {e}")

def calculate_xp_for_level(level):
    """Seviyeye göre gereken XP'yi hesapla (artan zorluk)"""
    # Her seviye için gereken XP artar: 100, 150, 200, 250...
    return 100 + (level - 1) * 50

def calculate_level(xp):
    """Deneyime göre seviyeyi hesapla"""
    level = 1
    while xp >= calculate_xp_for_level(level) and level < 99:
        xp -= calculate_xp_for_level(level)
        level += 1
    return level

def calculate_progress_percent(user_xp, user_level):
    """Seviye ilerlemesini yüzde olarak hesapla"""
    if user_level >= 99:
        return 100.0
    
    # Bu seviye için toplam XP gereksinimi
    xp_for_this_level = calculate_xp_for_level(user_level)
    
    # Önceki seviyelerden gelen toplam XP
    xp_used = sum(calculate_xp_for_level(i) for i in range(1, user_level))
    
    # Bu seviyede kullanılan XP
    xp_in_current_level = user_xp - xp_used
    
    # İlerleme yüzdesi
    return min(100.0, (xp_in_current_level / xp_for_this_level) * 100)

def get_user_rank(level):
    """Seviyeye göre kullanıcının rütbesini al"""
    # RANKS sözlüğündeki en yüksek seviyeyi bul
    rank_level = 1
    rank_title = "Tahta"
    
    for rank_threshold, rank_name in sorted(RANKS.items()):
        if level >= rank_threshold:
            rank_level = rank_threshold
            rank_title = rank_name
        else:
            break
    
    return rank_title

def get_user_info(user_id):
    """Kullanıcı bilgilerini al"""
    user_data = load_user_data()
    if str(user_id) not in user_data:
        user_data[str(user_id)] = {
            "xp": 0,
            "level": 1,
            "message_count": 0,
            "username": "Bilinmeyen Kullanıcı"
        }
        save_user_data(user_data)
    
    return user_data[str(user_id)]

def set_user_level(user_id, new_level, username=None):
    """Kullanıcının seviyesini ayarla"""
    user_data = load_user_data()
    user_id_str = str(user_id)
    
    if user_id_str not in user_data:
        user_data[user_id_str] = {
            "xp": 0,
            "level": 1,
            "message_count": 0,
            "username": username if username else "Bilinmeyen Kullanıcı"
        }
    
    # Seviyeyi güncelle
    old_level = user_data[user_id_str]["level"]
    user_data[user_id_str]["level"] = max(1, min(99, new_level))  # Seviyeyi 1-99 arasında sınırla
    
    # Yeni seviyeye uygun XP hesapla
    new_xp = sum(calculate_xp_for_level(i) for i in range(1, user_data[user_id_str]["level"]))
    user_data[user_id_str]["xp"] = new_xp
    
    # Kullanıcı adını güncelle
    if username:
        user_data[user_id_str]["username"] = username
    
    save_user_data(user_data)
    
    return {
        "old_level": old_level,
        "new_level": user_data[user_id_str]["level"],
        "xp": user_data[user_id_str]["xp"],
        "username": user_data[user_id_str]["username"]
    }

def find_user_id_by_username(username):
    """Kullanıcı adına göre kullanıcı ID'sini bul"""
    user_data = load_user_data()
    
    # Kullanıcı adı @ işaretliyse kaldır
    if username.startswith('@'):
        username = username[1:]
    
    # Tüm kullanıcıları kontrol et
    for user_id, user_info in user_data.items():
        if user_info.get("username", "").lower() == username.lower():
            return int(user_id)
    
    return None

def update_user_xp(user_id, username=None):
    """Kullanıcının XP'sini güncelle ve dönem liderlik tablolarını güncelle"""
    user_data = load_user_data()
    period_data = load_period_data()
    user_id_str = str(user_id)
    
    # Tarihleri kontrol et
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    current_week = datetime.datetime.now().strftime("%Y-%W")
    current_month = datetime.datetime.now().strftime("%Y-%m")
    
    # Dönem değişikliklerini kontrol et ve sıfırla
    if period_data["current_day"] != today:
        period_data["current_day"] = today
        period_data["daily_leaders"] = {}  # Günlük liderlik tablosunu sıfırla
    
    if period_data["current_week"] != current_week:
        period_data["current_week"] = current_week
        period_data["weekly_leaders"] = {}  # Haftalık liderlik tablosunu sıfırla
    
    if period_data["current_month"] != current_month:
        period_data["current_month"] = current_month
        period_data["monthly_leaders"] = {}  # Aylık liderlik tablosunu sıfırla
    
    if user_id_str not in user_data:
        user_data[user_id_str] = {
            "xp": 0,
            "level": 1,
            "message_count": 0,
            "username": username if username else "Bilinmeyen Kullanıcı"
        }
    
    # Kullanıcı adını güncelle
    if username:
        user_data[user_id_str]["username"] = username
    
    # Önceki seviye
    old_level = user_data[user_id_str]["level"]
    
    # XP ve mesaj sayacını güncelle
    user_data[user_id_str]["xp"] += XP_PER_MESSAGE
    user_data[user_id_str]["message_count"] += 1
    
    # Yeni seviyeyi hesapla
    new_level = calculate_level(user_data[user_id_str]["xp"])
    
    # Seviye atlaması varsa
    leveled_up = new_level > old_level
    user_data[user_id_str]["level"] = new_level
    
    # Dönem liderlik tablolarını güncelle
    username_to_use = user_data[user_id_str]["username"]
    
    # Günlük liderlik
    if user_id_str in period_data["daily_leaders"]:
        period_data["daily_leaders"][user_id_str]["xp"] += XP_PER_MESSAGE
    else:
        period_data["daily_leaders"][user_id_str] = {
            "username": username_to_use,
            "xp": XP_PER_MESSAGE
        }
    
    # Haftalık liderlik
    if user_id_str in period_data["weekly_leaders"]:
        period_data["weekly_leaders"][user_id_str]["xp"] += XP_PER_MESSAGE
    else:
        period_data["weekly_leaders"][user_id_str] = {
            "username": username_to_use,
            "xp": XP_PER_MESSAGE
        }
    
    # Aylık liderlik
    if user_id_str in period_data["monthly_leaders"]:
        period_data["monthly_leaders"][user_id_str]["xp"] += XP_PER_MESSAGE
    else:
        period_data["monthly_leaders"][user_id_str] = {
            "username": username_to_use,
            "xp": XP_PER_MESSAGE
        }
    
    # Verileri kaydet
    save_user_data(user_data)
    save_period_data(period_data)
    
    return {
        "xp": user_data[user_id_str]["xp"],
        "level": user_data[user_id_str]["level"],
        "message_count": user_data[user_id_str]["message_count"],
        "username": user_data[user_id_str]["username"],
        "leveled_up": leveled_up,
        "old_level": old_level,
        "new_level": new_level
    }

def get_top_users(period="all"):
    """Belirli bir dönemde en iyi kullanıcıları getir"""
    if period == "daily":
        period_data = load_period_data()
        leaders = period_data.get("daily_leaders", {})
        # XP'ye göre sırala
        sorted_leaders = sorted(leaders.items(), key=lambda x: x[1]["xp"], reverse=True)[:10]
        return sorted_leaders
    elif period == "weekly":
        period_data = load_period_data()
        leaders = period_data.get("weekly_leaders", {})
        # XP'ye göre sırala
        sorted_leaders = sorted(leaders.items(), key=lambda x: x[1]["xp"], reverse=True)[:10]
        return sorted_leaders
    elif period == "monthly":
        period_data = load_period_data()
        leaders = period_data.get("monthly_leaders", {})
        # XP'ye göre sırala
        sorted_leaders = sorted(leaders.items(), key=lambda x: x[1]["xp"], reverse=True)[:10]
        return sorted_leaders
    else:  # all time
        user_data = load_user_data()
        sorted_users = sorted(
            user_data.items(), 
            key=lambda x: x[1]["level"] * 1000 + x[1]["xp"], 
            reverse=True
        )[:10]
        return sorted_users

# Bot komutları
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Bot başlatıldığında çağrılır."""
    if update.message is not None and update.effective_user is not None:
        user = update.effective_user
        # Telegram kullanıcı adını kullan, yoksa first_name, yoksa varsayılan
        username = user.username if user.username else (user.first_name if user.first_name else "Bilinmeyen Kullanıcı")
        user_info = get_user_info(user.id)
        
        # Kullanıcının rütbesini al
        user_rank = get_user_rank(user_info["level"])
        
        await update.message.reply_text(
            f'🌟 Hoşgeldin, {username}!\n\n'
            f'🏆 Seviyen: {user_info["level"]} ({user_rank})\n'
            f'🔥 XP: {user_info["xp"]:,}\n'
            f'💬 Mesaj Sayın: {user_info["message_count"]}\n\n'
            f'🎯 Her mesajında +1 XP kazanırsın\n'
            f'💡 Komutlar için: /helprank'
        )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Yardım komutu."""
    if update.message is not None and update.effective_user is not None:
        user = update.effective_user
        
        # Temel yardım metni
        help_text = (
            '📚 Mevcut Komutlar:\n\n'
            '🌟 /start - Botu başlatır ve seviye bilgilerini gösterir\n'
            '💣 /helprank - Yardım menüsünü gösterir\n'
            '📊 /rank - Seviye bilgilerini ve ilerlemeyi gösterir\n'
            '🏆 /top - Tüm zamanların en iyi 10 kullanıcısı\n'
            '☀️ /daily - Günün en aktif 10 kullanıcısı (her gün sıfırlanır)\n'
            '📅 /weekly - Haftanın en aktif 10 kullanıcısı (her hafta sıfırlanır)\n'
            '📆 /monthly - Ayın en aktif 10 kullanıcısı (her ay sıfırlanır)\n\n'
            '🎯 Her mesaj gönderdiğinde 1 XP kazanırsın!'
        )
        
        # Admin kullanıcılar için ekstra yardım
        if user.id in ADMIN_IDS:
            help_text += '\n\n🔑 Admin Komutları:\n'
            help_text += '⚙️ /setlevel <kullanıcı_id | kullanıcı_adı> <seviye> - Belirtilen kullanıcıya seviye verir\n'
        
        await update.message.reply_text(help_text)

async def rank_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Kullanıcının seviye bilgilerini ve ilerlemeyi gösterir."""
    if update.message is not None and update.effective_user is not None:
        user = update.effective_user
        # Telegram kullanıcı adını kullan, yoksa first_name, yoksa varsayılan
        username = user.username if user.username else (user.first_name if user.first_name else "Bilinmeyen Kullanıcı")
        user_info = get_user_info(user.id)
        
        # Kullanıcının rütbesini al
        user_rank = get_user_rank(user_info["level"])
        
        # İlerleme yüzdesini hesapla
        progress_percent = calculate_progress_percent(user_info["xp"], user_info["level"])
        
        # Bir sonraki seviye için gereken XP
        xp_for_next_level = calculate_xp_for_level(user_info["level"])
        
        # Önceki seviyelerden gelen XP
        xp_used = sum(calculate_xp_for_level(i) for i in range(1, user_info["level"]))
        
        # Bu seviyede kazanılan XP
        xp_in_current_level = user_info["xp"] - xp_used
        
        await update.message.reply_text(
            f'👤 {username}\n\n'
            f'📊 Seviye: {user_info["level"]}/99 ({user_rank})\n'
            f'🔥 XP: {user_info["xp"]:,}\n'
            f'📈 İlerleme: {progress_percent:.1f}%\n'
            f'💪 Bu seviyede: {xp_in_current_level:,}/{xp_for_next_level:,} XP\n'
            f'💬 Mesajlar: {user_info["message_count"]:,}\n\n'
            f'🎉 Harika gidiyorsun!'
        )

async def top_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Tüm zamanların en iyi 10 kullanıcısı."""
    if update.message is not None:
        sorted_users = get_top_users("all")
        
        if not sorted_users:
            await update.message.reply_text("🚫 Henüz veri yok.")
            return
        
        leaderboard = "🏆 Tüm Zamanların En İyi 10 Kullanıcısı:\n\n"
        for i, (user_id, data) in enumerate(sorted_users, 1):
            username = data.get("username", "Bilinmeyen Kullanıcı")
            user_rank = get_user_rank(data['level'])
            leaderboard += f"🌟 {i}. {username}\n"
            leaderboard += f"   📊 Seviye: {data['level']} ({user_rank}) | 🔥 XP: {data['xp']:,}\n\n"
        
        await update.message.reply_text(leaderboard)

async def daily_top_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Günün en iyi 10 kullanıcısı."""
    if update.message is not None:
        sorted_users = get_top_users("daily")
        
        # Bugünün tarihi
        today = datetime.datetime.now().strftime("%d.%m.%Y")
        
        if not sorted_users:
            await update.message.reply_text("🚫 Henüz veri yok.")
            return
        
        leaderboard = f"☀️ {today} Tarihi İçin Günün En Aktif 10 Kullanıcısı:\n\n"
        for i, (user_id, data) in enumerate(sorted_users, 1):
            username = data.get("username", "Bilinmeyen Kullanıcı")
            xp = data.get("xp", 0)
            # Bu liderlik tablosunda seviye bilgisi doğrudan mevcut değil, bu yüzden varsayılan rütbe gösterilecek
            user_rank = "Tahta"  # Varsayılan rütbe
            leaderboard += f"🌟 {i}. {username}\n"
            leaderboard += f"   🔥 XP: {xp:,} ({user_rank})\n\n"
        
        await update.message.reply_text(leaderboard)

async def weekly_top_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Haftanın en iyi 10 kullanıcısı."""
    if update.message is not None:
        sorted_users = get_top_users("weekly")
        
        # Hafta bilgisi
        week_number = datetime.datetime.now().strftime("%W")
        year = datetime.datetime.now().strftime("%Y")
        
        if not sorted_users:
            await update.message.reply_text("🚫 Henüz veri yok.")
            return
        
        leaderboard = f"📅 {year} Yılı {week_number}. Haftası İçin Haftanın En Aktif 10 Kullanıcısı:\n\n"
        for i, (user_id, data) in enumerate(sorted_users, 1):
            username = data.get("username", "Bilinmeyen Kullanıcı")
            xp = data.get("xp", 0)
            # Bu liderlik tablosunda seviye bilgisi doğrudan mevcut değil, bu yüzden varsayılan rütbe gösterilecek
            user_rank = "Tahta"  # Varsayılan rütbe
            leaderboard += f"🌟 {i}. {username}\n"
            leaderboard += f"   🔥 XP: {xp:,} ({user_rank})\n\n"
        
        await update.message.reply_text(leaderboard)

async def monthly_top_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Ayın en iyi 10 kullanıcısı."""
    if update.message is not None:
        sorted_users = get_top_users("monthly")
        
        # Ay bilgisi
        month_year = datetime.datetime.now().strftime("%m.%Y")
        
        if not sorted_users:
            await update.message.reply_text("🚫 Henüz veri yok.")
            return
        
        leaderboard = f"📆 {month_year} Tarihi İçin Ayın En Aktif 10 Kullanıcısı:\n\n"
        for i, (user_id, data) in enumerate(sorted_users, 1):
            username = data.get("username", "Bilinmeyen Kullanıcı")
            xp = data.get("xp", 0)
            # Bu liderlik tablosunda seviye bilgisi doğrudan mevcut değil, bu yüzden varsayılan rütbe gösterilecek
            user_rank = "Tahta"  # Varsayılan rütbe
            leaderboard += f"🌟 {i}. {username}\n"
            leaderboard += f"   🔥 XP: {xp:,} ({user_rank})\n\n"
        
        await update.message.reply_text(leaderboard)

async def setlevel_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Admin komutu: Bir kullanıcıya seviye verir"""
    if update.message is None or update.effective_user is None:
        return
    
    user = update.effective_user
    
    # Sadece adminler bu komutu kullanabilir
    if user.id not in ADMIN_IDS:
        await update.message.reply_text("⛔ Bu komutu kullanma yetkiniz yok!")
        return
    
    # Komut argümanlarını al
    if not context.args or len(context.args) < 2:
        await update.message.reply_text("📚 Kullanım: /setlevel <kullanıcı_id | kullanıcı_adı> <seviye>\n👉 Örnek: /setlevel 123456789 10 veya /setlevel @kullaniciadi 10")
        return
    
    target_user_identifier = context.args[0]
    try:
        new_level = int(context.args[1])
        
        # Seviyeyi 1-99 arasında sınırla
        new_level = max(1, min(99, new_level))
        
        # Kullanıcı ID'si mi yoksa kullanıcı adı mı?
        if target_user_identifier.isdigit():
            # Sayısal ID
            target_user_id = int(target_user_identifier)
        else:
            # Kullanıcı adı
            target_user_id = find_user_id_by_username(target_user_identifier)
            if target_user_id is None:
                await update.message.reply_text(f"⛔ Kullanıcı '{target_user_identifier}' bulunamadı.\n👉 Kullanıcının daha önce mesaj gönderdiğinden emin olun.")
                return
        
        # Kullanıcının mevcut bilgilerini al
        user_data = load_user_data()
        target_user_info = user_data.get(str(target_user_id), {
            "username": f"Kullanıcı {target_user_id}",
            "level": 1
        })
        
        # Kullanıcının seviyesini ayarla
        result = set_user_level(target_user_id, new_level)
        
        # Sonucu gönder
        await update.message.reply_text(
            f"🎉 Kullanıcı {target_user_info['username']} için seviye başarıyla güncellendi!\n\n"
            f"↙️ Eski seviye: {result['old_level']}\n"
            f"↗️ Yeni seviye: 🏆 {result['new_level']}\n"
            f"🔥 Toplam XP: {result['xp']:,}\n\n"
            f"👏 İşlem başarıyla tamamlandı!"
        )
        
    except ValueError:
        await update.message.reply_text("⛔ Geçersiz seviye. Lütfen sayı girin.")
    except Exception as e:
        logger.error(f"Seviye ayarlama hatası: {e}")
        await update.message.reply_text("⛔ Seviye ayarlanırken bir hata oluştu.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Kullanıcının mesajını işle ve XP ver."""
    if update.message is not None and update.effective_user is not None:
        user = update.effective_user
        # Telegram kullanıcı adını kullan, yoksa first_name, yoksa varsayılan
        username = user.username if user.username else (user.first_name if user.first_name else "Bilinmeyen Kullanıcı")
        
        # Kullanıcının XP'sini güncelle
        user_stats = update_user_xp(user.id, username)
        
        # Seviye atlaması varsa bildirim gönder
        if user_stats["leveled_up"]:
            # Bir sonraki seviye için gereken XP
            next_level_xp = calculate_xp_for_level(user_stats["new_level"])
            
            await update.message.reply_text(
                f'🎉 Tebrikler {username}!\n\n'
                f'💪 Yeni seviyene ulaştın: 🏆 LV{user_stats["new_level"]}\n'
                f'📈 Bir sonraki seviye için: {next_level_xp:,} XP gerekiyor\n\n'
                f'🚀 Harika gidiyorsun!'
            )

def main() -> None:
    """Botu başlatır."""
    # Uygulamayı oluştur
    application = Application.builder().token(TOKEN).build()
    
    # Komut işleyicileri
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("helprank", help_command))
    application.add_handler(CommandHandler("rank", rank_command))
    application.add_handler(CommandHandler("top", top_command))
    application.add_handler(CommandHandler("daily", daily_top_command))
    application.add_handler(CommandHandler("weekly", weekly_top_command))
    application.add_handler(CommandHandler("monthly", monthly_top_command))
    application.add_handler(CommandHandler("setlevel", setlevel_command))
    
    # Mesaj işleyicisi (sadece metin mesajları)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Botu çalıştır
    print("Rank botu başlatılıyor...")
    application.run_polling()

if __name__ == "__main__":
    main()