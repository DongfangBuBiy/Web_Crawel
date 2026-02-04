# analysis.py - ماژول تحلیل داده‌های کراول شده (سازگار با ساختار جدید spider.py)
import json
import os
import numpy as np
import matplotlib

matplotlib.use('Agg')  # برای جلوگیری از مشکلات در محیط‌های بدون نمایشگر
import matplotlib.pyplot as plt
from collections import Counter

DATA_PATH = os.path.join("output", "data.json")


def load_data():
    """
    بارگذاری داده‌های کراول شده با استخراج صحیح ساختارهای تو در تو

    Returns:
        list: لیست صفحات معتبر با ساختار استاندارد
    """
    if not os.path.exists(DATA_PATH):
        print("❌ فایل داده یافت نشد")
        return []

    try:
        with open(DATA_PATH, encoding="utf-8") as f:
            raw_data = json.load(f)

        # تبدیل دیکشنری به لیست اگر لازم باشد
        if isinstance(raw_data, dict):
            raw_data = [raw_data]

        # فیلتر کردن صفحات معتبر (بدون خطا و با ساختار کامل)
        valid_pages = []
        for page in raw_data:
            # نادیده گرفتن صفحات با خطا
            if not isinstance(page, dict) or 'error' in page:
                continue

            # بررسی وجود ساختارهای اصلی
            has_content = 'content' in page and isinstance(page['content'], dict)
            has_keywords = 'keywords' in page and isinstance(page['keywords'], dict)

            if has_content or has_keywords:
                valid_pages.append(page)

        print(f"✅ {len(valid_pages)} صفحه معتبر از {len(raw_data)} آیتم کل بارگذاری شد")
        return valid_pages

    except Exception as e:
        print(f"❌ خطا در بارگذاری داده: {e}")
        return []


def extract_text_lengths(pages):
    """استخراج طول متن از ساختار تو در تو"""
    lengths = []
    for page in pages:
        content = page.get('content', {})
        text_length = content.get('text_length', 0)
        if isinstance(text_length, (int, float)) and text_length > 0:
            lengths.append(text_length)
    return lengths


def extract_languages(pages):
    """استخراج زبان‌ها از ساختار تو در تو"""
    languages = []
    for page in pages:
        content = page.get('content', {})
        lang = content.get('language', 'unknown')
        if lang and lang != 'unknown':
            languages.append(lang)
    return languages


def extract_top_keywords(pages):
    """استخراج کلمات کلیدی از ساختار تو در تو با پشتیبانی از فرمت‌های مختلف"""
    all_words = []
    for page in pages:
        # روش ۱: از بخش keywords
        keywords_info = page.get('keywords', {})
        keywords = keywords_info.get('top_keywords', [])

        # روش ۲: اگر در بخش content وجود داشت (برای سازگاری با نسخه‌های قدیمی)
        if not keywords:
            content = page.get('content', {})
            keywords = content.get('top_keywords', [])

        # پردازش فرمت‌های مختلف کلمات کلیدی
        for kw in keywords:
            if isinstance(kw, list) and len(kw) >= 2:
                word = kw[0]
                if isinstance(word, str) and len(word) > 1:
                    all_words.append(word.lower())
            elif isinstance(kw, dict) and 'keyword' in kw:
                word = kw['keyword']
                if isinstance(word, str) and len(word) > 1:
                    all_words.append(word.lower())
            elif isinstance(kw, str) and len(kw) > 1:
                all_words.append(kw.lower())

    return all_words


# 1️⃣ آمار عددی - اصلاح شده برای ساختار تو در تو
def numeric_stats():
    """
    محاسبه آمار عددی طول متن

    Returns:
        dict: دیکشنری شامل میانگین، میانه، انحراف معیار، حداکثر و حداقل
    """
    pages = load_data()
    if not pages:
        return None

    lengths = extract_text_lengths(pages)
    if not lengths:
        return None

    return {
        "mean": float(np.mean(lengths)),
        "median": float(np.median(lengths)),
        "std": float(np.std(lengths)),
        "max": int(np.max(lengths)),
        "min": int(np.min(lengths)),
        "count": len(lengths),
    }


