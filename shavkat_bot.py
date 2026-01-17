import logging
import requests
import tempfile
from pathlib import Path
import yt_dlp
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Bot token
BOT_TOKEN = "8253159744:AAHQbg4-tAdA0LIPIihhDEfwyS-GKP9gvkI"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send a message when the command /start is issued."""
    await update.message.reply_text(
        "👋 Welcome to Instagram Video Downloader!\n\n"
        "✅ Download videos in ORIGINAL quality\n"
        "🎵 Get video information\n\n"
        "Just send me an Instagram link!"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send a message when the command /help is issued."""
    await update.message.reply_text(
        "📖 How to use:\n"
        "1. Copy any Instagram video link\n"
        "2. Send it to me\n"
        "3. Get the video instantly!\n\n"
        "Supported:\n"
        "• Reels ✅\n"
        "• Posts ✅\n"
        "• Stories ✅\n"
        "• IGTV ✅"
    )

async def download_instagram_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Download Instagram video using yt-dlp."""
    url = update.message.text.strip()
    
    if 'instagram.com' not in url:
        await update.message.reply_text("❌ Please send a valid Instagram link!")
        return
    
    processing_msg = await update.message.reply_text("⏳ Downloading video...")
    
    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            video_file = temp_path / "video.mp4"
            
            # yt-dlp options for Instagram
            ydl_opts = {
                'format': 'best',
                'outtmpl': str(video_file),
                'quiet': True,
                'no_warnings': True,
            }
            
            # Download video
            await processing_msg.edit_text("📥 Downloading in high quality...")
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                
                # Get video info
                title = info.get('title', 'Instagram Video')
                description = info.get('description', '')
                uploader = info.get('uploader', 'Unknown')
                like_count = info.get('like_count', 0)
                view_count = info.get('view_count', 0)
                
                logger.info(f"Downloaded: {title}")
            
            if not video_file.exists():
                await processing_msg.edit_text("❌ Could not download. Video might be private or deleted.")
                return
            
            # Prepare caption
            caption = "✅ Downloaded successfully!\n\n"
            
            if uploader and uploader != 'Unknown':
                caption += f"👤 By: {uploader}\n"
            
            if view_count > 0:
                caption += f"👁 Views: {view_count:,}\n"
            
            if like_count > 0:
                caption += f"❤️ Likes: {like_count:,}\n"
            
            if description and len(description) > 0:
                # Add first 100 chars of description
                desc_preview = description[:100] + "..." if len(description) > 100 else description
                caption += f"\n📝 {desc_preview}\n"
            
            # Send video
            await processing_msg.edit_text("📤 Uploading...")
            
            file_size = video_file.stat().st_size
            logger.info(f"Video size: {file_size / (1024*1024):.2f} MB")
            
            # Telegram limit is 50MB for bots
            if file_size > 50 * 1024 * 1024:
                await processing_msg.edit_text(
                    "❌ Video is too large (>50MB)\n\n"
                    "Telegram bots can only send videos up to 50MB.\n"
                    "Try a shorter video or download directly from Instagram."
                )
                return
            
            with open(video_file, 'rb') as video:
                await update.message.reply_video(
                    video=video,
                    caption=caption,
                    supports_streaming=True,
                    width=1080,
                    height=1920
                )
            
            await processing_msg.delete()
            
    except yt_dlp.utils.DownloadError as e:
        error_msg = str(e)
        if "Private video" in error_msg or "login" in error_msg.lower():
            await processing_msg.edit_text(
                "❌ Cannot download!\n\n"
                "This account is PRIVATE. I can only download from public accounts."
            )
        elif "Video unavailable" in error_msg:
            await processing_msg.edit_text(
                "❌ Video not found!\n\n"
                "The video might be:\n"
                "• Deleted\n"
                "• Link is broken\n"
                "• Temporarily unavailable"
            )
        else:
            await processing_msg.edit_text(
                f"❌ Download failed!\n\n"
                f"Error: {error_msg[:150]}"
            )
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        await processing_msg.edit_text(
            f"❌ Unexpected error!\n\n"
            f"Details: {str(e)[:100]}\n\n"
            "Please try again or check if:\n"
            "• Link is correct\n"
            "• Account is public\n"
            "• Video still exists"
        )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle incoming messages."""
    text = update.message.text.strip()
    
    if 'instagram.com' in text:
        await download_instagram_video(update, context)
    else:
        await update.message.reply_text(
            "📱 Send me an Instagram link!\n\n"
            "Examples:\n"
            "• https://www.instagram.com/reel/ABC123/\n"
            "• https://www.instagram.com/p/XYZ789/\n\n"
            "Works with:\n"
            "✅ Reels\n"
            "✅ Posts\n"
            "✅ Stories\n"
            "✅ IGTV"
        )

if __name__ == '__main__':
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    logger.info("🤖 Bot started successfully!")
    logger.info("📱 Ready to download Instagram videos!")
    logger.info("⚡ No FFmpeg required - Pure Python solution!")
    
    app.run_polling()