# font_utils.py
"""
ابزارهای مدیریت فونت فارسی
"""

import os
import sys
import matplotlib
import matplotlib.font_manager as fm
from pathlib import Path


def get_project_root():
    """دریافت مسیر ریشه پروژه"""
    current_file = Path(__file__).resolve()
    project_root = current_file.parent.parent  # به پوشه اصلی پروژه برو
    return project_root


def setup_persian_font():
    """تنظیم فونت فارسی برای matplotlib"""

    project_root = get_project_root()
    fonts_dir = project_root / "fonts"

    print(f"📁 Project root: {project_root}")
    print(f"📁 Fonts directory: {fonts_dir}")

    # لیست فایل‌های فونت موجود
    font_files = list(fonts_dir.glob("*.ttf"))
    print(f"🔍 Found {len(font_files)} font files:")
    for font in font_files:
        print(f"   - {font.name} ({font.stat().st_size / 1024:.1f} KB)")

    # اولویت‌های فونت فارسی
    font_priority = [
        "Vazir.ttf",
        "IRANSans.ttf",
        "B Nazanin.ttf",
        "B Mitra.ttf",
        "B Lotus.ttf",
        "B Zar.ttf",
    ]

    # پیدا کردن فونت موجود
    selected_font = None
    for font_name in font_priority:
        font_path = fonts_dir / font_name
        if font_path.exists():
            selected_font = font_path
            print(f"✅ Selected font: {font_name}")
            break

    if not selected_font and font_files:
        # اگر فونتی با نام مشخص نبود، اولین فونت را انتخاب کن
        selected_font = font_files[0]
        print(f"✅ Using first available font: {selected_font.name}")

    if selected_font:
        try:
            # اضافه کردن فونت به matplotlib
            fm.fontManager.addfont(str(selected_font))

            # دریافت نام فونت
            font_prop = fm.FontProperties(fname=str(selected_font))
            font_name = font_prop.get_name()

            # تنظیم فونت در matplotlib
            matplotlib.rcParams['font.family'] = font_name
            matplotlib.rcParams['font.sans-serif'] = [font_name]
            matplotlib.rcParams['axes.unicode_minus'] = False

            print(f"✅ Persian font set: {font_name}")
            return True

        except Exception as e:
            print(f"❌ Error setting font: {e}")

    # اگر فونتی پیدا نشد، از فونت‌های سیستمی استفاده کن
    print("⚠️ No Persian font found in fonts directory, using system fonts")

    # فونت‌های فارسی سیستمی
    system_fonts = [
        'B Nazanin', 'B Mitra', 'B Lotus', 'B Yagut',
        'B Hamid', 'B Zar', 'B Tabassom', 'Iranian Sans',
        'Tahoma', 'Arial', 'Vazir', 'Sahel', 'IRANSans'
    ]

    # بررسی فونت‌های موجود در سیستم
    available_fonts = [f.name for f in fm.fontManager.ttflist]

    for font in system_fonts:
        if font in available_fonts:
            matplotlib.rcParams['font.family'] = font
            matplotlib.rcParams['font.sans-serif'] = [font]
            matplotlib.rcParams['axes.unicode_minus'] = False

            print(f"✅ Using system Persian font: {font}")
            return True

    # آخرین راه‌حل: فونت‌های fallback
    print("⚠️ No Persian font found, using fallback fonts")
    matplotlib.rcParams['font.family'] = ['DejaVu Sans', 'Arial', 'Tahoma', 'sans-serif']
    matplotlib.rcParams['axes.unicode_minus'] = False

    return False


def create_fallback_chart(words, counts, title="کلمات کلیدی"):
    """ایجاد نمودار با تنظیمات fallback برای فارسی"""
    import matplotlib.pyplot as plt
    import numpy as np

    # معکوس کردن کلمات برای نمایش RTL
    reversed_words = [word[::-1] for word in words]

    fig, ax = plt.subplots(figsize=(10, 7))

    # نمودار افقی
    y_pos = np.arange(len(reversed_words))
    bars = ax.barh(y_pos, counts, color='#4c72b0', edgecolor='#2c4c7a')

    # تنظیمات
    ax.set_title(title[::-1], fontsize=16, pad=20)  # معکوس کردن عنوان
    ax.set_xlabel("تعداد تکرار"[::-1], fontsize=12)

    # برچسب‌های محور Y
    ax.set_yticks(y_pos)
    ax.set_yticklabels(reversed_words, fontsize=12, ha='right')

    # معکوس کردن ترتیب
    ax.invert_yaxis()

    # اعداد روی میله‌ها
    for bar, count in zip(bars, counts):
        width = bar.get_width()
        ax.text(width + 0.5, bar.get_y() + bar.get_height() / 2,
                f'{count}', va='center', fontsize=11, fontweight='bold')

    # گرید
    ax.xaxis.grid(True, linestyle='--', alpha=0.3)
    ax.set_axisbelow(True)

    plt.tight_layout()
    return fig


def test_font_display():
    """تست نمایش فونت فارسی"""
    import matplotlib.pyplot as plt
    import numpy as np

    # تنظیم فونت
    setup_persian_font()

    # ایجاد نمودار تست
    fig, ax = plt.subplots(figsize=(8, 5))

    # داده‌های تست فارسی
    words = ["برنامه", "تحلیل", "داده", "وبسایت", "نمودار"]
    counts = [25, 18, 12, 8, 5]

    # نمودار
    bars = ax.bar(words, counts, color=['#ff6b6b', '#4ecdc4', '#45b7d1', '#96ceb4', '#feca57'])

    # تنظیمات فارسی
    try:
        ax.set_title("تست نمایش فونت فارسی", fontsize=16, pad=20)
        ax.set_ylabel("تعداد", fontsize=12)
        ax.set_xlabel("کلمات", fontsize=12)

        # چرخش برچسب‌ها
        plt.setp(ax.get_xticklabels(), rotation=15, ha='right')

    except:
        # اگر فونت کار نکرد، از fallback استفاده کن
        ax.set_title("Persian Font Test", fontsize=16)
        ax.set_ylabel("Count", fontsize=12)

    # ذخیره تصویر
    plt.tight_layout()
    plt.savefig("font_test.png", dpi=150, bbox_inches='tight')
    plt.close()

    print("✅ Font test saved as 'font_test.png'")

    # بررسی وجود فایل
    if os.path.exists("font_test.png"):
        return True
    return False


if __name__ == "__main__":
    print("🧪 Testing font setup...")
    setup_persian_font()
    test_font_display()