# 2️⃣ نمودار زبان - اصلاح شده برای ساختار تو در تو
def plot_languages():
    """
    تولید نمودار توزیع زبان‌ها

    Returns:
        matplotlib.figure.Figure: نمودار پای یا None در صورت عدم وجود داده
    """
    pages = load_data()
    if not pages:
        return None

    languages = extract_languages(pages)
    if not languages:
        return None

    lang_counter = Counter(languages)

    # ترجمه نام زبان‌ها برای نمایش بهتر
    lang_names = {
        'fa': 'فارسی',
        'en': 'انگلیسی',
        'unknown': 'نامشخص'
    }

    # ایجاد دیکشنری با نام‌های فارسی
    labeled_counts = {}
    for lang, count in lang_counter.items():
        label = lang_names.get(lang, lang)
        labeled_counts[label] = count

    # تولید نمودار
    fig, ax = plt.subplots(figsize=(8, 6))
    colors = ['#3498db', '#e74c3c', '#2ecc71', '#f39c12', '#9b59b6']

    wedges, texts, autotexts = ax.pie(
        labeled_counts.values(),
        labels=labeled_counts.keys(),
        autopct='%1.1f%%',
        colors=colors[:len(labeled_counts)],
        startangle=90,
        textprops={'fontsize': 12, 'fontweight': 'bold'},
        wedgeprops={'edgecolor': 'white', 'linewidth': 2}
    )

    # تنظیم رنگ متن‌ها
    for text in texts:
        text.set_color('#2c3e50')
    for autotext in autotexts:
        autotext.set_color('white')
        autotext.set_fontweight('bold')

    ax.set_title('توزیع زبان صفحات', fontsize=16, fontweight='bold', color='#2c3e50', pad=20)
    ax.axis('equal')  # دایره کامل

    plt.tight_layout()
    return fig


# 3️⃣ نمودار طول متن - اصلاح شده برای ساختار تو در تو
def plot_text_length():
    """
    تولید نمودار توزیع طول متن

    Returns:
        matplotlib.figure.Figure: نمودار هیستوگرام یا None در صورت عدم وجود داده
    """
    pages = load_data()
    if not pages:
        return None

    lengths = extract_text_lengths(pages)
    if not lengths:
        return None

    fig, ax = plt.subplots(figsize=(10, 6))

    # تعیین تعداد بازه‌ها بر اساس داده‌ها
    n_bins = min(20, max(5, len(lengths) // 10))

    # رسم هیستوگرام
    n, bins, patches = ax.hist(
        lengths,
        bins=n_bins,
        color='#3498db',
        edgecolor='white',
        linewidth=2,
        alpha=0.85
    )

    # رنگ‌آمیزی میله‌ها بر اساس ارتفاع
    for i, patch in enumerate(patches):
        color_intensity = (i + 1) / len(patches)
        patch.set_facecolor(
            f'#{int(52 + 150 * color_intensity):02x}{int(152 - 100 * color_intensity):02x}{int(187 - 80 * color_intensity):02x}')

    # افزودن خط میانگین
    mean_length = np.mean(lengths)
    ax.axvline(mean_length, color='#e74c3c', linestyle='--', linewidth=2, label=f'میانگین: {mean_length:,.0f}')

    # تنظیمات محورها و عنوان
    ax.set_title('توزیع طول متن صفحات (بر اساس کاراکتر)', fontsize=16, fontweight='bold', color='#2c3e50', pad=20)
    ax.set_xlabel('تعداد کاراکترها', fontsize=13, color='#34495e', fontweight='bold')
    ax.set_ylabel('تعداد صفحات', fontsize=13, color='#34495e', fontweight='bold')
    ax.legend(loc='upper right', fontsize=11)
    ax.grid(True, alpha=0.3, linestyle='--', color='#bdc3c7')

    # تنظیم رنگ محورها
    ax.tick_params(axis='both', colors='#34495e')
    for spine in ax.spines.values():
        spine.set_color('#bdc3c7')

    plt.tight_layout()
    return fig


# 4️⃣ پرتکرارترین کلمات سایت - اصلاح شده برای ساختار تو در تو
def plot_top_keywords():
    """
    تولید نمودار کلمات کلیدی پرتکرار

    Returns:
        matplotlib.figure.Figure: نمودار میله‌ای یا None در صورت عدم وجود داده
    """
    pages = load_data()
    if not pages:
        return None

    all_words = extract_top_keywords(pages)
    if not all_words:
        return None

    # شمارش کلمات و انتخاب ۱۵ کلمه پرتکرار
    word_counter = Counter(all_words)
    top_keywords = word_counter.most_common(15)

    if not top_keywords:
        return None

    words, counts = zip(*top_keywords)

    # ایجاد نمودار
    fig, ax = plt.subplots(figsize=(12, 7))

    # رنگ‌های متنوع برای میله‌ها
    colors = plt.cm.Set3(np.linspace(0.1, 0.9, len(words)))

    bars = ax.barh(
        range(len(words)),
        counts,
        color=colors,
        edgecolor='white',
        linewidth=2,
        alpha=0.9
    )

    # معکوس کردن محور y برای نمایش بهتر
    ax.set_yticks(range(len(words)))
    ax.set_yticklabels(words, fontsize=12, color='#2c3e50')
    ax.invert_yaxis()

    # افزودن اعداد روی میله‌ها
    for i, (bar, count) in enumerate(zip(bars, counts)):
        ax.text(
            count + max(counts) * 0.02,
            bar.get_y() + bar.get_height() / 2,
            str(count),
            va='center',
            fontsize=11,
            fontweight='bold',
            color='#2c3e50'
        )

    # تنظیمات عنوان و محورها
    ax.set_title('کلمات کلیدی پرتکرار در صفحات', fontsize=16, fontweight='bold', color='#2c3e50', pad=20)
    ax.set_xlabel('تعداد تکرار', fontsize=13, color='#34495e', fontweight='bold')
    ax.set_ylabel('کلمه کلیدی', fontsize=13, color='#34495e', fontweight='bold')

    # خطوط شبکه
    ax.grid(axis='x', alpha=0.3, linestyle='--', color='#bdc3c7')
    ax.set_axisbelow(True)

    # تنظیم رنگ محورها
    ax.tick_params(axis='both', colors='#34495e')
    for spine in ax.spines.values():
        spine.set_color('#bdc3c7')

    plt.tight_layout()
    return fig


def generate_analysis_result():
    """
    تولید گزارش کامل تحلیلی به صورت JSON

    Returns:
        dict: دیکشنری شامل آمار کامل تحلیل یا None در صورت عدم وجود داده
    """
    pages = load_data()
    if not pages:
        return None

    # آمار طول متن
    lengths = extract_text_lengths(pages)
    if lengths:
        stats = {
            "mean_text_length": float(np.mean(lengths)),
            "median_text_length": float(np.median(lengths)),
            "std_text_length": float(np.std(lengths)),
            "max_text_length": int(np.max(lengths)),
            "min_text_length": int(np.min(lengths)),
        }
    else:
        stats = {
            "mean_text_length": 0,
            "median_text_length": 0,
            "std_text_length": 0,
            "max_text_length": 0,
            "min_text_length": 0,
        }

    # توزیع زبان‌ها
    languages = extract_languages(pages)
    lang_distribution = dict(Counter(languages).most_common()) if languages else {}

    # کلمات کلیدی
    all_words = extract_top_keywords(pages)
    top_keywords = Counter(all_words).most_common(20) if all_words else []

    # تحلیل نوع سایت
    site_types = []
    for page in pages:
        content = page.get('content', {})
        site_type = content.get('site_type', 'عمومی')
        site_types.append(site_type)

    site_distribution = dict(Counter(site_types).most_common()) if site_types else {}

    # امتیاز کلی
    overall_scores = []
    for page in pages:
        quality = page.get('quality_metrics', {})
        score = quality.get('overall_score', 0)
        if isinstance(score, (int, float)):
            overall_scores.append(score)

    quality_stats = {
        "mean_score": float(np.mean(overall_scores)) if overall_scores else 0,
        "max_score": int(np.max(overall_scores)) if overall_scores else 0,
        "min_score": int(np.min(overall_scores)) if overall_scores else 0,
    }

    return {
        "stats": stats,
        "languages": lang_distribution,
        "site_types": site_distribution,
        "top_keywords": top_keywords,
        "quality_metrics": quality_stats,
        "pages_count": len(pages),
        "valid_pages_count": len([p for p in pages if 'error' not in p]),
        "timestamp": pages[-1].get('basic_info', {}).get('crawl_timestamp', 'نامشخص') if pages else 'نامشخص'
    }


# ======================
# توابع تست و دیباگ
# ======================

def test_analysis():
    """تابع تست برای بررسی عملکرد ماژول"""
    print("=" * 60)
    print("🧪 تست ماژول تحلیل داده‌ها")
    print("=" * 60)

    # تست بارگذاری داده
    print("\n📥 بارگذاری داده‌ها...")
    pages = load_data()
    print(f"✅ تعداد صفحات معتبر: {len(pages)}")

    if not pages:
        print("⚠️ هیچ داده معتبری یافت نشد")
        return

    # تست آمار عددی
    print("\n📊 آمار عددی طول متن:")
    stats = numeric_stats()
    if stats:
        for key, value in stats.items():
            print(f"  • {key}: {value:.2f}" if isinstance(value, float) else f"  • {key}: {value}")

    # تست استخراج زبان‌ها
    print("\n🌍 زبان‌های شناسایی شده:")
    langs = extract_languages(pages)
    if langs:
        for lang, count in Counter(langs).most_common():
            print(f"  • {lang}: {count} صفحه")

    # تست استخراج کلمات کلیدی
    print("\n🔑 نمونه کلمات کلیدی:")
    words = extract_top_keywords(pages)
    if words:
        for word, count in Counter(words).most_common(5):
            print(f"  • {word}: {count} بار")

    # تست گزارش کامل
    print("\n📋 نمونه گزارش کامل:")
    report = generate_analysis_result()
    if report:
        print(f"  • تعداد صفحات: {report['pages_count']}")
        print(f"  • میانگین طول متن: {report['stats']['mean_text_length']:,.0f} کاراکتر")
        print(f"  • زبان اصلی: {list(report['languages'].keys())[0] if report['languages'] else 'نامشخص'}")

    print("\n" + "=" * 60)
    print("✅ تست با موفقیت انجام شد")
    print("=" * 60)


if __name__ == "__main__":
    test_analysis()